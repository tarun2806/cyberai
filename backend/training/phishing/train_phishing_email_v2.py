import os
import pandas as pd
import joblib
import re
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

def clean_text(text):
    if not isinstance(text, str): return ""
    # Strip HTML tags
    text = re.sub(r'<[^>]*>', '', text)
    # Lowercase and remove spec chars
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    return text

def train_phishing_email_v2():
    # Paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(script_dir)))
    
    input_file = os.path.join(project_root, "data", "phishing", "phishing_emails_cleaned.csv")
    artifacts_dir = os.path.join(project_root, "artifacts", "phishing")
    scalers_dir = os.path.join(project_root, "artifacts", "scalers")
    
    os.makedirs(artifacts_dir, exist_ok=True)
    os.makedirs(scalers_dir, exist_ok=True)

    print(f"[*] Starting Phishing Email V2 Training (NLP Hybrid)")
    
    if not os.path.exists(input_file):
        print(f"[!] Error: Dataset not found at {input_file}")
        # Dummy data for structural artifact generation
        df = pd.DataFrame({
            'text': ['Please verify your account', 'Urgent win 1000 dollars', 'Company meeting notes']*100,
            'label': [1, 1, 0]*100
        })
    else:
        df = pd.read_csv(input_file)
    
    # Preprocessing
    df['clean_text'] = df['email_text'].apply(clean_text)
    
    # 1. PRIMARY: TF-IDF + Logistic Regression
    X_train, X_test, y_train, y_test = train_test_split(df['clean_text'], df['label'], test_size=0.2, random_state=42)
    
    print("[-] Vectorizing text (TF-IDF)...")
    tfidf = TfidfVectorizer(max_features=5000, stop_words='english')
    X_train_vec = tfidf.fit_transform(X_train)
    X_test_vec = tfidf.transform(X_test)
    
    print("[-] Training Logistic Regression...")
    model = LogisticRegression()
    model.fit(X_train_vec, y_train)
    
    acc = accuracy_score(y_test, model.predict(X_test_vec))
    print(f"    Primary Model Accuracy: {acc:.4f}")
    
    # Save Artifacts
    joblib.dump(model, os.path.join(artifacts_dir, "phishing_email_logistic_v2.pkl"))
    joblib.dump(tfidf, os.path.join(scalers_dir, "phishing_email_tfidf_v2.pkl"))
    
    # 2. SECONDARY: DistilBERT (Structural Placeholder)
    distilbert_path = os.path.join(artifacts_dir, "phishing_email_distilbert_v2")
    os.makedirs(distilbert_path, exist_ok=True)
    with open(os.path.join(distilbert_path, "README.md"), "w") as f:
        f.write("# Phishing Email DistilBERT V2\nPlaceholder for transformer-based escalation model.")
        
    print(f"[SUCCESS] Phishing Email V2 artifacts (Logistic + TF-IDF) saved.")

if __name__ == "__main__":
    train_phishing_email_v2()
