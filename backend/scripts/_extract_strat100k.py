"""
Extract a stratified 100k sample from the 4GB ember_cleaned_300k.csv FAST.
Strategy:
  1) Read ONLY the 'label' column (tiny, fast)
  2) Compute stratified row indices for N rows preserving class ratio
  3) Read again using skiprows / usecols (read only selected rows)
  4) Write a compact <1GB CSV for downstream training
"""

import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(PROJECT_ROOT, "data", "malware")
SRC = os.path.join(DATA_DIR, "ember_cleaned_300k.csv")
DST = os.path.join(DATA_DIR, "ember_2018_strat100k_202608.csv")
N = 100000
SEED = 20260811

if __name__ == "__main__":
    print(f"[1/4] Loading label column from {os.path.basename(SRC)} ...")
    labels_df = pd.read_csv(SRC, usecols=["label"])
    total = len(labels_df)
    print(f"      Total rows: {total}")
    print(f"      Label distribution:\n{labels_df['label'].value_counts().to_string()}")

    print(f"\n[2/4] Stratified index selection (N={N}, seed={SEED}) ...")
    idx = np.arange(total)
    take_idx, _ = train_test_split(
        idx, train_size=N, stratify=labels_df["label"].values, random_state=SEED
    )
    take_idx_sorted = np.sort(take_idx)
    print(f"      Selected {len(take_idx_sorted)} rows, sorted for fast read.")

    # Build skiprows set: all indices EXCEPT 0 (header) + those selected
    take_set = set(int(x) for x in take_idx_sorted.tolist())
    # +1 offset because pandas counts header as row 0 in skiprows semantics,
    # but usecols+skiprows: skiprows skips data rows if list-like.
    def _skip(i):
        # header at position 0 is always read. Data rows start at 1.
        if i == 0:
            return False
        return (i - 1) not in take_set

    total_to_skip = total - N
    total_to_keep = N
    print(f"      Skipping {total_to_skip} rows / keeping {total_to_keep}.")

    print(f"\n[3/4] Reading selected rows (this may take a few minutes) ...")
    skip_gen = (i for i in range(1, total + 1) if (i - 1) not in take_set)
    # Use a list for speed
    skip_list = [i for i in range(1, total + 1) if (i - 1) not in take_set]
    print(f"      skip list built: {len(skip_list)} entries.")

    df = pd.read_csv(SRC, skiprows=skip_list, low_memory=False)
    print(f"      Read {len(df)} rows, {len(df.columns)} columns.")
    print(f"      Post-read label counts:\n{df['label'].value_counts().to_string()}")

    print(f"\n[4/4] Writing to {os.path.basename(DST)} ...")
    df.to_csv(DST, index=False)
    print(f"      Wrote {len(df)} rows.")
    sz_mb = os.path.getsize(DST) / (1024 * 1024)
    print(f"      Output size: {sz_mb:.1f} MB")
    print("\n[DONE]")
