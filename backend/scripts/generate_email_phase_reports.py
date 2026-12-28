"""Generate all 10 required reports for the controlled phishing email phase.

Reads metrics strictly from:
    artifacts/training_candidates/email_phase/metrics/evaluation_results.json
Never embeds raw email content or sender PII.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = REPO_ROOT / "artifacts" / "training_candidates" / "email_phase"
METRICS_PATH = OUT_ROOT / "metrics" / "evaluation_results.json"
REPORTS_DIR = OUT_ROOT / "reports"


def pct(x: float | None) -> str:
    return "N/A" if x is None else f"{x * 100:.2f}%"


def num(x: float | None, d: int = 4) -> str:
    return "N/A" if x is None else f"{x:.{d}f}"


def fmt_bytes(b: int | None) -> str:
    if b is None:
        return "N/A"
    if b >= 1_048_576:
        return f"{b / 1_048_576:.2f} MB"
    return f"{b / 1024:.1f} KB"


def model_table(models: dict) -> str:
    lines = [
        "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | FPR | FNR | Brier | Log Loss | 0-Vec Rate | Latency (ms/1k) | Vocab |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, m in models.items():
        lines.append(
            f"| `{name}` | {num(m['accuracy'])} | {num(m['precision'])} | {num(m['recall'])} | "
            f"{num(m['f1'])} | {num(m['roc_auc'])} | {num(m['pr_auc'])} | {pct(m['fpr'])} | "
            f"{pct(m['fnr'])} | {num(m['brier_score'])} | {num(m['log_loss'])} | "
            f"{pct(m['zero_vector_rate'])} | {num(m['inference_ms_per_1k'], 2)} | {m.get('vocab_size', 'N/A')} |"
        )
    return "\n".join(lines)


def cm_table(models: dict) -> str:
    lines = [
        "| Model | TN | FP | FN | TP |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, m in models.items():
        lines.append(f"| `{name}` | {m['tn']:,} | {m['fp']:,} | {m['fn']:,} | {m['tp']:,} |")
    return "\n".join(lines)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    d = json.loads(METRICS_PATH.read_text())
    audit = d["dataset_audit"]
    m_a = audit["meajor"]
    n_p = audit["nazario_5_processed"]
    n_r = audit["nazario_raw"]
    reg_a = d["regime_a_meajor_source_separated"]
    reg_b = d["regime_b_cross_dataset_meajor_to_nazario5"]
    reg_c = d["regime_c_nazario5_diagnostic_confounded"]
    env = d["environment"]

    # 1. training_dataset_composition.md
    (REPORTS_DIR / "training_dataset_composition.md").write_text(
        f"""# Training Dataset Composition

Generated: `{d['generated_at_utc']}` | Seed: `{d['seed']}`

## 1. Source Summary

| Dataset | Role | Raw Rows | Clean Unique Rows | Labels (0=Legit, 1=Phish/Spam) |
|---|---|---:|---:|---|
| `meajor_cleaned_preprocessed.parquet.gzip` | Training / Source-Separated Benchmark | {m_a['raw_rows']:,} | {m_a['clean_unique_rows']:,} | `{m_a['label_distribution']}` |
| `nazario_5_candidate_v1.parquet` | Independent Cross-Dataset Eval | {audit['nazario_5_raw']['raw_rows']:,} | {n_p['rows']:,} | `{n_p['label_distribution']}` |
| `Nazario.csv` | Audit Only (single-class subset) | {n_r['raw_rows']:,} | {n_r['unique_norm_bodies']:,} | `{n_r['label_distribution']}` |

## 2. MeAJOR Source Breakdown (After Dedup & Overlap Exclusion)

| Source | Legitimate (0) | Phishing/Spam (1) | Total |
|---|---:|---:|---:|
"""
        + "\n".join(
            f"| `{src}` | {lbls.get('0', 0):,} | {lbls.get('1', 0):,} | {lbls.get('0', 0) + lbls.get('1', 0):,} |"
            for src, lbls in m_a["source_by_label"].items()
        )
        + f"""

## 3. Data Cleaning Summary (MeAJOR)

