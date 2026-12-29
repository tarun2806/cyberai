"""Phase 31 audit: Phase 30 candidate reproducibility, nested group-aware calibration,
operating-point FPR sweep, rare attack-family sufficiency, and group-level bootstrap uncertainty.

Strictly read-only on production artifacts and Phase 27-30 reports.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import sklearn
import xgboost as xgb
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

REPO = Path("/Users/pc/Documents/My Projects/CyberAi")
sys.path.insert(0, str(REPO / "backend"))

from training.network.cicids_diagnostics import (  # noqa: E402
    compute_binary_metrics,
    compute_ece,
    compute_score_summary,
    extract_positive_proba,
    map_attack_families,
    map_binary_labels,
    select_threshold_validation_only,
)
from training.network.phase30_group_pipeline import (  # noqa: E402
    CAPTURE_DAY_GROUP_MAP,
    fit_and_apply_calibrator,
    verify_group_disjoint,
)

D17 = REPO / "data/network/cicids/cicids2017_no_metadata"
D18 = REPO / "data/network/cicids/cse_cic_ids2018_no_metadata"
CONTRACT = REPO / "data/dataset_registry/feature_contracts/network_cicids_77feat_contract.json"
P30_DIR = REPO / "artifacts/training_candidates/network_cicids/phase30"
P30_MODEL = P30_DIR / "best_capture_aware_candidate.joblib"
P30_REPORT = P30_DIR / "phase30_experiment_report.json"
OUT_JSON = P30_DIR / "phase31_audit_report.json"

MAX_PER_FILE = 25000


def _sub(df: pd.DataFrame, k: int, rng: np.random.Generator) -> pd.DataFrame:
    return df if len(df) <= k else df.iloc[np.sort(rng.choice(len(df), size=k, replace=False))]


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _group_bootstrap_ci(
    y: np.ndarray,
    p: np.ndarray,
    groups: np.ndarray,
    thr: float,
    *,
    n_boot: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    """Resample entire capture-day groups (with replacement) to avoid flow-level independence fallacy."""
    uniq = np.unique(groups)
    rng = np.random.default_rng(seed)
    aucs, prs, recs, fprs, briers = [], [], [], [], []
    by_g = {g: np.where(groups == g)[0] for g in uniq}
    for _ in range(n_boot):
        drawn = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([by_g[g] for g in drawn])
        yb, pb = y[idx], p[idx]
        if np.unique(yb).size < 2:
            continue
        aucs.append(float(roc_auc_score(yb, pb)))
        prs.append(float(average_precision_score(yb, pb)))
        pred = (pb >= thr).astype(int)
        recs.append(float(pred[yb == 1].mean()))
        fprs.append(float(pred[yb == 0].mean()))
        briers.append(float(brier_score_loss(yb, np.clip(pb, 0.0, 1.0))))

    def _ci(vals: List[float]) -> Dict[str, float]:
        a = np.asarray(vals, dtype=np.float64)
        return {
            "mean": round(float(a.mean()), 4),
            "p05": round(float(np.percentile(a, 5)), 4),
            "p95": round(float(np.percentile(a, 95)), 4),
        }

    return {
        "n_groups": int(len(uniq)),
        "n_boot_valid": len(aucs),
        "roc_auc": _ci(aucs),
        "pr_auc": _ci(prs),
        "recall": _ci(recs),
        "fpr": _ci(fprs),
        "brier": _ci(briers),
    }


def main() -> None:
    p30 = json.loads(P30_REPORT.read_text())
    contract = json.loads(CONTRACT.read_text())
    features: List[str] = contract["features_ordered"]
    model_sha = _sha256(P30_MODEL)
    expected_sha = p30["best_experimental_candidate"]["artifact_sha256"]
    assert model_sha == expected_sha, f"Phase 30 model SHA mismatch: {model_sha} != {expected_sha}"

    # 1. Inspect saved Phase 30 candidate artifact (trusted local artifact created in Phase 30)
    mdl = joblib.load(P30_MODEL)
    artifact_audit = {
        "file": P30_MODEL.name,
        "sha256": model_sha,
        "sha256_matches_phase30_manifest": True,
        "model_class": f"{type(mdl).__module__}.{type(mdl).__name__}",
        "n_features_in": int(getattr(mdl, "n_features_in_", -1)),
        "classes": [int(c) for c in mdl.classes_],
        "preprocessing_embedded": False,
        "calibration_embedded": False,
        "threshold_embedded": False,
        "params": {k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v)) for k, v in mdl.get_params().items()},
        "training_config": p30["best_experimental_candidate"]["config"]["train_mode"],
        "feature_config": p30["best_experimental_candidate"]["config"]["feature_config"],
    }
    print(f"=== ARTIFACT AUDIT: {artifact_audit['model_class']} (n_feat={artifact_audit['n_features_in']}, sha_match=True) ===")
    print(f"  embedded: prep={artifact_audit['preprocessing_embedded']}, cal={artifact_audit['calibration_embedded']}, thr={artifact_audit['threshold_embedded']}")

    # 2. Reload EXACT Phase 30 deterministic data (seed=42, MAX_PER_FILE=25000)
    rng = np.random.default_rng(42)
    frames = []
    for ds_id, folder in (("CICIDS2017", D17), ("CSE_CIC_IDS2018", D18)):
        for fp in sorted(folder.glob("*.parquet")):
            df_full = pd.read_parquet(fp)
            lcol = "Label" if "Label" in df_full.columns else "label"
            sub = _sub(df_full, MAX_PER_FILE, rng).copy()
            sub["_dataset"] = ds_id
            sub["_group"] = CAPTURE_DAY_GROUP_MAP[fp.name]
            sub["_y"] = (sub[lcol].astype(str).str.strip().str.lower() != "benign").astype(int)
            sub["_fam"] = map_attack_families(sub[lcol].tolist(), strict=True)
            frames.append(sub)
    data = pd.concat(frames, ignore_index=True)

    train_groups = p30["split_groups"]["train_all"]
    val_groups = p30["split_groups"]["val_calibration"]
    eval_groups = p30["split_groups"]["eval_dev_holdout"]
    verify_group_disjoint(train_groups, val_groups, eval_groups)

    def _x(mask: np.ndarray) -> np.ndarray:
        return data.loc[mask, features].replace([np.inf, -np.inf], np.nan).fillna(0.0).to_numpy(dtype=np.float32)

    m_tr = data["_group"].isin(train_groups).to_numpy()
    m_va = data["_group"].isin(val_groups).to_numpy()
    m_ev = data["_group"].isin(eval_groups).to_numpy()

    X_va, y_va, g_va = _x(m_va), data.loc[m_va, "_y"].to_numpy(), data.loc[m_va, "_group"].to_numpy()
    X_ev, y_ev, g_ev = _x(m_ev), data.loc[m_ev, "_y"].to_numpy(), data.loc[m_ev, "_group"].to_numpy()
    fam_ev = data.loc[m_ev, "_fam"].to_numpy()
    fam_tr = data.loc[m_tr, "_fam"].to_numpy()
    g_tr = data.loc[m_tr, "_group"].to_numpy()
    fam_va = data.loc[m_va, "_fam"].to_numpy()

    # 3. Reproduce Phase 30 saved candidate predictions exactly
    p_va = extract_positive_proba(mdl.predict_proba(X_va), mdl.classes_)
    p_ev = extract_positive_proba(mdl.predict_proba(X_ev), mdl.classes_)
    repro_raw = compute_binary_metrics(y_ev, p_ev, 0.50)
    expected_auc = p30["best_experimental_candidate"]["config"]["eval_raw_050"]["auc"]
    print(f"\n=== REPRODUCE SAVED PHASE 30 CANDIDATE (multi_balanced / A_full_77 / lgbm) ===")
    print(f"  Expected AUC={expected_auc} | Reproduced AUC={repro_raw['auc']} | diff={abs(repro_raw['auc'] - expected_auc):.6f}")
    print(f"  Raw @0.50: P={repro_raw['prec']} R={repro_raw['rec']*100:.2f}% FPR={repro_raw['fpr']*100:.2f}% Brier={repro_raw['brier']} ECE={repro_raw['ece']}")

    # 4. TRUE NESTED GROUP-AWARE CALIBRATION (separate Cal days vs Threshold-Val day!)
    #    3 rotations across the 3 val_groups: 2 days fit Platt/Iso, 1 day selects threshold, 5 eval days untouched.
    print("\n=== NESTED GROUP-AWARE CALIBRATION (2 Cal days -> 1 Thr-Val day -> 5 Eval days) ===")
    nested_results: List[Dict[str, Any]] = []
    for thr_day in val_groups:
        cal_days = [d for d in val_groups if d != thr_day]
        verify_group_disjoint(train_groups + cal_days, [thr_day], eval_groups)
        mc = np.isin(g_va, cal_days)
        mt = g_va == thr_day
        for method in ("platt", "isotonic"):
            p_thr = fit_and_apply_calibrator(p_va[mc], y_va[mc], p_va[mt], method=method)
            p_ev_cal = fit_and_apply_calibrator(p_va[mc], y_va[mc], p_ev, method=method)
            thr_sel = select_threshold_validation_only(y_va[mt], p_thr, target_fpr=0.02)
            m_ev = compute_binary_metrics(y_ev, p_ev_cal, thr_sel)
            row = {
                "method": method,
                "cal_days": cal_days,
                "thr_val_day": thr_day,
                "selected_thr": thr_sel,
                "eval_metrics": m_ev,
            }
            nested_results.append(row)
            print(
                f"  {method:8s} | cal={cal_days} -> thr_day={thr_day} (thr={thr_sel:.2f}) "
                f"| Eval AUC={m_ev['auc']:.4f} R={m_ev['rec']*100:5.2f}% FPR={m_ev['fpr']*100:5.2f}% "
                f"Brier={m_ev['brier']:.4f} ECE={m_ev['ece']:.4f}"
            )

    # 5. Operating-point FPR sweep on Platt-calibrated scores (using rotation 1: cal=[2017_Wed, 2018_02_21], thr_day=2018_03_01)
    mc0 = np.isin(g_va, ["2017_Wed", "2018_02_21"])
    mt0 = g_va == "2018_03_01"
    p_thr0 = fit_and_apply_calibrator(p_va[mc0], y_va[mc0], p_va[mt0], method="platt")
    p_ev_platt0 = fit_and_apply_calibrator(p_va[mc0], y_va[mc0], p_ev, method="platt")
    print("\n=== OPERATING-POINT FPR SWEEP (nested Platt: cal=[2017_Wed, 2018_02_21], thr_day=2018_03_01) ===")
    fpr_sweep = {}
    for target in (0.001, 0.005, 0.01, 0.02):
        t_sel = select_threshold_validation_only(y_va[mt0], p_thr0, target_fpr=target)
        m_t = compute_binary_metrics(y_ev, p_ev_platt0, t_sel)
        fpr_sweep[f"fpr_le_{target}"] = {"selected_thr": t_sel, "eval": m_t}
        print(
            f"  target FPR<={target*100:4.1f}% -> thr={t_sel:.2f} | Eval P={m_t['prec']:.4f} R={m_t['rec']*100:5.2f}% "
            f"F1={m_t['f1']:.4f} FPR={m_t['fpr']*100:5.2f}% FP={m_t['cm']['fp']} FN={m_t['cm']['fn']}"
        )

    # 6. Rare Attack-Family Data Sufficiency & Score Diagnostics
    print("\n=== RARE ATTACK-FAMILY SUFFICIENCY & SCORE DIAGNOSTICS (Eval dev holdout) ===")
    family_audit: Dict[str, Any] = {}
    all_fams = sorted((set(fam_tr) | set(fam_va) | set(fam_ev)) - {"Benign"})
    for fam in all_fams:
        tr_n = int((fam_tr == fam).sum())
        tr_g = int(len(set(g_tr[fam_tr == fam])))
        va_n = int((fam_va == fam).sum())
        va_g = int(len(set(g_va[fam_va == fam])))
        ev_m = fam_ev == fam
        ev_n = int(ev_m.sum())
        ev_g = int(len(set(g_ev[ev_m])))
        ev_scores = p_ev[ev_m]
        ev_scores_platt = p_ev_platt0[ev_m]
        if ev_n > 0:
            raw_sum = compute_score_summary(ev_scores, thresholds=(0.05, 0.50))
            platt_rec050 = round(float((ev_scores_platt >= 0.50).mean()), 4)
            platt_med = round(float(np.median(ev_scores_platt)), 4)
            status = "INSUFFICIENT_GROUPS" if (tr_g < 2 or ev_g < 1) else "MULTI_GROUP_DEV"
        else:
            raw_sum, platt_rec050, platt_med, status = None, None, None, "ABSENT_FROM_EVAL"
        family_audit[fam] = {
            "train_rows": tr_n,
            "train_capture_days": tr_g,
            "val_rows": va_n,
            "val_capture_days": va_g,
            "eval_rows": ev_n,
            "eval_capture_days": ev_g,
            "sufficiency": status,
            "eval_raw_score": raw_sum,
            "eval_platt_median": platt_med,
            "eval_platt_rec_050": platt_rec050,
        }
        print(
            f"  {fam:14s} | tr={tr_n:5d} ({tr_g}d) va={va_n:5d} ({va_g}d) ev={ev_n:5d} ({ev_g}d) "
            f"| {status:19s} | raw_med={raw_sum['median']:.4f}" if raw_sum else
            f"  {fam:14s} | tr={tr_n:5d} ({tr_g}d) va={va_n:5d} ({va_g}d) ev={ev_n:5d} ({ev_g}d) | {status}"
        )

    # 7. Group-level Bootstrap Uncertainty (n=5 capture-day groups)
    t_platt_2pct = fpr_sweep["fpr_le_0.02"]["selected_thr"]
    boot_raw = _group_bootstrap_ci(y_ev, p_ev, g_ev, 0.50, n_boot=200, seed=42)
    boot_platt = _group_bootstrap_ci(y_ev, p_ev_platt0, g_ev, t_platt_2pct, n_boot=200, seed=42)
    print("\n=== GROUP-LEVEL BOOTSTRAP 90% CI (n=5 eval capture-day groups, 200 resamples) ===")
    print(f"  Raw @0.50       : AUC={boot_raw['roc_auc']} | Rec={boot_raw['recall']} | Brier={boot_raw['brier']}")
    print(f"  Platt @{t_platt_2pct:.2f}    : AUC={boot_platt['roc_auc']} | Rec={boot_platt['recall']} | FPR={boot_platt['fpr']} | Brier={boot_platt['brier']}")

    out = {
        "phase": "31",
        "evaluation_integrity_notice": "DEVELOPMENT_EVIDENCE_ONLY: Both CICIDS-2017 and CSE-CIC-IDS2018 were examined in Phases 27-30; no untouched external holdout exists locally.",
        "phase30_calibration_leakage_finding": (
            "CONFIRMED: Phase 30 fit Platt scaling AND selected thr_platt on the SAME 3 validation/calibration capture days "
            "(2017_Wed, 2018_02_21, 2018_03_01). Raw threshold search hit floor 0.05 (2.40% recall), while Platt rescaled "
            "probabilities so thr=0.47 sat inside the attack score range (21.85% recall)."
        ),
        "artifact_audit": artifact_audit,
        "reproduction_raw_eval": repro_raw,
        "nested_group_calibration": nested_results,
        "fpr_sweep_nested_platt": fpr_sweep,
        "rare_family_audit": family_audit,
        "group_bootstrap_90ci": {
            "raw_050": boot_raw,
            "nested_platt_fpr_le_002": boot_platt,
        },
        "external_validation_requirements": [
            "Independently sourced dataset with documented provenance and permitted license",
            "Verified feature-extraction pipeline and semantic equivalence to 77-feature contract",
            "True capture-group identifiers (>=5 independent benign+attack capture days)",
            "All major attack families represented with >=2 independent capture groups each",
            "Zero prior exposure during model training, feature selection, calibration, or thresholding",
        ],
        "promotion_decision": "REJECTED_RETAIN_PRODUCTION_ISOLATION_FOREST",
    }
    OUT_JSON.write_text(json.dumps(out, indent=2))
    print(f"\nSaved Phase 31 audit report to {OUT_JSON}")


if __name__ == "__main__":
    main()
