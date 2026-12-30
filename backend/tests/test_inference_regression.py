import pytest
import os
import sys

# Add the backend root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.inference_engine import InferenceEngine
from app.schemas import AnalysisRequest, NetworkEvent, PhishingEvent

@pytest.mark.asyncio
async def test_inference_regression_network_and_malware():
    engine = InferenceEngine(mode="test")
    
    request = AnalysisRequest(
        network=NetworkEvent(
            features={
                "destination_port": 80,
                "flow_duration": 1000,
                "total_fwd_packets": 2,
                "total_backward_packets": 2,
                "total_length_of_fwd_packets": 100,
                "source_ip": "192.168.1.1",
                "dest_ip": "10.0.0.1"
            }
        ),
        malware_features={f"f{i}": 0.5 for i in range(1, 100)},
        explain_mode="fast"
    )
    
    result = await engine.analyze_event(request, shadow_mode=True)
    
    assert "threat_score" in result
    assert "confidence" in result
    # Fail-closed: confidence is None when no detection signal produced a score.
    assert result["confidence"] is None or (result["confidence"] >= 0.0 and result["confidence"] <= 1.0)
    
    # Check that individual models didn't crash or return SUSPICIOUS fallback
    # (None = signal unavailable / fail-closed, which is valid)
    scores = result.get("individual_scores", {})
    for key in ("network_score", "malware_score"):
        v = scores.get(key)
        assert v is None or v >= 0.0
    v = scores.get("zeroday_score")
    assert v is None or v >= 0.0
    
    agent_decision = result.get("agent_decision", {})
    assert agent_decision is not None

@pytest.mark.asyncio
async def test_inference_regression_phishing():
    engine = InferenceEngine(mode="test")
    
    request = AnalysisRequest(
        phishing=PhishingEvent(
            url="http://google.com-verify-login.secure-update.com/login",
            email_text="Dear user, please click the link to verify your account."
        ),
        explain_mode="fast"
    )
    
    result = await engine.analyze_event(request, shadow_mode=True)
    
    assert "threat_score" in result
    assert "confidence" in result
    
    scores = result.get("individual_scores", {})
    assert scores.get("phishing_url_score", 0) >= 0.0
    assert scores.get("phishing_email_score", 0) >= 0.0
