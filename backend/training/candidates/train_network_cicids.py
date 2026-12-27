#!/usr/bin/env python3
"""Phase 3 — Network Anomaly Model Training (77-feat CICIDS2017 -> CSE-CIC-IDS2018 cross-year)."""
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import xgboost as xgb
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
SEED = 42
OUT_DIR = ROOT / "artifacts/training_candidates/network_cicids"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def clean_lbl(s: str) -> str:
    s = str(s).strip().replace("\ufffd", "-")
    return "Infiltration" if s == "Infilteration" else s


def eval_metrics(y_true, y_prob, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
        "threshold": float(threshold),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 5),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 5),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 5),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 5),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 5),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 5),
        "fpr": round(float(fp / (fp + tn)) if (fp + tn) else 0.0, 5),
        "fnr": round(float(fn / (fn + tp)) if (fn + tp) else 0.0, 5),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def load_cic_dir(d: Path, feat_cols: list, max_rows_per_file: int | None = None, seed: int = SEED):
    rng = np.random.default_rng(seed)
    Xs, ys, cats = [], [], []
    for p in sorted(d.glob("*.parquet")):
        df = pq.read_table(p, columns=feat_cols + ["Label"]).to_pandas()
        if max_rows_per_file and len(df) > max_rows_per_file:
            idx = rng.choice(len(df), size=max_rows_per_file, replace=False)
            df = df.iloc[idx]
        lbl_clean = df["Label"].astype(str).map(clean_lbl)
        y = (lbl_clean != "Benign").astype(np.int8).to_numpy()
        X = df[feat_cols].to_numpy(dtype=np.float32, copy=True)
        Xs.append(X)
        ys.append(y)
        cats.extend(lbl_clean.tolist())
    return np.vstack(Xs), np.concatenate(ys), np.array(cats, dtype=object)


def per_attack_recall(cats, y_prob, threshold: float = 0.5) -> dict:
    out = {}
    y_pred = (y_prob >= threshold).astype(int)
    for cat in sorted(set(cats)):
        if cat == "Benign":
            continue
        m = cats == cat
        out[cat] = {"count": int(m.sum()), "recall": round(float(y_pred[m].mean()), 5)}
    return out


