from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
import logging
from datetime import datetime
import uuid

from ..dependencies import get_inference_engine
from ..db.session import get_db
from ..schemas import PhishingEvent, AnalysisRequest, URLScanRequest, EmailAnalyzeRequest
from ..security.rbac import require_analyst, require_viewer

logger = logging.getLogger(__name__)

router = APIRouter()

def get_engine():
    """Return the shared InferenceEngine singleton."""
    return get_inference_engine()

@router.get("/status", dependencies=[Depends(require_viewer)])
async def get_status():
    return {"status": "active", "vector": "PHISHING"}

@router.post("/scan", dependencies=[Depends(require_analyst)])
async def scan_url(
    request: Request,
    scan_request: URLScanRequest,
    db: Session = Depends(get_db),
):
    """
    Scan a URL for phishing indicators.
    """
    try:
        user = getattr(request.state, 'user', {})
        audit_metadata = {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "endpoint": request.url.path,
            "request_id": str(uuid.uuid4()),
            "ip_address": request.client.host if request.client else "unknown"
        }

        engine = get_engine()

        analysis_request = AnalysisRequest(
            phishing=PhishingEvent(
                url=scan_request.url,
                source_ip=scan_request.source_ip
            ),
            explain_mode="fast"
        )

        result = await engine.analyze_event(analysis_request, audit_metadata=audit_metadata, db=db)

        phishing_score = result.get('individual_scores', {}).get('phishing_url_score', 0.0) * 100

        return {
            "threat_score": int(phishing_score),
            "verdict": "PHISHING DETECTED" if phishing_score > 50 else "CLEAN",
            "url": scan_request.url,
            "confidence": result.get('confidence', 0.5),
            "explanation": result.get('explanation', {}),
            "deep_explanation": result.get('deep_explanation'),
            "top_features": result.get('explanation', {}).get('top_features', []),
            "trend": result.get('temporal', {}).get('trend', 'STABLE'),
            "state": "ALERT" if phishing_score > 70 else "MONITORING",
            "timestamp": result.get('timestamp', datetime.now().isoformat())
        }
    except Exception as e:
        logger.error(f"URL scan failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")

@router.post("/analyze", dependencies=[Depends(require_analyst)])
async def analyze_email(
    request: Request,
    analyze_request: EmailAnalyzeRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze email content for phishing indicators.
    """
    try:
        user = getattr(request.state, 'user', {})
        audit_metadata = {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "endpoint": request.url.path,
            "request_id": str(uuid.uuid4()),
            "ip_address": request.client.host if request.client else "unknown"
        }

        engine = get_engine()

        analysis_request = AnalysisRequest(
            phishing=PhishingEvent(
                email_text=analyze_request.content,
                source_ip=analyze_request.source_ip
            ),
            explain_mode="fast"
        )

        result = await engine.analyze_event(analysis_request, audit_metadata=audit_metadata, db=db)

        raw_email_score = result.get('individual_scores', {}).get('phishing_email_score')
        email_score = (raw_email_score * 100) if isinstance(raw_email_score, (int, float)) and not isinstance(raw_email_score, bool) else None

        # Non-authoritative, non-blocking shadow scoring (disabled by default; never alters response).
        try:
            from ..services.email_shadow_service import get_email_shadow_service
            shadow_svc = get_email_shadow_service()
            auth_tenant_id = user.get("tenant_id")
            if shadow_svc.enabled and auth_tenant_id and email_score is not None:
                shadow_svc.submit_shadow(
                    email_text=analyze_request.content,
                    tenant_id=str(auth_tenant_id),
                    production_score=float(email_score) / 100.0,
                    production_label=1 if email_score > 50 else 0,
                    event_ref=audit_metadata.get("request_id"),
                )
        except Exception:
            logger.debug("Shadow email scoring skipped due to internal error")

        return {
            "threat_score": int(email_score) if email_score is not None else None,
            "verdict": "UNAVAILABLE" if email_score is None else ("PHISHING DETECTED" if email_score > 50 else "CLEAN"),
            "type": analyze_request.type,
            "confidence": result.get('confidence'),
            "explanation": result.get('explanation', {}),
            "deep_explanation": result.get('deep_explanation'),
            "top_features": result.get('explanation', {}).get('top_features', []),
            "trend": result.get('temporal', {}).get('trend', 'STABLE'),
            "state": "UNAVAILABLE" if email_score is None else ("ALERT" if email_score > 70 else "MONITORING"),
            "timestamp": result.get('timestamp', datetime.now().isoformat())
        }
    except Exception as e:
        logger.error(f"Email analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
