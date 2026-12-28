# CyberAI — Phase 4.1.2 Cross-Layer Propagation Verification

- `MalwareAgent` (`invalid_input`, `threat_score=None`) and `PhishingAgent` (`invalid_input`, `url_threat=None`, `email_threat=None`) now match `NetworkAgent`'s Phase 3.5 fail-closed contract.
- `SOCAgent`, `RiskEngine`, `ConfidenceAgent`, `CorrelationAgent`, and `InferenceEngine` safely exclude `None` signals without crashing or inflating confidence, and cannot authorize automated actions from invalid/missing evidence.
- All Phase 3.5 regression tests (`test_network_feature_validation.py`, `test_phase352_fail_closed_propagation.py`, `test_phase354_remediation.py`) continue to pass unchanged.
