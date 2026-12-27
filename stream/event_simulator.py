import time
import random
import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("EventSimulator")

API_URL = "http://localhost:8000/api/agent/ask"

def simulate_phishing():
    urls = ["http://secure-login-bank.com/update", "http://amazon-verify-account.net", "http://legit-site.com"]
    return {
        "phishing": {
            "url": random.choice(urls),
            "email_text": "Please click here to verify your account immediately or it will be suspended.",
            "source_ip": f"192.168.1.{random.randint(2, 254)}"
        }
    }

def simulate_network_anomaly():
    return {
        "network": {
            "features": {
                "duration": random.uniform(0.1, 5.0),
                "src_bytes": random.randint(1000, 1000000),
                "dst_bytes": random.randint(100, 50000),
                "count": random.randint(50, 500), # High count implies small burst/DDoS
                "source_ip": f"10.0.0.{random.randint(10, 50)}"
            }
        }
    }

def simulate_malware():
    return {
        "malware_features": {
            "api_calls": ["CreateProcess", "OpenProcess", "WriteProcessMemory"],
            "entropy": random.uniform(5.5, 7.9),
            "file_size": random.randint(50000, 2000000)
        }
    }

def start_simulation():
    logger.info("[🚀] Starting Real-time Autonomous Security Simulation...")
    while True:
        # Randomly pick an attack vector
        vector = random.choice([simulate_phishing, simulate_network_anomaly, simulate_malware])
        payload = vector()
        
        try:
            logger.info(f"[*] Sending Telemetry: {list(payload.keys())[0].upper()}")
            response = requests.post(API_URL, json=payload, timeout=5)
            if response.status_code == 200:
                res_data = response.json()
                logger.info(f"    [✔] SOC Agent Response: {res_data['severity']} | Action: {res_data['action']}")
            else:
                logger.error(f"    [✘] API Error: {response.status_code}")
        except Exception as e:
            logger.error(f"    [✘] Connection Failed: {e}")
            
        time.sleep(random.uniform(2, 5))

if __name__ == "__main__":
    start_simulation()
