from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
import logging
import math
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
            "tenant_id": user.get('tenant_id'),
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

        def _valid_prob(val) -> bool:
            return (
                isinstance(val, (int, float))
                and not isinstance(val, bool)
                and math.isfinite(float(val))
                and 0.0 <= float(val) <= 1.0
            )

        indiv_scores = result.get('individual_scores') or {}
        raw_net_score = indiv_scores.get('network_score')
        raw_zd_score = indiv_scores.get('zeroday_score')

        if result.get('status') in ('FAIL_SUSPICIOUS', 'DEGRADED') or not _valid_prob(raw_net_score):
            return {
                "threat_score": None,
                "severity": "UNKNOWN",
                "action": "NO_ACTION_INVALID_INPUT",
                "network_score": None,
                "zeroday_score": None,
                "confidence": None,
                "explanation": result.get('explanation', {}) or {"reason": "network_score_unavailable"},
                "deep_explanation": None,
                "trend": result.get('temporal', {}).get('trend', 'STABLE'),
                "event_rate": result.get('temporal', {}).get('event_rate', 0),
                "state": "UNAVAILABLE",
                "timestamp": result.get('timestamp', datetime.now().isoformat()),
                "evidence_availability": "UNAVAILABLE",
                "decision_class": "INSUFFICIENT_EVIDENCE",
                "automated_action_eligible": False,
            }

        network_score = float(raw_net_score) * 100.0
        zd_available = _valid_prob(raw_zd_score)
        zeroday_score = (float(raw_zd_score) * 100.0) if zd_available else None
        overall_score = max(network_score, zeroday_score * 0.8) if zeroday_score is not None else network_score

        raw_conf = result.get('confidence')
        safe_conf = float(raw_conf) if _valid_prob(raw_conf) else None

        return {
            "threat_score": int(overall_score),
            "severity": result.get('severity', 'NORMAL'),
            "action": result.get('action', 'Monitor'),
            "network_score": int(network_score),
            "zeroday_score": int(zeroday_score) if zeroday_score is not None else None,
            "zeroday_evidence_available": zd_available,
            "confidence": safe_conf,
            "explanation": result.get('explanation', {}),
            "deep_explanation": result.get('deep_explanation'),
            "trend": result.get('temporal', {}).get('trend', 'STABLE'),
            "event_rate": result.get('temporal', {}).get('event_rate', 0),
            "state": "ALERT" if overall_score > 70 else "MITIGATION_READY" if overall_score > 50 else "MONITORING",
            "timestamp": result.get('timestamp', datetime.now().isoformat()),
            "evidence_availability": "AVAILABLE",
            "automated_action_eligible": False,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Network analysis failed: error_type=%s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Internal network analysis error.")


# --- Real Packet Capture Lifecycle API (metadata-only, disabled by default) ---

from dataclasses import asdict
from pydantic import BaseModel, Field
from ..services.network_capture import (
    check_capture_capabilities,
    discover_interfaces,
    get_network_capture_service,
)


class CaptureStartRequest(BaseModel):
    interface: str = Field(..., min_length=1, max_length=64)
    bpf_filter: str = Field(default="", max_length=256)


def _capture_tenant_id(request: Request) -> str:
    """Resolve authenticated tenant context; fallback to user uid only when personal/single-tenant."""
    user = getattr(request.state, "user", {}) or {}
    return str(user.get("tenant_id") or user.get("uid") or "")


@router.get("/capture/interfaces", dependencies=[Depends(require_viewer)])
async def list_capture_interfaces():
    return {"interfaces": [asdict(i) for i in discover_interfaces()]}


@router.get("/capture/capabilities", dependencies=[Depends(require_viewer)])
async def capture_capabilities():
    return check_capture_capabilities()


@router.get("/capture/status", dependencies=[Depends(require_viewer)])
async def capture_status():
    return get_network_capture_service().get_status()


@router.get("/capture/stats", dependencies=[Depends(require_viewer)])
async def capture_stats(request: Request):
    tenant_id = _capture_tenant_id(request)
    stats = get_network_capture_service().get_stats(tenant_id=tenant_id or None)
    data = asdict(stats)
    data["state"] = stats.state.value
    return data


@router.get("/capture/packets", dependencies=[Depends(require_viewer)])
async def capture_recent_packets(request: Request, limit: int = 100):
    tenant_id = _capture_tenant_id(request)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated tenant context required.")
    safe_limit = min(max(limit, 1), 200)
    pkts = get_network_capture_service().get_recent_packets(tenant_id=tenant_id, limit=safe_limit)
    return {"packets": [asdict(p) for p in pkts]}


@router.get("/capture/flows", dependencies=[Depends(require_viewer)])
async def capture_flows(request: Request, limit: int = 100):
    tenant_id = _capture_tenant_id(request)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated tenant context required.")
    safe_limit = min(max(limit, 1), 200)
    flows = get_network_capture_service().get_flows(tenant_id=tenant_id, limit=safe_limit)
    return {"flows": [asdict(f) for f in flows]}


@router.get("/capture/anomalies", dependencies=[Depends(require_viewer)])
async def capture_anomalies(request: Request, limit: int = 100):
    tenant_id = _capture_tenant_id(request)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated tenant context required.")
    safe_limit = min(max(limit, 1), 200)
    anomalies = get_network_capture_service().get_anomalies(tenant_id=tenant_id, limit=safe_limit)
    return {"anomalies": [asdict(a) for a in anomalies]}


@router.post("/capture/start", dependencies=[Depends(require_analyst)])
async def start_capture(request: Request, body: CaptureStartRequest):
    tenant_id = _capture_tenant_id(request)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated tenant context required.")
    svc = get_network_capture_service()
    try:
        status_obj = svc.start(
            interface=body.interface,
            tenant_id=tenant_id,
            bpf_filter=body.bpf_filter,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return status_obj


@router.post("/capture/stop", dependencies=[Depends(require_analyst)])
async def stop_capture(request: Request):
    tenant_id = _capture_tenant_id(request)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated tenant context required.")
    try:
        return get_network_capture_service().stop(tenant_id=tenant_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
