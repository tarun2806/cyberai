from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..core.evidence_chain import EvidenceChain
from ..core.state_engine import StateEngine
from ..security.rbac import require_analyst
from ..security.tenant_context import resolve_scoped_tenant, TenantAccessError
import asyncio
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.API.Forensics")

@router.get("/verify", dependencies=[Depends(require_analyst)])
async def verify_history(request: Request, db: Session = Depends(get_db)):
    """
    Forensic Integrity Verification: Validates the SHA-256 evidence chain.
    If tampering is detected, escalates system state to CRITICAL.

    The evidence chain is a single global hash sequence, so continuity is
    always verified across all events. When the caller supplies a verified
    X-Tenant-ID, reported issue details are scoped to that tenant's events.
    """
    def _resolve_and_verify():
        try:
            tenant_ctx = resolve_scoped_tenant(request, db)
        except TenantAccessError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message)

        verified_tid = tenant_ctx.tenant_id if tenant_ctx is not None else None
        return verified_tid, EvidenceChain.verify_event_integrity(db, tenant_id=verified_tid)

    verified_tenant_id, report = await asyncio.to_thread(_resolve_and_verify)

    if report["status"] == "TAMPERED":
        logger.critical(f"[VERIFICATION_FAILURE] Evidence integrity check failed for {report['global_issue_count']} records.")

        # Escalate strictly using the authenticated TenantContext (never report fields).
        # Never mutate global DEFCON from a tenant-scoped verification request.
        if verified_tenant_id is not None:
            state_engine = StateEngine()
            await state_engine.update_state(1.0, tenant_id=verified_tenant_id)
            escalated = True
        else:
            escalated = False

        return {
            "status": "TAMPERED",
            "threat_escalated": escalated,
            "report": report
        }

    return {
        "status": report["status"],
        "threat_escalated": False,
        "total_verified": report["verified_records"],
        "total_records": report["total_records"],
        "complete_chain_verified": report["complete_chain_verified"],
        "algorithm": report["algorithm"],
        "scoped_event_count": report["scoped_event_count"],
        "tenant_scope": report["tenant_scope"],
    }
