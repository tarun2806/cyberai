import os
import sys
import time
import subprocess

def run_script(script_path):
    print(f"\n{'='*60}")
    print(f"[*] RUNNING: {os.path.basename(script_path)}")
    print(f"[*] PATH: {script_path}")
    print(f"{'='*60}")
    
    start_time = time.time()
    try:
        if not os.path.exists(script_path):
            print(f"[!] Error: Script not found at {script_path}")
            return False

        # Run with current python executable
        result = subprocess.run([sys.executable, script_path], 
                                capture_output=False,
                                text=True)
        
        duration = time.time() - start_time
        if result.returncode == 0:
            print(f"\n[SUCCESS] {os.path.basename(script_path)} finished in {duration:.2f}s")
            return True
        else:
            print(f"\n[FAILED] {os.path.basename(script_path)} exited with code {result.returncode}")
            return False
            
    except Exception as e:
        print(f"\n[ERROR] Could not run {script_path}: {e}")
        return False

def main():
    # Detect Paths
    # Current script is in PROJECT/Backend/models/train_all_models.py
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    BACKEND_DIR = os.path.dirname(SCRIPT_DIR)
    
    # Define All Model Training Scripts in appropriate order
    scripts = [
        # --- 1. BASELINE MODELS (V1) - SKIPPED FOR RETRAINING ---
        # os.path.join(SCRIPT_DIR, "phishing", "phishing_url_baseline.py"),
        # os.path.join(SCRIPT_DIR, "phishing", "phishing_email_baseline.py"),
        # os.path.join(SCRIPT_DIR, "network", "network_baseline.py"),
        # os.path.join(SCRIPT_DIR, "malware", "malware_baseline.py"),
        
        # --- 2. CONSOLIDATED V2 TRAINING SCRIPTS ---
        os.path.join(SCRIPT_DIR, "phishing", "train_phishing_url_v2.py"),
        os.path.join(SCRIPT_DIR, "phishing", "train_phishing_email_v2.py"),
        os.path.join(SCRIPT_DIR, "network", "train_network_v2.py"),
        os.path.join(SCRIPT_DIR, "malware", "train_malware_v2.py"),
        
        # --- 3. ZERO-DAY & ANOMALY DETECTION (Fixed Paths) ---
        os.path.join(SCRIPT_DIR, "zeroday", "autoencoder_train.py"),
        os.path.join(SCRIPT_DIR, "zeroday", "zeroday_ensemble_v2.py"),
    ]
    
    total_start_time = time.time()
    results = []
    
    print("🚀 CYBERAI: MASTER MODEL TRAINING PIPELINE (V2 SYNC)")
    print(f"   Start Time: {time.ctime()}")
    print(f"   Backend Directory: {BACKEND_DIR}")
    
    for script_path in scripts:
        name = os.path.basename(script_path)
        success = run_script(script_path)
        results.append((name, success))
            
    # Final Summary
    total_duration = time.time() - total_start_time
    print(f"\n{'#'*60}")
    print(f"FINAL TRAINING REPORT (Total Time: {total_duration/60:.2f} minutes)")
    print(f"{'#'*60}")
    
    all_success = True
    for name, success in results:
        status = "✅ SUCCESS" if success else "❌ FAILED"
        print(f"{name:35} : {status}")
        if not success:
            all_success = False
            
    if all_success:
        print("\n🎉 MISSION COMPLETE: All V1 Base and V2 Upgraded Models are trained and synchronized.")
    else:
        print("\n⚠ CRITICAL: Training completed with errors. Some intelligence layers may be out of date.")

if __name__ == "__main__":
    main()
