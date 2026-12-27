import os
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

def get_project_root():
    # This file is in src/models/network/
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))

def train_network_baseline():
    PROJECT_ROOT = get_project_root()
    
    # 1. CICIDS 2017
    INPUT_CICIDS = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "cicids_cleaned_1M.csv")
    OUTPUT_CICIDS = os.path.join(PROJECT_ROOT, "assets", "network_cicids_baseline.pkl")
    
    if os.path.exists(INPUT_CICIDS):
        print(f"[*] Training Network Baseline (CICIDS)...")
        df = pd.read_csv(INPUT_CICIDS)
        X = df.drop(columns=['target'])
        y = df['target']
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
        clf = RandomForestClassifier(n_estimators=100, max_depth=20, n_jobs=-1, random_state=42)
        clf.fit(X_train, y_train)
        print(f"    Accuracy: {accuracy_score(y_test, clf.predict(X_test)):.4f}")
        joblib.dump(clf, OUTPUT_CICIDS)
        print(f"[SUCCESS] Saved to {OUTPUT_CICIDS}")

    # 2. UNSW-NB15
    INPUT_UNSW = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "unsw_nb15_cleaned.csv")
    OUTPUT_UNSW = os.path.join(PROJECT_ROOT, "assets", "network_unsw_baseline.pkl")
    
    if os.path.exists(INPUT_UNSW):
        print(f"\n[*] Training Network Baseline (UNSW-NB15)...")
        df = pd.read_csv(INPUT_UNSW)
        X = df.drop(columns=['target'])
        y = df['target']
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
        clf = RandomForestClassifier(n_estimators=100, max_depth=20, n_jobs=-1, random_state=42)
        clf.fit(X_train, y_train)
        print(f"    Accuracy: {accuracy_score(y_test, clf.predict(X_test)):.4f}")
        joblib.dump(clf, OUTPUT_UNSW)
        print(f"[SUCCESS] Saved to {OUTPUT_UNSW}")

if __name__ == "__main__":
    train_network_baseline()
