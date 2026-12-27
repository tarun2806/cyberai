import subprocess
import os
import sys
import time

def run_script(script_path):
    print(f"\n{'='*60}")
    print(f"[*] RUNNING: {os.path.basename(script_path)}")
    print(f"{'='*60}")
    
    start_time = time.time()
    try:
        if not os.path.exists(script_path):
            print(f"[!] Error: Script not found at {script_path}")
            return False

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
    sys.stdout.reconfigure(line_buffering=True)
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # Updated to use the 3 available Scripts
    scripts = [
        "network_preprocessing.py",
        "malware_preprocessing.py",
        "phishing_preprocessing.py"
    ]
    
    total_start_time = time.time()
    results = []
    
    print("🚀 Starting Unified Preprocessing Pipeline...")
    
    for script_name in scripts:
        script_path = os.path.join(SCRIPT_DIR, script_name)
        success = run_script(script_path)
        results.append((script_name, success))
            
    # Final Summary
    total_duration = time.time() - total_start_time
    print(f"\n{'#'*60}")
    print(f"PIPELINE SUMMARY (Total Time: {total_duration/60:.2f} minutes)")
    print(f"{'#'*60}")
    
    for name, success in results:
        status = "✅ SUCCESS" if success else "❌ FAILED"
        print(f"{name:35} : {status}")

if __name__ == "__main__":
    main()