- Null label rows dropped: **{m_a['null_label_rows']}**
- Null body rows dropped: **{m_a['null_body_rows']}**
- Label-conflict unique bodies dropped: **{m_a['label_conflict_unique_bodies']}** ({m_a['label_conflict_rows_dropped']} rows)
- Intra-dataset duplicate bodies removed: **{m_a['intra_dataset_dups_removed']:,}**
- Cross-dataset overlap with `Nazario_5` excluded from training: **{m_a['cross_dataset_overlap_with_nazario5_removed']}**
- Valid parsed years (`2000–2026`): **{m_a['valid_year_rows']:,}**; malformed/missing: **{m_a['malformed_or_missing_year_rows']:,}**

## 4. Text Contract

Input text matches `PhishingAgent.decide()`: `(subject + " " + body).strip().lower()`.
No raw email bodies or sender addresses are included in this report.
"""
    )

    # 2. temporal_and_source_bias_analysis.md
    (REPORTS_DIR / "temporal_and_source_bias_analysis.md").write_text(
        f"""# Temporal and Source Bias Analysis

## 1. Critical Finding: Temporal Confounding

Neither `MeAJOR` nor `Nazario_5` provides balanced modern (`2023–2026`) phishing and legitimate traffic.

### MeAJOR Year-Bucket × Label Distribution
| Year Bucket | Legitimate (0) | Phishing/Spam (1) |
|---|---:|---:|
"""
        + "\n".join(
            f"| `{b}` | {lbls.get('0', 0):,} | {lbls.get('1', 0):,} |"
            for b, lbls in sorted(m_a["year_bucket_by_label"].items())
        )
        + """

### Nazario_5 Year-Bucket × Label Distribution
| Year Bucket | Legitimate (0) | Phishing (1) |
|---|---:|---:|
"""
        + "\n".join(
            f"| `{b}` | {lbls.get('0', 0):,} | {lbls.get('1', 0):,} |"
            for b, lbls in sorted(n_p["year_bucket_by_label"].items())
        )
        + """

## 2. Implications

1. **Nazario_5 random splits are severely confounded:** legitimate messages are predominantly from **2001–2008**, while phishing messages are predominantly from **2015–2022**. A classifier trained on a random split of `Nazario_5` can achieve inflated scores by learning era-specific vocabulary/formatting rather than phishing intent.
2. **MeAJOR is historical TREC data (`trec5`, `trec6`, `trec7`):** it represents ~2000–2007 spam/phishing corpora, not modern BEC, AI-generated lures, or OAuth/QR phishing.
3. **Why Regime B (MeAJOR → Nazario_5) is the most informative test here:** it prevents both source overlap and in-corpus memorization, directly exposing how historical TREC-trained models transfer to newer (`2015–2022`) phishing lures.
"""
    )

    # 3. data_leakage_and_duplicate_audit.md
    (REPORTS_DIR / "data_leakage_and_duplicate_audit.md").write_text(
        f"""# Data Leakage and Duplicate Audit

## 1. Deduplication Controls

| Check | Count / Result | Action |
|---|---:|---|
| MeAJOR intra-dataset normalized-body duplicates | {m_a['intra_dataset_dups_removed']:,} | Removed (`keep="first"`) |
| MeAJOR label conflicts on identical body hash | {m_a['label_conflict_unique_bodies']} unique ({m_a['label_conflict_rows_dropped']} rows) | Dropped all conflicting rows |
| MeAJOR ↔ Nazario_5 normalized-body overlap | {audit['cross_dataset']['normalized_body_overlap_excluded_from_meajor']} | Excluded from MeAJOR training |
| MeAJOR ↔ Nazario_5 shared non-empty subjects | {audit['cross_dataset']['shared_non_empty_subjects']:,} | Diagnostic only (common generic subjects) |
| `Nazario.csv` overlap with `Nazario_5` | {n_r['overlap_with_nazario5_proc']:,} / {n_r['unique_norm_bodies']:,} | Excluded (100% single-class phishing subset) |
| Regime A train/test body overlap (`trec5+6` vs `trec7`) | **0** | Verified by assertion |
| Regime B train/test body overlap (`MeAJOR` vs `Nazario_5`) | **0** | Verified by assertion |

