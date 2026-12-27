#!/usr/bin/env python3
"""Phase 3 — Enron Spam/Ham Email Baseline (NOT a targeted phishing detector)."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.svm import LinearSVC

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
SEED = 42
OUT_DIR = ROOT / "artifacts/training_candidates/phishing_email_spam"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(ch)
    return h.hexdigest()


def eval_metrics(y_true, y_prob, threshold: float = 0.5) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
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


def main():
    t0_all = time.time()
    es_path = ROOT / "data/phishing/processed/email/enron_spam_v1_fe9.parquet"
    tfidf_path = ROOT / "data/phishing/processed/transformers/enron_spam_tfidf_5000_train_only.joblib"
    scaler_path = ROOT / "data/phishing/processed/transformers/enron_spam_fe9_standard_scaler.joblib"

    es = pd.read_parquet(es_path)
    tfidf = joblib.load(tfidf_path)
    scaler = joblib.load(scaler_path)
    fe9_cols = list(scaler.feature_names_in_)

    tr, va, te = es[es["split"] == "train"], es[es["split"] == "val"], es[es["split"] == "test"]
    y_tr, y_va, y_te = tr["label"].to_numpy(), va["label"].to_numpy(), te["label"].to_numpy()

    # Transform using pre-fitted TRAIN-ONLY TF-IDF + structural scaler (no refitting!)
    X_tr = hstack([tfidf.transform(tr["text"].fillna("")), scaler.transform(tr[fe9_cols])]).tocsr()
    X_va = hstack([tfidf.transform(va["text"].fillna("")), scaler.transform(va[fe9_cols])]).tocsr()
    X_te = hstack([tfidf.transform(te["text"].fillna("")), scaler.transform(te[fe9_cols])]).tocsr()

    models = {
        "tfidf_logreg": LogisticRegression(C=2.0, max_iter=1000, random_state=SEED, n_jobs=-1),
        "tfidf_linear_svm_calibrated": CalibratedClassifierCV(LinearSVC(C=0.5, random_state=SEED), cv=3, method="sigmoid"),
    }

    res = {}
    for mname, clf in models.items():
        t0 = time.time()
        clf.fit(X_tr, y_tr)
        fit_sec = round(time.time() - t0, 2)
        p_tr = clf.predict_proba(X_tr)[:, 1]
        p_va = clf.predict_proba(X_va)[:, 1]
        p_te = clf.predict_proba(X_te)[:, 1]
        mpath = OUT_DIR / f"enron_spam_{mname}.joblib"
        joblib.dump(clf, mpath)
        res[mname] = {
            "model_path": str(mpath.relative_to(ROOT)),
            "model_sha256": sha256_file(mpath),
            "fit_seconds": fit_sec,
            "train_metrics": eval_metrics(y_tr, p_tr),
            "val_metrics": eval_metrics(y_va, p_va),
            "test_metrics": eval_metrics(y_te, p_te),
        }
        mt = res[mname]["test_metrics"]
        print(f"  {mname:28s} ({fit_sec:4.2f}s) | test F1={mt['f1']:.4f} AUC={mt['roc_auc']:.4f} FPR={mt['fpr']:.4f} FNR={mt['fnr']:.4f}", flush=True)

    summary = {
        "experiment_label": "ENRON SPAM/HAM BASELINE — NOT A PHISHING DETECTOR",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "dataset": str(es_path.relative_to(ROOT)),
        "dataset_sha256": sha256_file(es_path),
        "tfidf_transformer": str(tfidf_path.relative_to(ROOT)),
        "tfidf_vocab_size": len(tfidf.vocabulary_),
        "structural_features": fe9_cols,
        "split_sizes": {"train": len(tr), "val": len(va), "test": len(te)},
        "models": res,
    }
    (OUT_DIR / "enron_spam_results.json").write_text(json.dumps(summary, indent=2))
    print(f"Done in {time.time()-t0_all:.2f}s.")


if __name__ == "__main__":
    main()
