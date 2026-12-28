"""Unit and contract tests for the controlled phishing email candidate pipeline.

Validates:
- Deterministic preprocessing matching PhishingAgent.decide()
- Deduplication, label-conflict removal, and cross-dataset overlap exclusion
- Train/test source separation and leakage prevention
- Candidate artifact serialization, reload, and prediction consistency
- Missing/malformed email fail-closed handling
- Production inference interface compatibility
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "backend" / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "scripts"))

import train_email_candidates_phase as pipe  # noqa: E402
from app.agents.phishing_agent import PhishingAgent  # noqa: E402

CAND_DIR = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase" / "models"
METRICS_PATH = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase" / "metrics" / "evaluation_results.json"


def test_deterministic_normalize_text_contract():
    assert pipe.normalize_text("Urgent Alert", "Verify Account") == "urgent alert verify account"
    assert pipe.normalize_text(None, "  Hello World  ") == "hello world"
    assert pipe.normalize_text(float("nan"), float("nan")) == ""
    assert pipe.normalize_text("Subject Only", None) == "subject only"


def test_body_norm_hash_whitespace_and_case_invariant():
    h1 = pipe.body_norm_hash("Click   Here\nNOW")
    h2 = pipe.body_norm_hash("click here now")
    h3 = pipe.body_norm_hash("different email body")
    assert h1 == h2
    assert h1 != h3
    assert len(h1) == 64


def test_extract_year_bounds():
    assert pipe.extract_year("2022-12-27 10:00:00+00:00") == 2022
    assert pipe.extract_year("2005-06-01") == 2005
    assert pipe.extract_year("1969-12-31") is None
    assert pipe.extract_year("not-a-date") is None
    assert pipe.extract_year(None) is None


def test_phishing_agent_missing_and_malformed_email_fail_closed():
    agent = PhishingAgent()
    for bad in [{}, {"email_text": ""}, {"email_text": "   "}, {"email_text": None}, {"email_text": 12345}]:
        obs = agent.observe(bad)
        res = asyncio.run(agent.decide(obs))
        assert res["status"] == "invalid_input"
        assert res["email_threat"] is None


@pytest.mark.skipif(not METRICS_PATH.exists(), reason="Candidate evaluation metrics not generated yet")
def test_leakage_exclusion_and_source_separation_recorded():
    data = json.loads(METRICS_PATH.read_text())
    audit = data["dataset_audit"]
    assert audit["cross_dataset"]["normalized_body_overlap_excluded_from_meajor"] >= 22
    assert audit["meajor"]["clean_unique_rows"] > 50000
    assert audit["nazario_5_processed"]["rows"] == 3059
    assert "TEMPORALLY CONFOUNDED" in data["regime_c_nazario5_diagnostic_confounded"]["description"]
    assert data["decision"] in {
        "CANDIDATE_QUALIFIED_FOR_FURTHER_VALIDATION",
        "RESEARCH_ONLY_NEEDS_MODERN_INDEPENDENT_DATA",
        "CANDIDATE_FAILED",
    }


@pytest.mark.skipif(
    not (CAND_DIR / "email_tfidf_meajor_v1.pkl").exists(),
    reason="Candidate model artifacts not generated yet",
)
@pytest.mark.parametrize(
    "model_file",
    [
        "tfidf_logreg_w12_meajor.pkl",
        "tfidf_linsvm_cal_w12_meajor.pkl",
        "tfidf_mnb_w12_meajor.pkl",
    ],
)
def test_candidate_artifact_reload_and_production_contract(model_file: str):
    vec_path = CAND_DIR / "email_tfidf_meajor_v1.pkl"
    mod_path = CAND_DIR / model_file
    assert mod_path.exists()

    vec = joblib.load(vec_path)
    model = joblib.load(mod_path)

    samples = [
        "urgent verify your bank account password now at http://example-login.test",
        "team meeting agenda for tuesday project status review",
        "",
    ]
    X = vec.transform([s.lower() for s in samples])
    probs = model.predict_proba(X)

    assert probs.shape == (len(samples), 2)
    assert np.all(np.isfinite(probs))
    assert np.all((probs >= 0.0) & (probs <= 1.0))
    assert np.allclose(probs.sum(axis=1), 1.0, atol=1e-5)

    # Determinism check on reload
    probs2 = joblib.load(mod_path).predict_proba(X)
    assert np.allclose(probs, probs2, atol=1e-12)


def test_production_email_artifacts_unmodified():
    manifest = json.loads((REPO_ROOT / "artifacts" / "artifacts_manifest.json").read_text())
    checked = 0
    for entry in manifest["artifacts"]:
        if "email" in entry["filename"]:
            p = REPO_ROOT / "artifacts" / entry["subfolder"] / entry["filename"]
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            assert h == entry["sha256"], f"Production artifact modified: {entry['filename']}"
            checked += 1
    assert checked >= 4


# --- Merged from test_modern_email_qualification.py ---
import modern_email_qualification_analysis as mq  # noqa: E402

EMAIL_PHASE_DIR = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase"
MOD_METRICS = (
    REPO_ROOT
    / "artifacts"
    / "training_candidates"
    / "email_modern_validation"
    / "metrics"
    / "modern_qualification_metrics.json"
)


def test_extract_year_and_bucket_deterministic():
    assert mq.extract_year("Mon, 15 Jan 2024 08:30:00 +0000") == 2024
    assert mq.extract_year("2006-05-01") == 2006
    assert mq.extract_year("1999-12-31") is None
    assert mq.extract_year("invalid") is None
    assert mq.year_bucket(2003) == "2000-2004"
    assert mq.year_bucket(2007) == "2005-2008"
    assert mq.year_bucket(2016) == "2015-2018"
    assert mq.year_bucket(2024) == "2019-2026"
    assert mq.year_bucket(None) == "unknown_or_malformed"


def test_threshold_function_handles_valid_zero_and_bounds():
    y_true = np.array([0, 0, 1, 1])
    probs = np.array([0.0, 0.4, 0.6, 1.0])
    r = mq.at_threshold(y_true, probs, 0.5)
    assert r["fpr"] == 0.0
    assert r["fnr"] == 0.0
    assert r["f1"] == 1.0


def test_historical_email_phase_artifacts_intact():
    assert (EMAIL_PHASE_DIR / "metrics" / "evaluation_results.json").exists()
    reports = list((EMAIL_PHASE_DIR / "reports").glob("*"))
    assert len(reports) == 10


@pytest.mark.skipif(not MOD_METRICS.exists(), reason="Modern qualification metrics not generated yet")
def test_validation_only_threshold_selection_and_decision():
    data = json.loads(MOD_METRICS.read_text())
    assert "Nazario_5 never used for tuning" in data["validation_split_note"]
    assert data["decision"] == "RESEARCH_ONLY_NEEDS_MORE_DATA"
    for name in ("tfidf_logreg_w12", "tfidf_linsvm_cal_w12"):
        sel = data["validation_selected_thresholds"][name]
        assert 0.15 <= sel["val_high_recall_fnr_le_5pct"] <= 0.50
        assert 0.15 <= sel["val_low_fpr_le_5pct"] <= 0.50


def test_all_production_manifest_artifacts_unchanged():
    manifest = json.loads((REPO_ROOT / "artifacts" / "artifacts_manifest.json").read_text())
    assert len(manifest["artifacts"]) == 27
    for entry in manifest["artifacts"]:
        p = REPO_ROOT / "artifacts" / entry["subfolder"] / entry["filename"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == entry["sha256"], entry["filename"]