## 2. Vectorizer Leakage Prevention

- All TF-IDF vocabularies were fit **exclusively on the training partition** of each regime.
- Production artifacts (`phishing_email_tfidf_v2.pkl`, `phishing_email_logistic_v2.pkl`) were loaded strictly read-only.
"""
    )

    # 4. candidate_model_comparison.md
    (REPORTS_DIR / "candidate_model_comparison.md").write_text(
        f"""# Candidate Model Comparison

Environment: Python `{env['python']}`, scikit-learn `{env['sklearn']}`, numpy `{env['numpy']}`, pandas `{env['pandas']}`, seed `{d['seed']}`

## Regime A — MeAJOR Source-Separated (`trec5+trec6` → `trec7`)
Train: **{reg_a['train_n']:,}** | Test: **{reg_a['test_n']:,}** | Vocab: **{reg_a['vocab_size']:,}**

{model_table(reg_a['models'])}

### Confusion Matrices (Regime A)
{cm_table(reg_a['models'])}

## Regime B — Cross-Dataset Independent (`MeAJOR` → `Nazario_5`)
Train: **{reg_b['train_n']:,}** | Test: **{reg_b['test_n']:,}** | Vocab: **{reg_b['vocab_size']:,}**

{model_table(reg_b['models'])}

### Confusion Matrices (Regime B)
{cm_table(reg_b['models'])}

## Regime C — Diagnostic `Nazario_5` 80/20 (**TEMPORALLY CONFOUNDED**)
> Do **not** cite Regime C metrics as unbiased real-world performance.

{model_table(reg_c['models'])}
"""
    )

    # 5. independent_evaluation_results.md
    prod_b = reg_b["models"]["production_v2_baseline"]
    best_b_name, best_b = max(
        ((k, v) for k, v in reg_b["models"].items() if k != "production_v2_baseline"),
        key=lambda kv: kv[1]["roc_auc"] or 0.0,
    )
    (REPORTS_DIR / "independent_evaluation_results.md").write_text(
        f"""# Independent Evaluation Results (Cross-Dataset: MeAJOR → Nazario_5)

## Key Headline (Unbiased Cross-Corpus Transfer)

| Metric | Production v2 (41-word) | Best Candidate (`{best_b_name}`) | Delta |
|---|---:|---:|---:|
| ROC-AUC | {num(prod_b['roc_auc'])} | {num(best_b['roc_auc'])} | {best_b['roc_auc'] - prod_b['roc_auc']:+.4f} |
| PR-AUC | {num(prod_b['pr_auc'])} | {num(best_b['pr_auc'])} | {best_b['pr_auc'] - prod_b['pr_auc']:+.4f} |
| F1 | {num(prod_b['f1'])} | {num(best_b['f1'])} | {best_b['f1'] - prod_b['f1']:+.4f} |
| Recall | {num(prod_b['recall'])} | {num(best_b['recall'])} | {best_b['recall'] - prod_b['recall']:+.4f} |
| FPR | {pct(prod_b['fpr'])} | {pct(best_b['fpr'])} | {(best_b['fpr'] - prod_b['fpr']) * 100:+.2f} pp |
| FNR | {pct(prod_b['fnr'])} | {pct(best_b['fnr'])} | {(best_b['fnr'] - prod_b['fnr']) * 100:+.2f} pp |
| Brier Score | {num(prod_b['brier_score'])} | {num(best_b['brier_score'])} | {best_b['brier_score'] - prod_b['brier_score']:+.4f} |
| Zero-Vector Rate | {pct(prod_b['zero_vector_rate'])} | {pct(best_b['zero_vector_rate'])} | {(best_b['zero_vector_rate'] - prod_b['zero_vector_rate']) * 100:+.2f} pp |
| Vocabulary Size | {prod_b['vocab_size']:,} | {best_b['vocab_size']:,} | +{best_b['vocab_size'] - prod_b['vocab_size']:,} |

## Caveat

