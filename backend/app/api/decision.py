from fastapi import APIRouter, Depends, HTTPException, Body, Request
from sqlalchemy.orm import Session
from datetime import datetime
import hashlib
import json
from ..db.session import get_db
from ..db.models import ThreatEvent
from ..security.rbac import require_analyst
from ..core.audit_logger import Auditor
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.Decision")

@router.post("/{event_id}/attest")
async def attest_decision(
    event_id: int,
    request: Request,
    decision: str = Body(..., embed=True),
    notes: str = Body("", embed=True),
    db: Session = Depends(get_db),
    _role=Depends(require_analyst),
):
    """
    Human-in-the-Loop decision attestation.
    Cryptographically signs the analyst's decision and updates the threat event.
    """
    user = getattr(request.state, "user", {})
    user_email = user.get("email", "unknown")
    user_id = user.get("uid")

    event = db.query(ThreatEvent).filter(ThreatEvent.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event.tenant_id is not None:
        from ..security.tenant_context import TenantAccessError, TenantAuthorizationService
        try:
            TenantAuthorizationService.resolve_from_request(
                request, db, explicit_tenant_id=event.tenant_id
            )
        except TenantAccessError as err:
            raise HTTPException(status_code=err.status_code, detail=err.message)

    original_action = event.action
    timestamp = datetime.utcnow()

    sign_payload = {
        "event_id": event_id,
        "event_hash": event.event_hash,
        "decision": decision,
        "user": user_email,
        "timestamp": timestamp.isoformat(),
        "notes": notes
    }
    canonical_json = json.dumps(sign_payload, sort_keys=True)
    signature = hashlib.sha256(canonical_json.encode()).hexdigest()

    event.decision_source = "HUMAN"
    event.decision_owner_id = user_email
    event.decision_timestamp = timestamp
    event.attestation_signature = signature

    if decision == "APPROVE_BLOCK":
        event.action = event.action.replace("RECOMMEND_", "") if "RECOMMEND_" in event.action else "BLOCK_CONFIRMED"
    elif decision == "FALSE_POSITIVE":
        event.action = "IGNORE"
        event.severity = "LOW"
        event.threat_score = 0

    db.commit()
    db.refresh(event)

    audit_metadata = {
        "user_id": user_id,
        "user_email": user_email,
        "endpoint": request.url.path,
        "resource": f"ThreatEvent:{event_id}",
        "ip_address": request.client.host if request.client else "unknown",
    }
    Auditor.log_event(
        f"DECISION_{decision}",
        audit_metadata,
        db=db,
        extra={
            "event_id": event_id,
            "signature": signature,
            "original_action": original_action,
            "new_state": event.action,
            "notes": notes,
        },
    )

    logger.info(f"[DECISION] User {user_email} attested {decision} for Event {event_id}. Sig: {signature[:8]}")

    return {
        "status": "ATTESTED",
        "signature": signature,
        "new_state": event.action
    }
