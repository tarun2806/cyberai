import os
import sys
import pandas as pd
import numpy as np
import pytest
import joblib
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix,
)
from collections import Counter
import math

# Add the backend root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.model_loader import ModelLoader

loader = ModelLoader()

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Candidate artifact paths (post Phase 3B.2 retrain)
CANDIDATE_MODEL = os.path.join(PROJECT_ROOT, "artifacts", "malware", "malware_lightgbm_2026_08.pkl")
CANDIDATE_SCALER = os.path.join(PROJECT_ROOT, "artifacts", "scalers", "malware_scaler_2026_08.pkl")

# Validated two-class dataset (Phase 3B.2)
VALID_DATASET = os.path.join(PROJECT_ROOT, "data", "malware", "ember_2018_strat100k_202608.csv")
LEGACY_DATASET = os.path.join(PROJECT_ROOT, "data", "malware", "ember_baseline_small.csv")


def calculate_entropy(text):
    if not text: return 0
    length = len(text)
    counts = Counter(text)
    return -sum((count/length) * math.log2(count/length) for count in counts.values())

def extract_phishing_features(df):
    df['url_length'] = df['url'].apply(len)
    df['digit_count'] = df['url'].apply(lambda x: sum(c.isdigit() for c in x))
    df['special_count'] = df['url'].apply(lambda x: sum(not c.isalnum() for c in x))
    df['has_at'] = df['url'].apply(lambda x: 1 if '@' in x else 0)
    df['has_dash'] = df['url'].apply(lambda x: 1 if '-' in x else 0)
    df['has_dot'] = df['url'].apply(lambda x: 1 if '.' in x else 0)
    df['has_double_slash'] = df['url'].apply(lambda x: 1 if '//' in x else 0)
    df['entropy'] = df['url'].apply(calculate_entropy)
    return df

@pytest.mark.skipif(not os.path.exists("../data/phishing/phishing_urls_cleaned.csv"), reason="Dataset missing")
def test_phishing_url_evaluation():
    data_path = "../data/phishing/phishing_urls_cleaned.csv"
    df = pd.read_csv(data_path)
    
    # We simulate a "test" set evaluation by sampling
    # In a real environment, we'd use a dedicated holdout set.
    test_df = df.sample(frac=0.2, random_state=99)
    
    test_df = extract_phishing_features(test_df)
    
    model = loader.get_model("phishing_url_v2")
    scaler = loader.get_model("phishing_url_scaler_v2")
    
    assert model is not None, "Phishing model missing"
    assert scaler is not None, "Phishing scaler missing"
    
    feature_cols = scaler.feature_names_in_ if hasattr(scaler, 'feature_names_in_') else ['url_length', 'digit_count', 'special_count', 'has_at', 'has_dash', 'has_dot', 'has_double_slash', 'entropy']
    X = test_df[feature_cols]
    y_true = test_df['label']
    
    X_scaled = scaler.transform(X)
    
    y_pred = model.predict(X_scaled)
    y_prob = model.predict_proba(X_scaled)[:, 1]
    
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred)
    rec = recall_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred)
    auc = roc_auc_score(y_true, y_prob)
    
    print("\n--- Phishing URL Evaluation ---")
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print(f"ROC-AUC:   {auc:.4f}")
    
    assert f1 > 0.5, "Phishing URL F1 score is suspiciously low"


