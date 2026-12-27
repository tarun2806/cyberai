import hashlib
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db.models import ThreatEvent, AttackChain, AuditLog

logger = logging.getLogger("Cyberai.Forensics")

class EvidenceChain:
    """
    EvidenceChain: Enforces cryptographic integrity for security events and attack chains.
    Provides tamper-evidence via SHA-256 links.
    """
    
    @staticmethod
    def calculate_event_hash(event_data: Dict[str, Any], prev_hash: str) -> str:
        """Calculates a deterministic SHA-256 hash for a threat event."""
        timestamp = event_data.get("timestamp")
        if isinstance(timestamp, datetime):
            timestamp = timestamp.isoformat(timespec="milliseconds")

        # Standardize for hashing
        hashable_data = {
            "timestamp": timestamp,
            "threat_score": event_data.get("threat_score"),
            "severity": event_data.get("severity"),
            "source_ip": event_data.get("source_ip"),
            "request_id": event_data.get("request_id"),
            "individual_scores": event_data.get("individual_scores", {})
        }
        
        canonical_json = json.dumps(hashable_data, sort_keys=True, separators=(',', ':'))
        hash_input = f"{prev_hash}{canonical_json}"
        return hashlib.sha256(hash_input.encode('utf-8')).hexdigest()

    @staticmethod
    def calculate_chain_seal(chain_data: Dict[str, Any]) -> str:
        """Seals an attack chain with a cryptographic hash."""
        # Focus on the immutable aspects of the reconstruction
        seal_content = {
            "source_ip": chain_data.get("source_ip"),
            "narrative_hash": hashlib.md5(chain_data.get("narrative", "").encode()).hexdigest(),
            "event_count": len(chain_data.get("chain", [])),
            "confidence": chain_data.get("confidence")
        }
        return hashlib.sha256(json.dumps(seal_content, sort_keys=True).encode()).hexdigest()

    @staticmethod
    def verify_event_integrity(db: Session, limit: int = 1000) -> Dict[str, Any]:
        """Validates the forensic integrity of threat event history."""
        events = db.query(ThreatEvent).order_by(ThreatEvent.id).all()
        
        issues = []
        expected_prev_hash = "GENESIS"
        
        for event in events:
            # 1. Check Link
            if event.previous_hash != expected_prev_hash:
                issues.append({
                    "id": event.id,
                    "error": "CHAIN_BROKEN",
                    "expected": expected_prev_hash,
                    "actual": event.previous_hash
                })
            
            # 2. Recalculate
            actual_data = {
                "timestamp": event.timestamp.isoformat() if isinstance(event.timestamp, datetime) else event.timestamp,
                "threat_score": event.threat_score,
                "severity": event.severity,
                "source_ip": event.source_ip,
                "request_id": event.request_id,
                "individual_scores": event.individual_scores
            }
            canonical_json = json.dumps(actual_data, sort_keys=True, separators=(',', ':'))
            recalc_hash = hashlib.sha256(f"{event.previous_hash}{canonical_json}".encode()).hexdigest()
            
            if event.event_hash != recalc_hash:
                issues.append({
                    "id": event.id,
                    "error": "EVENT_TAMPERED",
                    "stored_hash": event.event_hash,
                    "recalculated": recalc_hash
                })
            
            expected_prev_hash = event.event_hash

        status = "VERIFIED" if not issues else "TAMPERED"
        if status == "TAMPERED":
            logger.critical(f"[FORENSIC_FAILURE] Threat event history compromised! Total issues: {len(issues)}")
            
        return {
            "status": status,
            "total_events": len(events),
            "issues": issues,
            "timestamp": datetime.utcnow().isoformat()
        }
