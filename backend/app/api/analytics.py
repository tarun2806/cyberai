from fastapi import APIRouter, Depends, HTTPException, Body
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
    try:
        result = HindsightEngine.record_outcome(db, event_id, outcome, user_email, notes)
        return {"status": "RECORDED", "id": result.id}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/performance", dependencies=[Depends(require_analyst)])
async def get_performance(db: Session = Depends(get_db)):
    """
    Retrieves governance metrics including false positive rates and resolution times.
    """
    return HindsightEngine.get_performance_stats(db)
