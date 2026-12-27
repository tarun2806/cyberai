
try:
    from ..config.loader import get_config
    _config_available = True
except ImportError:
    _config_available = False

class RiskEngine:
    """
    RiskEngine: Calculates a dynamic, multi-dimensional risk score
    based on model outputs, asset criticality, and environmental factors.
    Uses configuration-based weights.
    """
    
    def __init__(self):
        if _config_available:
            config = get_config()
            # Load weights from config with fallbacks
            self.weights = {
                'network': config.get_ensemble_weight('network_score', 0.35),
                'phishing': config.get_ensemble_weight('phishing_url_score', 0.20) + config.get_ensemble_weight('phishing_email_score', 0.05),
                'malware': config.get_ensemble_weight('malware_score', 0.25),
                'zeroday': config.get_ensemble_weight('zeroday_score', 0.15),
                'auth': config.get_ensemble_weight('auth_score', 0.20),
                'http': config.get_ensemble_weight('http_score', 0.15)
            }
            # Get severity thresholds from config
            self.critical_threshold = config.get('thresholds', 'severity_levels.critical.min_score', 81) / 100.0
            self.high_threshold = config.get('thresholds', 'severity_levels.high_risk.min_score', 61) / 100.0
            self.medium_threshold = config.get('thresholds', 'severity_levels.suspicious.min_score', 31) / 100.0
            self.low_threshold = 0.15
        else:
            # Default weights — must mirror models.yaml ensemble_weights
            # Previous (pre-auth): 0.35+0.25+0.25+0.15 = 1.00
            # Phase 3C-C: Rebalanced + http=0.15 = 1.00
            self.weights = {
                'network': 0.19,
                'phishing': 0.25,   # phishing_url 0.14 + phishing_email 0.11
                'malware': 0.19,
                'zeroday': 0.09,
                'auth': 0.13,
                'http': 0.15
            }
            self.critical_threshold = 0.85
            self.high_threshold = 0.65
            self.medium_threshold = 0.40
            self.low_threshold = 0.15

    def calculate_risk(self, scores: dict, criticality: float = 1.0) -> dict:
        """
        Calculates the aggregate threat score.
        :param scores: Dictionary of scores from individual models (0.0 - 1.0)
        :param criticality: Importance of the target asset (1.0 - 2.0)
        :return: Result dictionary with aggregate score and severity.
        """
        
        # Availability-aware weighted sum: exclude unavailable (None) evidence
        # instead of silently substituting 0.0 as a benign score.
        available_signals = []
        unavailable_signals = []
        weighted_score = 0.0
        available_weight = 0.0
        for key, weight in self.weights.items():
            raw_val = scores.get(f"{key}_score", 0.0)
            if raw_val is None:
                unavailable_signals.append(key)
                continue
            available_signals.append(key)
            weighted_score += float(raw_val) * weight
            available_weight += weight

        if available_weight == 0.0:
            return {
                "aggregate_score": None,
                "severity": "INSUFFICIENT_EVIDENCE",
                "is_actionable": False,
                "available_signals": available_signals,
                "unavailable_signals": unavailable_signals,
            }

        # Renormalize only when some (not all) signals are unavailable
        if unavailable_signals:
            weighted_score = weighted_score / available_weight

        # Amplify by criticality
        final_score = min(1.0, weighted_score * criticality)
        
        # Determine Severity Level (using config-based thresholds)
        severity = "LOW"
        if final_score >= self.critical_threshold:
            severity = "CRITICAL"
        elif final_score >= self.high_threshold:
            severity = "HIGH"
        elif final_score >= self.medium_threshold:
            severity = "MEDIUM"
        elif final_score >= self.low_threshold:
            severity = "LOW"
        else:
            severity = "INFORMATIONAL"
            
        return {
            "aggregate_score": float(final_score),
            "severity": severity,
            "is_actionable": final_score > 0.50,
            "available_signals": available_signals,
            "unavailable_signals": unavailable_signals,
        }

    def adjust_weights(self, new_weights: dict):
        """Allows dynamic reloading of weights based on the current threat climate."""
        if sum(new_weights.values()) == 1.0:
            self.weights.update(new_weights)
            return True
        return False
