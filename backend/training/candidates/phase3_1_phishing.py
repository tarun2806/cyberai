#!/usr/bin/env python3
"""Phase 3.1 — Phishing URL is_https Shortcut Audit & Controlled Ablations."""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.feature_selection import mutual_info_classif
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
sys.path.insert(0, str(ROOT))
from backend.training.preprocessing.url_features import URL_FEATURE_COLUMNS

SEED = 42
OUT = ROOT / "artifacts/training_candidates/phase3_1_robustness/phishing"
OUT.mkdir(parents=True, exist_ok=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def metrics(y_true, y_prob, thr=0.5):
    yp = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, yp).ravel()
    return {
        "threshold": float(thr),
        "precision": round(float(precision_score(y_true, yp, zero_division=0)), 5),
        "recall": round(float(recall_score(y_true, yp, zero_division=0)), 5),
        "f1": round(float(f1_score(y_true, yp, zero_division=0)), 5),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 5),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 5),
        "fpr": round(float(fp / (fp + tn)) if (fp + tn) else 0.0, 5),
        "fnr": round(float(fn / (fn + tp)) if (fn + tp) else 0.0, 5),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def main():
    t0 = time.time()
    phi = pd.read_parquet(ROOT / "data/phishing/processed/url/phiusiil_urls_v1_fe24.parquet")
    us = pd.read_parquet(ROOT / "data/phishing/processed/url/urlset_legacy_2013_fe24.parquet")

    tr = phi[phi["split"] == "train"]
    va = phi[phi["split"] == "val"]
    te = phi[phi["split"] == "test"]
    y_tr, y_va, y_te, y_us = tr["label"].to_numpy(), va["label"].to_numpy(), te["label"].to_numpy(), us["label"].to_numpy()

    # A. Audit is_https & scheme-dependent features
    https_by_class_phi = tr.groupby("label")["is_https"].agg(["count", "mean", "sum"]).to_dict("index")
    https_by_class_us = us.groupby("label")["is_https"].agg(["count", "mean", "sum"]).to_dict("index")
    dslash_by_class_phi = tr.groupby("label")["has_double_slash"].mean().to_dict()
    dslash_by_class_us = us.groupby("label")["has_double_slash"].mean().to_dict()

    # Correlation & Mutual Information on train split (PhiUSIIL)
    corrs = {}
    for c in URL_FEATURE_COLUMNS:
        s = tr[c].to_numpy(dtype=np.float64)
        if np.std(s) == 0:
            corrs[c] = 0.0
        else:
            corrs[c] = round(float(np.corrcoef(s, y_tr)[0, 1]), 5)
    mi_vals = mutual_info_classif(tr[URL_FEATURE_COLUMNS].iloc[:50000], y_tr[:50000], random_state=SEED)
    mi = {URL_FEATURE_COLUMNS[i]: round(float(mi_vals[i]), 5) for i in range(len(URL_FEATURE_COLUMNS))}

    audit = {
        "is_https_by_class_phiusiil_train": {str(k): {kk: round(float(vv), 5) for kk, vv in v.items()} for k, v in https_by_class_phi.items()},
        "is_https_by_class_urlset_2013": {str(k): {kk: round(float(vv), 5) for kk, vv in v.items()} for k, v in https_by_class_us.items()},
        "has_double_slash_mean_phiusiil_train": {str(k): round(float(v), 5) for k, v in dslash_by_class_phi.items()},
        "has_double_slash_mean_urlset_2013": {str(k): round(float(v), 5) for k, v in dslash_by_class_us.items()},
        "pearson_corr_with_label_phiusiil_train": dict(sorted(corrs.items(), key=lambda kv: -abs(kv[1]))),
        "mutual_info_phiusiil_train_50k": dict(sorted(mi.items(), key=lambda kv: -kv[1])),
    }
    print("is_https PhiUSIIL train:", audit["is_https_by_class_phiusiil_train"], flush=True)
    print("is_https urlset 2013:   ", audit["is_https_by_class_urlset_2013"], flush=True)

    # B. Controlled ablations
    feature_sets = {
        "core8": URL_FEATURE_COLUMNS[:8],
        "fe24_with_https": URL_FEATURE_COLUMNS,
        "fe23_no_https": [c for c in URL_FEATURE_COLUMNS if c != "is_https"],
        "fe22_no_https_no_dslash": [c for c in URL_FEATURE_COLUMNS if c not in ("is_https", "has_double_slash")],
        "fe21_scheme_agnostic": [c for c in URL_FEATURE_COLUMNS if c not in ("is_https", "has_double_slash", "url_length")],
    }
    # NOTE: scheme_agnostic drops is_https, has_double_slash, url_length (url_length includes 7-8 chars of http:///https://)

    ablation_res = {}
    for fs_name, cols in feature_sets.items():
        ablation_res[fs_name] = {}
        for mname in ("lightgbm", "xgboost"):
            if mname == "lightgbm":
                clf = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, random_state=SEED, n_jobs=-1, verbose=-1)
            else:
                clf = xgb.XGBClassifier(n_estimators=400, learning_rate=0.05, max_depth=8, eval_metric="logloss", tree_method="hist", random_state=SEED, n_jobs=-1)
            clf.fit(tr[cols], y_tr)
            p_va = clf.predict_proba(va[cols])[:, 1]
            p_te = clf.predict_proba(te[cols])[:, 1]
            p_us = clf.predict_proba(us[cols])[:, 1]
            mp = OUT / f"phishing_{fs_name}_{mname}.joblib"
            joblib.dump(clf, mp)
            ablation_res[fs_name][mname] = {
                "feature_count": len(cols),
                "features": cols,
                "model_path": str(mp.relative_to(ROOT)),
                "model_sha256": sha256_file(mp),
                "val": metrics(y_va, p_va),
                "test": metrics(y_te, p_te),
                "external_urlset_2013": metrics(y_us, p_us),
            }
            print(f"  {fs_name:24s}/{mname:8s} | Phi test F1={ablation_res[fs_name][mname]['test']['f1']:.4f} AUC={ablation_res[fs_name][mname]['test']['roc_auc']:.4f} FPR={ablation_res[fs_name][mname]['test']['fpr']:.4f} | urlset13 AUC={ablation_res[fs_name][mname]['external_urlset_2013']['roc_auc']:.4f} F1={ablation_res[fs_name][mname]['external_urlset_2013']['f1']:.4f}", flush=True)

    out_json = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "runtime_seconds": round(time.time() - t0, 2),
        "feature_shortcut_audit": audit,
        "ablations": ablation_res,
    }
    (OUT / "phishing_ablation_results.json").write_text(json.dumps(out_json, indent=2))
    print(f"Done in {out_json['runtime_seconds']}s.")


if __name__ == "__main__":
    main()
