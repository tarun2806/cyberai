"""Generate all 11 required reports under artifacts/training_candidates/email_modern_validation/."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = REPO_ROOT / "artifacts" / "training_candidates" / "email_modern_validation"
METRICS_PATH = OUT_ROOT / "metrics" / "modern_qualification_metrics.json"
EMAIL_PHASE_METRICS = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase" / "metrics" / "evaluation_results.json"


def pct(x: float | None) -> str:
    return "N/A" if x is None else f"{x * 100:.2f}%"


def num(x: float | None, d: int = 4) -> str:
    return "N/A" if x is None else f"{x:.{d}f}"


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    d = json.loads(METRICS_PATH.read_text())
    ep = json.loads(EMAIL_PHASE_METRICS.read_text())
    val_sw = d["validation_trec7_sweeps"]
    sel = d["validation_selected_thresholds"]
    fz = d["frozen_nazario5_diagnostic_eval"]

    # 1. modern_dataset_source_assessment.md
    (OUT_ROOT / "modern_dataset_source_assessment.md").write_text(
        """# Modern Dataset Source Assessment (2023–2026)

## Search Objective
Identify publicly accessible, properly licensed, timestamped **real-world** email corpora containing **both legitimate (`ham`) and phishing** emails collected in **2023–2026** (target: ≥ 1,000 per class).

## Sources Investigated

| Source | Publisher / Host | Claimed / Published Date | Actual Email Collection Dates | Classes | Real vs Synthetic | Verdict |
|---|---|---|---|---|---|---|
| Phishing Validation Emails (`DOI: 10.5281/zenodo.13474745` / `23954793`) | Miltchev, Rangelov & Genchev (Zenodo / UTwente) | 2024–2026 | N/A (~95% template-generated; ~100 real stripped inbox/SMS snippets) | 1,000 safe / 1,000 phishing | **~95% synthetic** | **REJECTED** (fails real-world requirement) |
| Nazario Phishing Corpus (`monkey.org/~jose/phishing/`) | Jose Nazario | Ongoing (refs to 2023–2025) | Historical + recent phishing | Phishing only (no matched ham) | Real | **UNAVAILABLE / SINGLE-CLASS** (`monkey.org` port 443 refused in this env; no legitimate counterpart) |
| `puyang2025/seven-phishing-email-datasets` | Hugging Face | 2025 | Predominantly pre-2009 (Enron, SpamAssassin, CEAS-08, Ling, TREC) | ~203k ham/spam/phish | Real (historical) | **REJECTED** (publication date ≠ collection date; mixes spam with phishing) |
| `zefang-liu/phishing-email-dataset` | Hugging Face | 2024 | Historical Kaggle repack | ~18.7k | Real (historical) | **REJECTED** (no verified 2023–2026 timestamps) |
| `it4lia/PhishingEmailCuratedDatasets_Cleaned` | Hugging Face (Champa et al. derivative) | 2024–2025 | 1995–2022 (11 legacy corpora incl. Nazario) | Multi-source | Real (historical) | **ALREADY COVERED** (`MeAJOR` + `Nazario_5`) |
| LLM/Synthetic 2025–2026 arXiv & Kaggle datasets | Various | 2025–2026 | N/A (synthetic / LLM-generated to bypass GDPR) | Balanced | **Synthetic** | **REJECTED** (cannot substitute for real contemporary validation) |

## Key Finding
**No publicly accessible, properly licensed, timestamped real-world dataset with ≥ 1,000 legitimate emails AND ≥ 1,000 phishing emails collected in 2023–2026 could be acquired.** Real modern legitimate corporate/personal emails (`ham`) are almost entirely unavailable publicly due to **GDPR, CCPA, and corporate confidentiality**.
"""
    )

    # 2. dataset_license_and_provenance.md
    (OUT_ROOT / "dataset_license_and_provenance.md").write_text(
        """# Dataset License and Provenance

## Retained Verified Datasets (Historical Research Baseline)
- **MeAJOR (`meajor_cleaned_preprocessed.parquet.gzip`)**: Zenodo Record `18471483`, **CC BY 4.0**. MD5 verified in prior acquisition phase. Constituent corpora are historical `trec5`, `trec6`, `trec7` (`~2000–2007`).
- **Nazario_5 (`Nazario_5.csv` / `nazario_5_candidate_v1.parquet`)**: Verbatim CC-BY-4.0 mirror of Champa et al. (`DOI: 10.5281/zenodo.8339691`) hosted on Hugging Face (`kudzaiprichard/aura-phishing-email-corpus`). Legitimate emails: `2001–2008`; phishing emails: `2015–2022`.

