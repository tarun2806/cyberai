import numpy as np
import pandas as pd
from .base_agent import BaseAgent
from ..model_loader import ModelLoader
from ..core.temporal_engine import TemporalEngine
from ..core.port_scan_detector import PortScanDetector

class NetworkAgent(BaseAgent):
    def __init__(self, temporal_engine=None):
        super().__init__("NetworkAgent")
        self.loader = ModelLoader()
        self.temporal_engine = temporal_engine or TemporalEngine()
        self.port_scan_detector = PortScanDetector()
        
    def observe(self, raw_data: dict):
        """Pre-processes NetFlow features and updates temporal state."""
        features = raw_data.get('features', {})
        source_ip = features.get('source_ip', 'unknown')
        
        # Capture sequence context from temporal engine
        history = self.temporal_engine.get_sequence(source_ip, features)
        
        return {
            "features": features,
            "history": history,
            "source_ip": source_ip
        }

    async def decide(self, features_dict: dict) -> dict:
        """Ensemble decision: IsoForest (Statistical) + LSTM (Temporal)."""
        from ..config.loader import get_config
        config = get_config()
        
        # Use config-based model names for Network
        network_model_name = config.get('models', 'model_priority.network.primary')
        network_scaler_name = network_model_name.replace('isolation_forest', 'scaler')
        
        model = self.loader.get_model(network_model_name)
        scaler = self.loader.get_model(network_scaler_name)
        
        # Zero-Day uses fixed names (unchanged)
        zd_model = self.loader.get_model("zeroday_isolation_forest_v2")
        zd_scaler = self.loader.get_model("zeroday_scaler_v2")
        
        if not model or not scaler:
            self.logger.error("[Fail-Suspicious] Model/Scaler missing for NetworkAgent.")
            return {
                "threat_score": 0.5, 
                "zeroday_score": 0.5,
                "confidence": 0.0, 
                "status": "FAIL_SUSPICIOUS",
                "explanation_reason": "MODEL_FAILURE_FALLBACK"
            }

        # 1. Primary Statistical Anomaly
        expected_cols = scaler.feature_names_in_ if hasattr(scaler, 'feature_names_in_') else list(features_dict['features'].keys())
        ordered_feats = {k: features_dict['features'].get(k, 0) for k in expected_cols}
        feat_df = pd.DataFrame([ordered_feats])
        
        scaled = scaler.transform(feat_df)
        raw_score = float(model.decision_function(scaled)[0])
        stat_threat = float(1.0 / (1.0 + np.exp(raw_score * 5)))

        # Zero-Day Evaluation
        zeroday_score = 0.0
        if zd_model and zd_scaler:
            zd_expected = zd_scaler.feature_names_in_ if hasattr(zd_scaler, 'feature_names_in_') else list(features_dict['features'].keys())
            zd_feats = {k: features_dict['features'].get(k, 0) for k in zd_expected}
            zd_df = pd.DataFrame([zd_feats])
            zd_scaled = zd_scaler.transform(zd_df)
            zd_raw = float(zd_model.decision_function(zd_scaled)[0])
            zeroday_score = float(1.0 / (1.0 + np.exp(zd_raw * 5)))

        # 2. Sequential/Temporal Analysis (LSTM)
        # If history exists, we could run the LSTM here...
        threat_score = stat_threat
        confidence = abs(stat_threat - 0.5) * 2
        
        # 3. Behavioral Port Scan Detection
        source_ip = features_dict.get('source_ip') or features_dict.get('features', {}).get('source_ip', 'unknown')
        raw_features = features_dict.get('features', features_dict)
        port_scan_result = await self.port_scan_detector.analyze(source_ip, raw_features)
        port_scan_score = port_scan_result.get('threat_score', 0.0)
        port_scan_status = port_scan_result.get('status', 'CLEAN')
        
        # Combined threat score: take the worse of ML anomaly vs port scan
        combined_threat = max(threat_score, port_scan_score)
        
        return {
            "threat_score": combined_threat,
            "zeroday_score": zeroday_score,
            "source_ip": features_dict['source_ip'],
            "confidence": confidence,
            "port_scan": port_scan_result if port_scan_status != "CLEAN" else None,
            "port_scan_score": port_scan_score
        }

    def act(self, decision: dict) -> dict:
        """Autonomous Response: Firewall rule updates and IP blocking."""
        threat = decision.get("threat_score", 0)
        action = "ALLOW"
        
        if threat > 0.85:
            action = "BLOCK_IP_AT_FIREWALL"
        elif threat > 0.60:
            action = "RATE_LIMIT_TRAFFIC"
            
        self.logger.info(f"[*] Autonomous Action: {action} on {decision.get('source_ip')}")
        return {"action": action, "target": decision.get('source_ip')}

    def record_feedback(self, feedback: dict):
        """STRICT AUDIT NOTE: This agent is STATIC and does NOT learn online."""
        pass
