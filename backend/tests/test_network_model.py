"""
Network Model Tests - Phase 3E.1 Repair Validation

Tests for Network ML pipeline to prevent data leakage and ensure
canonical feature contract compliance.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
import pandas as pd
import numpy as np
import asyncio
from app.config.loader import get_config


class TestNetworkFeatureContract:
    """Test Network feature contract compliance."""
    
    @pytest.fixture
    def network_scaler(self):
        """Load the current Network scaler."""
        config = get_config()
        model_name = config.get('models', 'model_priority.network.primary')
        scaler_name = model_name.replace('isolation_forest', 'scaler')
        
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        scaler_path = os.path.join(project_root, 'artifacts', 'scalers', f'{scaler_name}.pkl')
        
        return joblib.load(scaler_path)
    
    @pytest.fixture
    def network_model(self):
        """Load the current Network model."""
        config = get_config()
        model_name = config.get('models', 'model_priority.network.primary')
        
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        model_path = os.path.join(project_root, 'artifacts', 'network', f'{model_name}.pkl')
        
        return joblib.load(model_path)
    
    def test_no_target_in_scaler(self, network_scaler):
        """CRITICAL: Scaler must not contain 'target' column."""
        assert hasattr(network_scaler, 'feature_names_in_'), "Scaler must have feature_names_in_"
        assert "target" not in network_scaler.feature_names_in_, "CRITICAL: 'target' found in scaler features - DATA LEAKAGE"
    
    def test_no_label_in_scaler(self, network_scaler):
        """CRITICAL: Scaler must not contain 'label' column."""
        assert "label" not in network_scaler.feature_names_in_, "CRITICAL: 'label' found in scaler features - DATA LEAKAGE"
    
    def test_canonical_feature_count(self, network_scaler):
        """Scaler must have exactly 78 canonical features."""
        EXPECTED_FEATURE_COUNT = 78
        assert len(network_scaler.feature_names_in_) == EXPECTED_FEATURE_COUNT, \
            f"Expected {EXPECTED_FEATURE_COUNT} features, got {len(network_scaler.feature_names_in_)}"
    
    def test_no_identifiers_in_scaler(self, network_scaler):
        """Scaler must not contain identifier columns."""
        forbidden = ['source_ip', 'destination_ip', 'dest_ip', 'timestamp']
        for col in forbidden:
            assert col not in network_scaler.feature_names_in_, f"CRITICAL: '{col}' found in scaler features"
    
    def test_model_scaler_compatibility(self, network_model, network_scaler):
        """Model and scaler must have compatible feature counts."""
        # Isolation Forest doesn't store feature names, but we can test inference
        sample_features = {feat: np.random.rand() for feat in network_scaler.feature_names_in_}
        sample_df = pd.DataFrame([sample_features])
        
        scaled = network_scaler.transform(sample_df)
        assert scaled.shape == (1, 78), "Scaled features must be (1, 78)"
        
        # Should not raise error
        score = network_model.decision_function(scaled)
        assert score is not None, "Model inference should succeed"


class TestZeroDaySeparation:
    """Test Zero-Day model separation from Network model."""
    
    @pytest.fixture
    def network_scaler(self):
        """Load Network scaler."""
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config = get_config()
        model_name = config.get('models', 'model_priority.network.primary')
        scaler_name = model_name.replace('isolation_forest', 'scaler')
        scaler_path = os.path.join(project_root, 'artifacts', 'scalers', f'{scaler_name}.pkl')
        return joblib.load(scaler_path)
    
    @pytest.fixture
    def zeroday_scaler(self):
        """Load Zero-Day scaler."""
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        scaler_path = os.path.join(project_root, 'artifacts', 'scalers', 'zeroday_scaler_v2.pkl')
        return joblib.load(scaler_path)
    
    def test_scalers_are_separate_instances(self, network_scaler, zeroday_scaler):
        """Network and Zero-Day scalers must be separate instances."""
        assert network_scaler is not zeroday_scaler, "Scalers must be separate instances"
    
    def test_both_scalers_have_canonical_features(self, network_scaler, zeroday_scaler):
        """Both scalers should have 78 canonical features."""
        assert len(network_scaler.feature_names_in_) == 78
        assert len(zeroday_scaler.feature_names_in_) == 78
    
    def test_zeroday_scaler_no_leakage(self, zeroday_scaler):
        """Zero-Day scaler must also be leakage-free."""
        assert "target" not in zeroday_scaler.feature_names_in_, "Zero-Day scaler must not have 'target'"
        assert "label" not in zeroday_scaler.feature_names_in_, "Zero-Day scaler must not have 'label'"


class TestNetworkAgentRuntime:
    """Test NetworkAgent runtime behavior."""
    
    @pytest.fixture
    def network_agent(self):
        """Initialize NetworkAgent."""
        from app.agents.network_agent import NetworkAgent
        return NetworkAgent()
    
    def test_agent_uses_correct_model(self, network_agent):
        """Agent should use the model specified in config."""
        config = get_config()
        expected_model = config.get('models', 'model_priority.network.primary')
        actual_model = network_agent.loader.get_model(expected_model)
        assert actual_model is not None, f"Agent should load {expected_model}"
    
    def test_agent_uses_correct_scaler(self, network_agent):
        """Agent should use the scaler matching the model."""
        config = get_config()
        expected_model = config.get('models', 'model_priority.network.primary')
        expected_scaler = expected_model.replace('isolation_forest', 'scaler')
        actual_scaler = network_agent.loader.get_model(expected_scaler)
        assert actual_scaler is not None, f"Agent should load {expected_scaler}"
    
    @pytest.mark.asyncio
    async def test_agent_fallback_on_missing_model(self, network_agent):
        """Agent should return FAIL_SUSPICIOUS when model/scaler missing."""
        # Temporarily break the loader
        original_get_model = network_agent.loader.get_model
        network_agent.loader.get_model = lambda x: None
        
        features_dict = {
            'features': {f'feature_{i}': 0.5 for i in range(78)},
            'source_ip': '192.168.1.1'
        }
        
        result = await network_agent.decide(features_dict)
        assert result['status'] == 'FAIL_SUSPICIOUS', "Agent should fail safely"
        assert result['threat_score'] is None, "Fallback must not fabricate numeric score"
        assert result['zeroday_score'] is None, "Fallback must not fabricate zeroday score"
        
        # Restore
        network_agent.loader.get_model = original_get_model


class TestLeakagePrevention:
    """Tests to prevent the Phase 3E data leakage issue from returning."""
    
    def test_training_script_excludes_target(self):
        """Training script must explicitly drop 'target' column."""
        # Read the training script and check canonical features
        script_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'training', 'network', 'train_network_v2.py'
        )
        
        with open(script_path, 'r') as f:
            script_content = f.read()
        
        # Check that canonical features don't include target
        assert 'NETWORK_CANONICAL_FEATURES' in script_content, \
            "Training script must define canonical features"
        assert "'target'" not in script_content.split('NETWORK_CANONICAL_FEATURES')[1].split('EXPECTED_FEATURE_COUNT')[0], \
            "Canonical features must not include 'target'"
        assert "'label'" not in script_content.split('NETWORK_CANONICAL_FEATURES')[1].split('EXPECTED_FEATURE_COUNT')[0], \
            "Canonical features must not include 'label'"
    
    def test_training_script_has_assertions(self):
        """Training script must have leakage prevention assertions."""
        script_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'training', 'network', 'train_network_v2.py'
        )
        
        with open(script_path, 'r') as f:
            script_content = f.read()
        
        assert 'assert "target" not in df.columns' in script_content, \
            "Training script must assert no 'target' in features"
        assert 'assert "label" not in df.columns' in script_content, \
            "Training script must assert no 'label' in features"
        assert 'assert "target" not in scaler.feature_names_in_' in script_content, \
            "Training script must assert no 'target' in scaler"
        assert 'assert "label" not in scaler.feature_names_in_' in script_content, \
            "Training script must assert no 'label' in scaler"


class TestThresholdValidation:
    """Test that Network threshold has validation evidence."""
    
    def test_threshold_in_config(self):
        """Network threshold must be in config."""
        config = get_config()
        threshold = config.get('thresholds', 'model_thresholds.network.anomaly')
        assert threshold is not None, "Network threshold must be defined"
        assert isinstance(threshold, (int, float)), "Threshold must be numeric"
        assert 0 <= threshold <= 1, "Threshold must be between 0 and 1"
    
    def test_threshold_not_default_065(self):
        """Threshold should not be the unvalidated default 0.65."""
        config = get_config()
        threshold = config.get('thresholds', 'model_thresholds.network.anomaly')
        assert threshold != 0.65, "Threshold should be validated, not default 0.65"


class TestPortScanDetectorRegression:
    """Test that PortScanDetector remains unaffected."""
    
    @pytest.fixture
    def port_scan_detector(self):
        """Initialize PortScanDetector."""
        from app.core.port_scan_detector import PortScanDetector
        return PortScanDetector()
    
    def test_port_scan_detector_initializes(self, port_scan_detector):
        """PortScanDetector should initialize without errors."""
        assert port_scan_detector is not None
        assert port_scan_detector.vertical_threshold > 0
        assert port_scan_detector.horizontal_threshold > 0
    
    def test_port_scan_detector_has_config(self, port_scan_detector):
        """PortScanDetector should load from config."""
        config = get_config()
        expected_vertical = config.get('thresholds', 'network.port_scan.vertical_unique_port_threshold')
        expected_horizontal = config.get('thresholds', 'network.port_scan.horizontal_unique_host_threshold')
        
        assert port_scan_detector.vertical_threshold == expected_vertical
        assert port_scan_detector.horizontal_threshold == expected_horizontal


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