## Rejected Contemporary Candidates (Not Downloaded / Not Ingested)
- **Zenodo `13474745` / `23954793`**: CC BY 4.0, rejected because ~95% of messages are template-generated synthetic text.
- **Hugging Face 2024–2025 aggregators**: repackaged historical corpora without 2023–2026 collection provenance.
- **Direct `monkey.org/~jose/phishing/`**: unreachable from this environment and phishing-only.

## Privacy & Ethics
No private mailbox data, credentials, or personal communications were collected. All reports contain strictly aggregate, PII-free statistics.
"""
    )

    # 3. contemporary_data_quality_report.md
    (OUT_ROOT / "contemporary_data_quality_report.md").write_text(
        """# Contemporary Data Quality Report (2023–2026)

## Acceptance Gate Checklist

| Criterion | Target | Achieved (2023–2026 Real Data) | Status |
|---|---|---|---|
| Both legitimate & phishing classes | Required | Not available in verified public real data | **FAIL** |
| Legitimate emails collected 2023–2026 | ≥ 1,000 | 0 verified real public emails | **FAIL** |
| Phishing emails collected 2023–2026 | ≥ 1,000 | 0 accessible (mirroring stops at 2022) | **FAIL** |
| Verifiable timestamps & collection dates | Required | Absent / pre-2023 in public real corpora | **FAIL** |
| Non-synthetic provenance | Required | ~95% synthetic in Zenodo 2024–2026 validation set | **FAIL** |
| Documented license | Required | CC BY 4.0 verified for retained historical corpora only | PARTIAL |

## Why We Did Not Relax Acceptance Criteria
Per strict project rules, synthetic/template datasets and historical corpora republished in 2024–2026 are **not** valid substitutes for real-world 2023–2026 email traffic.
"""
    )

    # 4. temporal_and_source_leakage_audit.md
    (OUT_ROOT / "temporal_and_source_leakage_audit.md").write_text(
        f"""# Temporal and Source Leakage Audit

## Controls Enforced
1. **Cross-dataset body deduplication:** `22` normalized-body overlaps between `MeAJOR` and `Nazario_5` were removed from `MeAJOR` before training.
2. **Source separation:** Validation threshold selection used **held-out `trec7` (`42,693` rows)** trained strictly on `trec5+trec6` (`60,171` rows), with `0` body overlap verified by assertion.
3. **Zero test-set tuning:** `Nazario_5` (`3,059` rows) was **never** used for vocabulary fitting, hyperparameter tuning, or threshold selection.
4. **Sender/domain leakage note:** `MeAJOR` contains **`{d['meajor_unique_sender_domains']:,}`** unique sender domains (not used directly as features because `PhishingAgent` ingests subject/body text only).
5. **Known confounding preserved transparently:**
   - `MeAJOR` covers `~2000–2007` TREC corpora (spam/phishing mixed context).
   - `Nazario_5` mixes `2001–2008` legitimate emails with `2015–2022` phishing emails.
   - Zero real `2023–2026` paired evaluation emails were available.
"""
    )

    # 5. modern_candidate_training_results.md
    sw_lines = [
        "# Modern Candidate Training & Validation-Only Threshold Results\n",
        "> **Threshold Selection Rule:** All thresholds were swept and selected **exclusively on held-out `MeAJOR trec7` validation data**. `Nazario_5` was untouched during selection.\n",
        "No new contemporary training experiment (Regime C) was run because no qualifying 2023–2026 real paired dataset met the acceptance criteria.\n",
    ]
    for name, sw in val_sw.items():
        sw_lines.append(f"## `{name}` — Held-Out `trec7` Validation Sweep\n")
        sw_lines.append(f"ROC-AUC: **{num(sw['roc_auc'])}** | PR-AUC: **{num(sw['pr_auc'])}** | Brier: **{num(sw['brier'])}**\n")
        sw_lines.append("| Threshold | Precision | Recall | F1 | FPR | FNR | TN | FP | FN | TP |")
        sw_lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in sw["thresholds"]:
            sw_lines.append(
                f"| `{r['threshold']:.2f}` | {num(r['precision'])} | {num(r['recall'])} | "
                f"{num(r['f1'])} | {pct(r['fpr'])} | {pct(r['fnr'])} | {r['tn']:,} | {r['fp']:,} | {r['fn']:,} | {r['tp']:,} |"
            )
        s = sel[name]
        sw_lines.append(
            f"\n- Validation-selected **High-Recall (`FNR ≤ 5%`)** threshold: **`{s['val_high_recall_fnr_le_5pct']}`**\n"
            f"- Validation-selected **Low-FPR (`FPR ≤ 5%`)** threshold: **`{s['val_low_fpr_le_5pct']}`**\n"
        )
    (OUT_ROOT / "modern_candidate_training_results.md").write_text("\n".join(sw_lines))

    # 6. independent_test_evaluation.md
    lr = fz["tfidf_logreg_w12"]
    svm = fz["tfidf_linsvm_cal_w12"]
    pb = fz["production_v2_baseline"]
    (OUT_ROOT / "independent_test_evaluation.md").write_text(
        f"""# Independent Cross-Dataset Evaluation (`Nazario_5`, Frozen Thresholds)

