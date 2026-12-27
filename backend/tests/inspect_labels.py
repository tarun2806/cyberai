import pandas as pd
import numpy as np

def investigate():
    input_file = "../../data/malware/ember_baseline_small.csv"
    print(f"Loading {input_file}...")
    try:
        df = pd.read_csv(input_file, nrows=10000)
    except Exception as e:
        print(f"Error loading: {e}")
        return
        
    print("Initial Labels:")
    print(df['label'].value_counts(dropna=False))
    
    df = df.dropna()
    df['label'] = df['label'].astype(int)
    
    print("\nAfter dropna and astype(int):")
    print(df['label'].value_counts(dropna=False))
    
    # Check if there are only 0s in the first 5000 rows (used in test_model_evaluation.py)
    df_5000 = pd.read_csv(input_file, nrows=5000)
    df_5000 = df_5000.dropna()
    df_5000['label'] = df_5000['label'].astype(int)
    df_5000 = df_5000[df_5000['label'].isin([0, 1])]
    mapped_y_5000 = df_5000['label'].map({-1: 0, 0: 0, 1: 1}).fillna(0).astype(int)
    
    print("\nLabel distribution in first 5000 rows (mapped):")
    print(mapped_y_5000.value_counts(dropna=False))
    
    # Check overall dataset labels (if it's not too big)
    try:
        df_full_labels = pd.read_csv(input_file, usecols=['label'])
        print("\nFull dataset labels:")
        print(df_full_labels['label'].value_counts(dropna=False))
    except Exception as e:
        print(f"Error loading full dataset labels: {e}")

if __name__ == "__main__":
    investigate()
