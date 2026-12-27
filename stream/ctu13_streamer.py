import pandas as pd
import requests
import time
import os
import glob
import random

def stream_ctu13_traffic():
    """
    Simulates real-time network traffic by streaming the CTU-13 dataset
    to the Cyberai FastAPI backend.
    """
    # --------------------------------------------------------------------------
    # CONFIGURATION & PATHS
    # --------------------------------------------------------------------------
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
    
    INPUT_DIR = os.path.join(PROJECT_ROOT, "Data", "Realtime", "CTU 13")
    API_URL = "http://localhost:8000/api/analyze"
    
    print(f"[*] Starting CTU-13 Real-Time Traffic Streamer")
    print(f"[*] Target API: {API_URL}")
    print(f"[*] Data Source: {INPUT_DIR}")

    # 1. Identify parquet files
    parquet_files = glob.glob(os.path.join(INPUT_DIR, "*.parquet"))
    if not parquet_files:
        print(f"[!] Error: No CTU-13 parquet files found at {INPUT_DIR}")
        return

    # Pick a random file for simulation variety
    chosen_file = random.choice(parquet_files)
    print(f"[-] Loading scenario file: {os.path.basename(chosen_file)}")

    try:
        df = pd.read_parquet(chosen_file)
        # Normalize columns for internal logic
        df.columns = [c.lower().strip().replace(' ', '_') for c in df.columns]
        print(f"    Loaded {len(df):,d} network flows.")
    except Exception as e:
        print(f"[!] Error loading parquet: {e}")
        return

    # 2. Iterate and Stream
    print("\n[🚀] Beginning Live Stream (Ctrl+C to stop)...")
    print(f"{'INDEX':<10} | {'DUR':<8} | {'PKTS':<8} | {'BYTES':<10} | {'STATUS'}")
    print("-" * 60)

    try:
        for idx, row in df.iterrows():
            # Construct a feature set compatible with the backend InferenceEngine
            # The backend expects a 'network' object with 'features'
            payload = {
                "network": {
                    "features": {
                        "dur": float(row.get('dur', 0)),
                        "tot_pkts": float(row.get('tot_pkts', 0)),
                        "tot_bytes": float(row.get('tot_bytes', 0)),
                        "src_bytes": float(row.get('src_bytes', 0)),
                        # Map categorical states/protos to dummy numbers if needed
                        "raw_proto": str(row.get('proto', 'TCP')),
                        "raw_state": str(row.get('state', 'EST'))
                    }
                }
            }

            # Send to Backend
            try:
                response = requests.post(API_URL, json=payload, timeout=2)
                if response.status_code == 200:
                    res_json = response.json()
                    severity = res_json.get('severity', 'UNKNOWN')
                    score = res_json.get('threat_score', 0)
                    
                    print(f"{idx:<10} | {row['dur']:<8.4f} | {row['tot_pkts']:<8} | {row['tot_bytes']:<10} | [{severity}] Sc:{score}")
                else:
                    print(f"{idx:<10} | [FAILED] Server returned {response.status_code}")
            except requests.exceptions.ConnectionError:
                print(f"{idx:<10} | [ERROR] Backend Offline. Waiting 5s...")
                time.sleep(5)
                continue
            except Exception as e:
                print(f"{idx:<10} | [ERROR] {e}")

            # 3. Simulate real-world delay (0.5 to 1.5 seconds)
            time.sleep(random.uniform(0.5, 1.5))

    except KeyboardInterrupt:
        print("\n[!] Stream interrupted by user. Stopping...")
    finally:
        print("[*] CTU-13 Streaming Session Ended.")

if __name__ == "__main__":
    # Wait a moment to ensure user has uvicorn running
    time.sleep(2)
    stream_ctu13_traffic()
