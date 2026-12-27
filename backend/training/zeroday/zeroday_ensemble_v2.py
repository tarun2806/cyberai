import pandas as pd
import numpy as np
import joblib
import os
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

def train_zeroday_isolation_forest():
    # --------------------------------------------------------------------------
    # PATH CONFIGURATION
    # --------------------------------------------------------------------------
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
    
    # Standardized paths for Zero-Day anomaly detection
    INPUT_FILE = os.path.join(PROJECT_ROOT, "data", "network", "cicids_normal_only_1M.csv")
    MODEL_OUTPUT = os.path.join(PROJECT_ROOT, "artifacts", "network", "zeroday_isolation_forest_v2.pkl")
    SCALER_OUTPUT = os.path.join(PROJECT_ROOT, "artifacts", "scalers", "zeroday_scaler_v2.pkl")

    print(f"[*] Starting Zero-Day V2 Training (Isolation Forest)")
    print(f"[*] Input Data: {INPUT_FILE}")
    print(f"[*] Output Model: {MODEL_OUTPUT}")

    if not os.path.exists(INPUT_FILE):
        print(f"[!] Error: Dataset not found at {INPUT_FILE}")
        return

    # 1. Load Data
    print("[-] Loading normal traffic data...")
    try:
        df = pd.read_csv(INPUT_FILE, engine='pyarrow', nrows=100000)
    except:
        df = pd.read_csv(INPUT_FILE, nrows=100000)
    
    # Drop labels if present (we only need features for unsupervised)
    if 'target' in df.columns:
        df = df.drop(columns=['target'])
    if 'Label' in df.columns:
        df = df.drop(columns=['Label'])

    print(f"    Shape: {df.shape}")

    # 2. Preprocessing
    # Standard scaling is important for Isolation Forest distance metrics
    print("[-] Scaling features...")
    scaler = StandardScaler()
    X = scaler.fit_transform(df)

    # 3. Train Isolation Forest
    # n_estimators=100 is standard. contamination='auto' or low (since data is "normal")
    print("[-] Training Isolation Forest...")
    clf = IsolationForest(
        n_estimators=100,
        contamination=0.01, # Expect very few anomalies in "normal" training data
        max_samples='auto',
        random_state=42,
        n_jobs=-1,
        verbose=1
    )
    
    clf.fit(X)
    print("    Training complete.")

    # 4. Save
    print(f"\n[*] Saving V2 artifacts to {os.path.dirname(MODEL_OUTPUT)}...")
    os.makedirs(os.path.dirname(MODEL_OUTPUT), exist_ok=True)
    
    joblib.dump(clf, MODEL_OUTPUT)
    joblib.dump(scaler, SCALER_OUTPUT)
    print("[SUCCESS] Zero-Day Isolation Forest V2 saved.")
    
    print("\n[INFO] Ensemble Strategy:")
    print("       Final Score = (0.7 * Autoencoder_Score) + (0.3 * IsolationForest_Score)")

if __name__ == "__main__":
    train_zeroday_isolation_forest()
