from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..core.scenario_engine import ScenarioEngine
from ..security.rbac import require_admin
import logging

router = APIRouter()
logger = logging.getLogger("Cyberai.Scenarios")

@router.post("/simulate/{event_id}")
async def simulate_event(
    event_id: int,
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
    scenario_engine = ScenarioEngine(get_inference_engine())

    try:
        simulation_result = await scenario_engine.simulate_scenario(db, event_id, user_email)
        return simulation_result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Simulation error: {e}")
        raise HTTPException(status_code=500, detail="Counterfactual simulation failed")
