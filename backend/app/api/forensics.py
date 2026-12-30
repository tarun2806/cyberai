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

        scoped_tenant_id = tenant_ctx.tenant_id if tenant_ctx is not None else None
        return EvidenceChain.verify_event_integrity(db, tenant_id=scoped_tenant_id)

    report = await asyncio.to_thread(_resolve_and_verify)

    if report["status"] == "TAMPERED":
        logger.critical(f"[VERIFICATION_FAILURE] Evidence integrity check failed for {report['global_issue_count']} records.")

        state_engine = StateEngine()
        for _ in range(10):
            await state_engine.update_state(1.0)

        return {
            "status": "TAMPERED",
            "threat_escalated": True,
            "report": report
        }

    return {
        "status": "VERIFIED",
        "threat_escalated": False,
        "total_verified": report["total_events"],
        "scoped_event_count": report["scoped_event_count"],
        "tenant_scope": report["tenant_scope"],
    }
