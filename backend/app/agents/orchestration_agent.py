try:
    from ..config.loader import get_config
    _config_available = True
except ImportError:
    _config_available = False


class OrchestrationAgent:
    """
    OrchestrationAgent: High-level autonomous decision-making for SOC workflows.
    Bridges detection intelligence with operational response and forensic depth.
    Uses configuration-based thresholds.
    NOTE: This agent does NOT learn online.
    """
    def __init__(self):
        self.name = "OrchestrationAgent"
        # Severity vocabulary actually produced upstream (inference_engine /
        # risk_engine): UNKNOWN, LOW, MEDIUM, HIGH, CRITICAL, plus the
        # fail-suspicious SUSPICIOUS override. Temporal escalation bumps one
        # level along this ladder; terminal states are unchanged.
        self.severity_escalation = {
            "UNKNOWN": "MEDIUM",
            "LOW": "MEDIUM",
            "INFORMATIONAL": "LOW",
            "NORMAL": "LOW",
            "MEDIUM": "HIGH",
            "SUSPICIOUS": "HIGH",
            "HIGH": "CRITICAL",
            "HIGH RISK": "CRITICAL",
            "CRITICAL": "CRITICAL",
        }
        
        if _config_available:
            self.config = get_config()
            self.low_confidence_threshold = self.config.get('thresholds', 'confidence.low', 0.40)
            self.shap_trigger_threshold = self.config.get('thresholds', 'orchestration.shap_trigger_threshold', 0.70)
            self.auto_block_threshold = self.config.get('thresholds', 'orchestration.auto_block_threshold', 0.85)
            self.escalation_confidence = self.config.get('thresholds', 'orchestration.escalation_confidence_threshold', 0.60)
        else:
            self.low_confidence_threshold = 0.40
            self.shap_trigger_threshold = 0.70
            self.auto_block_threshold = 0.85
            self.escalation_confidence = 0.60

    async def orchestrate(
        self, 
        threat_score: int, 
        severity: str, 
        confidence: float, 
        temporal_risk: str, 
        model_agreement: float, 
        explain_mode_requested: str = "fast"
    ) -> dict:
        """
        Synthesizes signals to determine pipeline phase. Returns structured decision codes.
        """
        final_severity = severity
        explain_mode = "FAST_XAI"
        response_action = "ALERT"
        reason_codes = []

        # 1. Temporal Escalation Check
        if temporal_risk == "HIGH":
            reason_codes.append("TEMPORAL_HIGH")
            final_severity = self.severity_escalation.get(severity, severity)

        # 2. Confidence Based Analysis Escalation
        if confidence is not None and confidence < self.escalation_confidence:
            reason_codes.append("CONFIDENCE_LOW")
            threat_score_threshold = int(self.shap_trigger_threshold * 100)
            if threat_score is not None and threat_score > threat_score_threshold:
                 explain_mode = "SHAP"
                 reason_codes.append("LLM_REASONING_REQUIRED")

        # 3. Explainability Depth Decision (Option B: Restrict SHAP to forensic/high-severity)
        # SHAP is mathematically intensive and reserved for forensic deep-dives or high-stakes disagreement.
        # Note: model_agreement is None when <2 signals are available; treat as unavailable evidence
        # (never compare None < 0.4 or claim independent model agreement).
        if final_severity in ["HIGH", "HIGH RISK", "CRITICAL"]:
            if explain_mode_requested == "forensic":
                explain_mode = "FORENSIC"
            elif model_agreement is not None and model_agreement < 0.4:
                explain_mode = "FORENSIC"
                reason_codes.append("MODEL_DISAGREEMENT_FORENSIC")
            else:
                explain_mode = "FAST_XAI"
        else:
            # Low/Medium severity events ALWAYS use Fast XAI to prevent CPU exhaustion
            explain_mode = "FAST_XAI"
        
        # 4. Score-based SHAP Trigger (Only if not already decided and severity is high)
        threat_score_normalized = None if threat_score is None else (threat_score / 100.0)
        if threat_score_normalized is not None and threat_score_normalized >= self.shap_trigger_threshold and final_severity in ["HIGH", "HIGH RISK", "CRITICAL"]:
             if explain_mode_requested == "forensic":
                explain_mode = "FORENSIC"
                reason_codes.append("SHAP_THRESHOLD_MET")

        # 5. Critical Response Trigger
        if final_severity == "CRITICAL" or (threat_score_normalized is not None and threat_score_normalized >= self.auto_block_threshold):
            response_action = "BLOCK_SOURCE_IP"
            reason_codes.append("CRITICAL_THRESHOLD")
        
        # 6. Default state
        if not reason_codes:
            reason_codes.append("STEADY_STATE")

        return {
            "final_severity": final_severity,
            "explain_mode": explain_mode,
            "response_action": response_action,
            "reason_codes": reason_codes
        }
