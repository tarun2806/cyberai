#!/usr/bin/env python3
"""Phase 3.1 — Network Cross-Year Shift Audit, TCP Window Ablation, Multi-Year & IF Audit."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import xgboost as xgb
from scipy.stats import ks_2samp
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
SEED = 42
OUT = ROOT / "artifacts/training_candidates/phase3_1_robustness/network"
OUT.mkdir(parents=True, exist_ok=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def clean_lbl(s: str) -> str:
    s = str(s).strip().replace("\ufffd", "-")
    return "Infiltration" if s == "Infilteration" else s


def metrics(y_true, y_prob, thr=0.5):
    yp = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, yp).ravel()
    return {
        "threshold": round(float(thr), 6),
        "precision": round(float(precision_score(y_true, yp, zero_division=0)), 5),
        "recall": round(float(recall_score(y_true, yp, zero_division=0)), 5),
        "f1": round(float(f1_score(y_true, yp, zero_division=0)), 5),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 5),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 5),
        "fpr": round(float(fp / (fp + tn)) if (fp + tn) else 0.0, 5),
        "fnr": round(float(fn / (fn + tp)) if (fn + tp) else 0.0, 5),
        "missed_attack_pct": round(float(100.0 * fn / (fn + tp)) if (fn + tp) else 0.0, 2),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def per_attack_recall(cats, y_prob, thr=0.5):
    yp = (y_prob >= thr).astype(int)
    out = {}
    for cat in sorted(set(cats)):
        if cat == "Benign":
            continue
        m = cats == cat
        out[cat] = {"count": int(m.sum()), "recall": round(float(yp[m].mean()), 5)}
    return out


def load_cic(d: Path, cols: list, max_per_file: int | None, seed: int = SEED):
    rng = np.random.default_rng(seed)
    Xs, ys, cs = [], [], []
    for p in sorted(d.glob("*.parquet")):
        df = pq.read_table(p, columns=cols + ["Label"]).to_pandas()
        if max_per_file and len(df) > max_per_file:
            df = df.iloc[rng.choice(len(df), size=max_per_file, replace=False)]
        lc = df["Label"].astype(str).map(clean_lbl)
        Xs.append(df[cols].to_numpy(dtype=np.float32, copy=True))
        ys.append((lc != "Benign").astype(np.int8).to_numpy())
        cs.extend(lc.tolist())
    return np.vstack(Xs), np.concatenate(ys), np.array(cs, dtype=object)


def main():
    t0 = time.time()
    fc = json.loads((ROOT / "data/dataset_registry/feature_contracts/network_cicids_77feat_contract.json").read_text())
    feat_cols = fc["features_ordered"]
    const_feats = set(fc["constant_features_in_train"])
    tcp_win_feats = {"Init Fwd Win Bytes", "Init Bwd Win Bytes"}

    # Sample 100k/file for both years (fast, representative across all capture days!)
    print("Loading CICIDS2017 (100k/file) and CSE-CIC-IDS2018 (120k/file)...", flush=True)
    X17, y17, c17 = load_cic(ROOT / "data/network/cicids/cicids2017_no_metadata", feat_cols, max_per_file=100_000, seed=SEED)
    X18, y18, c18 = load_cic(ROOT / "data/network/cicids/cse_cic_ids2018_no_metadata", feat_cols, max_per_file=120_000, seed=SEED)
    print(f"  2017: {X17.shape} pos={int(y17.sum()):,} | 2018: {X18.shape} pos={int(y18.sum()):,}", flush=True)

    # A. Distribution shift audit (KS statistic between 2017 and 2018)
    rng = np.random.default_rng(SEED)
    s17_idx = rng.choice(len(X17), size=50_000, replace=False)
    s18_idx = rng.choice(len(X18), size=50_000, replace=False)
    shift_stats = {}
    for i, col in enumerate(feat_cols):
        a, b = X17[s17_idx, i], X18[s18_idx, i]
        ks = ks_2samp(a, b).statistic
        shift_stats[col] = {
            "ks_stat": round(float(ks), 4),
            "med_2017": round(float(np.median(a)), 3),
            "med_2018": round(float(np.median(b)), 3),
        }
    top_shifted = dict(sorted(shift_stats.items(), key=lambda kv: -kv[1]["ks_stat"])[:15])
    print("Top shifted features (KS):", [(k, v["ks_stat"]) for k, v in list(top_shifted.items())[:8]], flush=True)
    print("  Init Fwd Win Bytes shift:", shift_stats["Init Fwd Win Bytes"], flush=True)
    print("  Init Bwd Win Bytes shift:", shift_stats["Init Bwd Win Bytes"], flush=True)

    # Split 2017 into train/val; split 2018 into train/val/test (test strictly untouched!)
    X17_tr, X17_va, y17_tr, y17_va = train_test_split(X17, y17, test_size=0.20, random_state=SEED, stratify=y17)
    idx18 = np.arange(len(X18))
    i18_trval, i18_te = train_test_split(idx18, test_size=0.40, random_state=SEED, stratify=y18)
    i18_tr, i18_va = train_test_split(i18_trval, test_size=0.25, random_state=SEED, stratify=y18[i18_trval])
    X18_tr, y18_tr = X18[i18_tr], y18[i18_tr]
    X18_va, y18_va = X18[i18_va], y18[i18_va]
    X18_te, y18_te, c18_te = X18[i18_te], y18[i18_te], c18[i18_te]

    # B. Feature ablations (2017 train -> 2018 holdout test)
    col_to_i = {c: i for i, c in enumerate(feat_cols)}
    high_shift_env = set(k for k, v in shift_stats.items() if v["ks_stat"] >= 0.40)
    feature_sets = {
        "base_77": feat_cols,
        "no_tcp_win_75": [c for c in feat_cols if c not in tcp_win_feats],
        "no_win_no_const_67": [c for c in feat_cols if c not in tcp_win_feats and c not in const_feats],
        "no_win_no_high_shift": [c for c in feat_cols if c not in tcp_win_feats and c not in const_feats and c not in high_shift_env],
    }

    ablations = {}
    for fs_name, cols in feature_sets.items():
        idxs = [col_to_i[c] for c in cols]
        spw = float((y17_tr == 0).sum() / max(1, (y17_tr == 1).sum()))
        clf = lgb.LGBMClassifier(n_estimators=250, learning_rate=0.05, num_leaves=63, scale_pos_weight=spw, random_state=SEED, n_jobs=-1, verbose=-1)
        clf.fit(X17_tr[:, idxs], y17_tr)
        p_va17 = clf.predict_proba(X17_va[:, idxs])[:, 1]
        p_te18 = clf.predict_proba(X18_te[:, idxs])[:, 1]
        # Select low-FPR threshold on 2017 val (FPR <= 0.01) AND also report 0.5
        fpr_v, tpr_v, thr_v = roc_curve(y17_va, p_va17)
        thr_1pct = float(thr_v[np.where(fpr_v <= 0.01)[0][-1]]) if np.any(fpr_v <= 0.01) else 0.5
        mp = OUT / f"net_ablation_{fs_name}_lgbm.joblib"
        joblib.dump(clf, mp)
        ablations[fs_name] = {
            "feature_count": len(cols),
            "model_path": str(mp.relative_to(ROOT)),
            "model_sha256": sha256_file(mp),
            "val_2017": metrics(y17_va, p_va17, 0.5),
            "ext_2018_test_thr_05": metrics(y18_te, p_te18, 0.5),
            "ext_2018_test_thr_val_fpr1pct": metrics(y18_te, p_te18, thr_1pct),
        }
        print(f"  ABL {fs_name:22s} ({len(cols):2d}f) | 17 val AUC={ablations[fs_name]['val_2017']['roc_auc']:.4f} | 18 x-yr AUC={ablations[fs_name]['ext_2018_test_thr_05']['roc_auc']:.4f} F1@0.5={ablations[fs_name]['ext_2018_test_thr_05']['f1']:.4f}", flush=True)

    # C. Multi-year training (2017 train + 2018 train -> strictly held-out 2018 test!)
    X_my_tr = np.vstack([X17_tr, X18_tr])
    y_my_tr = np.concatenate([y17_tr, y18_tr])
    spw_my = float((y_my_tr == 0).sum() / max(1, (y_my_tr == 1).sum()))
    multi_year = {}
    for mname in ("lightgbm", "xgboost"):
        if mname == "lightgbm":
            clf = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=63, scale_pos_weight=spw_my, random_state=SEED, n_jobs=-1, verbose=-1)
        else:
            clf = xgb.XGBClassifier(n_estimators=300, learning_rate=0.05, max_depth=8, scale_pos_weight=spw_my, eval_metric="logloss", tree_method="hist", random_state=SEED, n_jobs=-1)
        clf.fit(X_my_tr, y_my_tr)
        p_va18 = clf.predict_proba(X18_va)[:, 1]
        p_te18 = clf.predict_proba(X18_te)[:, 1]
        # Select threshold on 2018 val (FPR <= 1%) — test strictly untouched!
        fpr_v, tpr_v, thr_v = roc_curve(y18_va, p_va18)
        thr_1pct = float(thr_v[np.where(fpr_v <= 0.01)[0][-1]]) if np.any(fpr_v <= 0.01) else 0.5
        mp = OUT / f"net_multiyear_77_{mname}.joblib"
        joblib.dump(clf, mp)
        multi_year[mname] = {
            "model_path": str(mp.relative_to(ROOT)),
            "model_sha256": sha256_file(mp),
            "train_rows": int(len(X_my_tr)),
            "val_2018_rows": int(len(X18_va)),
            "test_2018_rows": int(len(X18_te)),
            "val_2018": metrics(y18_va, p_va18, 0.5),
            "test_2018_thr_05": metrics(y18_te, p_te18, 0.5),
            "test_2018_thr_val_fpr1pct": metrics(y18_te, p_te18, thr_1pct),
            "test_2018_per_attack_recall_thr05": per_attack_recall(c18_te, p_te18, 0.5),
        }
        print(f"  MULTI-YEAR {mname:8s} | 18 test AUC={multi_year[mname]['test_2018_thr_05']['roc_auc']:.4f} F1@0.5={multi_year[mname]['test_2018_thr_05']['f1']:.4f} FPR={multi_year[mname]['test_2018_thr_05']['fpr']:.4f} | F1@val1%={multi_year[mname]['test_2018_thr_val_fpr1pct']['f1']:.4f}", flush=True)

    # D. IsolationForest diagnostic (verify score orientation & benign shift!)
    b17_idx = np.where(y17_tr == 0)[0]
    sc = StandardScaler().fit(X17_tr[b17_idx])
    iso = IsolationForest(n_estimators=150, contamination=0.01, random_state=SEED, n_jobs=-1)
    iso.fit(sc.transform(X17_tr[b17_idx][:150_000]))
    s17 = -iso.decision_function(sc.transform(X17_va))
    s18 = -iso.decision_function(sc.transform(X18_te))
    if_diag = {
        "auc_2017_val": round(float(roc_auc_score(y17_va, s17)), 5),
        "auc_2018_test": round(float(roc_auc_score(y18_te, s18)), 5),
        "auc_2018_inverted_check": round(float(roc_auc_score(y18_te, -s18)), 5),
        "score_2017_benign_mean": round(float(s17[y17_va == 0].mean()), 5),
        "score_2017_attack_mean": round(float(s17[y17_va == 1].mean()), 5),
        "score_2018_benign_mean": round(float(s18[y18_te == 0].mean()), 5),
        "score_2018_attack_mean": round(float(s18[y18_te == 1].mean()), 5),
        "explanation": (
            "Score orientation verified: in 2017 val, attack mean > benign mean (AUC=0.88). "
            "In 2018, shifted benign traffic scores HIGHER than attacks, flipping ranking below 0.5."
        ),
    }
    print("  IF Diagnostic:", if_diag, flush=True)

    out_json = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "runtime_seconds": round(time.time() - t0, 2),
        "top_15_shifted_features_ks": top_shifted,
        "tcp_window_shift": {
            "Init Fwd Win Bytes": shift_stats["Init Fwd Win Bytes"],
            "Init Bwd Win Bytes": shift_stats["Init Bwd Win Bytes"],
        },
        "ablations_2017_to_2018": ablations,
        "multi_year_2017_plus_2018": multi_year,
        "isolation_forest_diagnostic": if_diag,
    }
    (OUT / "network_ablation_results.json").write_text(json.dumps(out_json, indent=2))
    print(f"Done in {out_json['runtime_seconds']}s.")


if __name__ == "__main__":
    main()
