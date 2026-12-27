from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..core.evidence_chain import EvidenceChain
from ..core.state_engine import StateEngine
from ..security.rbac import require_analyst
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.API.Forensics")

@router.get("/verify", dependencies=[Depends(require_analyst)])
async def verify_history(db: Session = Depends(get_db)):
    """
    Forensic Integrity Verification: Validates the SHA-256 evidence chain.
    If tampering is detected, escalates system state to CRITICAL.
    """
    report = EvidenceChain.verify_event_integrity(db)

    if report["status"] == "TAMPERED":
        logger.critical(f"[VERIFICATION_FAILURE] Evidence integrity check failed for {len(report['issues'])} records.")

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
        "total_verified": report["total_events"]
    }
