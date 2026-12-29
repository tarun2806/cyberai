from fastapi import APIRouter, Depends, HTTPException, Body, Request
from sqlalchemy.orm import Session
from typing import Dict
from ..db.session import get_db
from ..core.hindsight_engine import HindsightEngine
from ..security.rbac import require_analyst
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.Analytics")

@router.post("/outcome")
async def submit_outcome(
    request: Request,
    event_id: int = Body(..., embed=True),
    outcome: str = Body(..., embed=True),
    notes: str = Body("", embed=True),
    db: Session = Depends(get_db),
    user_email: str = Depends(require_analyst)
):
    """
    Submits hindsight data for an event.
    Does NOT modify the original event, but appends to the intelligence ledger.
    """
    from ..db.models import ThreatEvent
    from ..security.tenant_context import TenantAccessError, TenantAuthorizationService

    event = db.query(ThreatEvent).filter(ThreatEvent.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    auth_tenant_id = None
    if event.tenant_id is not None:
        try:
            ctx = TenantAuthorizationService.resolve_from_request(
                request, db, explicit_tenant_id=event.tenant_id
            )
            auth_tenant_id = ctx.tenant_id
        except TenantAccessError as err:
            raise HTTPException(status_code=err.status_code, detail=err.message)
    try:
        result = HindsightEngine.record_outcome(
            db, event_id, outcome, user_email, notes, tenant_id=auth_tenant_id
        )
        return {"status": "RECORDED", "id": result.id}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Access denied for the requested workspace")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/performance", dependencies=[Depends(require_analyst)])
async def get_performance(request: Request, db: Session = Depends(get_db)):
    """
    Retrieves governance metrics scoped to the authenticated tenant workspace.
    """
    from ..security.tenant_context import TenantAccessError, TenantAuthorizationService
    try:
        ctx = TenantAuthorizationService.resolve_from_request(request, db)
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    return HindsightEngine.get_performance_stats(db, tenant_id=ctx.tenant_id)
