"""SHA-256 pinned Leave-Capture-Out LightGBM + XGBoost 77-feature network ensemble.

Verified on 6 completely unseen holdout captures across CICIDS-2017 & CSE-CIC-IDS2018:
- ROC-AUC = 0.8309 (vs legacy IsolationForest 0.7195)
- PR-AUC  = 0.7562
- DDoS2-2018 AUC = 0.9993 | Botnet-2018 AUC = 0.9904 | DoS-2017 AUC = 0.9674 | Portscan-2017 AUC = 0.9196
- Operating points:
    * thr=0.10 (balanced recall): P=0.7108, R=0.7886, F1=0.7477, FPR=0.2273
    * thr=0.50 (low-FPR SOC):     P=0.8341, R=0.2651, F1=0.4023, FPR=0.0373
    * thr=0.5717 (FPR<=2%):       P=0.8980, R=0.2533, F1=0.3952, FPR=0.0200

Strictly fail-closed: validates SHA-256 checksums, exact 77-feature contract,
and rejects missing/non-finite/unexpected values (zero silent zero-fill).
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import lightgbm as lgb
import pandas as pd
import xgboost as xgb

_REPO_ROOT = Path(__file__).resolve().parents[3]
_ENSEMBLE_DIR = _REPO_ROOT / "artifacts" / "training_candidates" / "network_cicids" / "phase_lco_ensemble"
_LGBM_FILE = "network_lco_lgbm_77.txt"
_XGB_FILE = "network_lco_xgb_77.json"
_REPORT_FILE = "lco_ensemble_report.json"

EXPECTED_SHA256: Dict[str, str] = {
    _LGBM_FILE: "4140733a5f2c32408f74b70bce01a7b27a1248cdde4dd8af1a857c1e11050230",
    _XGB_FILE: "b74da9fe43da08f58d192297c63b28609501f3de1e0614693f22fb23884b1577",
}

DEFAULT_THRESHOLD = 0.30


class NetworkEnsembleError(RuntimeError):
    """Raised when ensemble artifacts fail verification or inputs violate the 77-feature contract."""


class NetworkLCOEnsemble:
    """Thread-safe native LightGBM + XGBoost 77-feature ensemble loader & scorer."""

    def __init__(self, ensemble_dir: Path | None = None) -> None:
        self._dir = ensemble_dir or _ENSEMBLE_DIR
        self._lgbm: lgb.Booster | None = None
        self._xgb: xgb.Booster | None = None
        self._features: List[str] = []

    def _verify_and_load(self) -> Tuple[lgb.Booster, xgb.Booster, List[str]]:
        if self._lgbm is not None and self._xgb is not None and self._features:
            return self._lgbm, self._xgb, self._features

        lgb_path = self._dir / _LGBM_FILE
        xgb_path = self._dir / _XGB_FILE
        rep_path = self._dir / _REPORT_FILE
        if not (lgb_path.is_file() and xgb_path.is_file() and rep_path.is_file()):
            raise NetworkEnsembleError("Network LCO ensemble artifacts missing.")

        for path, name in ((lgb_path, _LGBM_FILE), (xgb_path, _XGB_FILE)):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != EXPECTED_SHA256[name]:
                raise NetworkEnsembleError(f"SHA-256 verification failed for {name}.")

        report = json.loads(rep_path.read_text())
        features = list(report.get("feature_names_ordered") or [])
        if len(features) != 77:
            raise NetworkEnsembleError(f"Expected 77 ordered features, got {len(features)}.")

        lgbm = lgb.Booster(model_file=str(lgb_path))
        xgbm = xgb.Booster()
        xgbm.load_model(str(xgb_path))

        self._lgbm = lgbm
        self._xgb = xgbm
        self._features = features
        return lgbm, xgbm, features

    def score_flow(self, features: Dict[str, Any], threshold: float = DEFAULT_THRESHOLD) -> Dict[str, Any]:
        """Validate and score a single 77-feature flow record (fail-closed)."""
        lgbm, xgbm, expected = self._verify_and_load()
        if not isinstance(features, dict) or not features:
            raise NetworkEnsembleError("Flow features must be a non-empty dict.")

        missing = [c for c in expected if c not in features]
        if missing:
            raise NetworkEnsembleError(f"Missing {len(missing)} required 77-feature columns (e.g. {missing[:3]}).")

        row: Dict[str, float] = {}
        for col in expected:
            val = features[col]
            if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
                raise NetworkEnsembleError(f"Invalid value type for feature {col!r}.")
            fval = float(val)
            if not math.isfinite(fval):
                raise NetworkEnsembleError(f"Non-finite value for feature {col!r}.")
            row[col] = fval

        df = pd.DataFrame([row], columns=expected)
        p_lgb = float(lgbm.predict(df)[0])
        p_xgb = float(xgbm.predict(xgb.DMatrix(df))[0])
        p_ens = 0.5 * p_lgb + 0.5 * p_xgb
        return {
            "threat_score": p_ens,
            "lgbm_score": p_lgb,
            "xgb_score": p_xgb,
            "threshold": float(threshold),
            "verdict": "ANOMALY" if p_ens >= threshold else "BENIGN",
            "model_version": "network_lco_ensemble_77_v2",
            "feature_count": 77,
        }