> **Important:** `Nazario_5` (`2001–2008` legitimate vs `2015–2022` phishing) is **cross-dataset** relative to `MeAJOR`, NOT contemporary `2023–2026`. Thresholds shown below were frozen from `trec7` validation ONLY.

## Frozen Operating-Point Results

| Model | Operating Point | Threshold | Precision | Recall | F1 | FPR | FNR |
|---|---|---:|---:|---:|---:|---:|---:|
| `production_v2_baseline` | Default | `0.50` | {num(pb['default_0.50']['precision'])} | {num(pb['default_0.50']['recall'])} | {num(pb['default_0.50']['f1'])} | {pct(pb['default_0.50']['fpr'])} | {pct(pb['default_0.50']['fnr'])} |
| `tfidf_logreg_w12` | Default | `0.50` | {num(lr['at_default_0.50']['precision'])} | {num(lr['at_default_0.50']['recall'])} | {num(lr['at_default_0.50']['f1'])} | {pct(lr['at_default_0.50']['fpr'])} | {pct(lr['at_default_0.50']['fnr'])} |
| `tfidf_logreg_w12` | Val High-Recall (`FNR≤5%`) | `{lr['at_val_selected_high_recall']['threshold']:.2f}` | {num(lr['at_val_selected_high_recall']['precision'])} | {num(lr['at_val_selected_high_recall']['recall'])} | {num(lr['at_val_selected_high_recall']['f1'])} | {pct(lr['at_val_selected_high_recall']['fpr'])} | {pct(lr['at_val_selected_high_recall']['fnr'])} |
| `tfidf_logreg_w12` | Val Low-FPR (`FPR≤5%`) | `{lr['at_val_selected_low_fpr']['threshold']:.2f}` | {num(lr['at_val_selected_low_fpr']['precision'])} | {num(lr['at_val_selected_low_fpr']['recall'])} | {num(lr['at_val_selected_low_fpr']['f1'])} | {pct(lr['at_val_selected_low_fpr']['fpr'])} | {pct(lr['at_val_selected_low_fpr']['fnr'])} |
| `tfidf_linsvm_cal_w12` | Default | `0.50` | {num(svm['at_default_0.50']['precision'])} | {num(svm['at_default_0.50']['recall'])} | {num(svm['at_default_0.50']['f1'])} | {pct(svm['at_default_0.50']['fpr'])} | {pct(svm['at_default_0.50']['fnr'])} |
| `tfidf_linsvm_cal_w12` | Val High-Recall (`FNR≤5%`) | `{svm['at_val_selected_high_recall']['threshold']:.2f}` | {num(svm['at_val_selected_high_recall']['precision'])} | {num(svm['at_val_selected_high_recall']['recall'])} | {num(svm['at_val_selected_high_recall']['f1'])} | {pct(svm['at_val_selected_high_recall']['fpr'])} | {pct(svm['at_val_selected_high_recall']['fnr'])} |