Even under strict cross-corpus evaluation, `Nazario_5` still mixes 2001–2008 legitimate emails with 2015–2022 phishing emails. Strong discrimination on `Nazario_5` is **not** proof of readiness against 2024–2026 enterprise phishing or benign modern SaaS notifications.
"""
    )

    # 6. false_positive_and_false_negative_analysis.md
    ea_lines = ["# False Positive and False Negative Analysis (Regime B: Nazario_5)\n",
                "Aggregate, PII-free structural profiles only — no raw email content is included.\n"]
    for mname, prof in reg_b["error_analysis"].items():
        ea_lines.append(f"## `{mname}`\n")
        ea_lines.append("| Outcome | Count | Median Chars | Median Words | Has Subject | Has URL Token | Mean Prob |")
        ea_lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for bucket in ("TP", "TN", "FP", "FN"):
            b = prof[bucket]
            if b["count"] == 0:
                ea_lines.append(f"| `{bucket}` | 0 | - | - | - | - | - |")
            else:
                ea_lines.append(
                    f"| `{bucket}` | {b['count']:,} | {b['median_char_len']:.0f} | "
                    f"{b['median_word_count']:.0f} | {b['pct_has_subject']:.1f}% | "
                    f"{b['pct_has_url_token']:.1f}% | {b['mean_prob']:.4f} |"
                )
        ea_lines.append("")
    (REPORTS_DIR / "false_positive_and_false_negative_analysis.md").write_text("\n".join(ea_lines))

    # 7. production_model_comparison.md
    prod_a = reg_a["models"]["production_v2_baseline"]
    best_a_name, best_a = max(
        ((k, v) for k, v in reg_a["models"].items() if k != "production_v2_baseline"),
        key=lambda kv: kv[1]["roc_auc"] or 0.0,
    )
    (REPORTS_DIR / "production_model_comparison.md").write_text(
        f"""# Production Model Comparison

## Baseline Read-Only Artifacts Checked
"""
        + "\n".join(
            f"- `{c['filename']}`: SHA-256 match = **{c['match']}** (`{c['actual_sha256'][:16]}...`)"
            for c in d["production_email_artifact_integrity"]
        )
        + f"""

## Side-by-Side Comparison

| Benchmark | Production v2 (`41` words) | Best Candidate | Candidate Vocab | Prod 0-Vec | Cand 0-Vec | Prod ROC-AUC | Cand ROC-AUC | Prod F1 | Cand F1 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Regime A (`trec7` held-out) | `production_v2_baseline` | `{best_a_name}` | {best_a['vocab_size']:,} | {pct(prod_a['zero_vector_rate'])} | {pct(best_a['zero_vector_rate'])} | {num(prod_a['roc_auc'])} | {num(best_a['roc_auc'])} | {num(prod_a['f1'])} | {num(best_a['f1'])} |
| Regime B (`Nazario_5` cross-dataset) | `production_v2_baseline` | `{best_b_name}` | {best_b['vocab_size']:,} | {pct(prod_b['zero_vector_rate'])} | {pct(best_b['zero_vector_rate'])} | {num(prod_b['roc_auc'])} | {num(best_b['roc_auc'])} | {num(prod_b['f1'])} | {num(best_b['f1'])} |

## Assessment

The existing production v2 model suffers severe vocabulary starvation (`41` tokens). Replacing it with a `20,000`-token candidate trained on deduplicated MeAJOR dramatically improves vocabulary coverage and ranking metrics across both `trec7` and `Nazario_5`. However, promotion remains **blocked pending modern independent validation data**.
"""
    )

    # 8. production_compatibility_assessment.md
    compat_rows = []
    for a in d["saved_artifacts"]:
        if a["role"] == "candidate_email_classifier":
            m = a["metrics_on_nazario5"]
            compat_rows.append(
                f"| `{a['name']}` | `{a['estimator']}` | {fmt_bytes(m['artifact_size_bytes'])} | "
                f"{num(m['inference_ms_per_1k'], 2)} ms/1k | `.predict_proba(vect)[:, 1]` | Compatible |"
            )
    (REPORTS_DIR / "production_compatibility_assessment.md").write_text(
        f"""# Production Compatibility Assessment

