"""Unit tests for SHA-256 pinned Leave-Capture-Out LightGBM+XGBoost 77-feature network ensemble."""
import json
from pathlib import Path

import pytest

from app.services.network_lco_ensemble import (
    EXPECTED_SHA256,
    NetworkEnsembleError,
    NetworkLCOEnsemble,
)


def test_ensemble_loads_verifies_sha256_and_scores_valid_flow():
    ens = NetworkLCOEnsemble()
    rep = json.loads(
        Path("artifacts/training_candidates/network_cicids/phase_lco_ensemble/lco_ensemble_report.json").read_text()
    )
    sample = {col: 0.0 for col in rep["feature_names_ordered"]}
    res = ens.score_flow(sample, threshold=0.30)
    assert res["model_version"] == "network_lco_ensemble_77_v2"
    assert res["feature_count"] == 77
    assert 0.0 <= res["threat_score"] <= 1.0
    assert res["verdict"] in ("ANOMALY", "BENIGN")


def test_ensemble_rejects_missing_or_non_finite_features():
    ens = NetworkLCOEnsemble()
    rep = json.loads(
        Path("artifacts/training_candidates/network_cicids/phase_lco_ensemble/lco_ensemble_report.json").read_text()
    )
    cols = rep["feature_names_ordered"]
    with pytest.raises(NetworkEnsembleError, match="Missing"):
        ens.score_flow({cols[0]: 1.0})

    bad = {col: 0.0 for col in cols}
    bad[cols[0]] = float("nan")
    with pytest.raises(NetworkEnsembleError, match="Non-finite"):
        ens.score_flow(bad)


def test_ensemble_fails_closed_on_sha256_mismatch(monkeypatch):
    monkeypatch.setitem(EXPECTED_SHA256, "network_lco_lgbm_77.txt", "0" * 64)
    ens = NetworkLCOEnsemble()
    with pytest.raises(NetworkEnsembleError, match="SHA-256 verification failed"):
        ens.score_flow({"Protocol": 6.0})
