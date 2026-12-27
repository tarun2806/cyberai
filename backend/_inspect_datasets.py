import pandas as pd
import numpy as np
import os

for name, path in [
    ('ember_baseline_small', '../data/malware/ember_baseline_small.csv'),
    ('ember_cleaned_300k', '../data/malware/ember_cleaned_300k.csv'),
]:
    print(f'\n=== Dataset: {name} ===')
    if os.path.exists(path):
        df_head = pd.read_csv(path, nrows=5)
        print(f'Columns ({len(df_head.columns)}): first 10 = {list(df_head.columns)[:10]}')
        print(f'Has label col: {"label" in df_head.columns}')
        print(f'Has sha256 col: {"sha256" in df_head.columns}')
        
        if 'label' in df_head.columns:
            df_labels = pd.read_csv(path, usecols=['label'])
            print(f'Label value counts:')
            print(df_labels['label'].value_counts().to_string())
            print(f'Label dtypes: {df_labels["label"].dtype}')
            print(f'NaN labels: {df_labels["label"].isna().sum()}')
        else:
            last_col = df_head.columns[-1]
            df_labels = pd.read_csv(path, usecols=[last_col])
            print(f'Last column ({last_col}) distribution:')
            print(df_labels[last_col].value_counts().to_string())
    else:
        print(f'  FILE NOT FOUND: {path}')