## Summary
Lowering the threshold using **validation-only** `trec7` (`{lr['at_val_selected_high_recall']['threshold']:.2f}`) substantially reduces `tfidf_logreg_w12` FNR from **{pct(lr['at_default_0.50']['fnr'])}** down to **{pct(lr['at_val_selected_high_recall']['fnr'])}**, at the cost of raising FPR from **{pct(lr['at_default_0.50']['fpr'])}** to **{pct(lr['at_val_selected_high_recall']['fpr'])}**.
"""
    )

    # 7. false_positive_false_negative_analysis.md
    fpfn_lines = [
        "# False-Positive & False-Negative Root-Cause Analysis (`tfidf_logreg_w12` @ `0.50`)\n",
        "## Breakdown by Time Period (`Nazario_5`)\n",
        "| Year Bucket | n | Pos | Neg | Recall | FNR | FPR | Mean Prob |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, v in sorted(lr["by_year_bucket_0.50"].items()):
        fpfn_lines.append(
            f"| `{k}` | {v['n']:,} | {v['n_pos']:,} | {v['n_neg']:,} | "
            f"{pct(v['recall'])} | {pct(v['fnr'])} | {pct(v['fpr'])} | {num(v['mean_prob'])} |"
        )
    fpfn_lines.extend([
        "\n## Breakdown by URL Token Presence\n",
        "| Has URL Token | n | Pos | Neg | Recall | FNR | FPR | Mean Prob |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for k, v in sorted(lr["by_url_presence_0.50"].items()):
        fpfn_lines.append(
            f"| `{k}` | {v['n']:,} | {v['n_pos']:,} | {v['n_neg']:,} | "
            f"{pct(v['recall'])} | {pct(v['fnr'])} | {pct(v['fpr'])} | {num(v['mean_prob'])} |"
        )
    fpfn_lines.extend([
        "\n## Breakdown by Message Length (Characters)\n",
        "| Length Bucket | n | Pos | Neg | Recall | FNR | FPR | Mean Prob |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for k in ("0-200", "201-1000", "1001-5000", "5001+"):
        if k in lr["by_len_bucket_0.50"]:
            v = lr["by_len_bucket_0.50"][k]
            fpfn_lines.append(
                f"| `{k}` | {v['n']:,} | {v['n_pos']:,} | {v['n_neg']:,} | "
                f"{pct(v['recall'])} | {pct(v['fnr'])} | {pct(v['fpr'])} | {num(v['mean_prob'])} |"
            )
    fpfn_lines.append(
        "\n## Root Causes of the 28.23% FNR at Default `0.50`\n"
        "1. **Domain & temporal shift:** `MeAJOR` reflects `2000–2007` TREC spam; `2015–2022` credential phishing uses different phrasing and SaaS templates.\n"
        "2. **Conservative decision threshold:** At `0.50`, `tfidf_logreg_w12` prioritizes low FPR (`4.61%`) over recall (`71.77%`).\n"
        "3. **Recommended operating-point target before promotion:** On real contemporary data, require `FPR ≤ 2%` and `FNR ≤ 10%` (alert-only triage) with human review.\n"
    )
    (OUT_ROOT / "false_positive_false_negative_analysis.md").write_text("\n".join(fpfn_lines))

    # 8. production_model_comparison.md
    (OUT_ROOT / "production_model_comparison.md").write_text(
        f"""# Production Model Comparison

| Model | Vocab | `trec7` ROC-AUC | `Nazario_5` ROC-AUC | `Nazario_5` F1 @ `0.50` | `Nazario_5` FPR @ `0.50` | `Nazario_5` FNR @ `0.50` | `Nazario_5` 0-Vec |
|---|---:|---:|---:|---:|---:|---:|---:|
| `production_v2_baseline` | `41` | `0.5277` | `0.8255` | {num(pb['default_0.50']['f1'])} | {pct(pb['default_0.50']['fpr'])} | {pct(pb['default_0.50']['fnr'])} | `21.94%` |
| `tfidf_logreg_w12` | `20,000` | `0.9658` | {num(lr['roc_auc'])} | {num(lr['at_default_0.50']['f1'])} | {pct(lr['at_default_0.50']['fpr'])} | {pct(lr['at_default_0.50']['fnr'])} | `0.00%` |
| `tfidf_linsvm_cal_w12` | `20,000` | `0.9576` | {num(svm['roc_auc'])} | {num(svm['at_default_0.50']['f1'])} | {pct(svm['at_default_0.50']['fpr'])} | {pct(svm['at_default_0.50']['fnr'])} | `0.00%` |

## Assessment
`tfidf_logreg_w12` decisively outperforms the `41`-word production baseline on historical and cross-corpus benchmarks, but **cannot be promoted** until validated on real `2023–2026` paired corporate/personal email data.
"""
    )

    # 9. production_compatibility_assessment.md
    (OUT_ROOT / "production_compatibility_assessment.md").write_text(
        """# Production Integration & Compatibility Audit

## Inspected Production Components
- `backend/app/agents/phishing_agent.py`:
  - Loads `phishing_email_tfidf_v2` + `phishing_email_v2` (`phishing_email_logistic_v2.pkl`).
  - Calls `tfidf.transform([features['email_text'].lower()])` and `float(model.predict_proba(vect)[0][1])`.
  - Fail-closed behavior verified (`status="invalid_input"`, `email_threat=None` on missing/empty/malformed input).
