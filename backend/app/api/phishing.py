from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
import logging
import math
from datetime import datetime
import uuid

from ..dependencies import get_inference_engine
from ..db.session import get_db
from ..schemas import PhishingEvent, AnalysisRequest, URLScanRequest, EmailAnalyzeRequest
from ..security.rbac import require_analyst, require_viewer
from ..security.tenant_context import TenantAccessError, resolve_ingestion_tenant
from ..services.email_decision_engine import evaluate_email_decision
from ..services.email_intelligence import extract_structural_features
from ..services.email_mime_parser import parse_mime_email

logger = logging.getLogger(__name__)

router = APIRouter()

_MAX_ANALYZED_TEXT_CHARS = 50000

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
        try:
            tenant_ctx = resolve_ingestion_tenant(request, db)
        except TenantAccessError as err:
            raise HTTPException(status_code=err.status_code, detail=err.message)
        user = getattr(request.state, 'user', {})
        audit_metadata = {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "tenant_id": tenant_ctx.tenant_id if tenant_ctx is not None else None,
            "endpoint": request.url.path,
            "request_id": str(uuid.uuid4()),
            "ip_address": request.client.host if request.client else "unknown"
        }

        if not isinstance(scan_request.url, str) or not scan_request.url.strip():
            raise HTTPException(status_code=400, detail="URL cannot be empty")

        engine = get_engine()

        analysis_request = AnalysisRequest(
            phishing=PhishingEvent(
                url=scan_request.url,
                source_ip=scan_request.source_ip
            ),
            explain_mode="fast"
        )

        result = await engine.analyze_event(analysis_request, audit_metadata=audit_metadata, db=db)

        raw_url_score = (result.get('individual_scores') or {}).get('phishing_url_score')
        url_score_available = (
            isinstance(raw_url_score, (int, float))
            and not isinstance(raw_url_score, bool)
            and math.isfinite(float(raw_url_score))
            and 0.0 <= float(raw_url_score) <= 1.0
        )

        if not url_score_available:
            return {
                "threat_score": None,
                "verdict": "UNAVAILABLE",
                "url": scan_request.url,
                "confidence": None,
                "explanation": result.get('explanation', {}) or {"reason": "URL score unavailable"},
                "deep_explanation": None,
                "top_features": [],
                "trend": result.get('temporal', {}).get('trend', 'STABLE'),
                "state": "UNAVAILABLE",
                "timestamp": result.get('timestamp', datetime.now().isoformat()),
                "evidence_availability": "UNAVAILABLE",
                "url_evidence": {"available": False, "status": "UNAVAILABLE", "score": None},
                "event_id": result.get("threat_event_id"),
                "decision_class": "INSUFFICIENT_EVIDENCE",
                "recommended_action": "NO_ACTION_INVALID_INPUT",
                "automated_action_eligible": False,
            }

        score_float = float(raw_url_score)
        phishing_score = score_float * 100.0
        raw_conf = result.get('confidence')
        safe_conf = (
            float(raw_conf)
            if (
                isinstance(raw_conf, (int, float))
                and not isinstance(raw_conf, bool)
                and math.isfinite(float(raw_conf))
                and 0.0 <= float(raw_conf) <= 1.0
            )
            else None
        )

        decision_meta = result.get('decision_metadata') or {}
        url_model_version = decision_meta.get('phishing_url_model_version')
        raw_thr = decision_meta.get('phishing_url_threshold')
        if isinstance(raw_thr, (int, float)) and not isinstance(raw_thr, bool) and math.isfinite(float(raw_thr)) and 0.0 <= float(raw_thr) <= 1.0:
            url_threshold = float(raw_thr)
        elif url_model_version == "phreshphish_lex20_v1":
            url_threshold = 0.78
        elif url_model_version == "core8_lgbm_v1":
            url_threshold = 0.69
        else:
            url_threshold = 0.50

        authoritative_status = decision_meta.get('phishing_status')
        if authoritative_status == "MALICIOUS":
            is_phishing = True
        elif authoritative_status == "CLEAN":
            is_phishing = False
        else:
            is_phishing = score_float >= url_threshold

        return {
            "threat_score": int(phishing_score),
            "raw_score": score_float,
            "decision_threshold": url_threshold,
            "model_version": url_model_version,
            "verdict": "PHISHING DETECTED" if is_phishing else "CLEAN",
            "url": scan_request.url,
            "confidence": safe_conf,
            "explanation": result.get('explanation', {}),
            "deep_explanation": result.get('deep_explanation'),
            "top_features": result.get('explanation', {}).get('top_features', []),
            "trend": result.get('temporal', {}).get('trend', 'STABLE'),
            "state": "ALERT" if is_phishing else "MONITORING",
            "timestamp": result.get('timestamp', datetime.now().isoformat()),
            "evidence_availability": "AVAILABLE",
            "event_id": result.get("threat_event_id"),
            "url_evidence": {
                "available": True,
                "status": "AVAILABLE",
                "score": score_float,
                "decision_threshold": url_threshold,
                "model_version": url_model_version,
            },
            "automated_action_eligible": False,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("URL scan failed: error_type=%s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Scan failed")

@router.post("/analyze", dependencies=[Depends(require_analyst)])
async def analyze_email(
    request: Request,
    analyze_request: EmailAnalyzeRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze email content (plain text, HTML, or raw RFC 5322/MIME) with fail-closed safeguards.
    Never executes scripts/attachments, fetches remote URLs, or trusts raw auth headers.
    """
    try:
        try:
            tenant_ctx = resolve_ingestion_tenant(request, db)
        except TenantAccessError as err:
            raise HTTPException(status_code=err.status_code, detail=err.message)
        user = getattr(request.state, 'user', {})
        auth_tenant_id = tenant_ctx.tenant_id if tenant_ctx is not None else None
        request_id = str(uuid.uuid4())
        audit_metadata = {
            "user_id": user.get('uid'),
            "user_email": user.get('email'),
            "user_role": user.get('role'),
            "tenant_id": auth_tenant_id,
            "endpoint": request.url.path,
            "request_id": request_id,
            "ip_address": request.client.host if request.client else "unknown"
        }

        parsed = parse_mime_email(analyze_request.content)
        if parsed.size_limit_exceeded:
            raise HTTPException(status_code=413, detail="Email payload exceeds maximum allowed size")
        if parsed.parse_error:
            raise HTTPException(status_code=400, detail="Malformed email payload")
        if parsed.is_empty:
            raise HTTPException(status_code=400, detail="Email content cannot be empty")

        safe_mime_summary = parsed.to_safe_summary()

        # Fail closed on image-only emails without fabricating CLEAN scores
        if parsed.is_image_only:
            decision = evaluate_email_decision(
                model_probability=None,
                is_image_only=True,
                hidden_text_detected=parsed.hidden_text_detected,
                model_version="phishing_email_logistic_v2",
            )
            return {
                "threat_score": None,
                "verdict": "UNAVAILABLE",
                "type": analyze_request.type,
                "confidence": None,
                "explanation": {"reason": decision.rationale},
                "deep_explanation": None,
                "top_features": [],
                "trend": "STABLE",
                "state": "UNAVAILABLE",
                "timestamp": datetime.now().isoformat(),
                "decision_class": decision.decision_class,
                "recommended_action": decision.recommended_action,
                "automated_action_eligible": decision.automated_action_eligible,
                "evidence_availability": decision.evidence_availability,
                "authentication_status": decision.authentication_status,
                "email_zero_vector": False,
                "event_id": None,
                "mime_summary": safe_mime_summary,
                "corroborating_signals": decision.corroborating_signals,
                "weak_heuristic_signals": decision.weak_heuristic_signals,
                "contradictory_evidence": decision.contradictory_evidence,
                "missing_metadata": decision.missing_metadata,
            }

        text_truncated = len(parsed.normalized_text) > _MAX_ANALYZED_TEXT_CHARS
        normalized_input = parsed.normalized_text[:_MAX_ANALYZED_TEXT_CHARS]
        safe_mime_summary = dict(safe_mime_summary)
        safe_mime_summary["input_truncated"] = text_truncated
        if not normalized_input.strip():
            # e.g., attachment-only email with zero visible text
            decision = evaluate_email_decision(
                model_probability=None,
                zero_vector=True,
                hidden_text_detected=parsed.hidden_text_detected,
                model_version="phishing_email_logistic_v2",
            )
            return {
                "threat_score": None,
                "verdict": "UNAVAILABLE",
                "type": analyze_request.type,
                "confidence": None,
                "explanation": {"reason": "No visible text available for email classification."},
                "deep_explanation": None,
                "top_features": [],
                "trend": "STABLE",
                "state": "UNAVAILABLE",
                "timestamp": datetime.now().isoformat(),
                "decision_class": decision.decision_class,
                "recommended_action": decision.recommended_action,
                "automated_action_eligible": decision.automated_action_eligible,
                "evidence_availability": decision.evidence_availability,
                "authentication_status": decision.authentication_status,
                "email_zero_vector": True,
                "event_id": None,
                "mime_summary": safe_mime_summary,
                "corroborating_signals": decision.corroborating_signals,
                "weak_heuristic_signals": decision.weak_heuristic_signals,
                "contradictory_evidence": decision.contradictory_evidence,
                "missing_metadata": decision.missing_metadata,
            }

        engine = get_engine()

        analysis_request = AnalysisRequest(
            phishing=PhishingEvent(
                email_text=normalized_input,
                source_ip=analyze_request.source_ip
            ),
            explain_mode="fast"
        )

        result = await engine.analyze_event(analysis_request, audit_metadata=audit_metadata, db=db)

        raw_email_score = result.get('individual_scores', {}).get('phishing_email_score')
        valid_raw = (
            isinstance(raw_email_score, (int, float))
            and not isinstance(raw_email_score, bool)
            and math.isfinite(float(raw_email_score))
            and 0.0 <= float(raw_email_score) <= 1.0
        )
        email_score = (float(raw_email_score) * 100.0) if valid_raw else None
        email_zero_vector = bool(
            result.get("email_zero_vector")
            or (result.get("agent_decision") or {}).get("email_zero_vector")
        )

        # Structural intelligence ONLY from normalized visible text — NEVER trust raw auth headers
        intel = extract_structural_features(normalized_input)
        decision = evaluate_email_decision(
            model_probability=float(raw_email_score) if valid_raw else None,
            zero_vector=email_zero_vector,
            is_image_only=parsed.is_image_only,
            hidden_text_detected=parsed.hidden_text_detected,
            intelligence=intel,
            analyst_verified=False,
            model_version="phishing_email_logistic_v2",
        )
        missing_meta = list(decision.missing_metadata)
        if text_truncated:
            missing_meta.append("input_truncated_at_50k")

        # Non-authoritative, non-blocking shadow scoring (disabled by default; never alters response).
        try:
            from ..services.email_shadow_service import get_email_shadow_service
            shadow_svc = get_email_shadow_service()
            if shadow_svc.enabled and auth_tenant_id and email_score is not None:
                shadow_svc.submit_shadow(
                    email_text=normalized_input,
                    tenant_id=str(auth_tenant_id),
                    production_score=float(email_score) / 100.0,
                    production_label=1 if email_score >= 50 else 0,
                    event_ref=request_id,
                )
        except Exception:
            logger.debug("Shadow email scoring skipped due to internal error")

        raw_conf = result.get('confidence')
        safe_conf = (
            float(raw_conf)
            if (
                valid_raw
                and isinstance(raw_conf, (int, float))
                and not isinstance(raw_conf, bool)
                and math.isfinite(float(raw_conf))
                and 0.0 <= float(raw_conf) <= 1.0
            )
            else None
        )

        return {
            "threat_score": int(email_score) if email_score is not None else None,
            "verdict": "UNAVAILABLE" if email_score is None else ("PHISHING DETECTED" if email_score >= 50 else "CLEAN"),
            "type": analyze_request.type,
            "confidence": safe_conf,
            "explanation": result.get('explanation', {}),
            "deep_explanation": result.get('deep_explanation'),
            "top_features": result.get('explanation', {}).get('top_features', []),
            "trend": result.get('temporal', {}).get('trend', 'STABLE'),
            "state": "UNAVAILABLE" if email_score is None else ("ALERT" if email_score > 70 else "MONITORING"),
            "timestamp": result.get('timestamp', datetime.now().isoformat()),
            "decision_class": decision.decision_class,
            "recommended_action": decision.recommended_action,
            "automated_action_eligible": decision.automated_action_eligible,
            "evidence_availability": decision.evidence_availability,
            "authentication_status": decision.authentication_status,
            "email_zero_vector": email_zero_vector,
            "mime_summary": safe_mime_summary,
            "corroborating_signals": decision.corroborating_signals,
            "weak_heuristic_signals": decision.weak_heuristic_signals,
            "contradictory_evidence": decision.contradictory_evidence,
            "missing_metadata": missing_meta,
            "input_truncated": text_truncated,
            "event_id": result.get("threat_event_id"),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Email analysis failed: error_type=%s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Analysis failed")
