import asyncio

import numpy as np
import pandas as pd
from .base_agent import BaseAgent
from ..model_loader import ModelLoader
from ..core.temporal_engine import TemporalEngine
from ..core.port_scan_detector import PortScanDetector
from ..core.network_feature_validator import (
    NETWORK_FEATURE_CONTRACT_VERSION,
    NetworkFeatureValidationError,
    validate_network_features,
)

class NetworkAgent(BaseAgent):
    def __init__(self, temporal_engine=None):
        super().__init__("NetworkAgent")
        self.loader = ModelLoader()
        self.temporal_engine = temporal_engine or TemporalEngine()
        self.port_scan_detector = PortScanDetector()
        
    def observe(self, raw_data: dict):
        """Pre-processes NetFlow features. Temporal history is fetched
        asynchronously inside decide() — observe() is synchronous and must
        never store unawaited coroutines."""
        features = raw_data.get('features', {})
        source_ip = features.get('source_ip', 'unknown')

        return {
            "features": features,
            "source_ip": source_ip
        }

    async def decide(self, features_dict: dict) -> dict:
        """Scores validated 78-feature flows with IsolationForest, zero-day IsolationForest, and port-scan rules."""
        from ..config.loader import get_config
        config = get_config()
        
        # Use config-based model names for Network
        network_model_name = config.get('models', 'model_priority.network.primary')
        # Explicit model→scaler mapping: the previous string-replace heuristic
        # resolved to the model artifact itself for non-IsolationForest names,
        # silently breaking the escalation/rollback path.
        _SCALER_MAP = {
            "network_isolation_forest_2026_08_12": "network_scaler_2026_08_12",
            "network_isolation_forest_v2": "network_scaler_v2",
            "network_xgboost_v2": "network_scaler_v2",
            "network_lightgbm_v2": "network_scaler_v2",
            "network_cicids": "network_scaler_v2",
            "network_ctu13": "network_scaler_v2",
            "network_unsw": "network_scaler_v2",
        }
        network_scaler_name = _SCALER_MAP.get(
            network_model_name,
            network_model_name.replace('isolation_forest', 'scaler'),
        )
        
        model = self.loader.get_model(network_model_name)
        scaler = self.loader.get_model(network_scaler_name)
        
        # Zero-Day uses fixed names (unchanged)
        zd_model = self.loader.get_model("zeroday_isolation_forest_v2")
        zd_scaler = self.loader.get_model("zeroday_scaler_v2")
        
        if not model or not scaler:
            self.logger.error("[Fail-Suspicious] Model/Scaler missing for NetworkAgent.")
            return {
                "threat_score": None,
                "zeroday_score": None,
                "confidence": None,
                "status": "FAIL_SUSPICIOUS",
                "explanation_reason": "MODEL_FAILURE_FALLBACK",
                "model_version": network_model_name,
                "feature_contract_version": NETWORK_FEATURE_CONTRACT_VERSION,
            }

        # 1. Strict fail-closed feature validation (never silently zero-fill missing telemetry)
        raw_input_features = features_dict.get('features') if isinstance(features_dict, dict) else None
        expected_cols = (
            list(scaler.feature_names_in_)
            if hasattr(scaler, 'feature_names_in_')
            else []
        )
        if not expected_cols:
            return {
                "status": "invalid_input",
                "prediction": None,
                "risk_score": None,
                "threat_score": None,
                "zeroday_score": None,
                "source_ip": features_dict.get('source_ip', 'unknown') if isinstance(features_dict, dict) else 'unknown',
                "confidence": 0.0,
                "validation_errors": {
                    "error": "network_feature_contract_unavailable",
                    "message": "Production scaler does not expose feature_names_in_ contract.",
                    "feature_contract_version": NETWORK_FEATURE_CONTRACT_VERSION,
                },
                "model_version": network_model_name,
                "feature_contract_version": NETWORK_FEATURE_CONTRACT_VERSION,
            }

        try:
            ordered_feats = validate_network_features(raw_input_features, expected_cols)
        except NetworkFeatureValidationError as exc:
            self.logger.warning(
                "[Fail-Closed] Network feature contract violation: missing=%d unexpected=%d invalid=%d",
                len(exc.missing_features),
                len(exc.unexpected_features),
                len(exc.invalid_values),
            )
            return {
                "status": "invalid_input",
                "prediction": None,
                "risk_score": None,
                "threat_score": None,
                "zeroday_score": None,
                "source_ip": features_dict.get('source_ip', 'unknown') if isinstance(features_dict, dict) else 'unknown',
                "confidence": 0.0,
                "validation_errors": exc.to_dict(),
                "model_version": network_model_name,
                "feature_contract_version": NETWORK_FEATURE_CONTRACT_VERSION,
            }

        feat_df = pd.DataFrame([ordered_feats], columns=expected_cols)

        source_ip = features_dict.get('source_ip') or features_dict.get('features', {}).get('source_ip', 'unknown')

        # Temporal feature sequence (async — fetched here, not in observe()).
        # Raw history is surfaced for downstream consumers; sequence-based
        # scoring (LSTM) remains inactive, so this is data collection only.
        feature_history = await self.temporal_engine.get_sequence(
            source_ip, current_features=ordered_feats
        )

        raw_score = await asyncio.to_thread(
            lambda: float(model.decision_function(scaler.transform(feat_df))[0])
        )
        stat_threat = float(1.0 / (1.0 + np.exp(raw_score * 5)))

        # Zero-Day Evaluation (strict validation against zero-day scaler contract too)
        # None = unavailable; a fabricated 0.0 would masquerade as benign evidence
        # in downstream fusion weighting.
        zeroday_score = None
        if zd_model and zd_scaler:
            zd_expected = (
                list(zd_scaler.feature_names_in_)
                if hasattr(zd_scaler, 'feature_names_in_')
                else expected_cols
            )
            try:
                zd_feats = validate_network_features(raw_input_features, zd_expected)
            except NetworkFeatureValidationError as exc:
                self.logger.warning(
                    "[Fail-Closed] Zero-day network feature contract violation: %s", exc.message
                )
                return {
                    "status": "invalid_input",
                    "prediction": None,
                    "risk_score": None,
                    "threat_score": None,
                    "zeroday_score": None,
                    "source_ip": features_dict.get('source_ip', 'unknown'),
                    "confidence": 0.0,
                    "validation_errors": exc.to_dict(),
                    "model_version": network_model_name,
                    "feature_contract_version": NETWORK_FEATURE_CONTRACT_VERSION,
                }
            zd_df = pd.DataFrame([zd_feats], columns=zd_expected)
            zd_raw = await asyncio.to_thread(
                lambda: float(zd_model.decision_function(zd_scaler.transform(zd_df))[0])
            )
            zeroday_score = float(1.0 / (1.0 + np.exp(zd_raw * 5)))

        # 2. Sequential/Temporal Analysis (LSTM)
        # If history exists, we could run the LSTM here...
        threat_score = stat_threat
        confidence = abs(stat_threat - 0.5) * 2
        
        # 3. Behavioral Port Scan Detection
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
            "port_scan_score": port_scan_score,
            "feature_history": feature_history,
            "temporal_sequence_status": "COLLECTED"
        }

    def act(self, decision: dict) -> dict:
        """Autonomous Response: Firewall rule updates and IP blocking."""
        if decision.get("status") == "invalid_input" or decision.get("threat_score") is None:
            return {"action": "NO_ACTION_INVALID_INPUT", "target": decision.get("source_ip")}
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
