"""Controlled phishing email model training and independent evaluation.

Research and qualification exercise ONLY.
Does NOT modify production models, artifacts_manifest.json, or inference code.
Saves all candidate models, metrics, and reports under:
    artifacts/training_candidates/email_phase/
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

SEED = 42
REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase"
MODEL_DIR = OUT_ROOT / "models"
METRICS_DIR = OUT_ROOT / "metrics"
REPORTS_DIR = OUT_ROOT / "reports"

MEAJOR_PATH = REPO_ROOT / "data" / "phishing" / "raw" / "meajor_cleaned_preprocessed.parquet.gzip"
NAZARIO_RAW_PATH = REPO_ROOT / "data" / "phishing" / "raw" / "Nazario.csv"
NAZARIO5_RAW_PATH = REPO_ROOT / "data" / "phishing" / "raw" / "Nazario_5.csv"
NAZARIO5_PROC_PATH = REPO_ROOT / "data" / "phishing" / "processed" / "email" / "nazario_5_candidate_v1.parquet"

PROD_V2_MODEL_PATH = REPO_ROOT / "artifacts" / "phishing" / "phishing_email_logistic_v2.pkl"
PROD_V2_TFIDF_PATH = REPO_ROOT / "artifacts" / "scalers" / "phishing_email_tfidf_v2.pkl"
PROD_MANIFEST_PATH = REPO_ROOT / "artifacts" / "artifacts_manifest.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_text(subject: Any, body: Any) -> str:
    """Deterministic text contract matching PhishingAgent.decide() (.lower())."""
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
    dt = pd.to_datetime(date_val, errors="coerce", utc=True)
    if pd.isna(dt):
        return None
    y = int(dt.year)
    if 2000 <= y <= 2026:
        return y
    return None


def compute_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    zero_vec_rate: float,
    latency_ms_per_1k: float,
    threshold: float = 0.5,
) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    y_prob_clipped = np.clip(y_prob, 1e-7, 1 - 1e-7)
    has_both = len(np.unique(y_true)) == 2
    return {
        "n_samples": int(len(y_true)),
        "n_pos": int((y_true == 1).sum()),
        "n_neg": int((y_true == 0).sum()),
        "threshold": threshold,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 6),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 6),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 6),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 6),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 6) if has_both else None,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 6) if has_both else None,
        "fpr": round(float(fpr), 6),
        "fnr": round(float(fnr), 6),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 6),
        "log_loss": round(float(log_loss(y_true, y_prob_clipped, labels=[0, 1])), 6),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "zero_vector_rate": round(float(zero_vec_rate), 6),
        "inference_ms_per_1k": round(float(latency_ms_per_1k), 3),
    }


def make_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=20000,
        sublinear_tf=True,
        min_df=2,
        strip_accents="unicode",
    )


def build_estimators(seed: int = SEED) -> Dict[str, Any]:
    return {
        "tfidf_logreg_w12": LogisticRegression(
            C=2.0,
            max_iter=1000,
            class_weight="balanced",
            random_state=seed,
        ),
        "tfidf_linsvm_cal_w12": CalibratedClassifierCV(
            estimator=LinearSVC(
                C=0.5,
                class_weight="balanced",
                random_state=seed,
                max_iter=2000,
            ),
            cv=3,
            method="sigmoid",
        ),
        "tfidf_mnb_w12": MultinomialNB(alpha=0.1),
    }


def eval_pair(
    vec: TfidfVectorizer,
    model: Any,
    texts: List[str],
    y_true: np.ndarray,
) -> Tuple[Dict[str, Any], np.ndarray]:
    t0 = time.perf_counter()
    X = vec.transform(texts)
    probs = np.asarray(model.predict_proba(X)[:, 1], dtype=float)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    row_nnz = np.diff(X.indptr)
    zero_rate = float((row_nnz == 0).mean()) if len(texts) else 0.0
    ms_per_1k = elapsed_ms / max(len(texts), 1) * 1000.0
    return compute_metrics(y_true, probs, zero_rate, ms_per_1k), probs


def structural_error_profile(
    df: pd.DataFrame,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> Dict[str, Any]:
    """Aggregate, PII-free error analysis across structural attributes."""
    y_pred = (y_prob >= threshold).astype(int)
    work = pd.DataFrame(
        {
            "y_true": y_true,
            "y_pred": y_pred,
            "y_prob": y_prob,
            "text_len": df["text"].str.len().to_numpy(),
            "word_count": df["text"].str.split().str.len().to_numpy(),
            "has_subject": df["subject"].notna().to_numpy(),
            "has_url_token": df["text"].str.contains(r"https?://|www\.", regex=True).to_numpy(),
            "year_bucket": df["year_bucket"].to_numpy(),
        }
    )

    def summarize(sub: pd.DataFrame) -> Dict[str, Any]:
        if len(sub) == 0:
            return {"count": 0}
        return {
            "count": int(len(sub)),
            "median_char_len": float(sub["text_len"].median()),
            "median_word_count": float(sub["word_count"].median()),
            "pct_has_subject": round(float(sub["has_subject"].mean() * 100), 2),
            "pct_has_url_token": round(float(sub["has_url_token"].mean() * 100), 2),
            "mean_prob": round(float(sub["y_prob"].mean()), 4),
            "year_buckets": {str(k): int(v) for k, v in sub["year_bucket"].value_counts().items()},
        }

    return {
        "TP": summarize(work[(work.y_true == 1) & (work.y_pred == 1)]),
        "TN": summarize(work[(work.y_true == 0) & (work.y_pred == 0)]),
        "FP": summarize(work[(work.y_true == 0) & (work.y_pred == 1)]),
        "FN": summarize(work[(work.y_true == 1) & (work.y_pred == 0)]),
    }


def year_bucket_series(years: pd.Series) -> pd.Series:
    def _b(y: Any) -> str:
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

    return years.apply(_b)


def load_and_audit() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    print("[1/5] Loading datasets and auditing overlaps/duplicates...")
    meajor = pd.read_parquet(MEAJOR_PATH)
    naz_raw = pd.read_csv(NAZARIO_RAW_PATH, low_memory=False)
    naz5_raw = pd.read_csv(NAZARIO5_RAW_PATH, low_memory=False)
    naz5_proc = pd.read_parquet(NAZARIO5_PROC_PATH)

    meajor_total_raw = int(len(meajor))
    meajor_null_label = int(meajor["label"].isna().sum())
    meajor_null_body = int(meajor["body"].isna().sum())

    meajor_clean = meajor.dropna(subset=["label", "body"]).copy()
    meajor_clean["label"] = meajor_clean["label"].astype(int)
    meajor_clean["body_sha256_norm"] = meajor_clean["body"].apply(body_norm_hash)
    meajor_clean["text"] = [
        normalize_text(s, b) for s, b in zip(meajor_clean["subject"], meajor_clean["body"])
    ]
    meajor_clean = meajor_clean[meajor_clean["text"].str.len() > 0].copy()

    # Detect label conflicts on identical normalized bodies
    lbl_nunique = meajor_clean.groupby("body_sha256_norm")["label"].nunique()
    conflict_hashes = set(lbl_nunique[lbl_nunique > 1].index)
    meajor_conflict_rows = int(meajor_clean["body_sha256_norm"].isin(conflict_hashes).sum())
    meajor_clean = meajor_clean[~meajor_clean["body_sha256_norm"].isin(conflict_hashes)].copy()

    before_dedup = int(len(meajor_clean))
    meajor_clean = meajor_clean.drop_duplicates(subset=["body_sha256_norm"], keep="first").copy()
    meajor_dups_removed = before_dedup - int(len(meajor_clean))

    # Prepare Nazario_5 processed candidate
    naz = naz5_proc.copy()
    naz["label"] = naz["label"].astype(int)
    naz["body_sha256_norm"] = naz["body"].apply(body_norm_hash)
    naz["text"] = [normalize_text(s, b) for s, b in zip(naz["subject"], naz["body"])]
    naz_hashes = set(naz["body_sha256_norm"])

    # Cross-dataset overlap exclusion from MeAJOR
    overlap_mask = meajor_clean["body_sha256_norm"].isin(naz_hashes)
    cross_overlap_removed = int(overlap_mask.sum())
    meajor_clean = meajor_clean[~overlap_mask].copy()

    # Subject-only overlap metric (diagnostic, non-destructive)
    m_subj = set(meajor_clean["subject"].dropna().astype(str).str.strip().str.lower())
    n_subj = set(naz["subject"].dropna().astype(str).str.strip().str.lower())
    subj_overlap_count = len(m_subj & n_subj - {""})

    # Parse years
    meajor_clean["year"] = meajor_clean["date"].apply(extract_year)
    meajor_clean["year_bucket"] = year_bucket_series(meajor_clean["year"])
    naz["year"] = naz["date"].apply(extract_year)
    naz["year_bucket"] = year_bucket_series(naz["year"])

    # Nazario.csv check (single-class phishing subset of Nazario_5)
    naz_raw_hashes = set(naz_raw["body"].apply(body_norm_hash))
    naz_raw_in_naz5 = len(naz_raw_hashes & naz_hashes)

    audit = {
        "meajor": {
            "raw_rows": meajor_total_raw,
            "null_label_rows": meajor_null_label,
            "null_body_rows": meajor_null_body,
            "label_conflict_rows_dropped": meajor_conflict_rows,
            "label_conflict_unique_bodies": len(conflict_hashes),
            "intra_dataset_dups_removed": meajor_dups_removed,
            "cross_dataset_overlap_with_nazario5_removed": cross_overlap_removed,
            "clean_unique_rows": int(len(meajor_clean)),
            "label_distribution": {str(k): int(v) for k, v in meajor_clean["label"].value_counts().sort_index().items()},
            "source_distribution": {str(k): int(v) for k, v in meajor_clean["source"].value_counts().items()},
            "source_by_label": {
                str(src): {str(lbl): int(cnt) for lbl, cnt in grp["label"].value_counts().sort_index().items()}
                for src, grp in meajor_clean.groupby("source")
            },
            "year_bucket_by_label": {
                str(b): {str(lbl): int(cnt) for lbl, cnt in grp["label"].value_counts().sort_index().items()}
                for b, grp in meajor_clean.groupby("year_bucket")
            },
            "valid_year_rows": int(meajor_clean["year"].notna().sum()),
            "malformed_or_missing_year_rows": int(meajor_clean["year"].isna().sum()),
            "language_top5": {str(k): int(v) for k, v in meajor_clean["language"].value_counts().head(5).items()},
        },
        "nazario_raw": {
            "raw_rows": int(len(naz_raw)),
            "label_distribution": {str(k): int(v) for k, v in naz_raw["label"].value_counts().sort_index().items()},
            "unique_norm_bodies": len(naz_raw_hashes),
            "overlap_with_nazario5_proc": naz_raw_in_naz5,
            "note": "Single-class phishing-only subset; excluded from independent evaluation.",
        },
        "nazario_5_raw": {
            "raw_rows": int(len(naz5_raw)),
            "label_distribution": {str(k): int(v) for k, v in naz5_raw["label"].value_counts().sort_index().items()},
        },
        "nazario_5_processed": {
            "rows": int(len(naz)),
            "label_distribution": {str(k): int(v) for k, v in naz["label"].value_counts().sort_index().items()},
            "year_bucket_by_label": {
                str(b): {str(lbl): int(cnt) for lbl, cnt in grp["label"].value_counts().sort_index().items()}
                for b, grp in naz.groupby("year_bucket")
            },
            "valid_year_rows": int(naz["year"].notna().sum()),
            "malformed_or_missing_year_rows": int(naz["year"].isna().sum()),
            "temporal_confounding_warning": "Legitimate emails are predominantly 2001-2008; phishing emails are predominantly 2015-2022.",
        },
        "cross_dataset": {
            "normalized_body_overlap_excluded_from_meajor": cross_overlap_removed,
            "shared_non_empty_subjects": subj_overlap_count,
        },
    }
    return meajor_clean, naz, audit


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    meajor, naz5, audit = load_and_audit()
    print(f"    MeAJOR clean unique (Nazario overlap excluded): {len(meajor):,} | Nazario_5: {len(naz5):,}")

    # Load read-only production v2 model
    print("[2/5] Loading read-only production v2 model for baseline comparison...")
    prod_tfidf = joblib.load(PROD_V2_TFIDF_PATH)
    prod_model = joblib.load(PROD_V2_MODEL_PATH)
    prod_vocab_size = int(len(prod_tfidf.vocabulary_))

    # ------------------------------------------------------------------
    # Regime A: MeAJOR Source-Separated (train trec5+trec6 -> test trec7)
    # ------------------------------------------------------------------
    print("[3/5] Training & evaluating Regime A (MeAJOR trec5+trec6 -> held-out trec7)...")
    tr_a = meajor[meajor["source"].isin(["trec5", "trec6"])].copy()
    te_a = meajor[meajor["source"] == "trec7"].copy()
    # Defensive assertion: zero normalized-body overlap between train and test
    assert len(set(tr_a["body_sha256_norm"]) & set(te_a["body_sha256_norm"])) == 0

    vec_a = make_vectorizer()
    X_tr_a = vec_a.fit_transform(tr_a["text"].tolist())
    y_tr_a = tr_a["label"].to_numpy()
    te_a_texts = te_a["text"].tolist()
    y_te_a = te_a["label"].to_numpy()

    regime_a_results: Dict[str, Any] = {
        "description": "Train on MeAJOR trec5+trec6; evaluate on held-out source trec7 (zero body overlap).",
        "train_n": int(len(tr_a)),
        "test_n": int(len(te_a)),
        "train_labels": {str(k): int(v) for k, v in tr_a["label"].value_counts().sort_index().items()},
        "test_labels": {str(k): int(v) for k, v in te_a["label"].value_counts().sort_index().items()},
        "vocab_size": int(len(vec_a.vocabulary_)),
        "models": {},
    }

    # Production v2 on trec7
    p_metrics_a, _ = eval_pair(prod_tfidf, prod_model, te_a_texts, y_te_a)
    p_metrics_a["vocab_size"] = prod_vocab_size
    p_metrics_a["artifact_size_bytes"] = int(PROD_V2_MODEL_PATH.stat().st_size + PROD_V2_TFIDF_PATH.stat().st_size)
    regime_a_results["models"]["production_v2_baseline"] = p_metrics_a

    for name, est in build_estimators(SEED).items():
        t0 = time.perf_counter()
        est.fit(X_tr_a, y_tr_a)
        fit_s = time.perf_counter() - t0
        m, _ = eval_pair(vec_a, est, te_a_texts, y_te_a)
        m["train_seconds"] = round(float(fit_s), 3)
        m["vocab_size"] = int(len(vec_a.vocabulary_))
        regime_a_results["models"][name] = m
        print(f"    [A] {name}: F1={m['f1']:.4f} ROC-AUC={m['roc_auc']:.4f} FPR={m['fpr']:.4f} FNR={m['fnr']:.4f}")

    # ------------------------------------------------------------------
    # Regime B: Cross-Dataset (train full dedup MeAJOR -> eval Nazario_5)
    # ------------------------------------------------------------------
    print("[4/5] Training & evaluating Regime B (full MeAJOR -> independent Nazario_5)...")
    assert len(set(meajor["body_sha256_norm"]) & set(naz5["body_sha256_norm"])) == 0

    vec_b = make_vectorizer()
    X_tr_b = vec_b.fit_transform(meajor["text"].tolist())
    y_tr_b = meajor["label"].to_numpy()
    te_b_texts = naz5["text"].tolist()
    y_te_b = naz5["label"].to_numpy()

    vec_b_path = MODEL_DIR / "email_tfidf_meajor_v1.pkl"
    joblib.dump(vec_b, vec_b_path)

    regime_b_results: Dict[str, Any] = {
        "description": "Train on full deduplicated MeAJOR (trec5+trec6+trec7, Nazario_5 overlap excluded); evaluate independently on Nazario_5.",
        "train_n": int(len(meajor)),
        "test_n": int(len(naz5)),
        "train_labels": {str(k): int(v) for k, v in meajor["label"].value_counts().sort_index().items()},
        "test_labels": {str(k): int(v) for k, v in naz5["label"].value_counts().sort_index().items()},
        "vocab_size": int(len(vec_b.vocabulary_)),
        "models": {},
        "error_analysis": {},
    }

    # Production v2 on Nazario_5
    p_metrics_b, p_probs_b = eval_pair(prod_tfidf, prod_model, te_b_texts, y_te_b)
    p_metrics_b["vocab_size"] = prod_vocab_size
    p_metrics_b["artifact_size_bytes"] = int(PROD_V2_MODEL_PATH.stat().st_size + PROD_V2_TFIDF_PATH.stat().st_size)
    regime_b_results["models"]["production_v2_baseline"] = p_metrics_b
    regime_b_results["error_analysis"]["production_v2_baseline"] = structural_error_profile(naz5, y_te_b, p_probs_b)

    saved_artifacts: List[Dict[str, Any]] = [
        {
            "name": "email_tfidf_meajor_v1.pkl",
            "path": str(vec_b_path.relative_to(REPO_ROOT)),
            "role": "candidate_tfidf_vectorizer",
            "sha256": sha256_file(vec_b_path),
            "size_bytes": int(vec_b_path.stat().st_size),
            "vocab_size": int(len(vec_b.vocabulary_)),
        }
    ]

    for name, est in build_estimators(SEED).items():
        t0 = time.perf_counter()
        est.fit(X_tr_b, y_tr_b)
        fit_s = time.perf_counter() - t0
        m, probs_b = eval_pair(vec_b, est, te_b_texts, y_te_b)
        model_path = MODEL_DIR / f"{name}_meajor.pkl"
        joblib.dump(est, model_path)
        total_bytes = int(model_path.stat().st_size + vec_b_path.stat().st_size)
        m["train_seconds"] = round(float(fit_s), 3)
        m["vocab_size"] = int(len(vec_b.vocabulary_))
        m["artifact_size_bytes"] = total_bytes
        regime_b_results["models"][name] = m
        regime_b_results["error_analysis"][name] = structural_error_profile(naz5, y_te_b, probs_b)
        saved_artifacts.append(
            {
                "name": model_path.name,
                "path": str(model_path.relative_to(REPO_ROOT)),
                "role": "candidate_email_classifier",
                "estimator": name,
                "sha256": sha256_file(model_path),
                "size_bytes": int(model_path.stat().st_size),
                "metrics_on_nazario5": m,
            }
        )
        print(f"    [B] {name}: F1={m['f1']:.4f} ROC-AUC={m['roc_auc']:.4f} FPR={m['fpr']:.4f} FNR={m['fnr']:.4f} 0-vec={m['zero_vector_rate']:.4f}")

    # ------------------------------------------------------------------
    # Regime C: Nazario_5 diagnostic stratified 80/20 (TEMPORALLY CONFOUNDED)
    # ------------------------------------------------------------------
    print("[5/5] Running diagnostic Regime C (Nazario_5 80/20 — flagged TEMPORALLY CONFOUNDED)...")
    tr_c, te_c = train_test_split(
        naz5, test_size=0.2, random_state=SEED, stratify=naz5["label"]
    )
    vec_c = make_vectorizer()
    X_tr_c = vec_c.fit_transform(tr_c["text"].tolist())
    y_tr_c = tr_c["label"].to_numpy()
    te_c_texts = te_c["text"].tolist()
    y_te_c = te_c["label"].to_numpy()

    regime_c_results: Dict[str, Any] = {
        "description": "DIAGNOSTIC ONLY — TEMPORALLY CONFOUNDED (legit 2001-2008 vs phishing 2015-2022). NOT an unbiased evaluation.",
        "train_n": int(len(tr_c)),
        "test_n": int(len(te_c)),
        "vocab_size": int(len(vec_c.vocabulary_)),
        "models": {},
    }
    for name, est in build_estimators(SEED).items():
        est.fit(X_tr_c, y_tr_c)
        m, _ = eval_pair(vec_c, est, te_c_texts, y_te_c)
        regime_c_results["models"][name] = m
        print(f"    [C-CONFOUNDED] {name}: F1={m['f1']:.4f} ROC-AUC={m['roc_auc']:.4f}")

    # Production artifacts integrity snapshot
    prod_manifest = json.loads(PROD_MANIFEST_PATH.read_text())
    prod_checks = []
    for entry in prod_manifest["artifacts"]:
        if "email" in entry["filename"]:
            p = REPO_ROOT / "artifacts" / entry["subfolder"] / entry["filename"]
            actual = sha256_file(p)
            prod_checks.append(
                {
                    "filename": entry["filename"],
                    "expected_sha256": entry["sha256"],
                    "actual_sha256": actual,
                    "match": actual == entry["sha256"],
                }
            )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "sklearn": sklearn.__version__,
            "joblib": joblib.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
        },
        "dataset_audit": audit,
        "regime_a_meajor_source_separated": regime_a_results,
        "regime_b_cross_dataset_meajor_to_nazario5": regime_b_results,
        "regime_c_nazario5_diagnostic_confounded": regime_c_results,
        "saved_artifacts": saved_artifacts,
        "production_email_artifact_integrity": prod_checks,
        "decision": "RESEARCH_ONLY_NEEDS_MODERN_INDEPENDENT_DATA",
    }

    out_json = METRICS_DIR / "evaluation_results.json"
    out_json.write_text(json.dumps(summary, indent=2))
    print(f"\nDone. Metrics written to {out_json.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
