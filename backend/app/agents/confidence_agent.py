try:
    from ..config.loader import get_config
    _config_available = True
except ImportError:
    _config_available = False

class ConfidenceAgent:
    """
    ConfidenceAgent: Assesses the reliability of ensemble decisions in a 
    multi-vector threat landscape.
    Uses configuration-based thresholds.
    NOTE: This agent does NOT learn online.
    """
    def __init__(self):
        self.name = "ConfidenceAgent"
        if _config_available:
            config = get_config()
            self.threshold = config.get('thresholds', 'confidence.medium', 0.5)
            self.low_confidence = config.get('thresholds', 'confidence.low', 0.40)
            self.high_confidence = config.get('thresholds', 'confidence.high', 0.80)
        else:
            self.threshold = 0.5
            self.low_confidence = 0.40
            self.high_confidence = 0.80

    @staticmethod
    def _is_valid_score(value) -> bool:
        import math
        if value is None or isinstance(value, bool):
            return False
        if not isinstance(value, (int, float)):
            return False
        return math.isfinite(float(value))

    def calculate_confidence(self, scores: dict) -> dict:
        """
        Analyzes model outputs to determine cross-model agreement and coverage.

        Never inflates agreement to 1.0 when evidence is missing or only a
        single signal is available. Preserves valid numerical 0.0 as available.
        """
        total_expected = len(scores)
        valid_scores = {
            k: float(v) for k, v in scores.items() if self._is_valid_score(v)
        }
        unavailable_keys = sorted(k for k in scores if k not in valid_scores)
        available_count = len(valid_scores)
        coverage = round(available_count / total_expected, 4) if total_expected > 0 else 0.0

        # 0 valid signals: agreement unavailable
        if available_count == 0:
            return {
                "agreement": None,
                "dominant_signal": "INSUFFICIENT_EVIDENCE",
                "confidence_adjustment": -0.4,
                "status": "INSUFFICIENT_EVIDENCE",
                "evidence_coverage": coverage,
                "available_signals": [],
                "unavailable_signals": unavailable_keys,
            }

        active_signals = {k: v for k, v in valid_scores.items() if v > 0.05}
        if not active_signals:
            dominant_key = "NONE"
            dominant_val = 0.0
        else:
            dominant_key = max(active_signals, key=active_signals.get)
            dominant_val = active_signals[dominant_key]

        # 1 valid signal: cannot measure cross-model agreement
        if available_count == 1:
            return {
                "agreement": None,
                "dominant_signal": dominant_key.replace("_score", "").upper() if dominant_key != "NONE" else "NONE",
                "confidence_adjustment": -0.25,
                "status": "LIMITED_EVIDENCE",
                "evidence_coverage": coverage,
                "available_signals": sorted(valid_scores.keys()),
                "unavailable_signals": unavailable_keys,
            }

        # >= 2 valid signals: calculate agreement across valid active signals
        if active_signals:
            votes = [1 for v in active_signals.values() if v >= self.threshold]
            agreement = round(len(votes) / len(active_signals), 2)
        else:
            agreement = 1.0 if not unavailable_keys else round(coverage, 2)

        adjustment = 0.0
        # Penalize missing evidence proportionally so missing signals never improve confidence
        if unavailable_keys and total_expected > 0:
            adjustment -= 0.2 * (len(unavailable_keys) / total_expected)

        # Rule: Penalize if dominant signal is strong but other models are silent
        if dominant_val > 0.8 and agreement <= 0.25:
            adjustment -= 0.15

        # Rule: Penalize high disagreement across available active signals
        if dominant_val > 0.6 and active_signals:
            low_signals = [v for v in active_signals.values() if v < 0.1]
            if low_signals:
                adjustment -= 0.1 * len(low_signals)

        adjustment = max(-0.4, min(0.0, adjustment))

        return {
            "agreement": float(agreement),
            "dominant_signal": dominant_key.replace("_score", "").upper() if dominant_key != "NONE" else "NONE",
            "confidence_adjustment": float(round(adjustment, 2)),
            "status": "PARTIAL_EVIDENCE" if unavailable_keys else "COMPLETE",
            "evidence_coverage": coverage,
            "available_signals": sorted(valid_scores.keys()),
            "unavailable_signals": unavailable_keys,
        }
