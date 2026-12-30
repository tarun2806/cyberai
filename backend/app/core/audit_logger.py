import logging
import json
import uuid
import hashlib
from typing import Any, Dict, Optional
from fastapi import Request
from sqlalchemy.orm import Session

logger = logging.getLogger("Cyberai.Audit")

class Auditor:
    @staticmethod
    def capture_metadata(request: Request) -> Dict[str, Any]:
        state = getattr(request, 'state', None)
        user = getattr(state, 'user', None) or {}
        tenant_ctx = getattr(state, 'tenant_context', None)
        verified_tenant_id = (
            tenant_ctx.tenant_id
            if tenant_ctx is not None and getattr(tenant_ctx, 'tenant_id', None)
            else user.get('tenant_id')
        )
        request_id = str(uuid.uuid4())
        
        return {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "tenant_id": verified_tenant_id,
            "endpoint": request.url.path,
            "request_id": request_id,
            "ip_address": request.client.host if request.client else "unknown"
        }

    @staticmethod
    def log_event(event_name: str, metadata: Dict[str, Any], db: Optional[Session] = None, extra: Dict[str, Any] = None, commit: bool = True):
        """
        Log an audit event. If DB session is provided, also creates a hash-chained DB record.
        Pass commit=False when the caller owns the surrounding SQLAlchemy transaction.
        """
        log_entry = {
            "event": event_name,
            **metadata
        }
        if extra:
            log_entry.update(extra)
            
        json_data = json.dumps(log_entry, sort_keys=True)
        logger.info(f"AUDIT_RECORD: {json_data}")

        if db:
            from ..db.crud import create_audit_log
            
            # Map metadata to AuditLog schema
            create_audit_log(db, {
                "user_id": metadata.get("user_id"),
                "user_email": metadata.get("user_email"),
                "tenant_id": metadata.get("tenant_id") or (extra or {}).get("tenant_id"),
                "action": event_name,
                "resource": metadata.get("resource") or metadata.get("endpoint"),
                "ip_address": metadata.get("ip_address"),
                "success": metadata.get("success", True),
                "metadata": extra or {}
            }, commit=commit)

    @staticmethod
    def verify_integrity(db: Session) -> Dict[str, Any]:
        """
        Verifies the forensic integrity of the entire audit chain.
        Detects if any record was modified or deleted by recalculating SHA-256 links.
        """
        from ..db.models import AuditLog
        from datetime import datetime
        import hashlib
        
        logs = db.query(AuditLog).order_by(AuditLog.id).all()
        
        issues = []
        expected_previous_hash = "GENESIS"
        
        for log in logs:
            # 1. Verify Chain Link continuity
            if log.previous_hash != expected_previous_hash:
                issues.append({
                    "id": log.id,
                    "error": "CHAIN_BROKEN",
                    "expected": expected_previous_hash,
                    "actual": log.previous_hash
                })
            
            # 2. Reconstruct Canonical Payload (Must match crud.py EXACTLY)
            content_to_hash = {
                "user_id": log.user_id,
                "user_email": log.user_email,
                "action": log.action,
                "resource": log.resource,
                "ip_address": log.ip_address,
                "success": bool(log.success), 
                "timestamp": log.timestamp.isoformat(timespec='milliseconds') if log.timestamp else None,
                "metadata": log.metadata_ or {}
            }
            canonical_json = json.dumps(content_to_hash, sort_keys=True, separators=(',', ':'))
            
            # 3. Recalculate and Verify Hash
            hash_input = f"{log.previous_hash}{canonical_json}"
            recalculated_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()
            
            if log.entry_hash != recalculated_hash:
                issues.append({
                    "id": log.id,
                    "error": "ENTRY_MODIFIED",
                    "stored_hash": log.entry_hash,
                    "recalculated": recalculated_hash
                })
                
            expected_previous_hash = log.entry_hash
            
        status = "SECURE" if not issues else "TAMPERED"
        
        return {
            "status": status,
            "total_records": len(logs),
            "tampered_count": len(issues),
            "issues": issues,
            "timestamp": datetime.now().isoformat()
        }

    @staticmethod
    async def verify_and_escalate(db: Session):
        """
        Runs forensic verification and escalates system state if tampering is detected.
        This is a fail-safe against unauthorized database modifications.
        """
        from .state_engine import StateEngine
        
        report = Auditor.verify_integrity(db)
        
        if report["status"] == "TAMPERED":
            logger.critical(f"[FORENSIC_ALERT] Audit log tampering detected! Records affected: {report['tampered_count']}")
            
            # Force System to CRITICAL state (Fail-Closed mentality)
            state_engine = StateEngine()
            # We bypass the weighted average and directly set the state if we had a direct 'set' 
            # or we simulate 10 critical events.
            for _ in range(10):
                await state_engine.update_state(1.0)
            
            logger.critical("[SYSTEM_ESC_CRITICAL] Audit integrity failure triggered immediate DEFCON 1.")
            
        return report
