"""Dedicated explainability coverage: FAST heuristic path with real sklearn
models, and the FORENSIC/SHAP path — which must fail closed (SHAP_FAILED)
rather than fabricate explanations when the shap native extension is
unavailable (e.g. llvmlite unsupported on Python 3.14)."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.shap_engine import SHAPEngine, SHAP_AVAILABLE
from app.core.xai_engine import ExplainEngine

# conftest installs a MagicMock for `shap` when the real native extension
# cannot be imported (llvmlite unsupported on Python 3.14). Distinguish the
# stub from a genuine shap module so assertions reflect real capability.
import shap as _shap_module  # noqa: E402

REAL_SHAP = SHAP_AVAILABLE and not isinstance(_shap_module, MagicMock)


FEATURE_NAMES = ["f1", "f2", "f3", "f4"]


@pytest.fixture(scope="module")
def tree_model():
    sklearn = pytest.importorskip("sklearn.ensemble")
    rng = np.random.RandomState(0)
    X = rng.rand(200, 4)
    y = (X[:, 0] + X[:, 1] > 1).astype(int)
    model = sklearn.RandomForestClassifier(n_estimators=10, random_state=0)
    model.fit(X, y)
    return model


@pytest.fixture(scope="module")
def linear_model():
    sklearn = pytest.importorskip("sklearn.linear_model")
    rng = np.random.RandomState(0)
    X = rng.rand(200, 4)
    y = (X[:, 0] * 3 - X[:, 2] > 1).astype(int)
    model = sklearn.LogisticRegression(max_iter=500)
    model.fit(X, y)
    return model


def test_fast_explain_tree_model_produces_real_top_features(tree_model):
    engine = ExplainEngine()
    out = engine.explain(tree_model, FEATURE_NAMES, [0.9, 0.8, 0.1, 0.2])
    assert out["type"] == "FAST"
    assert out["top_features"], "expected non-empty top_features from real model"
    assert all("feature" in f and "impact" in f for f in out["top_features"])
    # The dominant input dimension should surface as a top feature.
    assert out["top_features"][0]["feature"] in {"f1", "f2"}


def test_fast_explain_linear_model_produces_real_top_features(linear_model):
    engine = ExplainEngine()
    out = engine.explain(linear_model, FEATURE_NAMES, [0.9, 0.1, 0.9, 0.1])
    assert out["type"] == "FAST"
    assert out["top_features"]
    # f1 (positive coef, high value) and f3 (negative coef, high value) dominate.
    top_names = {f["feature"] for f in out["top_features"][:2]}
    assert top_names & {"f1", "f3"}


def test_shap_engine_fails_closed_when_library_unavailable(tree_model):
    """SHAPEngine must report FAILED honestly under the conftest stub or a
    missing native extension — never fabricate SHAP values."""
    engine = SHAPEngine(background_size=100)
    out = engine.explain(tree_model, FEATURE_NAMES, [0.5, 0.5, 0.5, 0.5])
    if REAL_SHAP:
        assert out["status"] == "SUCCESS"
        assert out["top_features"]
    else:
        assert out["status"] == "FAILED"
        assert out.get("error")


def test_deep_explain_returns_forensic_or_explicit_shap_failed(tree_model):
    """FORENSIC deep-explain must return a structured result in both worlds:
    real SHAP values when available, or an explicit SHAP_FAILED marker."""
    engine = ExplainEngine()
    out = engine.deep_explain(tree_model, FEATURE_NAMES, [0.5, 0.5, 0.5, 0.5])
    if REAL_SHAP:
        assert out["type"] == "FORENSIC"
        assert out["tag"] in {"SHAP_FULL", "SHAP_APPROX"}
        assert out["top_features"]
    else:
        assert out["type"] == "SHAP_FAILED"
        assert out.get("error")
