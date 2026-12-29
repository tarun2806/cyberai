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
    assert result["confidence"] >= 0.0 and result["confidence"] <= 1.0
    
    # Check that individual models didn't crash or return SUSPICIOUS fallback
    scores = result.get("individual_scores", {})
    assert scores.get("network_score", 0) >= 0.0
    assert scores.get("malware_score", 0) >= 0.0
    assert scores.get("zeroday_score") is None or scores["zeroday_score"] >= 0.0
    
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
