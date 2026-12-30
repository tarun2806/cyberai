from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import logging
from ..db.models import ThreatEvent
from ..schemas import AnalysisRequest, NetworkEvent, PhishingEvent
from ..inference_engine import InferenceEngine

logger = logging.getLogger("Cyberai.Scenario")

class ScenarioEngine:
    """
    ScenarioEngine: Facilitates Counterfactual Reasoning ("What-If" Analysis).
    Re-runs historical events through the CURRENT intelligence pipeline in SHADOW MODE.
    """
    
    def __init__(self, inference_engine: InferenceEngine):
        self.inference_engine = inference_engine

    async def simulate_scenario(
        self,
        db: Session,
        event_id: int,
        user_email: str,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Re-evaluates a past event using current models/policies.
        Returns a comparison analysis.
        """
        # 1. Fetch Historical Event
        event = db.query(ThreatEvent).filter(ThreatEvent.id == event_id).first()
        if not event:
            raise ValueError("Event not found")

        if event.tenant_id is not None and (
            not tenant_id or str(event.tenant_id) != str(tenant_id)
        ):
            raise PermissionError("Access denied for the requested workspace")
        
        # 2. Reconstruct AnalysisRequest from Raw Features
        request = self._reconstruct_request(event)
        if not request:
             raise ValueError("Insufficient raw data for reconstruction")

        # 3. Run Inference in SHADOW MODE
        # (Zero side-effects: No DB write, no alerts, no metrics update)
        try:
            shadow_result = await self.inference_engine.analyze_event(
                request, 
                audit_metadata={"user_email": user_email, "tenant_id": tenant_id, "request_id": f"sim_{event_id}"},
                db=db, # Passed for context, but writes disabled by shadow_mode
                shadow_mode=True 
            )
        except Exception as e:
            logger.error("Simulation failed: error_type=%s", type(e).__name__)
            return {"status": "INDETERMINATE", "error": "Simulation execution failed"}

        # 4. Generate Delta Analysis
        return self._compare_outcomes(event, shadow_result)

    def _reconstruct_request(self, event: ThreatEvent) -> Optional[AnalysisRequest]:
        """Rebuilds the Pydantic request object from stored JSON features.

        Returns None when critical raw inputs (malware vectors or email text) were not
        persisted, rather than running an incomplete counterfactual silently.
        """
        raw = event.raw_features
        if not raw:
            return None

        # Refuse incomplete counterfactual reconstruction for unpersisted malware/email payloads.
        if raw.get('malware_features_count') and not raw.get('malware_features'):
            return None
        if raw.get('phishing_email_length') and not raw.get('phishing_url') and not raw.get('phishing_email_text'):
            return None

        req = AnalysisRequest()

        if raw.get('network_features'):
            req.network = NetworkEvent(features=raw['network_features'])

        if raw.get('phishing_url') or raw.get('phishing_email_text'):
            req.phishing = PhishingEvent(
                url=raw.get('phishing_url'),
                email_text=raw.get('phishing_email_text'),
                source_ip=raw.get('source_ip') or event.source_ip
            )

        if raw.get('malware_features'):
            req.malware_features = raw['malware_features']

        return req

    def _compare_outcomes(self, original: ThreatEvent, shadow: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates the delta between THEN (Original) and NOW (Shadow)."""
        shadow_score = shadow.get('threat_score')
        orig_score = original.threat_score

        if shadow_score is None or orig_score is None:
            return {
                "status": "INDETERMINATE",
                "original": {
                    "score": orig_score,
                    "action": original.action,
                    "confidence": original.ai_confidence,
                    "timestamp": original.timestamp.isoformat(),
                },
                "counterfactual": {
                    "score": shadow_score,
                    "action": shadow.get('action'),
                    "confidence": shadow.get('confidence'),
                    "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
                },
                "delta": {
                    "score_change": None,
                    "change_type": "INDETERMINATE",
                    "reason": "One or both scores are unavailable; cannot compute counterfactual delta.",
                },
            }

        score_delta = shadow_score - orig_score

        change_type = "STABLE"
        if shadow['action'] != original.action:
            change_type = "ACTION_FLIP"
        elif abs(score_delta) > 10:
            change_type = "SCORE_DRIFT"

        return {
            "status": "SUCCESS",
            "original": {
                "score": orig_score,
                "action": original.action,
                "confidence": original.ai_confidence,
                "timestamp": original.timestamp.isoformat()
            },
            "counterfactual": {
                "score": shadow_score,
                "action": shadow['action'],
                "confidence": shadow['confidence'],
                "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
            },
            "delta": {
                "score_change": score_delta,
                "action_changed": original.action != shadow['action'],
                "change_type": change_type,
                "explanation": "Model weights updated" if abs(score_delta) > 5 else "Temporal context shift"
            }
        }
