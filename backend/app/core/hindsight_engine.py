from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db.models import DecisionOutcome, ThreatEvent
from datetime import datetime, timezone
import logging

logger = logging.getLogger("Cyberai.Hindsight")

class HindsightEngine:
    """
    HindsightEngine: Analyzes the gap between AI Prediction and Real Outcome.
    Calculates calibration metrics without modifying historical evidence.
    """
    
    @staticmethod
    def record_outcome(
        db: Session,
        event_id: int,
        outcome: str,
        user_id: str,
        notes: str,
        tenant_id: Optional[str] = None,
    ) -> DecisionOutcome:
        """Records the ground truth for an event."""
        # 1. Fetch original event for timing calc
        event = db.query(ThreatEvent).filter(ThreatEvent.id == event_id).first()
        if not event:
            raise ValueError("Event not found")

        if event.tenant_id is not None and (
            not tenant_id or str(event.tenant_id) != str(tenant_id)
        ):
            raise PermissionError("Access denied for the requested workspace")
            
        time_to_res = (datetime.now(timezone.utc).replace(tzinfo=None) - event.timestamp).total_seconds()
        
        # 2. Append to Outcome Ledger
        decision = DecisionOutcome(
            event_id=event_id,
            outcome=outcome,
            notes=notes,
            time_to_resolution=int(time_to_res),
            user_id=user_id,
            resolved_at=datetime.now(timezone.utc).replace(tzinfo=None)
        )
        db.add(decision)
        db.commit()
        db.refresh(decision)
        
        # 3. Drift Check (Governance)
        HindsightEngine._check_confidence_drift(event, outcome)
        
        return decision

    @staticmethod
    def _check_confidence_drift(event: ThreatEvent, outcome: str):
        """
        Detects dangerous mismatches between AI confidence and reality.
        Example: AI says 99% Confident Threat -> Human says False Positive.
        """
        if not event.ai_confidence:
            return
            
        drift_alert = False
        
        # Case A: Overconfident False Positive
        if outcome == "FALSE_POSITIVE" and event.ai_confidence > 0.90:
            drift_alert = True
            logger.warning(f"[DRIFT] High Confidence FP Detected! Event {event.id} (Score: {event.ai_confidence}) marked False Positive.")
            
        # Case B: Missed Detection (Low confidence but confirmed threat)
        if outcome == "CONFIRMED_THREAT" and event.ai_confidence < 0.40:
            drift_alert = True
            logger.warning(f"[DRIFT] Missed Detection! Event {event.id} (Score: {event.ai_confidence}) confirmed malicious.")
            
        if drift_alert:
            # In a real enterprise system, this would trigger a Model Retraining Request ticket
            pass

    @staticmethod
    def get_performance_stats(db: Session, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Calculates drift metrics scoped to tenant_id when provided (via ThreatEvent join)."""
        query = db.query(DecisionOutcome)
        if tenant_id is not None:
            query = (
                query.join(ThreatEvent, DecisionOutcome.event_id == ThreatEvent.id)
                .filter(ThreatEvent.tenant_id == tenant_id)
            )
        outcomes = query.order_by(desc(DecisionOutcome.resolved_at)).limit(100).all()
        
        total = len(outcomes)
        if total == 0:
            return {"accuracy": 0, "fps": 0}
            
        fps = sum(1 for x in outcomes if x.outcome == "FALSE_POSITIVE")
        confirmed = sum(1 for x in outcomes if x.outcome == "CONFIRMED_THREAT")
        
        return {
            "recent_sample_size": total,
            "false_positive_rate": fps / total,
            "confirmed_threat_rate": confirmed / total,
            "avg_resolution_time_seconds": sum(x.time_to_resolution for x in outcomes) / total
        }