def main():
    t0_all = time.time()
    fc = json.loads((ROOT / "data/dataset_registry/feature_contracts/network_cicids_77feat_contract.json").read_text())
    feat_cols = fc["features_ordered"]
    assert len(feat_cols) == 77

    print("Loading CICIDS2017 (all 2.31M? capped 80k/file for fast 16GB RAM training)...", flush=True)
    # 8 files x up to 100k = ~800k stratified-by-file rows, preserving 100% of rare attacks?
    # Better: load full CICIDS2017 (2.31M x 77 float32 = ~710 MB RAM — totally fits easily!)
    X17, y17, c17 = load_cic_dir(ROOT / "data/network/cicids/cicids2017_no_metadata", feat_cols)
    print(f"  CICIDS2017 loaded: {X17.shape}, attack={int(y17.sum()):,} ({100*y17.mean():.2f}%)", flush=True)

    # Stratified internal train/val split for early stopping & hyperparam check (NOT used as primary benchmark!)
    X_tr, X_va, y_tr, y_va = train_test_split(X17, y17, test_size=0.20, random_state=SEED, stratify=y17)
    del X17, y17, c17

    print("Loading CSE-CIC-IDS2018 cross-year external test (100k/file = ~1.0M flows)...", flush=True)
    X18, y18, c18 = load_cic_dir(ROOT / "data/network/cicids/cse_cic_ids2018_no_metadata", feat_cols, max_rows_per_file=100_000, seed=SEED)
    print(f"  CSE-CIC-IDS2018 loaded: {X18.shape}, attack={int(y18.sum()):,} ({100*y18.mean():.2f}%)", flush=True)

    spw = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))
    results = {}

    # 1. LightGBM
    print("\nTraining LightGBM (77-feature CICIDS)...", flush=True)
    t0 = time.time()
    clf_lgb = lgb.LGBMClassifier(
        n_estimators=300, learning_rate=0.05, num_leaves=63,
        scale_pos_weight=spw, random_state=SEED, n_jobs=-1, verbose=-1
    )
    clf_lgb.fit(X_tr, y_tr)
    fit_s = round(time.time() - t0, 2)
    p_va = clf_lgb.predict_proba(X_va)[:, 1]
    p_18 = clf_lgb.predict_proba(X18)[:, 1]
    mp = OUT_DIR / "network_cicids77_lightgbm.joblib"
    joblib.dump(clf_lgb, mp)
    fi = {feat_cols[i]: round(float(v), 5) for i, v in enumerate(clf_lgb.feature_importances_)}
    results["lightgbm"] = {
        "model_path": str(mp.relative_to(ROOT)),
        "model_sha256": sha256_file(mp),
        "fit_seconds": fit_s,
        "cicids2017_val_metrics": eval_metrics(y_va, p_va),
        "cicids2018_cross_year_metrics": eval_metrics(y18, p_18),
        "cicids2018_per_attack_recall": per_attack_recall(c18, p_18),
        "top_15_features": dict(sorted(fi.items(), key=lambda kv: -kv[1])[:15]),
    }
    print(f"  LGBM ({fit_s}s) | 2017 val AUC={results['lightgbm']['cicids2017_val_metrics']['roc_auc']:.4f} F1={results['lightgbm']['cicids2017_val_metrics']['f1']:.4f} | 2018 x-year AUC={results['lightgbm']['cicids2018_cross_year_metrics']['roc_auc']:.4f} F1={results['lightgbm']['cicids2018_cross_year_metrics']['f1']:.4f} FPR={results['lightgbm']['cicids2018_cross_year_metrics']['fpr']:.4f}", flush=True)

    # 2. XGBoost
    print("Training XGBoost (77-feature CICIDS)...", flush=True)
    t0 = time.time()
    clf_xgb = xgb.XGBClassifier(
        n_estimators=300, learning_rate=0.05, max_depth=8,
        scale_pos_weight=spw, eval_metric="logloss",
        tree_method="hist", random_state=SEED, n_jobs=-1
    )
    clf_xgb.fit(X_tr, y_tr)
    fit_s = round(time.time() - t0, 2)
    p_va = clf_xgb.predict_proba(X_va)[:, 1]
    p_18 = clf_xgb.predict_proba(X18)[:, 1]
    mp = OUT_DIR / "network_cicids77_xgboost.joblib"
    joblib.dump(clf_xgb, mp)
    fi = {feat_cols[i]: round(float(v), 5) for i, v in enumerate(clf_xgb.feature_importances_)}
    results["xgboost"] = {
        "model_path": str(mp.relative_to(ROOT)),
        "model_sha256": sha256_file(mp),
        "fit_seconds": fit_s,
        "cicids2017_val_metrics": eval_metrics(y_va, p_va),
        "cicids2018_cross_year_metrics": eval_metrics(y18, p_18),
        "cicids2018_per_attack_recall": per_attack_recall(c18, p_18),
        "top_15_features": dict(sorted(fi.items(), key=lambda kv: -kv[1])[:15]),
    }
    print(f"  XGB  ({fit_s}s) | 2017 val AUC={results['xgboost']['cicids2017_val_metrics']['roc_auc']:.4f} F1={results['xgboost']['cicids2017_val_metrics']['f1']:.4f} | 2018 x-year AUC={results['xgboost']['cicids2018_cross_year_metrics']['roc_auc']:.4f} F1={results['xgboost']['cicids2018_cross_year_metrics']['f1']:.4f} FPR={results['xgboost']['cicids2018_cross_year_metrics']['fpr']:.4f}", flush=True)

    # 3. Random Forest baseline (200k stratified train subset)
    print("Training RandomForest baseline (200k stratified CICIDS2017 subset)...", flush=True)
    rng = np.random.default_rng(SEED)
    rf_idx = rng.choice(len(X_tr), size=min(200_000, len(X_tr)), replace=False)
    t0 = time.time()
    clf_rf = RandomForestClassifier(n_estimators=150, max_depth=18, class_weight="balanced", random_state=SEED, n_jobs=-1)
    clf_rf.fit(X_tr[rf_idx], y_tr[rf_idx])
    fit_s = round(time.time() - t0, 2)
    p_va = clf_rf.predict_proba(X_va)[:, 1]
    p_18 = clf_rf.predict_proba(X18)[:, 1]
    mp = OUT_DIR / "network_cicids77_random_forest.joblib"
    joblib.dump(clf_rf, mp)
    results["random_forest"] = {
        "model_path": str(mp.relative_to(ROOT)),
        "model_sha256": sha256_file(mp),
        "fit_seconds": fit_s,
        "train_subset_rows": len(rf_idx),
        "cicids2017_val_metrics": eval_metrics(y_va, p_va),
        "cicids2018_cross_year_metrics": eval_metrics(y18, p_18),
        "cicids2018_per_attack_recall": per_attack_recall(c18, p_18),
    }
    print(f"  RF   ({fit_s}s) | 2017 val AUC={results['random_forest']['cicids2017_val_metrics']['roc_auc']:.4f} F1={results['random_forest']['cicids2017_val_metrics']['f1']:.4f} | 2018 x-year AUC={results['random_forest']['cicids2018_cross_year_metrics']['roc_auc']:.4f} F1={results['random_forest']['cicids2018_cross_year_metrics']['f1']:.4f} FPR={results['random_forest']['cicids2018_cross_year_metrics']['fpr']:.4f}", flush=True)

    # 4. Unsupervised IsolationForest (trained STRICTLY on benign CICIDS2017 train flows!)
    print("Training IsolationForest (benign-only CICIDS2017, 250k benign flows)...", flush=True)
    scaler_pkg = joblib.load(ROOT / "data/network/processed/transformers/cicids2017_77feat_standard_scaler.joblib")
    scaler = scaler_pkg["scaler"]
    benign_idx = np.where(y_tr == 0)[0]
    b_sample = rng.choice(benign_idx, size=min(250_000, len(benign_idx)), replace=False)
    t0 = time.time()
    iso = IsolationForest(n_estimators=150, contamination=0.01, random_state=SEED, n_jobs=-1)
    iso.fit(scaler.transform(X_tr[b_sample]))
    fit_s = round(time.time() - t0, 2)
    # Anomaly score: higher = more anomalous (negate decision_function)
    s_va = -iso.decision_function(scaler.transform(X_va))
    s_18 = -iso.decision_function(scaler.transform(X18))
    thr = float(np.quantile(s_va[y_va == 0], 0.95))  # 5% benign FPR threshold on val
    mp = OUT_DIR / "network_cicids77_isolation_forest_benign_only.joblib"
    joblib.dump(iso, mp)
    results["isolation_forest_unsupervised"] = {
        "model_path": str(mp.relative_to(ROOT)),
        "model_sha256": sha256_file(mp),
        "fit_seconds": fit_s,
        "benign_train_rows": len(b_sample),
        "note": "Unsupervised anomaly score (NOT a calibrated attack probability). Threshold = 95th percentile of benign val score.",
        "cicids2017_val_metrics": eval_metrics(y_va, s_va, threshold=thr),
        "cicids2018_cross_year_metrics": eval_metrics(y18, s_18, threshold=thr),
    }
    print(f"  IF   ({fit_s}s) | 2017 val AUC={results['isolation_forest_unsupervised']['cicids2017_val_metrics']['roc_auc']:.4f} | 2018 x-year AUC={results['isolation_forest_unsupervised']['cicids2018_cross_year_metrics']['roc_auc']:.4f} FPR={results['isolation_forest_unsupervised']['cicids2018_cross_year_metrics']['fpr']:.4f}", flush=True)

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "total_seconds": round(time.time() - t0_all, 2),
        "feature_contract": "data/dataset_registry/feature_contracts/network_cicids_77feat_contract.json",
        "feature_count": 77,
        "production_compatible": False,
        "train_rows_cicids2017": int(len(X_tr)),
        "val_rows_cicids2017": int(len(X_va)),
        "external_test_rows_cicids2018": int(len(X18)),
        "models": results,
    }
    (OUT_DIR / "network_cicids77_results.json").write_text(json.dumps(summary, indent=2))
    print(f"\nDone in {summary['total_seconds']}s.")


if __name__ == "__main__":
    main()