@pytest.mark.skipif(not os.path.exists(LEGACY_DATASET), reason="Legacy dataset missing")
def test_malware_legacy_dataset_invalid_baseline_recorded():
    """
    INTEGRITY TEST — Records baseline of the LEGACY single-class dataset.
    This dataset (ember_baseline_small.csv) contains ONLY class 0 (Clean).
    Per Phase 3B.1 investigation it is INVALID and cannot produce F1>0 for malware.
    This test documents and enforces that known state.
    """
    data_path = LEGACY_DATASET
    df = pd.read_csv(data_path, nrows=5000)
    
    df = df.dropna()
    df['label'] = df['label'].astype(int)
    df = df[df['label'].isin([0, 1])] 
    
    y_true = df['label'].map({-1: 0, 0: 0, 1: 1}).fillna(0).astype(int)
    X = df.drop(columns=['label', 'sha256'], errors='ignore')
    
    test_X = X.sample(frac=0.2, random_state=99)
    test_y = y_true.loc[test_X.index]
    
    model = loader.get_model("malware_xgboost_v2")
    scaler = loader.get_model("malware_scaler_v2")
    
    assert model is not None, "Malware legacy model missing"
    assert scaler is not None, "Malware legacy scaler missing"
    
    feature_cols = scaler.feature_names_in_ if hasattr(scaler, 'feature_names_in_') else list(test_X.columns)
    
    for col in feature_cols:
        if col not in test_X.columns:
            test_X[col] = 0.0
            
    test_X = test_X[feature_cols]
    
    X_scaled = scaler.transform(test_X)
    
    y_pred = model.predict(X_scaled)
    y_prob = model.predict_proba(X_scaled)[:, 1]
    
    acc = accuracy_score(test_y, y_pred)
    prec = precision_score(test_y, y_pred, zero_division=0)
    rec = recall_score(test_y, y_pred, zero_division=0)
    f1 = f1_score(test_y, y_pred, zero_division=0)
    auc = roc_auc_score(test_y, y_prob) if len(set(test_y)) > 1 else 0.5
    
    print("\n--- Malware LEGACY Evaluation (baseline, INVALID dataset) ---")
    print(f"Ground truth unique labels: {sorted(set(test_y.tolist()))}")
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print(f"ROC-AUC:   {auc:.4f}")
    
    # --- Documented legacy state: single-class dataset blocks meaningful evaluation ---
    if len(set(test_y)) < 2:
        # This is the KNOWN invalid state. Document it.
        print("[DOCUMENTED] Dataset contains only a single class — evaluating on this dataset is INVALID per ML hygiene.")
        pytest.skip(f"LEGACY dataset INVALID: single class only (Clean=all, Malware=0). F1={f1:.4f} recorded only for provenance.")
    
    # If (unexpectedly) the legacy dataset DOES contain both classes,
    # the integrity of the prediction must still be verifiable.
    if len(set(y_true)) < 2:
        pytest.fail("Dataset has only a single class — evaluation is not scientifically meaningful.")


# ----------------------------------------------------------------------------------
# PHASE 3B.2N — CANDIDATE MALWARE MODEL EVALUATION INTEGRITY
#
# Per the Phase 3B.2N requirements, we assert SCIENTIFIC INTEGRITY properties,
# NOT an arbitrary F1 threshold. Required assertions:
#   1) Metrics are generated (not None / no exceptions)
#   2) Metrics are finite (no NaN, Inf)
#   3) Both classes exist in the GROUND TRUTH
#   4) Confusion matrix has expected dimensions (2x2)
#   5) Model can PREDICT both classes (y_pred has 0 AND 1)
# ----------------------------------------------------------------------------------
@pytest.mark.skipif(not (os.path.exists(VALID_DATASET) and os.path.exists(CANDIDATE_MODEL)),
                    reason="Valid dataset or candidate artifacts missing (Phase 3B.2 retrain pending)")