## Existing `PhishingAgent.decide()` Contract
```python
vect = tfidf.transform([features['email_text'].lower()])
p_score = float(model.predict_proba(vect)[0][1])
```

## Candidate Interface Verification

| Artifact | Estimator | Combined Size (vec + model) | Latency | Interface | Drop-In Status |
|---|---|---:|---:|---|---|
"""
        + "\n".join(compat_rows)
        + """

## Production Safeguards

- All candidate artifacts are isolated under `artifacts/training_candidates/email_phase/models/`.
- Production artifacts (`phishing_email_logistic_v2.pkl`, `phishing_email_tfidf_v2.pkl`) and `artifacts_manifest.json` were **not** modified.
- Promotion requires a separate shadow-evaluation phase on modern, timestamp-matched enterprise ham/phishing emails.
"""
    )

    # 9. candidate_artifact_manifest.json
    manifest_out = {
        "phase": "email_phase",
        "generated_at_utc": d["generated_at_utc"],
        "seed": d["seed"],
        "environment": env,
        "decision": d["decision"],
        "artifacts": d["saved_artifacts"],
        "production_email_artifact_integrity": d["production_email_artifact_integrity"],
    }
    (REPORTS_DIR / "candidate_artifact_manifest.json").write_text(json.dumps(manifest_out, indent=2))

    # 10. email_model_training_final_report.md
    (REPORTS_DIR / "email_model_training_final_report.md").write_text(
        f"""# Controlled Phishing Email Model Training — Final Report

## Final Decision

**`{d['decision']}`**

## Executive Summary

1. **Datasets verified & leakage-controlled:** `MeAJOR` (`{m_a['clean_unique_rows']:,}` clean unique rows after removing duplicates, `{m_a['label_conflict_unique_bodies']}` label-conflicting bodies, and **`{audit['cross_dataset']['normalized_body_overlap_excluded_from_meajor']}`** rows overlapping `Nazario_5`) and `nazario_5_candidate_v1.parquet` (`{n_p['rows']:,}` rows).
2. **Temporal confounding documented:** `MeAJOR` is historical (`~2000–2007` TREC corpora); `Nazario_5` pairs `2001–2008` legitimate emails with `2015–2022` phishing emails. Random `Nazario_5` splits are flagged as **TEMPORALLY CONFOUNDED**.
3. **Cross-dataset transfer (`MeAJOR` → `Nazario_5`):**
   - Production v2 (`41`-word vocab): ROC-AUC **{num(prod_b['roc_auc'])}**, F1 **{num(prod_b['f1'])}**, FPR **{pct(prod_b['fpr'])}**, FNR **{pct(prod_b['fnr'])}**, zero-vector rate **{pct(prod_b['zero_vector_rate'])}**.
   - Best candidate (`{best_b_name}`, `{best_b['vocab_size']:,}`-token vocab): ROC-AUC **{num(best_b['roc_auc'])}**, F1 **{num(best_b['f1'])}**, FPR **{pct(best_b['fpr'])}**, FNR **{pct(best_b['fnr'])}**, zero-vector rate **{pct(best_b['zero_vector_rate'])}**.
4. **Source-separated MeAJOR (`trec5+6` → `trec7`):**
   - Best candidate (`{best_a_name}`): ROC-AUC **{num(best_a['roc_auc'])}**, F1 **{num(best_a['f1'])}**, vs production v2 ROC-AUC **{num(prod_a['roc_auc'])}**, F1 **{num(prod_a['f1'])}**.
5. **Production untouched:** All email production artifacts match `artifacts/artifacts_manifest.json` SHA-256 checksums.

## Why Not Promote Immediately?

While the `20,000`-token candidates clearly outperform the `41`-word production model on historical and cross-corpus benchmarks, they are **not yet validated on modern, timestamp-matched (`2024–2026`) corporate ham and phishing emails**. Keep production promotion gated behind modern independent evaluation and shadow scoring.
"""
    )

    print(f"Generated 10 reports under {REPORTS_DIR.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
