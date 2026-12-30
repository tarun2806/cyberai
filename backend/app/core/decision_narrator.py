import re
from typing import Dict, List, Any

class ExplanationRenderer:
    """
    ExplanationRenderer: Translates structured agent decision codes into 
    clean, human-readable English for SOC analysts and executives.
    NOTE: All intelligence is derived from static pre-trained models.
    """
    
    REASON_MAP = {
        "TEMPORAL_HIGH": {
            "analyst": "High temporal risk and packet velocity detected from the source, indicating a potential automated attack.",
            "executive": "Unusual activity speed detected from a single source."
        },
        "CONFIDENCE_LOW": {
            "analyst": "Model confidence is below threshold, escalating for deeper analysis to verify signals.",
            "executive": "AI confidence is low; detailed cross-verification is in progress."
        },
        "MODEL_DISAGREEMENT_FORENSIC": {
            "analyst": "Significant disagreement between detection models triggered forensic verification via statistically valid SHAP samples (n>=100).",
            "executive": "System models show conflicting signals; deep forensic analysis initiated."
        },
        "SHAP_THRESHOLD_MET": {
            "analyst": "Threat score exceeded the deep-analysis threshold, enabling feature-level transparency via SHAP KernelExplainer (Valid Foreman/Replay mode).",
            "executive": "High-risk score detected; performing deep inspection."
        },
        "CRITICAL_THRESHOLD": {
            "analyst": "Severity reached CRITICAL level. Analyst-reviewed containment is recommended (automated blocking is disabled by policy).",
            "executive": "Critical threat detected. Containment recommendation queued for analyst approval."
        },
        "STEADY_STATE": {
            "analyst": "System maintains steady-state monitoring with no significant escalations.",
            "executive": "System is operating normally."
        }
    }

    @classmethod
    def render(cls, agent_decision: Dict[str, Any], mode: str = "analyst") -> str:
        """
        Renders structured decision codes into a clean prose explanation.
        """
        reason_codes = agent_decision.get("reason_codes", ["STEADY_STATE"])
        
        if not reason_codes:
            reason_codes = ["STEADY_STATE"]
            
        sentences = []
        for code in reason_codes:
            entry = cls.REASON_MAP.get(code, {})
            sentence = entry.get(mode, entry.get("analyst", "Anomalous pattern noted."))
            sentences.append(sentence)
            
        explanation = " ".join(sentences)
        return cls.sanitize(explanation)

    @staticmethod
    def sanitize(text: str) -> str:
        """
        Aggressive guardrail system to prevent code leakage and maintain prose purity.
        """
        # 1. Strip markdown code blocks and backticks
        text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        text = text.replace("`", "")
        
        # 2. Strip sensitive programming keywords (Blacklist)
        keywords = ["def ", "import ", "if ", "return ", "class ", "elif ", "else:", "print("]
        for kw in keywords:
            text = text.replace(kw, "")
            
        # 3. Strip variable assignments and code-like structures
        text = re.sub(r"\b[a-z_][a-z0-9_]*\s*=\s*[^.\n]+", "", text)
        
        # 4. Clean up whitespace
        text = re.sub(r"\s+", " ", text).strip()
        
        return text
