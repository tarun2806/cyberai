import os
import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_recall_fscore_support, roc_auc_score, confusion_matrix
import sys

# Canonical Network feature contract (78 features, no identifiers or labels)
NETWORK_CANONICAL_FEATURES = [
    'destination_port', 'flow_duration', 'total_fwd_packets', 'total_backward_packets',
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
    'fwd_avg_bytes/bulk', 'fwd_avg_packets/bulk', 'fwd_avg_bulk_rate',
    'bwd_avg_bytes/bulk', 'bwd_avg_packets/bulk', 'bwd_avg_bulk_rate',
    'subflow_fwd_packets', 'subflow_fwd_bytes', 'subflow_bwd_packets', 'subflow_bwd_bytes',
    'init_win_bytes_forward', 'init_win_bytes_backward', 'act_data_pkt_fwd',
    'min_seg_size_forward', 'active_mean', 'active_std', 'active_max', 'active_min',
    'idle_mean', 'idle_std', 'idle_max', 'idle_min'
]

EXPECTED_FEATURE_COUNT = len(NETWORK_CANONICAL_FEATURES)  # 78

def validate_dataset(df):
    """Validate the CICIDS dataset before training."""
    print("[*] Validating dataset...")
    
    # Check for required columns
    missing_features = set(NETWORK_CANONICAL_FEATURES) - set(df.columns)
    if missing_features:
        print(f"[FAIL] Missing required features: {missing_features}")
        sys.exit(1)
    
    # Check for forbidden columns (identifiers and labels)
    forbidden = ['source_ip', 'destination_ip', 'dest_ip', 'timestamp', 'label', 'target']
    found_forbidden = [col for col in forbidden if col in df.columns]
    if found_forbidden:
        print(f"[FAIL] Found forbidden columns: {found_forbidden}")
        sys.exit(1)
    
    # Check for missing values
    missing_values = df[NETWORK_CANONICAL_FEATURES].isnull().sum()
    if missing_values.sum() > 0:
        print(f"[FAIL] Missing values found:\n{missing_values[missing_values > 0]}")
        sys.exit(1)
    
    # Check for infinite values
    for col in NETWORK_CANONICAL_FEATURES:
        if np.isinf(df[col]).any():
            print(f"[FAIL] Infinite values found in column: {col}")
            sys.exit(1)
    
    # Check for duplicates
    duplicates = df.duplicated().sum()
    if duplicates > 0:
        print(f"[WARN] Found {duplicates} duplicate rows, removing...")
        df = df.drop_duplicates()
    
    print(f"[+] Dataset validation passed: {len(df)} rows, {len(df.columns)} features")
    return df

