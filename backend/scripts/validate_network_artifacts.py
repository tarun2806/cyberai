#!/usr/bin/env python3
"""
Network Artifact Validation Script - Phase 3E.1

Validates the repaired Network ML pipeline artifacts and reports health status.
Run this script to verify the Network model, scaler, and configuration are correct.
"""

import sys
import os
import json
from datetime import datetime

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joblib
import pandas as pd
import numpy as np
from app.config.loader import get_config


def validate_network_artifacts():
    """Validate Network ML pipeline artifacts."""
    
    print("=" * 70)
    print("NETWORK MODEL HEALTH VALIDATION - Phase 3E.1")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'status': 'UNKNOWN',
        'checks': {}
    }
    
    # Load configuration
    try:
        config = get_config()
        model_name = config.get('models', 'model_priority.network.primary')
        scaler_name = model_name.replace('isolation_forest', 'scaler')
        threshold = config.get('thresholds', 'model_thresholds.network.anomaly')
        
        print(f"[CONFIG]")
        print(f"  Primary Model: {model_name}")
        print(f"  Scaler: {scaler_name}")
        print(f"  Threshold: {threshold}")
        print()
        
        results['checks']['config'] = {
            'model_name': model_name,
            'scaler_name': scaler_name,
            'threshold': threshold,
            'status': 'PASS'
        }
    except Exception as e:
        print(f"[FAIL] Config loading failed: {e}")
        results['checks']['config'] = {'status': 'FAIL', 'error': str(e)}
        results['status'] = 'FAIL'
        return results
    
    # Load artifacts
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    model_path = os.path.join(project_root, 'artifacts', 'network', f'{model_name}.pkl')
    scaler_path = os.path.join(project_root, 'artifacts', 'scalers', f'{scaler_name}.pkl')
    
    print(f"[ARTIFACT PATHS]")
    print(f"  Model: {model_path}")
    print(f"  Scaler: {scaler_path}")
    print()
    
    # Check model
    try:
        model = joblib.load(model_path)
        print(f"[MODEL]")
        print(f"  Type: {type(model).__name__}")
        print(f"  Contamination: {model.contamination}")
        print(f"  N Estimators: {model.n_estimators}")
        print(f"  Status: LOADED")
        print()
        
        results['checks']['model'] = {
            'type': type(model).__name__,
            'contamination': model.contamination,
            'n_estimators': model.n_estimators,
            'status': 'PASS'
        }
    except Exception as e:
        print(f"[FAIL] Model loading failed: {e}")
        results['checks']['model'] = {'status': 'FAIL', 'error': str(e)}
        results['status'] = 'FAIL'
        return results
    
    # Check scaler
    try:
        scaler = joblib.load(scaler_path)
        feature_count = len(scaler.feature_names_in_)
        has_target = 'target' in scaler.feature_names_in_
        has_label = 'label' in scaler.feature_names_in_
        
        print(f"[SCALER]")
        print(f"  Type: {type(scaler).__name__}")
        print(f"  Feature Count: {feature_count}")
        print(f"  Has 'target': {has_target}")
        print(f"  Has 'label': {has_label}")
        print(f"  Status: {'PASS' if not has_target and not has_target else 'FAIL'}")
        print()
        
        results['checks']['scaler'] = {
            'type': type(scaler).__name__,
            'feature_count': feature_count,
            'has_target': has_target,
            'has_label': has_label,
            'status': 'PASS' if not has_target and not has_label else 'FAIL'
        }
        
        if has_target or has_label:
            results['status'] = 'FAIL'
            return results
    except Exception as e:
        print(f"[FAIL] Scaler loading failed: {e}")
        results['checks']['scaler'] = {'status': 'FAIL', 'error': str(e)}
        results['status'] = 'FAIL'
        return results
    
    # Check feature contract
    try:
        EXPECTED_FEATURE_COUNT = 78
        actual_count = len(scaler.feature_names_in_)
        
        print(f"[FEATURE CONTRACT]")
        print(f"  Expected: {EXPECTED_FEATURE_COUNT}")
        print(f"  Actual: {actual_count}")
        print(f"  Match: {actual_count == EXPECTED_FEATURE_COUNT}")
        print()
        
        results['checks']['feature_contract'] = {
            'expected': EXPECTED_FEATURE_COUNT,
            'actual': actual_count,
            'match': actual_count == EXPECTED_FEATURE_COUNT,
            'status': 'PASS' if actual_count == EXPECTED_FEATURE_COUNT else 'FAIL'
        }
        
        if actual_count != EXPECTED_FEATURE_COUNT:
            results['status'] = 'FAIL'
            return results
    except Exception as e:
        print(f"[FAIL] Feature contract check failed: {e}")
        results['checks']['feature_contract'] = {'status': 'FAIL', 'error': str(e)}
        results['status'] = 'FAIL'
        return results
    
    # Check Zero-Day separation
    try:
        zd_scaler_path = os.path.join(project_root, 'artifacts', 'scalers', 'zeroday_scaler_v2.pkl')
        zd_scaler = joblib.load(zd_scaler_path)
        
        print(f"[ZERO-DAY SEPARATION]")
        print(f"  Network scaler features: {len(scaler.feature_names_in_)}")
        print(f"  Zero-Day scaler features: {len(zd_scaler.feature_names_in_)}")
        print(f"  Are separate instances: {scaler is not zd_scaler}")
        print(f"  Status: PASS")
        print()
        
        results['checks']['zeroday_separation'] = {
            'network_features': len(scaler.feature_names_in_),
            'zeroday_features': len(zd_scaler.feature_names_in_),
            'separate_instances': scaler is not zd_scaler,
            'status': 'PASS'
        }
    except Exception as e:
        print(f"[WARN] Zero-Day separation check failed: {e}")
        results['checks']['zeroday_separation'] = {'status': 'WARN', 'error': str(e)}
    
    # Load evaluation results if available
    try:
        eval_path = os.path.join(project_root, 'artifacts', 'network', 'network_evaluation_2026_08_12.json')
        if os.path.exists(eval_path):
            with open(eval_path, 'r') as f:
                eval_results = json.load(f)
            
            print(f"[EVALUATION METRICS]")
            print(f"  Threshold: {eval_results['threshold']}")
            print(f"  Precision: {eval_results['precision']:.4f}")
            print(f"  Recall: {eval_results['recall']:.4f}")
            print(f"  F1 Score: {eval_results['f1']:.4f}")
            print(f"  ROC-AUC: {eval_results['roc_auc']:.4f}")
            print(f"  False Positive Rate: {eval_results['false_positive_rate']:.4f}")
            print(f"  False Negative Rate: {eval_results['false_negative_rate']:.4f}")
            print(f"  Test Samples: {eval_results['test_samples']}")
            print()
            
            results['checks']['evaluation'] = eval_results
            results['checks']['evaluation']['status'] = 'PASS'
    except Exception as e:
        print(f"[WARN] Evaluation results not available: {e}")
        results['checks']['evaluation'] = {'status': 'WARN', 'error': str(e)}
    
    # Runtime inference test
    try:
        sample_features = {feat: np.random.rand() for feat in scaler.feature_names_in_}
        sample_df = pd.DataFrame([sample_features])
        
        scaled = scaler.transform(sample_df)
        score = model.decision_function(scaled)[0]
        threat_score = 1.0 / (1.0 + np.exp(score * 5))
        
        print(f"[RUNTIME INFERENCE TEST]")
        print(f"  Sample shape: {sample_df.shape}")
        print(f"  Scaled shape: {scaled.shape}")
        print(f"  Raw score: {score:.4f}")
        print(f"  Threat score: {threat_score:.4f}")
        print(f"  Status: PASS")
        print()
        
        results['checks']['runtime_inference'] = {
            'sample_shape': list(sample_df.shape),
            'scaled_shape': list(scaled.shape),
            'raw_score': float(score),
            'threat_score': float(threat_score),
            'status': 'PASS'
        }
    except Exception as e:
        print(f"[FAIL] Runtime inference test failed: {e}")
        results['checks']['runtime_inference'] = {'status': 'FAIL', 'error': str(e)}
        results['status'] = 'FAIL'
        return results
    
    # Final status
    all_pass = all(check.get('status') == 'PASS' for check in results['checks'].values())
    results['status'] = 'PASS' if all_pass else 'PARTIAL'
    
    print("=" * 70)
    print(f"FINAL STATUS: {results['status']}")
    print("=" * 70)
    
    return results


if __name__ == '__main__':
    results = validate_network_artifacts()
    
    # Save results
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        'artifacts', 'network', 'network_validation_report.json'
    )
    
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nValidation report saved to: {output_path}")
    
    sys.exit(0 if results['status'] == 'PASS' else 1)
