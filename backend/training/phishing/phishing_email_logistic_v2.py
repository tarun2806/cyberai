import os
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def train_phishing_email_v2():
    # Detect Project Root (assuming script is in Backend/models/phishing/)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    
    input_file = os.path.join(project_root, "Data", "Phishing", "phishing_emails_cleaned.csv")
    model_output = os.path.join(project_root, "assets", "phishing_email_logistic_v2.pkl")
    tfidf_output = os.path.join(project_root, "assets", "phishing_email_tfidf_v2.pkl")
    
    print(f"[*] Starting Phishing Email V2 Training (TF-IDF + Logistic)")
    
    if not os.path.exists(input_file):
        print(f"[!] Error: Dataset not found at {input_file}")
        return

    # 1. Load dataset
    df = pd.read_csv(input_file)
    
    # Ensure necessary columns exist
    if 'email_text' not in df.columns or 'label' not in df.columns:
        print("[!] Error: Required columns 'email_text' and 'label' not found.")
        return

    # Basic cleaning
    X_raw = df['email_text'].fillna("").astype(str)
    y = df['label']

    # 2. Handle single-class safely
    if len(np.unique(y)) < 2:
        print("[!] Warning: Only one class detected in training data. Training aborted for safety.")
        return

    # 3. TF-IDF vectorization
    print("[-] Vectorizing text with TF-IDF (max_features=5000)...")
    vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
    X_tfidf = vectorizer.fit_transform(X_raw)

    # 4. Stratified train-test split (80/20)
    X_train, X_test, y_train, y_test = train_test_split(
        X_tfidf, y, test_size=0.2, stratify=y, random_state=42
    )

    # 5. Train Logistic Regression
    print("[-] Training Logistic Regression Classifier...")
    clf = LogisticRegression(max_iter=1000, solver='liblinear', random_state=42)
    clf.fit(X_train, y_train)

    # 6. Evaluate
    print("[*] Evaluation Results:")
    y_pred = clf.predict(X_test)
    
    print(f"    Accuracy  : {accuracy_score(y_test, y_pred):.4f}")
    print(f"    Precision : {precision_score(y_test, y_pred):.4f}")
    print(f"    Recall    : {recall_score(y_test, y_pred):.4f}")
    print(f"    F1-Score  : {f1_score(y_test, y_pred):.4f}")

    # 7. Save model and vectorizer
    os.makedirs(os.path.dirname(model_output), exist_ok=True)
    joblib.dump(clf, model_output)
    joblib.dump(vectorizer, tfidf_output)
    print(f"[SUCCESS] Model saved to: {model_output}")
    print(f"[SUCCESS] Vectorizer saved to: {tfidf_output}")

if __name__ == "__main__":
    train_phishing_email_v2()
