import os
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

def get_project_root():
    # This file is in src/models/phishing/
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))

def train_phishing_email_baseline():
    PROJECT_ROOT = get_project_root()
    INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Phishing", "phishing_emails_cleaned.csv")
    MODEL_OUTPUT = os.path.join(PROJECT_ROOT, "assets", "phishing_email_baseline.pkl")
    VECTORIZER_OUTPUT = os.path.join(PROJECT_ROOT, "assets", "phishing_email_tfidf.pkl")

    if not os.path.exists(INPUT_FILE):
        print(f"[!] Input not found: {INPUT_FILE}")
        return

    print(f"[*] Training Phishing Email Baseline...")
    df = pd.read_csv(INPUT_FILE)
    
    X_raw = df['email_text'].fillna('') 
    y = df['label']

    vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
    X_tfidf = vectorizer.fit_transform(X_raw)

    X_train, X_test, y_train, y_test = train_test_split(X_tfidf, y, test_size=0.2, stratify=y, random_state=42)

    clf = LogisticRegression(max_iter=1000, solver='liblinear', random_state=42)
    clf.fit(X_train, y_train)

    print(f"    Accuracy: {accuracy_score(y_test, clf.predict(X_test)):.4f}")
    
    joblib.dump(clf, MODEL_OUTPUT)
    joblib.dump(vectorizer, VECTORIZER_OUTPUT)
    print(f"[SUCCESS] Saved to {MODEL_OUTPUT}")

if __name__ == "__main__":
    train_phishing_email_baseline()
