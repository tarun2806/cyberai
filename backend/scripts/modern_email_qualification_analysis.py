"""Validation-only threshold & FNR root-cause analysis for CyberAI email candidates.

Strictly NO tuning on Nazario_5 (independent cross-dataset evaluation).
All threshold selection happens on held-out MeAJOR trec7 validation data only.
Saves outputs exclusively under:
    artifacts/training_candidates/email_modern_validation/
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.svm import LinearSVC

SEED = 42
REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = REPO_ROOT / "artifacts" / "training_candidates" / "email_modern_validation"
METRICS_PATH = OUT_ROOT / "metrics" / "modern_qualification_metrics.json"

MEAJOR_PATH = REPO_ROOT / "data" / "phishing" / "raw" / "meajor_cleaned_preprocessed.parquet.gzip"
NAZARIO5_PROC_PATH = REPO_ROOT / "data" / "phishing" / "processed" / "email" / "nazario_5_candidate_v1.parquet"
EMAIL_PHASE_MODELS = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase" / "models"
PROD_V2_MODEL = REPO_ROOT / "artifacts" / "phishing" / "phishing_email_logistic_v2.pkl"
PROD_V2_TFIDF = REPO_ROOT / "artifacts" / "scalers" / "phishing_email_tfidf_v2.pkl"

THRESHOLDS = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_text(subject: Any, body: Any) -> str:
    s = "" if pd.isna(subject) else str(subject)
    b = "" if pd.isna(body) else str(body)
    return f"{s} {b}".strip().lower()


def body_norm_hash(body: Any) -> str:
    b = "" if pd.isna(body) else str(body)
    norm = re.sub(r"\s+", " ", b).strip().lower()
    return hashlib.sha256(norm.encode("utf-8", errors="ignore")).hexdigest()


def extract_year(date_val: Any) -> int | None:
    if pd.isna(date_val):
        return None
    s = str(date_val)
    m = re.search(r"\b(20[0-2][0-9])\b", s)
    if not m:
        return None
    y = int(m.group(1))
    return y if 2000 <= y <= 2026 else None


def year_bucket(y: Any) -> str:
    if pd.isna(y):
        return "unknown_or_malformed"
    yi = int(y)
    if yi <= 2004:
        return "2000-2004"
    if yi <= 2008:
        return "2005-2008"
    if yi <= 2014:
        return "2009-2014"
    if yi <= 2018:
        return "2015-2018"
    return "2019-2026"


def at_threshold(y_true: np.ndarray, probs: np.ndarray, thr: float) -> Dict[str, Any]:
    pred = (probs >= thr).astype(int)
    tn, fp, fn, tp = (int(x) for x in confusion_matrix(y_true, pred, labels=[0, 1]).ravel())
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    return {
        "threshold": thr,
        "precision": round(float(precision_score(y_true, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, pred, zero_division=0)), 4),
        "fpr": round(float(fpr), 4),
        "fnr": round(float(fnr), 4),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def slice_metrics(df: pd.DataFrame, y_true: np.ndarray, probs: np.ndarray, col: str, thr: float = 0.5) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for val, grp_idx in df.groupby(col).groups.items():
        idx = np.asarray(list(grp_idx), dtype=int)
        yt = y_true[idx]
        yp = probs[idx]
        pred = (yp >= thr).astype(int)
        n_pos = int((yt == 1).sum())
        n_neg = int((yt == 0).sum())
        tp = int(((yt == 1) & (pred == 1)).sum())
        fn = int(((yt == 1) & (pred == 0)).sum())
        fp = int(((yt == 0) & (pred == 1)).sum())
        tn = int(((yt == 0) & (pred == 0)).sum())
        out[str(val)] = {
            "n": int(len(idx)),
            "n_pos": n_pos,
            "n_neg": n_neg,
            "recall": round(tp / n_pos, 4) if n_pos else None,
            "fnr": round(fn / n_pos, 4) if n_pos else None,
            "fpr": round(fp / n_neg, 4) if n_neg else None,
            "mean_prob": round(float(yp.mean()), 4),
            "roc_auc": round(float(roc_auc_score(yt, yp)), 4) if (n_pos > 0 and n_neg > 0) else None,
        }
    return out


def main() -> None:
    (OUT_ROOT / "metrics").mkdir(parents=True, exist_ok=True)
    print("[1/4] Loading deduplicated MeAJOR & Nazario_5...")
    meajor = pd.read_parquet(MEAJOR_PATH).dropna(subset=["label", "body"]).copy()
    meajor["label"] = meajor["label"].astype(int)
    meajor["body_sha256_norm"] = meajor["body"].apply(body_norm_hash)
    meajor["text"] = [normalize_text(s, b) for s, b in zip(meajor["subject"], meajor["body"])]
    meajor = meajor[meajor["text"].str.len() > 0].copy()
    lbl_nu = meajor.groupby("body_sha256_norm")["label"].nunique()
    meajor = meajor[~meajor["body_sha256_norm"].isin(set(lbl_nu[lbl_nu > 1].index))].copy()
    meajor = meajor.drop_duplicates(subset=["body_sha256_norm"], keep="first").copy()

    naz5 = pd.read_parquet(NAZARIO5_PROC_PATH).reset_index(drop=True)
    naz5["label"] = naz5["label"].astype(int)
    naz5["body_sha256_norm"] = naz5["body"].apply(body_norm_hash)
    naz5["text"] = [normalize_text(s, b) for s, b in zip(naz5["subject"], naz5["body"])]
    naz5["year"] = naz5["date"].apply(extract_year)
    naz5["year_bucket"] = naz5["year"].apply(year_bucket)
    naz5["has_url_token"] = naz5["text"].str.contains(r"https?://|www\.", regex=True)
    naz5["len_bucket"] = pd.cut(
        naz5["text"].str.len(),
        bins=[-1, 200, 1000, 5000, 10_000_000],
        labels=["0-200", "201-1000", "1001-5000", "5001+"],
    ).astype(str)

    # Exclude cross-dataset overlaps
    meajor = meajor[~meajor["body_sha256_norm"].isin(set(naz5["body_sha256_norm"]))].copy()

    # Sender domain leakage check (diagnostic)
    m_domains = set(meajor["sender_domain"].dropna().astype(str).str.lower().str.strip()) - {""}

    # Validation split: train trec5+trec6 -> validation trec7 (Nazario_5 UNTOUCHED for threshold choice)
    print("[2/4] Computing validation-only threshold sweep on held-out MeAJOR trec7...")
    tr_val = meajor[meajor["source"].isin(["trec5", "trec6"])].copy()
    va = meajor[meajor["source"] == "trec7"].copy()
    assert len(set(tr_val["body_sha256_norm"]) & set(va["body_sha256_norm"])) == 0

    vec_val = TfidfVectorizer(ngram_range=(1, 2), max_features=20000, sublinear_tf=True, min_df=2, strip_accents="unicode")
    X_tr = vec_val.fit_transform(tr_val["text"].tolist())
    y_tr = tr_val["label"].to_numpy()
    X_va = vec_val.transform(va["text"].tolist())
    y_va = va["label"].to_numpy()

    models_val = {
        "tfidf_logreg_w12": LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced", random_state=SEED),
        "tfidf_linsvm_cal_w12": CalibratedClassifierCV(
            LinearSVC(C=0.5, class_weight="balanced", random_state=SEED, max_iter=2000),
            cv=3,
            method="sigmoid",
        ),
    }
    val_sweeps: Dict[str, Any] = {}
    selected_thresholds: Dict[str, Any] = {}
    for name, est in models_val.items():
        est.fit(X_tr, y_tr)
        va_probs = np.asarray(est.predict_proba(X_va)[:, 1], dtype=float)
        sweep = [at_threshold(y_va, va_probs, t) for t in THRESHOLDS]
        val_sweeps[name] = {
            "roc_auc": round(float(roc_auc_score(y_va, va_probs)), 4),
            "pr_auc": round(float(average_precision_score(y_va, va_probs)), 4),
            "brier": round(float(brier_score_loss(y_va, va_probs)), 4),
            "thresholds": sweep,
        }
        # Validation-only operating point selection:
        # 1) High-recall (FNR <= 0.05 on trec7 if achievable, else lowest threshold)
        hr_cands = [r for r in sweep if r["fnr"] <= 0.05]
        hr_pick = max(hr_cands, key=lambda r: r["threshold"]) if hr_cands else sweep[0]
        # 2) Balanced low-FPR (FPR <= 0.05 on trec7 if achievable, else highest threshold)
        lf_cands = [r for r in sweep if r["fpr"] <= 0.05]
        lf_pick = min(lf_cands, key=lambda r: r["threshold"]) if lf_cands else sweep[-1]
        selected_thresholds[name] = {
            "default_0.50": 0.50,
            "val_high_recall_fnr_le_5pct": hr_pick["threshold"],
            "val_low_fpr_le_5pct": lf_pick["threshold"],
            "val_high_recall_metrics": hr_pick,
            "val_low_fpr_metrics": lf_pick,
        }

    # Evaluate frozen full-MeAJOR candidates (already saved in email_phase/models/) on Nazario_5
    print("[3/4] Evaluating frozen email_phase candidates on Nazario_5 by slice & frozen thresholds...")
    vec_full = joblib.load(EMAIL_PHASE_MODELS / "email_tfidf_meajor_v1.pkl")
    X_naz = vec_full.transform(naz5["text"].tolist())
    y_naz = naz5["label"].to_numpy()

    prod_tfidf = joblib.load(PROD_V2_TFIDF)
    prod_model = joblib.load(PROD_V2_MODEL)
    X_naz_prod = prod_tfidf.transform(naz5["text"].tolist())
    prod_probs = np.asarray(prod_model.predict_proba(X_naz_prod)[:, 1], dtype=float)

    frozen_eval: Dict[str, Any] = {
        "production_v2_baseline": {
            "default_0.50": at_threshold(y_naz, prod_probs, 0.50),
            "by_year_bucket": slice_metrics(naz5, y_naz, prod_probs, "year_bucket", 0.50),
            "by_url_presence": slice_metrics(naz5, y_naz, prod_probs, "has_url_token", 0.50),
            "by_len_bucket": slice_metrics(naz5, y_naz, prod_probs, "len_bucket", 0.50),
        }
    }

    for name in ("tfidf_logreg_w12", "tfidf_linsvm_cal_w12"):
        est = joblib.load(EMAIL_PHASE_MODELS / f"{name}_meajor.pkl")
        t0 = time.perf_counter()
        probs = np.asarray(est.predict_proba(X_naz)[:, 1], dtype=float)
        latency_ms = (time.perf_counter() - t0) * 1000.0 / len(y_naz) * 1000.0
        sel = selected_thresholds[name]
        frozen_eval[name] = {
            "inference_ms_per_1k_clf_only": round(float(latency_ms), 3),
            "roc_auc": round(float(roc_auc_score(y_naz, probs)), 4),
            "pr_auc": round(float(average_precision_score(y_naz, probs)), 4),
            "brier": round(float(brier_score_loss(y_naz, probs)), 4),
            "at_default_0.50": at_threshold(y_naz, probs, 0.50),
            "at_val_selected_high_recall": at_threshold(y_naz, probs, sel["val_high_recall_fnr_le_5pct"]),
            "at_val_selected_low_fpr": at_threshold(y_naz, probs, sel["val_low_fpr_le_5pct"]),
            "by_year_bucket_0.50": slice_metrics(naz5, y_naz, probs, "year_bucket", 0.50),
            "by_url_presence_0.50": slice_metrics(naz5, y_naz, probs, "has_url_token", 0.50),
            "by_len_bucket_0.50": slice_metrics(naz5, y_naz, probs, "len_bucket", 0.50),
        }
        print(
            f"    {name}: @0.50 FNR={frozen_eval[name]['at_default_0.50']['fnr']:.4f} "
            f"FPR={frozen_eval[name]['at_default_0.50']['fpr']:.4f} | "
            f"@val_HR({sel['val_high_recall_fnr_le_5pct']}) FNR={frozen_eval[name]['at_val_selected_high_recall']['fnr']:.4f} "
            f"FPR={frozen_eval[name]['at_val_selected_high_recall']['fpr']:.4f}"
        )

    # Checksums of preserved artifacts
    print("[4/4] Recording artifact integrity checksums...")
    preserved = {}
    for rel in [
        "artifacts/phishing/phishing_email_logistic_v2.pkl",
        "artifacts/scalers/phishing_email_tfidf_v2.pkl",
        "artifacts/artifacts_manifest.json",
        "artifacts/training_candidates/email_phase/models/email_tfidf_meajor_v1.pkl",
        "artifacts/training_candidates/email_phase/models/tfidf_logreg_w12_meajor.pkl",
        "artifacts/training_candidates/email_phase/models/tfidf_linsvm_cal_w12_meajor.pkl",
        "artifacts/training_candidates/email_phase/metrics/evaluation_results.json",
    ]:
        p = REPO_ROOT / rel
        preserved[rel] = {"sha256": sha256_file(p), "size_bytes": int(p.stat().st_size)}

    out = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "meajor_unique_sender_domains": len(m_domains),
        "validation_split_note": "Thresholds selected EXCLUSIVELY on held-out MeAJOR trec7 (Nazario_5 never used for tuning).",
        "validation_trec7_sweeps": val_sweeps,
        "validation_selected_thresholds": selected_thresholds,
        "frozen_nazario5_diagnostic_eval": frozen_eval,
        "preserved_artifact_checksums": preserved,
        "decision": "RESEARCH_ONLY_NEEDS_MORE_DATA",
    }
    METRICS_PATH.write_text(json.dumps(out, indent=2))
    print(f"Done. Wrote {METRICS_PATH.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
