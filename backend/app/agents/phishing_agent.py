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
        """Canonical binary-flag lexical feature extraction matching phishing_url_scaler_v2."""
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
        """Normalizes URL and Email data for the deciding phase (never fabricate empty strings)."""
        if not isinstance(raw_data, dict):
            return {"url_features": None, "email_text": None, "raw_url": None, "invalid_url": False, "invalid_email": False}
        url = raw_data.get('url')
        email_text = raw_data.get('email_text')

        invalid_url = url is not None and (not isinstance(url, str) or not url.strip())
        invalid_email = email_text is not None and (not isinstance(email_text, str) or not email_text.strip())

        clean_url = url.strip() if isinstance(url, str) and url.strip() else None
        clean_email = email_text.strip() if isinstance(email_text, str) and email_text.strip() else None

        return {
            "url_features": self._extract_url_features(clean_url) if clean_url else None,
            "email_text": clean_email,
            "raw_url": clean_url,
            "invalid_url": invalid_url,
            "invalid_email": invalid_email,
        }

    async def decide(self, features: dict) -> dict:
        """Runs URL and/or Email phishing models with fail-closed unavailable semantics."""
        results = {
            "url_threat": None,
            "email_threat": None,
            "confidence": None,
            "version": "v2",
            "status": "invalid_input",
        }

        has_url = bool(isinstance(features, dict) and features.get('url_features'))
        has_email = bool(isinstance(features, dict) and features.get('email_text'))

        if not has_url and not has_email:
            results["explanation_reason"] = "MISSING_PHISHING_INPUT"
            return results

        valid_scores = []
        any_degraded = False

        # 1. URL Analysis
        if has_url:
            model = self.loader.get_model(self.priority.get('primary', "phishing_url_v2"))
            scaler = self.loader.get_model("phishing_url_scaler_v2")
            if model and scaler:
                expected_cols = list(scaler.feature_names_in_) if hasattr(scaler, 'feature_names_in_') else list(features['url_features'].keys())
                missing_cols = [k for k in expected_cols if k not in features['url_features']]
                if missing_cols:
                    self.logger.warning("[Fail-Closed] Missing required URL features: %s", missing_cols)
                    results["status"] = "INSUFFICIENT_EVIDENCE"
                    results["explanation_reason"] = f"MISSING_REQUIRED_FEATURE:{','.join(missing_cols)}"
                    return results
                ordered_feats = {k: features['url_features'][k] for k in expected_cols}
                feat_df = pd.DataFrame([ordered_feats], columns=expected_cols)
                scaled = scaler.transform(feat_df)
                p_score = float(model.predict_proba(scaled)[0][1])
                results["url_threat"] = p_score
                results["confidence"] = abs(p_score - 0.5) * 2
                valid_scores.append(p_score)
            else:
                self.logger.error("[Fail-Suspicious] URL Phishing model or scaler missing.")
                any_degraded = True
                results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"

        # 2. Email Analysis
        if has_email:
            tfidf = self.loader.get_model("phishing_email_tfidf_v2")
            model = self.loader.get_model(self.email_priority.get('primary', "phishing_email_v2"))
            if model and tfidf:
                vect = tfidf.transform([features['email_text'].lower()])
                p_score = float(model.predict_proba(vect)[0][1])
                results["email_threat"] = p_score
                email_conf = abs(p_score - 0.5) * 2
                results["confidence"] = max(results["confidence"] or 0.0, email_conf)
                valid_scores.append(p_score)
            else:
                self.logger.error("[Fail-Suspicious] Email Phishing artifacts missing.")
                any_degraded = True
                results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"

        if any_degraded and not valid_scores:
            results["status"] = "FAIL_SUSPICIOUS"
        elif any_degraded:
            results["status"] = "PARTIAL_ANALYSIS"
        elif max(valid_scores) >= 0.5:
            results["status"] = "MALICIOUS"
        else:
            results["status"] = "CLEAN"

        return results

    def act(self, decision: dict) -> dict:
        """Autonomous Mitigation: Quarantine or Block (never act on missing/invalid evidence)."""
        valid = [v for v in (decision.get("url_threat"), decision.get("email_threat")) if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if decision.get("status") in ("invalid_input", "FAIL_SUSPICIOUS") or not valid:
            return {"action": "NO_ACTION_INVALID_INPUT", "threat_level": None}
        max_threat = max(valid)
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
