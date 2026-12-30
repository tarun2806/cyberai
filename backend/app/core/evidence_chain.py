import hashlib
import json
import logging
from datetime import datetime, timezone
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
    def canonical_timestamp(value: Any) -> Optional[str]:
        """Serialize event timestamps deterministically with millisecond precision.

        Matches the historical precision used by calculate_event_hash() so creation
        and verification agree identically on timestamps with sub-millisecond parts.
        """
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat(timespec="milliseconds")
        if isinstance(value, str):
            return value
        raise ValueError("Invalid event timestamp")

    @staticmethod
    def calculate_event_hash(event_data: Dict[str, Any], prev_hash: str) -> str:
        """Calculates a deterministic SHA-256 hash for a threat event."""
        timestamp = EvidenceChain.canonical_timestamp(event_data.get("timestamp"))

        # Standardize for hashing
        scores = event_data.get("individual_scores")
        hashable_data = {
            "timestamp": timestamp,
            "threat_score": event_data.get("threat_score"),
            "severity": event_data.get("severity"),
            "source_ip": event_data.get("source_ip"),
            "request_id": event_data.get("request_id"),
            "individual_scores": scores if scores is not None else {},
        }
        
        canonical_json = json.dumps(hashable_data, sort_keys=True, separators=(',', ':'))
        hash_input = f"{prev_hash}{canonical_json}"
        return hashlib.sha256(hash_input.encode('utf-8')).hexdigest()

    @staticmethod
    def calculate_chain_seal(chain_data: Dict[str, Any]) -> str:
        """Seals an attack chain with a cryptographic SHA-256 hash."""
        seal_content = {
            "source_ip": chain_data.get("source_ip"),
            "narrative_hash": hashlib.sha256(chain_data.get("narrative", "").encode("utf-8")).hexdigest(),
            "event_count": len(chain_data.get("chain", [])),
            "confidence": chain_data.get("confidence")
        }
        return hashlib.sha256(json.dumps(seal_content, sort_keys=True).encode("utf-8")).hexdigest()

    @staticmethod
    def verify_event_integrity(db: Session, limit: int = 1000, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Validates the forensic integrity of threat event history with bounded memory.

        The SHA-256 chain is a single global sequence ordered by event id, so
        chain continuity is verified sequentially from GENESIS up to `limit`
        records (streaming in batches to avoid unbounded `.all()` memory loads).
        Partial verification is reported explicitly (`complete_chain_verified: false`).
        """
        total_records = db.query(ThreatEvent).count()
        effective_limit = max(1, int(limit)) if limit is not None else total_records
        query = db.query(ThreatEvent).order_by(ThreatEvent.id).limit(effective_limit)

        issues = []
        expected_prev_hash = "GENESIS"
        verified_count = 0
        scoped_count = 0

        for event in query.yield_per(200):
            verified_count += 1
            if tenant_id is not None and event.tenant_id == tenant_id:
                scoped_count += 1
            elif tenant_id is None:
                scoped_count += 1

            # 1. Check Link
            if event.previous_hash != expected_prev_hash:
                issues.append({
                    "id": event.id,
                    "tenant_id": event.tenant_id,
                    "error": "CHAIN_BROKEN",
                    "expected": expected_prev_hash,
                    "actual": event.previous_hash
                })

            # 2. Recalculate using the exact same canonical serializer as hash creation
            actual_data = {
                "timestamp": event.timestamp,
                "threat_score": event.threat_score,
                "severity": event.severity,
                "source_ip": event.source_ip,
                "request_id": event.request_id,
                "individual_scores": event.individual_scores if event.individual_scores is not None else {},
            }
            recalc_hash = EvidenceChain.calculate_event_hash(actual_data, event.previous_hash)

            if event.event_hash != recalc_hash:
                issues.append({
                    "id": event.id,
                    "tenant_id": event.tenant_id,
                    "error": "EVENT_TAMPERED",
                    "stored_hash": event.event_hash,
                    "recalculated": recalc_hash
                })

            expected_prev_hash = event.event_hash

        complete_chain_verified = verified_count >= total_records
        if issues:
            status = "TAMPERED"
            logger.critical(f"[FORENSIC_FAILURE] Threat event history compromised! Total issues: {len(issues)}")
        elif not complete_chain_verified:
            status = "PARTIAL"
        else:
            status = "VERIFIED"

        scoped_issues = (
            [i for i in issues if i.get("tenant_id") == tenant_id]
            if tenant_id is not None
            else issues
        )

        return {
            "status": status,
            "algorithm": "SHA-256",
            "total_events": verified_count,
            "total_records": total_records,
            "verified_records": verified_count,
            "complete_chain_verified": complete_chain_verified,
            "scoped_event_count": scoped_count,
            "issues": scoped_issues,
            "tenant_scope": tenant_id,
            "global_issue_count": len(issues),
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
        }
