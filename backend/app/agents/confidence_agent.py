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

    def calculate_confidence(self, scores: dict) -> dict:
        """
        Analyzes model outputs to determine the overall decision confidence.
        """
        active_signals = {k: v for k, v in scores.items() if v is not None and v > 0.05}
        if not active_signals:
            return {
                "agreement": 1.0,
                "dominant_signal": "NONE",
                "confidence_adjustment": 0.0
            }

        # 1. Identify Dominant Signal
        dominant_signal_key = max(active_signals, key=active_signals.get)
        dominant_val = active_signals[dominant_signal_key]
        
        # 2. Compute Agreement Ratio
        # Check how many models are signaling above the detection threshold
        votes = [1 for v in active_signals.values() if v >= self.threshold]
        total_active = len(active_signals)
        agreement = len(votes) / total_active if total_active > 0 else 0.0

        # 3. Confidence Adjustment (Penalty Logic)
        adjustment = 0.0
        
        # Rule: Penalize if dominant signal is strong but other models are completely silent
        if dominant_val > 0.8 and agreement <= 0.25:
            adjustment = -0.15
            
        # Rule: Penalize high disagreement (e.g., one model says 0.9, another says 0.01)
        # We look for signal conflicts between Network and Malware if applicable
        if dominant_val > 0.6:
            low_signals = [v for v in active_signals.values() if v < 0.1]
            if low_signals:
                adjustment -= 0.1 * len(low_signals)

        # Cap the adjustment to ensure it only penalizes
        adjustment = max(-0.4, min(0.0, adjustment))

        return {
            "agreement": float(round(agreement, 2)),
            "dominant_signal": dominant_signal_key.replace('_score', '').upper(),
            "confidence_adjustment": float(round(adjustment, 2))
        }
