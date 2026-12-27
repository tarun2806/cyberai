import os
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

def get_project_root():
    # This file is in src/models/phishing/
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))

def feature_engineering(df):
    df['url_len'] = df['url'].apply(len)
    df['digit_count'] = df['url'].apply(lambda x: sum(c.isdigit() for c in x))
    df['special_char_count'] = df['url'].apply(lambda x: sum(not c.isalnum() for c in x))
    df['has_at'] = df['url'].apply(lambda x: 1 if '@' in x else 0)
    df['has_hyphen'] = df['url'].apply(lambda x: 1 if '-' in x else 0)
    df['has_dot'] = df['url'].apply(lambda x: 1 if '.' in x else 0)
    df['has_double_slash'] = df['url'].apply(lambda x: 1 if '//' in x else 0)
    return df

def train_phishing_url_baseline():
    PROJECT_ROOT = get_project_root()
    INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Phishing", "phishing_urls_cleaned.csv")
    MODEL_OUTPUT = os.path.join(PROJECT_ROOT, "assets", "phishing_url_baseline.pkl")
    SCALER_OUTPUT = os.path.join(PROJECT_ROOT, "assets", "phishing_url_scaler.pkl")

    if not os.path.exists(INPUT_FILE):
        print(f"[!] Input not found: {INPUT_FILE}")
        return

    print(f"[*] Training Phishing URL Baseline...")
    df = pd.read_csv(INPUT_FILE)
    df = feature_engineering(df)
    
    feature_cols = ['url_len', 'digit_count', 'special_char_count', 'has_at', 'has_hyphen', 'has_dot', 'has_double_slash']
    X = df[feature_cols]
    y = df['label']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    clf = LogisticRegression(max_iter=1000, solver='liblinear', random_state=42)
    clf.fit(X_train_scaled, y_train)

    print(f"    Accuracy: {accuracy_score(y_test, clf.predict(X_test_scaled)):.4f}")
    
    joblib.dump(clf, MODEL_OUTPUT)
    joblib.dump(scaler, SCALER_OUTPUT)
    print(f"[SUCCESS] Saved to {MODEL_OUTPUT}")

if __name__ == "__main__":
    train_phishing_url_baseline()
