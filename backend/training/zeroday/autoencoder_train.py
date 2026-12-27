import pandas as pd
import numpy as np
import os
import joblib
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import train_test_split

def train_zero_day_autoencoder():
    # --------------------------------------------------------------------------
    # CONFIGURATION & PATHS
    # --------------------------------------------------------------------------
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
    
    # Updated path logic to match project structure
    INPUT_FILE = os.path.join(PROJECT_ROOT, "data", "network", "cicids_normal_only_1M.csv")
    if not os.path.exists(INPUT_FILE):
        INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Network Anomaly", "cicids_normal_only.csv")
    if not os.path.exists(INPUT_FILE):
        INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "cicids_normal_only.csv")
        
    MODEL_OUTPUT = os.path.join(PROJECT_ROOT, "artifacts", "network", "zeroday_autoencoder.pkl")
    SCALER_OUTPUT = os.path.join(PROJECT_ROOT, "artifacts", "scalers", "zeroday_scaler.pkl")
    
    print(f"[*] Starting Zero-Day Autoencoder Training (Sklearn MLP Implementation)")
    print(f"[*] Note: TensorFlow is unavailable on Python 3.14; using Sklearn MLPRegressor as a robust alternative.")
    print(f"[*] Input Data: {INPUT_FILE}")
    print(f"[*] Output Model: {MODEL_OUTPUT}")

    # Safety Check: Ensure data exists
    if not os.path.exists(INPUT_FILE):
        print(f"[!] Error: Normal-only dataset not found at {INPUT_FILE}")
        return

    # 1. Load the normal-only dataset
    print("\n[-] Loading normal-only dataset...")
    try:
        # Sample for speed
        df = pd.read_csv(INPUT_FILE, nrows=50000)
        # Drop non-feature columns
        df = df.drop(columns=['target', 'label', 'timestamp', 'source_ip', 'dest_ip'], errors='ignore')
        print(f"    Dataset loaded. Shape: {df.shape}")
    except Exception as e:
        print(f"[!] Error loading dataset: {e}")
        return

    # 2. Apply StandardScaler to features
    print("[-] Scaling features...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df)
    
    # Save the scaler for inference
    os.makedirs(os.path.dirname(SCALER_OUTPUT), exist_ok=True)
    joblib.dump(scaler, SCALER_OUTPUT)
    print(f"    Scaler saved to {SCALER_OUTPUT}")

    # 3. Build a deep autoencoder using MLPRegressor
    # hidden_layer_sizes represents the encoder -> bottleneck -> decoder path
    print("\n[-] Initializing Deep Autoencoder (64 -> 32 -> 16 -> 32 -> 64)...")
    model = MLPRegressor(
        hidden_layer_sizes=(64, 32, 16, 32, 64),
        activation='relu',
        solver='adam',
        max_iter=20, # Equivalent to 'epochs'
        batch_size=256,
        verbose=True,
        random_state=42
    )

    # 5. Train model
    print("\n[-] Training Autoencoder...")
    try:
        # For an autoencoder, we train the model to predict its own input (X -> X)
        model.fit(X_scaled, X_scaled)
        print("    Model training completed.")
    except Exception as e:
        print(f"[!] Error during training: {e}")
        return

    # 6. Save trained model
    print(f"\n[*] Saving model to {MODEL_OUTPUT}...")
    try:
        os.makedirs(os.path.dirname(MODEL_OUTPUT), exist_ok=True)
        joblib.dump(model, MODEL_OUTPUT)
        print("[SUCCESS] Zero-Day Autoencoder training and export complete.")
    except Exception as e:
        print(f"[!] Error saving model: {e}")

if __name__ == "__main__":
    train_zero_day_autoencoder()
