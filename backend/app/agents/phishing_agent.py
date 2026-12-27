import pandas as pd
from .base_agent import BaseAgent
from ..model_loader import ModelLoader
from ..config.loader import get_config

class PhishingAgent(BaseAgent):
    def __init__(self):
        super().__init__("PhishingAgent")
        self.loader = ModelLoader()
        self.config = get_config()
        self.priority = self.config.get('models', 'model_priority', {}).get('phishing_url', {})
        self.email_priority = self.config.get('models', 'model_priority', {}).get('phishing_email', {})

    def _extract_url_features(self, url: str):
        """Lexical feature extraction for URL modeling."""
        return {
            'url_length': len(url),
            'digit_count': sum(c.isdigit() for c in url),
            'special_count': sum(not c.isalnum() for c in url),
            'has_at': int('@' in url),
            'has_dash': int('-' in url),
            'has_dot': int('.' in url),
            'has_double_slash': int('//' in url),
            'entropy': self._calculate_entropy(url)
        }

    def _calculate_entropy(self, text):
        import math
        from collections import Counter
        if not text: return 0
        length = len(text)
        counts = Counter(text)
        return -sum((count/length) * math.log2(count/length) for count in counts.values())

    def observe(self, raw_data: dict):
        """Normalizes URL and Email data for the deciding phase."""
        url = raw_data.get('url')
        email_text = raw_data.get('email_text')
        
        observed_state = {
            "url_features": self._extract_url_features(url) if url else None,
            "email_text": email_text,
            "raw_url": url
        }
        return observed_state

    async def decide(self, features: dict) -> dict:
        """Runs the Hybrid ML/DL models (XGBoost + CNN + DistilBERT)."""
        results = {"url_threat": 0.0, "email_threat": 0.0, "confidence": 0.0, "version": "v2", "status": "CLEAN"}
        
        # 1. URL Analysis (XGBoost + CNN Fallback/Ensemble)
        if features['url_features']:
            model = self.loader.get_model(self.priority.get('primary', "phishing_url_v2"))
            scaler = self.loader.get_model("phishing_url_scaler_v2")
            if model and scaler:
                # Prepare DF exactly as training expected (enforce feature order)
                expected_cols = scaler.feature_names_in_ if hasattr(scaler, 'feature_names_in_') else list(features['url_features'].keys())
                # Reorder keys to match expected_cols
                ordered_feats = {k: features['url_features'].get(k, 0) for k in expected_cols}
                feat_df = pd.DataFrame([ordered_feats])
                
                # Apply scaler
                scaled = scaler.transform(feat_df)
                p_score = float(model.predict_proba(scaled)[0][1])
                results["url_threat"] = p_score
                # Model-derived confidence margin
                url_conf = abs(p_score - 0.5) * 2
                results["confidence"] = url_conf
            else:
                self.logger.error("[Fail-Suspicious] URL Phishing model or scaler missing.")
                results["url_threat"] = 0.5
                results["status"] = "FAIL_SUSPICIOUS"
                results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"
                
        # 2. Email Analysis (TF-IDF + DistilBERT Escalation)
        if features['email_text']:
            tfidf = self.loader.get_model("phishing_email_tfidf_v2")
            model = self.loader.get_model(self.email_priority.get('primary', "phishing_email_v2"))
            if model and tfidf:
                vect = tfidf.transform([features['email_text'].lower()])
                p_score = float(model.predict_proba(vect)[0][1])
                results["email_threat"] = p_score
                
                # Dynamic confidence weighting: take the stronger signal's confidence
                email_conf = abs(p_score - 0.5) * 2
                results["confidence"] = max(results.get("confidence", 0.0), email_conf)
            else:
                self.logger.error("[Fail-Suspicious] Email Phishing artifacts missing.")
                results["email_threat"] = 0.5
                results["status"] = "FAIL_SUSPICIOUS"
                results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"

        return results

    def act(self, decision: dict) -> dict:
        """Autonomous Mitigation: Quarantine or Block."""
        max_threat = max(decision.get("url_threat", 0), decision.get("email_threat", 0))
        action = "MONITOR"
        
        if max_threat > 0.90:
            action = "QUARANTINE_AND_BLOCK"
        elif max_threat > 0.70:
            action = "ALERT_USER"
            
        self.logger.info(f"[!] Autonomous Action: {action} (Threat: {max_threat:.2f})")
        return {"action": action, "threat_level": max_threat}

    def record_feedback(self, feedback: dict):
        """STRICT AUDIT NOTE: This agent is STATIC and does NOT learn online."""
        pass
