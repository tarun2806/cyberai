import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

from ..config.settings import settings

logger = logging.getLogger("Cyberai.DB")

def _build_engine():
    """
    Build SQLAlchemy engine with configuration-driven database selection.
    
    - SQLite: Development mode with check_same_thread=False, no pooling config.
    - PostgreSQL: Production mode with connection pooling and health checks.
    """
    url = settings.DATABASE_URL
    
    if url.startswith("sqlite"):
        # --- SQLite Development Configuration ---
        logger.info(f"[DB] Configuring SQLite engine: {url}")
        eng = create_engine(
            url,
            connect_args={"check_same_thread": False},
        )
        
        # Enable WAL mode for better concurrent read performance in SQLite
        @event.listens_for(eng, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
        
        logger.info("[DB] SQLite engine ready (development mode)")
        return eng
    else:
        # --- PostgreSQL Production Configuration ---
        pool_size = settings.DB_POOL_SIZE
        max_overflow = settings.DB_MAX_OVERFLOW
        pool_pre_ping = settings.DB_POOL_PRE_PING
        pool_recycle = settings.DB_POOL_RECYCLE
        
        logger.info(
            f"[DB] Configuring PostgreSQL engine: "
            f"pool_size={pool_size}, max_overflow={max_overflow}, "
            f"pool_pre_ping={pool_pre_ping}, pool_recycle={pool_recycle}s"
        )
        
        eng = create_engine(
            url,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_pre_ping=pool_pre_ping,
            pool_recycle=pool_recycle,
            pool_timeout=30,
        )
        
        logger.info("[DB] PostgreSQL engine ready (production mode)")
        return eng


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
