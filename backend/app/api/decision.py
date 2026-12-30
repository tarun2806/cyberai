from fastapi import APIRouter, Depends, HTTPException, Body, Request
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from ..db.session import get_db
from ..db.models import ThreatEvent
from ..security.rbac import require_analyst
from ..core.audit_logger import Auditor
from ..core import attestation
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.Decision")

_VALID_DECISIONS = {"APPROVE_BLOCK", "FALSE_POSITIVE"}


@router.post("/{event_id}/attest")
def attest_decision(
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

    if decision not in _VALID_DECISIONS:
        raise HTTPException(status_code=422, detail=f"Invalid decision: {decision}")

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
    timestamp = datetime.now(timezone.utc).replace(tzinfo=None)

    sign_payload = {
        "event_id": event_id,
        "event_hash": event.event_hash,
        "decision": decision,
        "user": user_email,
        "timestamp": timestamp.isoformat(),
        "notes": notes
    }
    signature, signed_payload = attestation.sign_decision(sign_payload)

    event.decision_source = "HUMAN"
    event.decision_owner_id = user_email
    event.decision_timestamp = timestamp
    event.attestation_signature = signature
    event.attestation_payload = signed_payload

    # Preserve original forensic severity & threat_score so event_hash remains valid.
    if decision == "APPROVE_BLOCK":
        event.action = event.action.replace("RECOMMEND_", "") if "RECOMMEND_" in event.action else "BLOCK_CONFIRMED"
    elif decision == "FALSE_POSITIVE":
        event.action = "IGNORE"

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
        "key_version": signed_payload.get("key_version"),
        "new_state": event.action
    }


@router.get("/{event_id}/attestation/verify")
def verify_attestation(
    event_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _role=Depends(require_analyst),
):
    """
    Independently verify a stored decision attestation.

    Recomputes the HMAC over the persisted ``attestation_payload`` — never
    trusts client-supplied fields — and reports the result honestly.
    """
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

    if not event.attestation_signature or not event.attestation_payload:
        return {
            "event_id": event_id,
            "attested": False,
            "valid": False,
            "reason": "no_attestation_recorded",
        }

    result = attestation.verify_decision(event.attestation_payload, event.attestation_signature)
    return {
        "event_id": event_id,
        "attested": True,
        "decision": event.attestation_payload.get("decision"),
        "decision_owner": event.decision_owner_id,
        "decision_timestamp": (
            event.decision_timestamp.isoformat() if event.decision_timestamp else None
        ),
        **result,
    }