def train_network_v2():
    # Paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(script_dir)))
    
    input_file = os.path.join(project_root, "data", "network", "cicids_normal_only_1M.csv")
    labeled_file = os.path.join(project_root, "data", "network", "cicids_cleaned_1M.csv")
    artifacts_dir = os.path.join(project_root, "artifacts", "network")
    scalers_dir = os.path.join(project_root, "artifacts", "scalers")
    
    os.makedirs(artifacts_dir, exist_ok=True)
    os.makedirs(scalers_dir, exist_ok=True)

    print(f"[*] Starting Network Anomaly V2 Training (Leakage-Safe)")
    
    # CRITICAL: Fail explicitly if dataset not found (no dummy data fallback)
    if not os.path.exists(input_file):
        print(f"[FAIL] Normal dataset not found at {input_file}")
        print("[FAIL] Training requires the normal traffic dataset. Cannot proceed.")
        sys.exit(1)
    
    # Load and validate dataset
    print("[-] Loading normal traffic data...")
    df = pd.read_csv(input_file)
    
    # CRITICAL: Drop forbidden columns BEFORE validation
    columns_to_drop = ['label', 'timestamp', 'source_ip', 'dest_ip', 'destination_ip', 'target']
    df = df.drop(columns=[col for col in columns_to_drop if col in df.columns], errors='ignore')
    
    # Validate dataset
    df = validate_dataset(df)
    
    # CRITICAL: Enforce canonical feature ordering
    df = df[NETWORK_CANONICAL_FEATURES]
    
    # CRITICAL: Assert no target/label leakage
    assert "target" not in df.columns, "CRITICAL: 'target' column still present in features"
    assert "label" not in df.columns, "CRITICAL: 'label' column still present in features"
    assert len(df.columns) == EXPECTED_FEATURE_COUNT, f"CRITICAL: Expected {EXPECTED_FEATURE_COUNT} features, got {len(df.columns)}"
    
    print(f"[+] Feature contract validated: {len(df.columns)} features")
    
    # Train/Validation/Test Split (80/10/10)
    # For unsupervised training, we split the normal data
    # For evaluation, we use the labeled dataset separately
    X_train, X_temp = train_test_split(df, test_size=0.20, random_state=42)
    X_val, X_test = train_test_split(X_temp, test_size=0.50, random_state=42)
    
    print(f"[+] Data split: Train={len(X_train)}, Val={len(X_val)}, Test={len(X_test)}")
    
    # CRITICAL: Fit scaler ONLY on training data
    print("[-] Fitting scaler on training data only...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    
    # CRITICAL: Assert scaler feature names match canonical contract
    assert hasattr(scaler, 'feature_names_in_'), "CRITICAL: Scaler does not have feature_names_in_"
    assert len(scaler.feature_names_in_) == EXPECTED_FEATURE_COUNT, f"CRITICAL: Scaler has {len(scaler.feature_names_in_)} features, expected {EXPECTED_FEATURE_COUNT}"
    assert "target" not in scaler.feature_names_in_, "CRITICAL: 'target' in scaler feature names"
    assert "label" not in scaler.feature_names_in_, "CRITICAL: 'label' in scaler feature names"
    
    print(f"[+] Scaler validated: {len(scaler.feature_names_in_)} features, no leakage")
    
    # Transform validation and test sets
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)
    
    # 1. PRIMARY: Isolation Forest (trained on normal data only)
    print("[-] Training Isolation Forest on training data only...")
    iso_forest = IsolationForest(n_estimators=100, contamination=0.01, random_state=42, n_jobs=-1)
    iso_forest.fit(X_train_scaled)
    
    print(f"[+] Isolation Forest trained: {len(X_train)} samples")
    
    # 2. EVALUATION using labeled dataset
    print("\n[*] Evaluating on labeled dataset...")
    if not os.path.exists(labeled_file):
        print("[WARN] Labeled dataset not found. Skipping evaluation.")
        evaluation_results = None
    else:
        # Load labeled dataset
        df_labeled = pd.read_csv(labeled_file, nrows=100000)  # Sample 100k for evaluation
        
        # Check for target/label column BEFORE dropping
        label_col = None
        if 'target' in df_labeled.columns:
            label_col = 'target'
        elif 'label' in df_labeled.columns:
            label_col = 'label'
        
        if label_col is None:
            print("[WARN] No label column found in labeled dataset. Skipping evaluation.")
            evaluation_results = None
        else:
            # Extract labels
            y_true = df_labeled[label_col].values
            
            # Drop forbidden columns EXCEPT the label column
            columns_to_drop_excluding_label = [col for col in columns_to_drop if col != label_col]
            df_labeled = df_labeled.drop(columns=[col for col in columns_to_drop_excluding_label if col in df_labeled.columns], errors='ignore')
            
            # Now drop the label column from features
            df_features = df_labeled.drop(columns=[label_col], errors='ignore')
            
            # Ensure canonical features
            df_features = df_features[NETWORK_CANONICAL_FEATURES]
            
            # Scale features
            X_labeled_scaled = scaler.transform(df_features)
            
            # Get anomaly scores
            anomaly_scores = iso_forest.decision_function(X_labeled_scaled)
            
            # Convert to threat scores (higher = more anomalous)
            # Isolation Forest: negative = anomaly, positive = normal
            threat_scores = 1.0 / (1.0 + np.exp(anomaly_scores * 5))
            
            # Binary classification based on threshold
            # For evaluation, we'll test multiple thresholds
            print("\n[*] Testing candidate thresholds on validation set...")
            
            # Use first 20% of labeled data as validation for threshold selection
            X_val_labeled, X_test_labeled, y_val, y_test = train_test_split(
                threat_scores, y_true, test_size=0.80, random_state=42
            )
            
            # Test thresholds from 0.3 to 0.9
            best_threshold = 0.5
            best_f1 = 0.0
            
            for threshold in np.arange(0.3, 0.91, 0.05):
                y_pred = (X_val_labeled >= threshold).astype(int)
                precision, recall, f1, _ = precision_recall_fscore_support(y_val, y_pred, average='binary', zero_division=0)
                
                if f1 > best_f1:
                    best_f1 = f1
                    best_threshold = threshold
                
                print(f"  Threshold {threshold:.2f}: Precision={precision:.3f}, Recall={recall:.3f}, F1={f1:.3f}")
            
            print(f"\n[+] Selected threshold: {best_threshold:.2f} (max F1: {best_f1:.3f})")
            
            # Final evaluation on test set
            y_pred_test = (X_test_labeled >= best_threshold).astype(int)
            precision, recall, f1, _ = precision_recall_fscore_support(y_test, y_pred_test, average='binary', zero_division=0)
            
            # Calculate ROC-AUC
            try:
                roc_auc = roc_auc_score(y_test, X_test_labeled)
            except:
                roc_auc = 0.0
            
            # Confusion matrix
            cm = confusion_matrix(y_test, y_pred_test)
            tn, fp, fn, tp = cm.ravel()
            
            fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
            fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
            
            evaluation_results = {
                'threshold': best_threshold,
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'roc_auc': roc_auc,
                'false_positive_rate': fpr,
                'false_negative_rate': fnr,
                'confusion_matrix': cm.tolist(),
                'test_samples': len(y_test)
            }
            
            print("\n[*] Final Evaluation Results:")
            print(f"  Threshold: {best_threshold:.2f}")
            print(f"  Precision: {precision:.4f}")
            print(f"  Recall: {recall:.4f}")
            print(f"  F1 Score: {f1:.4f}")
            print(f"  ROC-AUC: {roc_auc:.4f}")
            print(f"  False Positive Rate: {fpr:.4f}")
            print(f"  False Negative Rate: {fnr:.4f}")
            print(f"  Test Samples: {len(y_test)}")
    
    # 3. SAVE NEW ARTIFACTS (with date stamp to avoid overwriting)
    from datetime import datetime
    date_str = datetime.now().strftime("%Y_%m_%d")
    
    model_filename = f"network_isolation_forest_{date_str}.pkl"
    scaler_filename = f"network_scaler_{date_str}.pkl"
    
    model_path = os.path.join(artifacts_dir, model_filename)
    scaler_path = os.path.join(scalers_dir, scaler_filename)
    
    print(f"\n[*] Saving repaired artifacts...")
    joblib.dump(iso_forest, model_path)
    joblib.dump(scaler, scaler_path)
    
    print(f"[+] Model saved: {model_path}")
    print(f"[+] Scaler saved: {scaler_path}")
    
    # 4. VALIDATE NEW ARTIFACTS
    print("\n[*] Validating new artifacts...")
    
    # Load and check model
    test_model = joblib.load(model_path)
    print(f"[+] Model loaded: {type(test_model)}")
    print(f"[+] Model contamination: {test_model.contamination}")
    print(f"[+] Model n_estimators: {test_model.n_estimators}")
    
    # Load and check scaler
    test_scaler = joblib.load(scaler_path)
    print(f"[+] Scaler loaded: {type(test_scaler)}")
    print(f"[+] Scaler feature count: {len(test_scaler.feature_names_in_)}")
    assert "target" not in test_scaler.feature_names_in_, "CRITICAL: 'target' in new scaler"
    assert "label" not in test_scaler.feature_names_in_, "CRITICAL: 'label' in new scaler"
    assert len(test_scaler.feature_names_in_) == EXPECTED_FEATURE_COUNT, f"CRITICAL: Expected {EXPECTED_FEATURE_COUNT} features"
    print(f"[+] Scaler validated: no leakage, {EXPECTED_FEATURE_COUNT} features")
    
    # 5. SAVE EVALUATION RESULTS
    if evaluation_results:
        import json
        eval_path = os.path.join(artifacts_dir, f"network_evaluation_{date_str}.json")
        with open(eval_path, 'w') as f:
            json.dump(evaluation_results, f, indent=2)
        print(f"[+] Evaluation results saved: {eval_path}")
    
    print(f"\n[SUCCESS] Network V2 training complete with repaired artifacts.")
    print(f"[+] New model: {model_filename}")
    print(f"[+] New scaler: {scaler_filename}")
    if evaluation_results:
        print(f"[+] Selected threshold: {evaluation_results['threshold']:.2f} (F1: {evaluation_results['f1']:.4f})")
    
    print("\n[*] NEXT STEPS:")
    print("1. Update models.yaml to point to new artifacts")
    print("2. Update thresholds.yaml with validated threshold")
    print("3. Run regression tests")
    print("4. Verify Zero-Day separation")
    print("5. Verify PortScanDetector integration")

if __name__ == "__main__":
    train_network_v2()