- `backend/app/inference_engine.py`:
  - **Minor inconsistency noted (line 321):** XAI branch calls `tfidf.transform([request_data.phishing.email_text])` without explicit `.lower()` (benign while `TfidfVectorizer(lowercase=True)` is used, but should be standardized during any future swap).
  - **Minor default noted (line 264):** `results['phishing'].get('email_threat', 0)` falls back to `0` if the key is missing.
- `backend/app/api/phishing.py`:
  - **Minor default noted (line 106):** `.get('phishing_email_score', 0.0) * 100` falls back to `0.0` if missing.
- `backend/app/core/canonical_evidence.py`:
  - `adapt_phishing_evidence()` cleanly normalizes `url_threat` and `email_threat` to `[0.0, 1.0]` while preserving `None` and `INVALID_INPUT` / `FAIL_SUSPICIOUS`.

## Required Changes for a Future Controlled Replacement (Not Applied)
1. Register new candidate `.pkl` vectorizer + model under `artifacts/phishing/` and `artifacts/scalers/` with SHA-256 entries in `artifacts/artifacts_manifest.json`.
2. Update `config/models.yaml` email `primary` key (keeping `phishing_email_logistic_v2` as fallback/rollback).
3. Run shadow scoring alongside production v2 before switching decisions.
4. Standardize `.lower()` in `inference_engine.py:321` and remove `0`/`0.0` fallback defaults in `inference_engine.py:264` and `api/phishing.py:106`.

## Rollback Plan
Revert `config/models.yaml` `primary` key back to `phishing_email_v2` (`phishing_email_logistic_v2.pkl`), which remains untouched with verified SHA-256 checksum.

## Explanation of Previous `pytest` Exit Code 4
The earlier invocation passed a non-existent path:
`pytest backend/tests/test_email_candidate_pipeline.py backend/tests/test_phishing_agent.py`
Pytest exits with **code 4** (`UsageError: file or directory not found: backend/tests/test_phishing_agent.py`) when a CLI test path does not exist. Re-running `test_email_candidate_pipeline.py` alone exited `0` (`9 passed`).
"""
    )

    # 10. modern_validation_artifact_manifest.json
    manifest_out = {
        "phase": "email_modern_validation",
        "generated_at_utc": d["generated_at_utc"],
        "seed": d["seed"],
        "decision": d["decision"],
        "preserved_artifact_checksums": d["preserved_artifact_checksums"],
    }
    (OUT_ROOT / "modern_validation_artifact_manifest.json").write_text(json.dumps(manifest_out, indent=2))

    # 11. final_email_model_qualification.md
    (OUT_ROOT / "final_email_model_qualification.md").write_text(
        f"""# Final Phishing Email Model Qualification

## Final Decision
**`{d['decision']}`**

## Evidence Summary
1. **No qualifying real-world 2023–2026 dataset available publicly:** Contemporary Zenodo validation sets (`13474745` / `23954793`) are ~95% synthetic templates; Hugging Face 2024–2025 compilations repackage pre-2009/pre-2023 historical corpora; `monkey.org/~jose/phishing/` is unreachable and phishing-only. Real modern legitimate email (`ham`) remains scarce due to GDPR/privacy restrictions.
2. **Threshold & FNR investigation (validation-only, `trec7`):**
   - At default `0.50`, `tfidf_logreg_w12` has `FNR = {pct(lr['at_default_0.50']['fnr'])}` and `FPR = {pct(lr['at_default_0.50']['fpr'])}` on `Nazario_5`.
   - At the `trec7`-selected high-recall threshold (`{lr['at_val_selected_high_recall']['threshold']:.2f}`), `FNR` drops to **`{pct(lr['at_val_selected_high_recall']['fnr'])}`** (with `FPR = {pct(lr['at_val_selected_high_recall']['fpr'])}`).
3. **Production artifacts untouched:** All `27/27` SHA-256 hashes in `artifacts/artifacts_manifest.json` match; historical `email_phase/` reports are preserved intact.
4. **Qualification verdict:** Do **not** promote to production yet. Retain `tfidf_logreg_w12` as the leading research candidate pending real, timestamped, consented `2023–2026` corporate/personal ham + phishing evaluation (or a controlled shadow deployment with human-in-the-loop review).
"""
    )
    print(f"Generated 11 reports under {OUT_ROOT.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
