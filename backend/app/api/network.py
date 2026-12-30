from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
import logging
import math
from datetime import datetime

from ..dependencies import get_inference_engine
from ..db.session import get_db
from ..schemas import NetworkEvent, AnalysisRequest, NetworkAnalyzeRequest
from ..security.rbac import require_analyst, require_viewer
from ..security.tenant_context import TenantAccessError, resolve_ingestion_tenant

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
        try:
            tenant_ctx = resolve_ingestion_tenant(request, db)
        except TenantAccessError as err:
            raise HTTPException(status_code=err.status_code, detail=err.message)
        user = getattr(request.state, 'user', {})
        import uuid
        audit_metadata = {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "tenant_id": tenant_ctx.tenant_id if tenant_ctx is not None else None,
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


@router.post("/analyze-v2", dependencies=[Depends(require_analyst)])
async def analyze_network_v2(
    body: dict,
):
    """Score a 77-feature CICIDS-2017/2018 flow with the Leave-Capture-Out LightGBM+XGBoost ensemble.

    Strictly fail-closed: validates exact 77-feature contract and SHA-256 pinned artifacts.
    Keeps the legacy 78-feature /analyze endpoint untouched so schemas are never silently mixed.
    """
    from ..services.network_lco_ensemble import (
        DEFAULT_THRESHOLD,
        NetworkEnsembleError,
        NetworkLCOEnsemble,
    )

    if not isinstance(body, dict):
        raise HTTPException(status_code=422, detail={"error": "payload_must_be_object"})

    features = body.get("features") if "features" in body else body
    threshold_raw = body.get("threshold", DEFAULT_THRESHOLD) if "features" in body else DEFAULT_THRESHOLD
    try:
        threshold = float(threshold_raw)
        if not math.isfinite(threshold) or not (0.0 < threshold < 1.0):
            raise ValueError("out of range")
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail={"error": "invalid_threshold"})

    ens = get_network_lco_ensemble()
    try:
        result = ens.score_flow(features, threshold=threshold)
    except NetworkEnsembleError as exc:
        msg = str(exc)
        status = 503 if ("SHA-256" in msg or "artifacts missing" in msg) else 422
        raise HTTPException(
            status_code=status,
            detail={
                "status": "model_unavailable" if status == 503 else "invalid_input",
                "error": msg,
                "model_version": "network_lco_ensemble_77_v2",
                "feature_count": 77,
            },
        )
    except Exception as exc:
        logger.error("Network v2 analysis failed: error_type=%s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Internal network v2 analysis error.")

    return {
        **result,
        "threat_score_pct": round(result["threat_score"] * 100.0, 2),
        "severity": (
            "CRITICAL" if result["threat_score"] >= 0.70
            else "HIGH" if result["threat_score"] >= threshold
            else "LOW"
        ),
        "evidence_availability": "AVAILABLE",
        "automated_action_eligible": False,
        "timestamp": datetime.now().isoformat(),
    }


_NETWORK_LCO_ENSEMBLE = None


def get_network_lco_ensemble():
    global _NETWORK_LCO_ENSEMBLE
    if _NETWORK_LCO_ENSEMBLE is None:
        from ..services.network_lco_ensemble import NetworkLCOEnsemble
        _NETWORK_LCO_ENSEMBLE = NetworkLCOEnsemble()
    return _NETWORK_LCO_ENSEMBLE


@router.get("/model-v2/metadata", dependencies=[Depends(require_viewer)])
async def get_network_v2_metadata():
    """Return verified offline holdout metadata for the 77-feature LCO ensemble."""
    import json
    from pathlib import Path
    rep_path = (
        Path(__file__).resolve().parents[3]
        / "artifacts"
        / "training_candidates"
        / "network_cicids"
        / "phase_lco_ensemble"
        / "lco_ensemble_report.json"
    )
    if not rep_path.is_file():
        raise HTTPException(status_code=503, detail="Ensemble report unavailable.")
    data = json.loads(rep_path.read_text())
    return {
        "model_version": "network_lco_ensemble_77_v2",
        "feature_count": data.get("feature_count"),
        "ensemble_auc": data.get("ensemble_auc"),
        "ensemble_pr_auc": data.get("ensemble_pr_auc"),
        "operating_points": data.get("operating_points"),
        "unseen_holdout_captures": data.get("unseen_holdout_captures"),
        "train_samples": data.get("train_samples"),
        "test_samples": data.get("test_samples"),
        "lgbm_sha256": data.get("lgbm_sha256"),
        "xgb_sha256": data.get("xgb_sha256"),
    }


@router.post("/capture/stop", dependencies=[Depends(require_analyst)])
async def stop_capture(request: Request):
    tenant_id = _capture_tenant_id(request)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated tenant context required.")
    try:
        return get_network_capture_service().stop(tenant_id=tenant_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
