"""
DeduplicationEngine - Phase 3D.1 Incident Correlation Foundation

Responsible for:
- Determining whether incoming events are materially identical to recent events
- Preventing duplicate alert/incident flooding
- Bounded deduplication state with TTLs

This is NOT incident grouping. It's duplicate detection.
"""

import logging
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_

from ..db.models import ThreatEvent
from ..config.loader import get_config
from ..core.redis_client import RedisClient

logger = logging.getLogger(__name__)


class DeduplicationEngine:
    """
    Detects duplicate events to prevent alert flooding.
    
    Fingerprint considers:
    - source_ip
    - destination_ip (if available)
    - threat_type
    - detection category
    - user identity (if available)
    - relevant request characteristics
    
    Does NOT hash raw sensitive evidence unnecessarily.
    """
    
    def __init__(self):
        self.config = get_config()
        self._load_deduplication_config()
        self.redis_client = RedisClient()
    
    def _load_deduplication_config(self):
        """Load deduplication configuration."""
        # Incident config is in thresholds.yaml under 'incident' section
        incident_config = self.config.get('thresholds', 'incident', {})
        
        self.deduplication_window_seconds = incident_config.get(
            'deduplication_window_seconds',
            300  # 5 minutes default
        )
        
        logger.info(f"DeduplicationEngine initialized: window={self.deduplication_window_seconds}s")
    
    def check_duplicate(self, event_data: Dict[str, Any], db: Session) -> Dict[str, Any]:
        """
        Check if the event is a duplicate of a recent event.
        
        Args:
            event_data: The threat event result from InferenceEngine
            db: Database session
            
        Returns:
            Dict with duplicate information:
            {
                "is_duplicate": bool,
                "fingerprint": str,
                "duplicate_count": int,
                "last_seen": Optional[datetime]
            }
        """
        # Generate deterministic fingerprint
        fingerprint = self._generate_fingerprint(event_data)
        
        # Check Redis cache first (fast path)
        cached_result = self._check_redis_cache(fingerprint)
        if cached_result is not None:
            logger.debug(f"Duplicate detected via Redis cache: {fingerprint}")
            return cached_result
        
        # Check database (fallback if Redis unavailable or cache miss)
        db_result = self._check_database(fingerprint, db)
        
        if db_result:
            # Update Redis cache for future fast lookups
            self._update_redis_cache(fingerprint, db_result)
            logger.debug(f"Duplicate detected via database: {fingerprint}")
            return db_result
        
        # Not a duplicate - cache this as seen
        self._cache_fingerprint(fingerprint)
        
        return {
            "is_duplicate": False,
            "fingerprint": fingerprint,
            "duplicate_count": 0,
            "last_seen": None
        }
    
    def _generate_fingerprint(self, event_data: Dict[str, Any]) -> str:
        """
        Generate deterministic fingerprint for deduplication.
        
        Uses only non-sensitive fields:
        - source_ip
        - destination_ip (if available)
        - threat_type (derived from individual_scores)
        - threat_subtype (specific attack sub-category to distinguish SQLi vs XSS etc.)
        - severity
        - user_id (if available)
        
        Does NOT include:
        - raw_features (may contain sensitive data)
        - explanation (may contain sensitive patterns)
        - raw payload content
        """
        # Extract threat type and sub-type
        threat_type = self._extract_threat_type(event_data)
        threat_subtype = self._extract_threat_subtype(event_data)
        
        # Build fingerprint fields (deterministic order)
        fingerprint_fields = {
            'source_ip': event_data.get('source_ip', 'unknown'),
            'destination_ip': event_data.get('temporal', {}).get('destination_ip') or 'unknown',
            'threat_type': threat_type,
            'threat_subtype': threat_subtype,
            'severity': event_data.get('severity', 'LOW'),
            'user_id': event_data.get('user_email') or 'unknown'
        }
        
        # Create deterministic string representation
        fingerprint_string = '|'.join(
            f"{k}:{v}" for k, v in sorted(fingerprint_fields.items())
        )
        
        # Compute SHA-256 hash
        return hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    def _extract_threat_subtype(self, event_data: Dict[str, Any]) -> str:
        """
        Extract specific detection subtype to prevent cross-attack deduplication false positives.
        Phase 3D.4: Distinguishes SQLi vs XSS, Port Scans vs C2 Beacons, Brute Force vs Spray.
        """
        threat_type = self._extract_threat_type(event_data)
        explanation = str(event_data.get('explanation', '')).upper()
        
        # Check HTTP sub-types
        if threat_type == 'HTTP':
            if "SQL" in explanation or "UNION" in explanation:
                return "HTTP_SQLI"
            if "XSS" in explanation or "SCRIPT" in explanation:
                return "HTTP_XSS"
            return "HTTP_GENERIC"
            
        # Check Network sub-types
        if threat_type == 'NETWORK':
            if "PORT SCAN" in explanation or "SCAN" in explanation:
                return "NETWORK_PORT_SCAN"
            if "BEACON" in explanation or "C2" in explanation:
                return "NETWORK_C2_BEACON"
            return "NETWORK_GENERIC"
            
        # Check Auth sub-types
        if threat_type == 'AUTH':
            if "SPRAY" in explanation:
                return "AUTH_PASSWORD_SPRAY"
            if "BRUTE" in explanation or "FAILURE" in explanation:
                return "AUTH_BRUTE_FORCE"
            return "AUTH_GENERIC"
            
        # Check Phishing sub-types
        if threat_type == 'PHISHING':
            ind = event_data.get('individual_scores', {})
            if ind.get('phishing_url_score', 0) > ind.get('phishing_email_score', 0):
                return "PHISHING_URL"
            if ind.get('phishing_email_score', 0) > 0:
                return "PHISHING_EMAIL"
            return "PHISHING_GENERIC"

        return threat_type

    def _extract_threat_type(self, event_data: Dict[str, Any]) -> str:
        """Extract primary threat type from event data."""
        individual_scores = event_data.get('individual_scores', {})
        
        # Find highest scoring domain
        max_score = 0
        max_domain = "UNKNOWN"
        
        for domain, score in individual_scores.items():
            if score > max_score:
                max_score = score
                max_domain = domain
        
        # Map domain names to threat types
        threat_type_map = {
            'network_score': 'NETWORK',
            'malware_score': 'MALWARE',
            'phishing_url_score': 'PHISHING',
            'phishing_email_score': 'PHISHING',
            'zeroday_score': 'ZERO_DAY',
            'auth_score': 'AUTH',
            'http_score': 'HTTP'
        }
        
        return threat_type_map.get(max_domain, 'UNKNOWN')
    
    def _check_redis_cache(self, fingerprint: str) -> Optional[Dict[str, Any]]:
        """
        Check Redis cache for duplicate fingerprint.
        
        Returns None if Redis unavailable or no match.
        """
        try:
            redis_key = f"cyberai:dedup:{fingerprint}"
            cached_data = self.redis_client.get(redis_key)
            
            if cached_data:
                import json
                data = json.loads(cached_data)
                return {
                    "is_duplicate": True,
                    "fingerprint": fingerprint,
                    "duplicate_count": data.get('count', 1),
                    "last_seen": data.get('last_seen')
                }
        except Exception as e:
            logger.warning(f"Redis deduplication check failed: {e}")
            # Fail gracefully - fall back to database check
        
        return None
    
    def _check_database(self, fingerprint: str, db: Session) -> Optional[Dict[str, Any]]:
        """
        Check database for recent events with same fingerprint.
        
        Only checks events within deduplication window.
        
        Phase 3D.2: Now uses stored fingerprint column for exact matching.
        """
        try:
            window_start = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=self.deduplication_window_seconds)
            
            # Query for recent events with exact fingerprint match
            recent_events = db.query(ThreatEvent).filter(
                ThreatEvent.fingerprint == fingerprint,
                ThreatEvent.timestamp >= window_start
            ).order_by(ThreatEvent.timestamp.desc()).limit(10).all()
            
            if recent_events:
                return {
                    "is_duplicate": True,
                    "fingerprint": fingerprint,
                    "duplicate_count": len(recent_events),
                    "last_seen": recent_events[0].timestamp
                }
        except Exception as e:
            logger.error(f"Database deduplication check failed: {e}")
        
        return None
    
    def _update_redis_cache(self, fingerprint: str, result: Dict[str, Any]):
        """Update Redis cache with duplicate information."""
        try:
            redis_key = f"cyberai:dedup:{fingerprint}"
            import json
            
            cached_data = {
                'count': result.get('duplicate_count', 1),
                'last_seen': result.get('last_seen').isoformat() if result.get('last_seen') else None
            }
            
            # Set with TTL equal to deduplication window
            self.redis_client.setex(
                redis_key,
                self.deduplication_window_seconds,
                json.dumps(cached_data)
            )
        except Exception as e:
            logger.warning(f"Redis deduplication cache update failed: {e}")
    
    def _cache_fingerprint(self, fingerprint: str):
        """Cache a new fingerprint as seen."""
        try:
            redis_key = f"cyberai:dedup:{fingerprint}"
            import json
            
            cached_data = {
                'count': 1,
                'last_seen': datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
            }
            
            # Set with TTL equal to deduplication window
            self.redis_client.setex(
                redis_key,
                self.deduplication_window_seconds,
                json.dumps(cached_data)
            )
        except Exception as e:
            logger.warning(f"Redis fingerprint cache failed: {e}")
