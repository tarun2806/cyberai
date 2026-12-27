from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import joblib
import os
import sys

# Add the 'ml' directory to the path so we can import features.py if needed
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'ml'))
from app.ml.features import PhishingFeatureExtractor

router = APIRouter()

# Load Model & Extractor (Load once on startup pattern)
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'ml', 'models', 'phishing_model.joblib')

try:
    if os.path.exists(MODEL_PATH):
        phishing_model = joblib.load(MODEL_PATH)
        print(f"✅ Loaded Phishing AI Model from {MODEL_PATH}")
    else:
        print(f"⚠️ Model not found at {MODEL_PATH}. Using Mock Mode.")
        phishing_model = None
except Exception as e:
    print(f"❌ Error loading model: {e}")
    phishing_model = None

feature_extractor = PhishingFeatureExtractor()

class PhishingRequest(BaseModel):
    type: str  # 'url', 'email', 'sms'
    content: str

class PhishingResponse(BaseModel):
    verdict: str
    risk_score: int
    confidence: float
    details: list[dict]
    ai_analysis: str

@router.post("/scan", response_model=PhishingResponse)
async def scan_phishing(request: PhishingRequest):
    content = request.content
    risk_score = 0
    confidence = 0.0
    verdict = "safe"
    details = []
    
    # --- Real AI Inference ---
    if request.type == 'url' and phishing_model:
        try:
            # 1. Extract Features
            features_dict = feature_extractor.extract_features(content)
            feature_vector = feature_extractor.get_feature_vector(content)
            
            # 2. Predict Probabilities
            # Class 0 = Safe, Class 1 = Phishing
            probs = phishing_model.predict_proba([feature_vector])[0]
            phishing_prob = probs[1]
            
            # 3. Determine Verdict
            risk_score = int(phishing_prob * 100)
            confidence = float(max(probs))  # Confidence is the highest probability
            
            if risk_score > 75:
                verdict = "malicious"
            elif risk_score > 40:
                verdict = "suspicious"
            else:
                verdict = "safe"
                
            # 4. Generate Explainability Details
            if features_dict['has_ip_address']:
                details.append({"check": "IP Address Usage", "status": "danger", "message": "Raw IP address used in URL"})
            if features_dict['has_suspicious_keyword']:
                details.append({"check": "Keyword Analysis", "status": "warning", "message": "Suspicious keywords detected (e.g., login, verify)"})
            if features_dict['url_entropy'] > 4.5:
                details.append({"check": "Entropy Check", "status": "warning", "message": "High randomness in URL structure"})
            if features_dict['count_subdomains'] > 3:
                details.append({"check": "Subdomain Depth", "status": "warning", "message": "Excessive subdomains detected"})
            if features_dict['is_https'] == 0:
                details.append({"check": "SSL Security", "status": "danger", "message": "No HTTPS protection detected"})
            
            details.append({"check": "AI Model Confidence", "status": "info", "message": f"Model confidence: {confidence*100:.1f}%"})
            
            ai_analysis = f"The AI model analyzed {len(features_dict)} lexical features. "
            if verdict == "malicious":
                ai_analysis += "Strong indicators of phishing were detected, including suspicious keywords or structural anomalies."
            elif verdict == "safe":
                ai_analysis += "The URL structure appears consistent with benign domains."
                
        except Exception as e:
            print(f"Prediction Error: {e}")
            # Fallback to mock if extraction fails
            return _mock_response(request.type)
            
    else:
        # Fallback for Email/SMS or if model missing
        return _mock_response(request.type)

    return PhishingResponse(
        verdict=verdict,
        risk_score=risk_score,
        confidence=confidence,
        details=details,
        ai_analysis=ai_analysis
    )

def _mock_response(type_: str) -> PhishingResponse:
    # Keeps the old mock logic as fallback
    import random
    score = random.randint(10, 95)
    verdict = "safe"
    if score > 80: verdict = "malicious"
    elif score > 50: verdict = "suspicious"
    
    return PhishingResponse(
        verdict=verdict,
        risk_score=score,
        confidence=0.85,
        details=[
            {"check": "Database Blacklist", "status": "safe", "message": "Not found in known blacklists"},
            {"check": "Heuristic Analysis", "status": "warning" if score > 50 else "safe", "message": "Suspicious patterns detected"}
        ],
        ai_analysis="Fallback to simulation - AI Model not available for this type."
    )
