from fastapi import APIRouter, HTTPException, Depends, Request
import logging
from datetime import datetime

from ..security.rbac import require_analyst, require_viewer
from ..core.decision_narrator import ExplanationRenderer
from ..core.llm_engine import llm
from ..db.session import get_db
from ..db.crud import get_system_stats
from ..schemas import ChatRequest, AskRequest
from sqlalchemy.orm import Session

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/status", dependencies=[Depends(require_viewer)])
async def get_status(request: Request, db: Session = Depends(get_db)):
    """Returns real-time status metrics for the SOC dashboard, tenant-scoped when a tenant context is supplied."""
    from ..security.tenant_context import TenantAccessError, resolve_scoped_tenant
    try:
        tenant_ctx = resolve_scoped_tenant(request, db)
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    try:
        stats = get_system_stats(
            db,
            tenant_id=tenant_ctx.tenant_id if tenant_ctx else None,
            unscoped_only=tenant_ctx is None,
        )
        return stats
    except Exception as e:
        logger.error(f"Failed to fetch system stats: {e}")
        return {
            "threats_count": 0,
            "quarantined_count": 0,
            "scans_today": 0,
            "users_protected": 0
        }

@router.post("/chat", dependencies=[Depends(require_analyst)])
async def agent_chat(request: ChatRequest):
    """
    Security Assistant chat endpoint - provides security advice powered by static LLM models.
    """
    try:
        response = await llm.get_security_advice(
            message=request.message,
            context=request.context,
            mode=request.mode
        )

        return {
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "agent": "CyberAI Security Assistant Agent"
        }
    except Exception as e:
        logger.error(f"Agent chat failed: {e}", exc_info=True)
        message_lower = request.message.lower()
        response = _generate_sanitized_response(message_lower, request.mode)
        return {
            "response": response,
            "timestamp": datetime.now().isoformat(),
            "agent": "CyberAI Security Agent (Fallback Mode)"
        }

@router.post("/ask", dependencies=[Depends(require_analyst)])
async def agent_ask(request: AskRequest):
    """
    Agent analysis endpoint - analyzes security context using advanced LLM models.
    """
    try:
        context_lower = request.context.lower()
        risk_codes = []
        if any(word in context_lower for word in ['attack', 'breach', 'critical']):
            risk_codes.append("CRITICAL_THRESHOLD")
        elif any(word in context_lower for word in ['suspicious', 'anomaly']):
            risk_codes.append("TEMPORAL_HIGH")
        else:
            risk_codes.append("STEADY_STATE")

        forensics = await llm.analyze_threat_forensics(
            context={"raw_text": request.context},
            mode=request.mode
        )

        render_mode = request.mode or "analyst"
        explanation = forensics.get("analysis") or ExplanationRenderer.render({"reason_codes": risk_codes}, mode=render_mode)

        return {
            "action": "INVESTIGATE" if any(c in ["CRITICAL_THRESHOLD"] for c in risk_codes) else "MONITOR",
            "explanation": explanation,
            "forensics": forensics,
            "reasoning": forensics.get("analysis") or ("Critical threat signals detected in context." if any(c in ["CRITICAL_THRESHOLD"] for c in risk_codes) else "No immediate high-severity threats found."),
            "recommendation": "Isolate affected systems immediately." if any(c in ["CRITICAL_THRESHOLD"] for c in risk_codes) else "Continue standard monitoring.",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Agent ask failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Analysis failed")

def _generate_sanitized_response(message: str, mode: str = "analyst") -> str:
    """Helper to generate and sanitize responses for the chat endpoint"""
    responses = {
        "phishing": "Verify the sender and hover over links. Do not provide credentials via email.",
        "malware": "Isolate the host and perform a full scan.",
        "network": "Check firewall logs and egress traffic for anomalies.",
        "default": "I am the CyberAI Security Assistant. Ask me about phishing, malware, or network security."
    }

    key = "default"
    if "phishing" in message: key = "phishing"
    elif "malware" in message: key = "malware"
    elif "network" in message: key = "network"

    raw_text = responses[key]
    if mode == "executive":
        executive_responses = {
            "phishing": "Email security protocols are active. Employee awareness training is recommended.",
            "malware": "Antivirus and isolation systems are monitoring for malicious software.",
            "network": "Network traffic is being analyzed for unusual activity patterns.",
            "default": "The system is maintaining active security monitoring across all vectors."
        }
        raw_text = executive_responses.get(key, executive_responses["default"])

    return ExplanationRenderer.sanitize(raw_text)
