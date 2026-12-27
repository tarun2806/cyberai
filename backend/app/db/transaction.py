"""
Transaction Safety Module for CyberAI.

Provides:
- Atomic transaction context manager for critical write paths
- Bounded exponential backoff retry decorator for transient DB errors
- Safe rollback on failure to prevent partial persistence

Phase 4A: Production Security & Reliability Hardening
"""

import logging
import time
import functools
from contextlib import contextmanager
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError, DBAPIError, IntegrityError

logger = logging.getLogger("Cyberai.Transaction")

# PostgreSQL transient error codes that are safe to retry
_TRANSIENT_PG_CODES = frozenset([
    "40001",  # serialization_failure
    "40P01",  # deadlock_detected
    "08006",  # connection_failure
    "08001",  # sqlclient_unable_to_establish_sqlconnection
    "08004",  # sqlserver_rejected_establishment_of_sqlconnection
    "57P01",  # admin_shutdown
    "57P02",  # crash_shutdown
    "57P03",  # cannot_connect_now
])

# Maximum retry configuration
MAX_RETRIES = 3
BASE_BACKOFF_MS = 100  # 100ms base, doubles each retry


def _is_transient_error(exc: Exception) -> bool:
    """
    Determine if a database exception is transient and safe to retry.
    
    Only retries:
    - OperationalError with transient PostgreSQL state codes
    - DBAPIError with transient connection issues
    
    Never retries:
    - IntegrityError (bad input / constraint violations)
    - ProgrammingError (bugs)
    - Validation errors
    - Any non-database exception
    """
    if isinstance(exc, IntegrityError):
        return False
    
    if isinstance(exc, (OperationalError, DBAPIError)):
        # Check for PostgreSQL-specific error codes
        orig = getattr(exc, 'orig', None)
        if orig is not None:
            pgcode = getattr(orig, 'pgcode', None)
            if pgcode and pgcode in _TRANSIENT_PG_CODES:
                return True
        
        # Check for generic connection errors (SQLite or PG)
        error_str = str(exc).lower()
        transient_patterns = [
            "database is locked",       # SQLite under load
            "connection refused",        # DB temporarily down
            "connection reset",          # Network blip
            "could not connect",         # Startup race
            "server closed the connection",
        ]
        return any(pattern in error_str for pattern in transient_patterns)
    
    return False


@contextmanager
def atomic_transaction(db: Session):
    """
    Context manager for atomic database transactions.
    
    Usage:
        with atomic_transaction(db):
            db.add(record)
            db.add(related_record)
        # Both records committed or neither committed
    
    On exception: rolls back and re-raises.
    On success: commits once at the end.
    """
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def with_transient_retry(max_retries: int = MAX_RETRIES, base_backoff_ms: int = BASE_BACKOFF_MS):
    """
    Decorator that retries a function on transient database errors.
    
    Uses bounded exponential backoff: 100ms, 200ms, 400ms.
    
    Only retries errors identified as transient by _is_transient_error().
    Non-transient errors (integrity violations, auth errors, programming errors)
    are raised immediately without retry.
    
    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        base_backoff_ms: Base backoff in milliseconds (default: 100)
    
    Usage:
        @with_transient_retry()
        def create_incident(db, data):
            ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    last_exception = exc
                    
                    if not _is_transient_error(exc):
                        # Non-transient error — fail immediately
                        raise
                    
                    if attempt >= max_retries:
                        # Exhausted retries
                        logger.error(
                            f"[Transaction] {func.__name__} failed after {max_retries + 1} attempts: {exc}"
                        )
                        raise
                    
                    # Calculate backoff with exponential increase
                    backoff_s = (base_backoff_ms * (2 ** attempt)) / 1000.0
                    logger.warning(
                        f"[Transaction] Transient error in {func.__name__} "
                        f"(attempt {attempt + 1}/{max_retries + 1}): {type(exc).__name__}. "
                        f"Retrying in {backoff_s:.3f}s..."
                    )
                    time.sleep(backoff_s)
            
            # Should not reach here, but safety net
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator
