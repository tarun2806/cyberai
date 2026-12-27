#!/usr/bin/env python3
"""Deep network quality profiling, train-only 77-feature scaler, and feature contracts."""
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import sklearn
from sklearn.preprocessing import StandardScaler

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
sys.path.insert(0, str(ROOT))

from backend.training.preprocessing.data_profiler import sha256_file

RAW_CIC17 = ROOT / "data/network/cicids/cicids2017_no_metadata"
RAW_CIC18 = ROOT / "data/network/cicids/cse_cic_ids2018_no_metadata"
OUT_TRANS = ROOT / "data/network/processed/transformers"
OUT_META = ROOT / "data/network/processed/metadata"
OUT_FC = ROOT / "data/dataset_registry/feature_contracts"

for d in (OUT_TRANS, OUT_META, OUT_FC):
    d.mkdir(parents=True, exist_ok=True)


def main():
    print("=== NETWORK DEEP PROFILING & TRAIN-ONLY SCALER (77-feature CICIDS) ===", flush=True)
    sm17 = json.loads((ROOT / "data/network/processed/splits/cicids2017_contiguous_block_splits.json").read_text())
    ranges_17 = {r["capture_file"]: tuple(r["train_range"]) for r in sm17["capture_ranges"]}

    files17 = sorted(RAW_CIC17.glob("*.parquet"))
    feat_cols = [c for c in pq.ParquetFile(files17[0]).schema_arrow.names if c != "Label"]
    assert len(feat_cols) == 77, f"Expected 77 features, got {len(feat_cols)}"

    # Incremental StandardScaler fitted STRICTLY on CICIDS2017 train blocks
    scaler = StandardScaler()
    n_train_fit = 0
    g_min = np.full(len(feat_cols), np.inf, dtype=np.float64)
    g_max = np.full(len(feat_cols), -np.inf, dtype=np.float64)
    proto_counts = Counter()

    for p in files17:
        tbl = pq.read_table(p, columns=feat_cols)
        df = tbl.to_pandas()
        s0, s1 = ranges_17[p.name]
        tr = df.iloc[s0:s1]
        X = tr.to_numpy(dtype=np.float64, copy=False)
        if np.isnan(X).any() or np.isinf(X).any():
            raise ValueError(f"NaN/Inf found in {p.name}")
        scaler.partial_fit(X)
        n_train_fit += len(tr)
        g_min = np.minimum(g_min, X.min(axis=0))
        g_max = np.maximum(g_max, X.max(axis=0))
        if "Protocol" in tr.columns:
            for k, v in tr["Protocol"].value_counts().items():
                proto_counts[str(k)] += int(v)
        del df, tbl, tr, X

    constant_feats = [feat_cols[i] for i in range(len(feat_cols)) if g_min[i] == g_max[i]]
    # Save scaler with exact ordered feature names
    scaler_path = OUT_TRANS / "cicids2017_77feat_standard_scaler.joblib"
    joblib.dump({
        "scaler": scaler,
        "feature_names_ordered": feat_cols,
        "fit_dataset": "CICIDS2017_no_metadata_parquet (train contiguous blocks only)",
        "fit_rows": n_train_fit,
    }, scaler_path)

    # Check CSE-CIC-IDS2018 feature order matches CICIDS2017 identically
    files18 = sorted(RAW_CIC18.glob("*.parquet"))
    feat_cols_18 = [c for c in pq.ParquetFile(files18[0]).schema_arrow.names if c != "Label"]
    order_match = (feat_cols == feat_cols_18)

    meta = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "software_versions": {
            "python": sys.version.split()[0],
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
        "canonical_77_feature_order": feat_cols,
        "cicids2017_vs_2018_exact_order_match": order_match,
        "scaler_artifact": str(scaler_path.relative_to(ROOT)),
        "scaler_sha256": sha256_file(scaler_path),
        "scaler_fit_rows": n_train_fit,
        "constant_features_in_cicids2017_train": constant_feats,
        "protocol_value_counts_cicids2017_train": dict(proto_counts.most_common(10)),
        "production_78_compat": False,
        "production_78_compat_note": "67/78 column name match vs artifacts/scalers/network_scaler_2026_08_12.pkl; do NOT mix silently.",
    }
    meta_path = OUT_META / "network_finalization_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2))

    # Write feature contracts
    (OUT_FC / "network_cicids_77feat_contract.json").write_text(json.dumps({
        "contract_name": "cicids_no_metadata_77feat_v1",
        "feature_count": 77,
        "features_ordered": feat_cols,
        "compatible_datasets": ["CICIDS2017_no_metadata_parquet", "CSE_CIC_IDS2018_no_metadata_parquet"],
        "compatible_with_production_78_scaler": False,
        "constant_features_in_train": constant_feats,
        "canonical_binary_label": {"0": "benign", "1": "malicious"},
    }, indent=2))
    (OUT_FC / "network_ctu13_9feat_contract.json").write_text(json.dumps({
        "contract_name": "ctu13_binetflow_9feat_v1",
        "feature_count": 9,
        "features_ordered": ["dur", "proto", "dir", "state", "stos", "dtos", "tot_pkts", "tot_bytes", "src_bytes"],
        "compatible_with_cicids": False,
        "classes": ["botnet", "normal", "background"],
    }, indent=2))
    print(f"Done. Scaler fit on {n_train_fit:,} CICIDS2017 train rows. Constant feats: {constant_feats}. Order match 2017==2018: {order_match}.")


if __name__ == "__main__":
    main()
