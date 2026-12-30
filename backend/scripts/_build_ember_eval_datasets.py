"""
Build small EMBER evaluation CSVs from the raw EMBER 2018 JSONL features.

MUST be run with the EMBER worker interpreter (has `ember` + `lief` + sklearn):

    .venv-ember/bin/python backend/scripts/_build_ember_eval_datasets.py

Outputs (gitignored under data/):
  - data/malware/ember_baseline_small.csv          (~5k rows, label=0 only —
    reproduces the documented INVALID single-class legacy baseline)
  - data/malware/ember_2018_eval20k_202608.csv      (~20k rows, stratified
    label 0/1 — feeds test_malware_candidate_evaluation_integrity)

Columns: sha256, label, f1..f2381  (positional EMBER v2 feature vector,
matching artifacts/scalers/malware_scaler_2026_08.pkl feature_names_in_).

NOTE: ember 0.1.0's SectionInfo.process_raw_features passes a bare string to
FeatureHasher, which sklearn>=1.x rejects ("Samples can not be a single
string"). We patch that one method with the equivalent [[entry]] wrap — the
hashed value is identical to the intended single-string feature.
"""

import json
import os
import sys
import time

import numpy as np
import pandas as pd
from sklearn.feature_extraction import FeatureHasher

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(
    PROJECT_ROOT,
    "data", "malware", "processed", "ember_2018", "ember2018", "test_features.jsonl",
)
OUT_DIR = os.path.join(PROJECT_ROOT, "data", "malware")
BASELINE_OUT = os.path.join(OUT_DIR, "ember_baseline_small.csv")
EVAL_OUT = os.path.join(OUT_DIR, "ember_2018_eval20k_202608.csv")

EVAL_PER_CLASS = 10000   # -> ~20k rows total (>15k required by the eval test)
BASELINE_CLEAN = 5000    # -> matches test's nrows=5000 read
SCAN_LIMIT = 400000      # safety cap on JSONL lines scanned


def _fixed_section_process(self, raw_obj):
    """Copy of ember.features.SectionInfo.process_raw_features with the
    sklearn>=1.x single-string fix on the entry-name hash."""
    sections = raw_obj["sections"]
    general = [
        len(sections),
        sum(1 for s in sections if s["size"] == 0),
        sum(1 for s in sections if s["name"] == ""),
        sum(1 for s in sections if "MEM_READ" in s["props"] and "MEM_EXECUTE" in s["props"]),
        sum(1 for s in sections if "MEM_WRITE" in s["props"]),
    ]
    section_sizes = [(s["name"], s["size"]) for s in sections]
    section_sizes_hashed = FeatureHasher(50, input_type="pair").transform([section_sizes]).toarray()[0]
    section_entropy = [(s["name"], s["entropy"]) for s in sections]
    section_entropy_hashed = FeatureHasher(50, input_type="pair").transform([section_entropy]).toarray()[0]
    section_vsize = [(s["name"], s["vsize"]) for s in sections]
    section_vsize_hashed = FeatureHasher(50, input_type="pair").transform([section_vsize]).toarray()[0]
    entry_name_hashed = FeatureHasher(50, input_type="string").transform([[raw_obj["entry"]]]).toarray()[0]
    characteristics = [p for s in sections for p in s["props"] if s["name"] == raw_obj["entry"]]
    characteristics_hashed = FeatureHasher(50, input_type="string").transform([characteristics]).toarray()[0]
    return np.hstack([
        general, section_sizes_hashed, section_entropy_hashed, section_vsize_hashed,
        entry_name_hashed, characteristics_hashed,
    ]).astype(np.float32)


def main():
    from ember.features import PEFeatureExtractor, SectionInfo

    # Patch the sklearn>=1.x incompatibility once, globally.
    SectionInfo.process_raw_features = _fixed_section_process

    extractor = PEFeatureExtractor(feature_version=2, print_feature_warning=False)
    assert extractor.dim == 2381, f"Unexpected EMBER dim {extractor.dim}"

    eval_rows = {0: [], 1: []}          # list of (sha256, vector)
    baseline_rows = []                  # clean-only rows for legacy baseline
    scanned = kept = 0
    t0 = time.time()

    with open(SRC, "r", encoding="utf8") as f:
        for line in f:
            scanned += 1
            if scanned > SCAN_LIMIT:
                break
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            label = rec.get("label")
            if label not in (0, 1):
                continue
            if label == 0 and len(baseline_rows) < BASELINE_CLEAN and len(eval_rows[0]) < EVAL_PER_CLASS:
                # reuse the same vector for both outputs
                pass
            needs_eval = len(eval_rows[label]) < EVAL_PER_CLASS
            needs_base = label == 0 and len(baseline_rows) < BASELINE_CLEAN
            if not (needs_eval or needs_base):
                if all(len(v) >= EVAL_PER_CLASS for v in eval_rows.values()) and len(baseline_rows) >= BASELINE_CLEAN:
                    break
                continue
            try:
                vec = extractor.process_raw_features(rec)
            except Exception:
                continue
            kept += 1
            sha = rec.get("sha256", "")
            if needs_eval:
                eval_rows[label].append((sha, vec))
            if needs_base:
                baseline_rows.append((sha, vec))
            if scanned % 5000 == 0:
                el = time.time() - t0
                print(f"  scanned={scanned} kept={kept} eval0={len(eval_rows[0])} "
                      f"eval1={len(eval_rows[1])} base={len(baseline_rows)} {el:.0f}s", flush=True)
            if (all(len(v) >= EVAL_PER_CLASS for v in eval_rows.values())
                    and len(baseline_rows) >= BASELINE_CLEAN):
                break

    feature_cols = [f"f{i}" for i in range(1, extractor.dim + 1)]

    eval_tuples = [(s, l, v) for l, rows in eval_rows.items() for s, v in rows]
    if eval_tuples:
        arr = np.stack([v for _, _, v in eval_tuples]).astype(np.float32)
        df = pd.DataFrame(arr, columns=feature_cols)
        df.insert(0, "label", [l for _, l, _ in eval_tuples])
        df.insert(0, "sha256", [s for s, _, _ in eval_tuples])
        df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
        df.to_csv(EVAL_OUT, index=False)
        print(f"[write] {os.path.basename(EVAL_OUT)}: {len(df)} rows -> {EVAL_OUT}")

    base_tuples = [(s, 0, v) for s, v in baseline_rows]
    if base_tuples:
        arr = np.stack([v for _, _, v in base_tuples]).astype(np.float32)
        df = pd.DataFrame(arr, columns=feature_cols)
        df.insert(0, "label", [l for _, l, _ in base_tuples])
        df.insert(0, "sha256", [s for s, _, _ in base_tuples])
        df.to_csv(BASELINE_OUT, index=False)
        print(f"[write] {os.path.basename(BASELINE_OUT)}: {len(df)} rows -> {BASELINE_OUT}")

    print(f"done: scanned={scanned} kept={kept} in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    sys.exit(main())
