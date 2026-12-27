# Phase 3E.1: Network ML Pipeline Baseline

**Date:** 2026-08-12  
**Purpose:** Read-only baseline inspection before Network ML pipeline repair

---

## Current State

### Training Script
**File:** `backend/training/network/train_network_v2.py`

- **Dataset:** `data/network/cicids_normal_only_1M.csv`
- **Sampling:** 50k rows for speed (line 38)
- **Preprocessing:** Drops `label`, `timestamp`, `source_ip`, `dest_ip` (line 39)
- **Dummy Data Fallback:** YES (lines 32-34) - creates random data if dataset not found
- **Scaler Fitting:** StandardScaler fit on X_normal (line 43)
- **Model:** IsolationForest (n_estimators=100, contamination=0.01, random_state=42)
- **Artifacts Saved:**
  - `network_isolation_forest_v2.pkl`
  - `network_scaler_v2.pkl`
  - `network_lstm_v2.h5` (if TensorFlow available)
  - `network_autoencoder_v2.h5` (if TensorFlow available)

### Current Scaler
**File:** `artifacts/scalers/network_scaler_v2.pkl`

- **Type:** StandardScaler
- **Feature Count:** 79
- **Feature Names:** Includes 'target' column (DATA LEAKAGE)
- **Features:** 
  ```
  ['destination_port', 'flow_duration', 'total_fwd_packets', 'total_backward_packets', 
   'total_length_of_fwd_packets', 'total_length_of_bwd_packets', 'fwd_packet_length_max', 
   'fwd_packet_length_min', 'fwd_packet_length_mean', 'fwd_packet_length_std', 
   'bwd_packet_length_max', 'bwd_packet_length_min', 'bwd_packet_length_mean', 
   'bwd_packet_length_std', 'flow_bytes/s', 'flow_packets/s', 'flow_iat_mean', 
   'flow_iat_std', 'flow_iat_max', 'flow_iat_min', 'fwd_iat_total', 'fwd_iat_mean', 
   'fwd_iat_std', 'fwd_iat_max', 'fwd_iat_min', 'bwd_iat_total', 'bwd_iat_mean', 
   'bwd_iat_std', 'bwd_iat_max', 'bwd_iat_min', 'fwd_psh_flags', 'bwd_psh_flags', 
   'fwd_urg_flags', 'bwd_urg_flags', 'fwd_header_length', 'bwd_header_length', 
   'fwd_packets/s', 'bwd_packets/s', 'min_packet_length', 'max_packet_length', 
   'packet_length_mean', 'packet_length_std', 'packet_length_variance', 'fin_flag_count', 
   'syn_flag_count', 'rst_flag_count', 'psh_flag_count', 'ack_flag_count', 'urg_flag_count', 
   'cwe_flag_count', 'ece_flag_count', 'down/up_ratio', 'average_packet_size', 
   'avg_fwd_segment_size', 'avg_bwd_segment_size', 'fwd_header_length.1', 
   'fwd_avg_bytes/bulk', 'fwd_avg_packets/bulk', 'fwd_avg_bulk_rate', 'bwd_avg_bytes/bulk', 
   'bwd_avg_packets/bulk', 'bwd_avg_bulk_rate', 'subflow_fwd_packets', 'subflow_fwd_bytes', 
   'subflow_bwd_packets', 'subflow_bwd_bytes', 'init_win_bytes_forward', 
   'init_win_bytes_backward', 'act_data_pkt_fwd', 'min_seg_size_forward', 'active_mean', 
   'active_std', 'active_max', 'active_min', 'idle_mean', 'idle_std', 'idle_max', 
   'idle_min', 'target']
  ```

### Current Model
**File:** `artifacts/network/network_isolation_forest_v2.pkl`

- **Type:** IsolationForest
- **Contamination:** 0.01
- **N Estimators:** 100
- **Feature Names:** Not stored in model

### Runtime Agent
**File:** `backend/app/agents/network_agent.py`

- **Model Used:** `network_isolation_forest_v2`
- **Scaler Used:** `network_scaler_v2`
- **Feature Ordering:** Enforces scaler.feature_names_in_ order (lines 48-50)
- **Fallback:** FAIL_SUSPICIOUS if model/scaler missing (lines 37-45)
- **Zero-Day Integration:** Uses `zeroday_isolation_forest_v2` and `zeroday_scaler_v2` (lines 34-64)
- **PortScanDetector:** Integrated (line 74)

### Current Threshold
**File:** `backend/app/config/thresholds.yaml`

- **Network Anomaly Threshold:** 0.65 (line 30)
- **Validation Evidence:** None
- **Selection Method:** Default/arbitrary

### Dataset
**File:** `data/network/cicids_normal_only_1M.csv`

- **Total Rows:** 1,000,001 (including header)
- **Columns:** 79 (including 'target')
- **Purpose:** Normal traffic only for unsupervised training
- **Labeled Dataset Available:** `cicids_cleaned_1M.csv` (1M rows with labels)

### Configuration
**File:** `backend/app/config/models.yaml`

- **Network Primary:** `network_isolation_forest_v2` (line 19)
- **Network Secondary:** `network_xgboost_v2` (line 20)
- **Network Fallback:** `network_lightgbm_v2`, `network_cicids` (line 21)

### Zero-Day Baseline
**File:** `backend/training/zeroday/zeroday_ensemble_v2.py`

- **Scaler:** `zeroday_scaler_v2.pkl` (78 features, NO target)
- **Model:** `zeroday_isolation_forest_v2.pkl`
- **Status:** Correctly drops target column

### PortScanDetector
**File:** `backend/app/core/port_scan_detector.py`

- **Status:** Independent behavioral detector
- **Integration:** Called from NetworkAgent
- **State:** Redis-backed sliding window
- **Status:** Unaffected by ML pipeline

---

## Exact Leakage Evidence

**CRITICAL DATA LEAKAGE CONFIRMED:**

1. **Dataset:** `cicids_normal_only_1M.csv` contains 'target' column (79th column)
2. **Training Script:** Drops `label`, `timestamp`, `source_ip`, `dest_ip` but NOT `target` (line 39)
3. **Scaler:** Fitted on 79 features including 'target'
4. **Scaler Feature Names:** Explicitly includes 'target' as last feature
5. **Model:** Trained on 79 features (including target)
6. **Runtime:** NetworkAgent uses scaler with 79 features

**Root Cause:** Training script line 39 drops `label` but not `target`. The dataset uses `target` as the label column name.

---

## Current Tests

**Search Results:** No dedicated Network model tests found in `tests/` directory.

**Existing Tests:**
- `test_malware_agent.py` - Malware-specific
- `test_auth_agent.py` - Authentication-specific
- `test_model_evaluation.py` - General model evaluation

**Missing Tests:**
- Network feature contract validation
- Network scaler leakage prevention
- Network model/scaler compatibility
- Zero-Day separation verification
- PortScanDetector regression

---

## Summary

| Component | Current State | Issue |
|-----------|---------------|-------|
| Training Script | Has dummy fallback | P0 |
| Scaler | 79 features with 'target' | P0 - DATA LEAKAGE |
| Model | IsolationForest, no feature names | P0 |
| Runtime | Uses leaked scaler | P0 |
| Threshold | 0.65, no evidence | P1 |
| Tests | Missing | P2 |

**Status:** BASELINE DOCUMENTED - Ready for repair