def test_malware_candidate_evaluation_integrity():
    # --- 0) Load candidate artifacts independently (Phase 3B.2P style) ---
    model = joblib.load(CANDIDATE_MODEL)
    scaler = joblib.load(CANDIDATE_SCALER)
    assert model is not None, "Candidate model load failed"
    assert scaler is not None, "Candidate scaler load failed"

    feature_cols = list(scaler.feature_names_in_) if hasattr(scaler, 'feature_names_in_') else None
    assert feature_cols is not None, "Scaler has no feature_names_in_; contract cannot be verified"
    assert len(feature_cols) == 2381, f"Expected 2381 EMBER features, got {len(feature_cols)}"

    # --- 1) Load a stratified sample from the VALID two-class dataset ---
    # Use only 15k rows for speed, stratified to preserve class balance
    from sklearn.model_selection import train_test_split
    df_full = pd.read_csv(VALID_DATASET)
    _, df_sample = train_test_split(
        df_full, test_size=15000, stratify=df_full['label'], random_state=20260811
    )
    df_sample = df_sample.reset_index(drop=True)
    y_true = df_sample['label'].astype(int)
    X_raw = df_sample.drop(columns=['label', 'sha256'], errors='ignore')

    # Align features to scaler contract
    for c in feature_cols:
        if c not in X_raw.columns:
            X_raw[c] = 0.0
    X_aligned = X_raw[feature_cols]

    # --- 2) Transform + Predict (TRANSFORM ONLY, never FIT) ---
    X_scaled = scaler.transform(X_aligned)
    y_pred = model.predict(X_scaled)
    y_prob = model.predict_proba(X_scaled)[:, 1]

    # --- 3) Generate metrics (assertions 1 & 2: generated + finite) ---
    metrics = {
        "accuracy":  accuracy_score(y_true, y_pred),
        "precision_macro": precision_score(y_true, y_pred, average="macro", zero_division=0),
        "recall_macro":    recall_score(y_true, y_pred, average="macro", zero_division=0),
        "f1_macro":        f1_score(y_true, y_pred, average="macro", zero_division=0),
        "precision_malware": precision_score(y_true, y_pred, pos_label=1, zero_division=0),
        "recall_malware":    recall_score(y_true, y_pred, pos_label=1, zero_division=0),
        "f1_malware":        f1_score(y_true, y_pred, pos_label=1, zero_division=0),
    }
    if len(set(y_true)) > 1:
        metrics["roc_auc"] = roc_auc_score(y_true, y_prob)

    print("\n--- Malware CANDIDATE Evaluation (integrity assertions) ---")
    for k, v in metrics.items():
        print(f"  {k:22s}: {v:.4f}")

    # --- INTEGRITY ASSERTION 1: All metrics generated (non-None, no exceptions) ---
    for k, v in metrics.items():
        assert v is not None, f"Metric {k} was NOT generated (None)"

    # --- INTEGRITY ASSERTION 2: All metrics are finite ---
    for k, v in metrics.items():
        assert math.isfinite(v), f"Metric {k} is NOT finite (value={v})"

    # --- INTEGRITY ASSERTION 3: Both classes exist in GROUND TRUTH ---
    y_true_unique = sorted(set(y_true.tolist()))
    print(f"  Ground truth classes: {y_true_unique}")
    assert 0 in y_true_unique and 1 in y_true_unique, (
        f"Ground truth must contain BOTH classes (0=Clean, 1=Malware). Got: {y_true_unique}"
    )

    # --- INTEGRITY ASSERTION 4: Confusion matrix is 2x2 with expected labels ---
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    print(f"  Confusion matrix shape: {cm.shape}")
    print(f"  CM: TN={cm[0,0]}  FP={cm[0,1]}")
    print(f"      FN={cm[1,0]}  TP={cm[1,1]}")
    assert cm.shape == (2, 2), (
        f"Confusion matrix must be shape (2,2) for binary classification, got {cm.shape}"
    )
    tn, fp, fn, tp = cm.ravel()
    # All four entries must be valid non-negative integers:
    for name, val in [("TN", tn), ("FP", fp), ("FN", fn), ("TP", tp)]:
        assert val >= 0 and math.isfinite(float(val)), (
            f"Confusion matrix entry {name}={val} is invalid (non-finite or negative)"
        )

    # --- INTEGRITY ASSERTION 5: Model PREDICTS both classes ---
    y_pred_unique = sorted(set(y_pred.tolist()))
    print(f"  Predicted classes: {y_pred_unique}")
    assert 0 in y_pred_unique, (
        f"Model never predicted class 0 (Clean) — predicts only Malware. "
        f"Possible degenerate model/threshold issue."
    )
    assert 1 in y_pred_unique, (
        f"Model never predicted class 1 (Malware) — predicts only Clean. "
        f"Possible single-class training artifact or threshold bug."
    )

    # --- BONUS: Documented informational warning (not assertion) on miss rate ---
    miss_rate_pct = fn / max(1, fn + tp) * 100.0
    print(f"  Malware miss rate (FN/all actual malware): {miss_rate_pct:.2f}%")
    # ↓ This is INFORMATIONAL only. No arbitrary F1 threshold asserted per 3B.2N.

    # All 5 integrity checks passed
    print("\n[OK] Phase 3B.2N — All MALWARE CANDIDATE evaluation INTEGRITY assertions PASSED.")
