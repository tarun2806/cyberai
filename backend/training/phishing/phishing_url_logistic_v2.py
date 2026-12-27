import os
import pandas as pd
import numpy as np
import joblib
import math
from collections import Counter
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def calculate_entropy(text):
    if not text:
        return 0
    entropy = 0
    length = len(text)
    counts = Counter(text)
    for count in counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy

def extract_features(df):
    print("[-] Extracting features (Lexical + Character)...")
    df['url_length'] = df['url'].apply(len)
    df['digit_count'] = df['url'].apply(lambda x: sum(c.isdigit() for c in x))
    df['special_count'] = df['url'].apply(lambda x: sum(not c.isalnum() for c in x))
    df['has_at'] = df['url'].apply(lambda x: x.count('@'))
    df['has_dash'] = df['url'].apply(lambda x: x.count('-'))
    df['has_dot'] = df['url'].apply(lambda x: x.count('.'))
    df['has_double_slash'] = df['url'].apply(lambda x: x.count('//'))
    df['entropy'] = df['url'].apply(calculate_entropy)
    return df

def train_phishing_logistic_v2():
    # Detect Project Root (assuming script is in Backend/models/phishing/)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    
    input_file = os.path.join(project_root, "Data", "Phishing", "phishing_urls_cleaned.csv")
    model_output = os.path.join(project_root, "assets", "phishing_url_logistic_v2.pkl")
    
    print(f"[*] Starting Phishing URL V2 Training (Logistic Regression Fallback)")
    
    if not os.path.exists(input_file):
        print(f"[!] Error: Dataset not found.")
        return

    # 1. Load dataset
    df = pd.read_csv(input_file)
    
    # 2. Extract features
    df = extract_features(df)
    
    feature_cols = [
        'url_length', 'digit_count', 'special_count', 'entropy', 
        'has_at', 'has_dash', 'has_dot', 'has_double_slash'
    ]
    
    X = df[feature_cols]
    y = df['label']
    
    # 3. Stratified train-test split (80/20)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    
    # 4. Standardize for Logistic Regression
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # 5. Train Logistic Regression
    print("[-] Training Logistic Regression...")
    clf = LogisticRegression(max_iter=1000, random_state=42, solver='liblinear')
    clf.fit(X_train_scaled, y_train)
    
    # 6. Evaluate
    print("[*] Evaluation Results:")
    y_pred = clf.predict(X_test_scaled)
    
    print(f"    Accuracy  : {accuracy_score(y_test, y_pred):.4f}")
    print(f"    Precision : {precision_score(y_test, y_pred):.4f}")
    print(f"    Recall    : {recall_score(y_test, y_pred):.4f}")
    print(f"    F1-Score  : {f1_score(y_test, y_pred):.4f}")
    
    # 7. Save model
    os.makedirs(os.path.dirname(model_output), exist_ok=True)
    # We save both the model and the scaler for the fallback path
    save_package = {
        'model': clf,
        'scaler': scaler,
        'features': feature_cols
    }
    joblib.dump(save_package, model_output)
    print(f"[SUCCESS] Fallback model saved to: {model_output}")

if __name__ == "__main__":
    train_phishing_logistic_v2()
