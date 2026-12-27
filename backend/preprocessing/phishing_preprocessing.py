import os
import pandas as pd
import numpy as np
import re
import random
import csv

def get_project_root():
    # PROJECT/src/preprocessing/ -> PROJECT
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(current_dir))

# --------------------------------------------------------------------------
# 1. PHISHING URL PREPROCESSING
# --------------------------------------------------------------------------

def preprocess_phishing_urls():
    PROJECT_ROOT = get_project_root()
    INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Phishing", "phishing_site_urls.csv") # Kaggle dataset
    OUTPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Phishing", "phishing_urls_cleaned.csv")
    
    print(f"\n[*] [Phishing URL] processing...")
    
    if not os.path.exists(INPUT_FILE):
        print(f"[!] Input not found: {INPUT_FILE}")
        return

    try:
        # Try loading standard format
        df = pd.read_csv(INPUT_FILE)
    except:
        print("[!] Error reading CSV.")
        return

    # Standardize columns
    # Expected: 'URL' and 'Label' (good/bad)
    if 'URL' in df.columns:
        df = df.rename(columns={'URL': 'url'})
    if 'Label' in df.columns:
        df = df.rename(columns={'Label': 'label'})
    
    # Filter
    df = df[['url', 'label']].dropna()
    df['url'] = df['url'].astype(str)
    
    # Save
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"[SUCCESS] Saved {len(df)} URLs to {OUTPUT_FILE}")


# --------------------------------------------------------------------------
# 2. PHISHING EMAIL GENERATION & PREPROCESSING
# --------------------------------------------------------------------------

def generate_and_preprocess_emails():
    PROJECT_ROOT = get_project_root()
    OUTPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Phishing", "phishing_emails_cleaned.csv")
    
    print(f"\n[*] [Phishing Email] Generating/Preprocessing...")
    
    # Simulating a dataset for 'Vibe Coding' if no raw source exists, 
    # or loading from raw if available. The previous scripts simulated generation.
    
    data = []
    
    # Legitimate Samples
    legit_templates = [
        "Hi Team, Meeting rescheduled to 3 PM.",
        "Please find the attached quarterly report.",
        "Your Amazon order #12345 has shipped.",
        "Happy Birthday! Let's celebrate.",
        "Project update: Phase 1 complete."
    ]
    
    # Phishing Samples
    phish_templates = [
        "URGENT: Your account will be suspended. Verify now.",
        "You have won a lottery! Click here to claim.",
        "CEO Request: Wire transfer needed urgently.",
        "Password expiry notification. Update immediately.",
        "Suspicious login detected. Secure your account."
    ]
    
    # Generate 5000 of each
    print("    Generating synthetic email data...")
    for _ in range(5000):
        data.append({"email_text": random.choice(legit_templates) + " " + str(random.random()), "label": 0})
        data.append({"email_text": random.choice(phish_templates) + " " + str(random.random()), "label": 1})
        
    df = pd.DataFrame(data)
    df = df.sample(frac=1).reset_index(drop=True) # Shuffle
    
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"[SUCCESS] Saved {len(df)} emails to {OUTPUT_FILE}")

def run_all_phishing_prep():
    preprocess_phishing_urls()
    generate_and_preprocess_emails()

if __name__ == "__main__":
    run_all_phishing_prep()
