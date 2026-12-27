import requests
import time
import random

API_URL = "http://localhost:8000/api/analyze"

def simulate_threats():
    print("🚀 Starting Cyberai Threat Simulator...")
    print("This script will send simulated network events to the backend to populate the dashboard.")
    
    scenarios = [
        # Normal Traffic
        {"network": {"features": {"destination_port": 443, "total_fwd_packets": 10, "fwd_packet_length_mean": 64, "source_ip": "1.2.3.4"}}, "label": "Normal"},
        # Potential DDoS
        {"network": {"features": {"destination_port": 80, "total_fwd_packets": 1500, "fwd_packet_length_mean": 800, "source_ip": "11.22.33.44"}}, "label": "DDoS Pattern"},
        # Phishing Attempt
        {"phishing": {"url": "http://verify-your-identity-paypal.wellsfargo-secure.com/login", "source_ip": "5.5.5.5"}, "label": "Phishing URL"},
        # Zero-Day Anomaly
        {"network": {"features": {"destination_port": 65535, "fwd_packet_length_mean": 1400, "flow_iat_max": 9000000, "source_ip": "99.88.77.66"}}, "label": "Zero-Day Anomaly"},
        # Critical Exploit
        {"network": {"features": {"destination_port": 22, "total_fwd_packets": 500, "init_win_bytes_forward": -1, "source_ip": "6.6.6.6"}}, "label": "SSH Brute Force"},
        # Persistent Attacker Phase 1
        {"network": {"features": {"destination_port": 445, "total_fwd_packets": 20, "source_ip": "192.168.1.100"}}, "label": "Scanner Activity"},
        # Multi-Vector Attack
        {"network": {"features": {"destination_port": 443, "total_fwd_packets": 80, "init_win_bytes_forward": 2048, "source_ip": "192.168.1.100"}}, 
         "phishing": {"url": "http://update-system-patch.com", "source_ip": "192.168.1.100"}, 
         "label": "Compound Attack"}
    ]

    while True:
        scenario = random.choice(scenarios)
        print(f"\n[SIM] Sending: {scenario['label']}")
        
        try:
            payload = {"label": scenario["label"]}
            if "network" in scenario: payload["network"] = scenario["network"]
            if "phishing" in scenario: payload["phishing"] = scenario["phishing"]
            
            print(f"[DEBUG] Sending Payload: {payload}")
            response = requests.post(API_URL, json=payload)
            if response.status_code == 200:
                print(f"[ACK] Dashboard updated: {response.json()['severity']}")
            else:
                print(f"[ERR] Backend error: {response.status_code}")
        except Exception as e:
            print(f"[ERR] Could not connect to backend: {e}")
            print("      Make sure uvicorn is running on port 8000.")

        time.sleep(random.uniform(3, 8))

if __name__ == "__main__":
    simulate_threats()
