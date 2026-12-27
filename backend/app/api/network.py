from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
import logging
from datetime import datetime

from ..dependencies import get_inference_engine
from ..db.session import get_db
from ..schemas import NetworkEvent, AnalysisRequest, NetworkAnalyzeRequest
from ..security.rbac import require_analyst, require_viewer

router = APIRouter()
logger = logging.getLogger(__name__)

def get_engine():
    """Return the shared InferenceEngine singleton."""
    return get_inference_engine()

@router.get("/status", dependencies=[Depends(require_viewer)])
async def get_status():
    return {"status": "active", "vector": "NETWORK"}

@router.post("/analyze", dependencies=[Depends(require_analyst)])
async def analyze_network(
    request: Request,
    analyze_request: NetworkAnalyzeRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze network packet/flow for anomalies.
    """
    try:
        user = getattr(request.state, 'user', {})
        import uuid
        audit_metadata = {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "endpoint": request.url.path,
            "request_id": str(uuid.uuid4()),
            "ip_address": request.client.host if request.client else "unknown"
        }

        engine = get_engine()

        features = analyze_request.payload.copy()

        if "source_ip" not in features:
            features["source_ip"] = analyze_request.payload.get("source", "0.0.0.0")

        analysis_request = AnalysisRequest(
            network=NetworkEvent(features=features),
            explain_mode="fast"
        )

        result = await engine.analyze_event(analysis_request, audit_metadata=audit_metadata, db=db)

        # Fail-closed HTTP 422 on network feature contract violation (never HTTP 500 or false 0)
        if result.get('status') == 'invalid_input':
            raise HTTPException(
                status_code=422,
                detail={
                    "status": "invalid_input",
                    "error": "network_feature_contract_violation",
                    "validation_errors": result.get("validation_errors", {}),
                    "model_version": result.get("model_version"),
                    "feature_contract_version": result.get("feature_contract_version"),
                },
            )

        raw_net_score = result.get('individual_scores', {}).get('network_score', 0.0)
        raw_zd_score = result.get('individual_scores', {}).get('zeroday_score', 0.0)
        if raw_net_score is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "status": "invalid_input",
                    "error": "network_feature_contract_violation",
                    "validation_errors": result.get("validation_errors", {"error": "network_score_unavailable"}),
                    "model_version": result.get("model_version"),
                    "feature_contract_version": result.get("feature_contract_version"),
                },
            )

        network_score = raw_net_score * 100
        zeroday_score = (raw_zd_score or 0.0) * 100

        overall_score = max(network_score, zeroday_score * 0.8)

        return {
            "threat_score": int(overall_score),
            "severity": result.get('severity', 'NORMAL'),
            "action": result.get('action', 'Monitor'),
            "network_score": int(network_score),
            "zeroday_score": int(zeroday_score),
            "confidence": result.get('confidence', 0.5),
            "explanation": result.get('explanation', {}),
            "deep_explanation": result.get('deep_explanation'),
            "trend": result.get('temporal', {}).get('trend', 'STABLE'),
            "event_rate": result.get('temporal', {}).get('event_rate', 0),
            "state": "ALERT" if overall_score > 70 else "MITIGATION_READY" if overall_score > 50 else "MONITORING",
            "timestamp": result.get('timestamp', datetime.now().isoformat())
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Network analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal network analysis error.")
