import os
import pandas as pd
import numpy as np

def get_project_root():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(current_dir))

# --------------------------------------------------------------------------
# 1. CICIDS 2017
# --------------------------------------------------------------------------

def preprocess_cicids():
    PROJECT_ROOT = get_project_root()
    # Assuming raw files might be split, or we look for "Wednesday-workingHours.pcap_ISCX.csv" etc.
    # For baseline simplicity, we assume one merged raw file or we skip if not found.
    # This script mimics the logic of reducing/cleaning the heavy dataset.
    
    INPUT_DIR = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "Raw")
    OUTPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "cicids_cleaned_1M.csv") # Reduced version
    
    print(f"\n[*] [CICIDS] Preprocessing...")
    
    # Check if we already have the cleaned file to avoid re-processing 1GB+
    if os.path.exists(OUTPUT_FILE):
        print(f"    Cleaned file already exists at {OUTPUT_FILE}. Skipping heavy processing.")
        return

    print("    [!] Raw data processing not fully implemented in this unified script (filesize > 1GB).")
    print("    Please ensure 'cicids_cleaned_1M.csv' exists in Data/Network Anamoly/.")

# --------------------------------------------------------------------------
# 2. UNSW-NB15
# --------------------------------------------------------------------------

def preprocess_unsw():
    PROJECT_ROOT = get_project_root()
    INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "UNSW_NB15_training-set.csv")
    OUTPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "unsw_nb15_cleaned.csv")
    
    print(f"\n[*] [UNSW-NB15] Preprocessing...")
    
    if os.path.exists(OUTPUT_FILE):
        print("    Cleaned file already exists.")
        return
        
    if not os.path.exists(INPUT_FILE):
        print(f"    [!] Raw input not found: {INPUT_FILE}")
        return

    try:
        df = pd.read_csv(INPUT_FILE)
        # Standardize labels
        # 'label' column usually exists (0 or 1)
        if 'label' in df.columns:
            df = df.rename(columns={'label': 'target'})
        
        # Select common features if strict schema needed, else save all
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"[SUCCESS] Saved to {OUTPUT_FILE}")
    except Exception as e:
        print(f"    [!] Error: {e}")

# --------------------------------------------------------------------------
# 3. CTU-13
# --------------------------------------------------------------------------

def preprocess_ctu13():
    PROJECT_ROOT = get_project_root()
    # Placeholder for CTU logic
    print(f"\n[*] [CTU-13] Preprocessing logic placeholder.")

def run_all_network_prep():
    preprocess_cicids()
    preprocess_unsw()
    preprocess_ctu13()

if __name__ == "__main__":
    run_all_network_prep()
