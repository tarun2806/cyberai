from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..core.scenario_engine import ScenarioEngine
from ..security.rbac import require_admin
import asyncio
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.Scenarios")

@router.post("/simulate/{event_id}")
async def simulate_event(
    event_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user_email: str = Depends(require_admin)
):
    """
    Counterfactual Analysis Endpoint (Admin Only).
    Re-runs a specific historical event through the *current* model pipeline
    to answer 'What if this happened today?'.

    Returns: Original vs. Counterfactual comparison.
    """
    from ..dependencies import get_inference_engine
    from ..db.models import ThreatEvent
    from ..security.tenant_context import TenantAccessError, TenantAuthorizationService

    def _load_event_and_tenant():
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
        return auth_tenant_id

    auth_tenant_id = await asyncio.to_thread(_load_event_and_tenant)
    scenario_engine = ScenarioEngine(get_inference_engine())

    try:
        simulation_result = await scenario_engine.simulate_scenario(
            db, event_id, user_email, tenant_id=auth_tenant_id
        )
        return simulation_result
    except PermissionError:
        raise HTTPException(status_code=403, detail="Access denied for the requested workspace")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Simulation error: error_type=%s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Counterfactual simulation failed")
