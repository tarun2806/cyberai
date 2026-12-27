import pandas as pd
import joblib
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from features import PhishingFeatureExtractor

def train_model():
    print("🧠 Initializing Phishing AI Training...")
    extractor = PhishingFeatureExtractor()
    
    # 1. Create Synthetic Dataset (Seed Data)
    # Label 0: Benign, Label 1: Phishing
    data = [
        # Benign Examples
        ("google.com", 0), ("facebook.com", 0), ("youtube.com", 0),
        ("wikipedia.org", 0), ("amazon.com", 0), ("github.com", 0),
        ("stackoverflow.com", 0), ("reddit.com", 0), ("microsoft.com", 0),
        ("apple.com", 0), ("netflix.com", 0), ("linkedin.com", 0),
        ("nytimes.com", 0), ("cnn.com", 0), ("bbc.co.uk", 0),
        ("threatforge.ai", 0), ("openai.com", 0), ("python.org", 0),
        
        # Phishing Examples (Simulated)
        ("secure-login-paypal.com.verify.me", 1),
        ("apple-id-update-required.gq", 1),
        ("login-verify-account-security.tk", 1),
        ("banking-secure-authorize.net", 1),
        ("user-confirm-password-reset.com", 1),
        ("192.168.1.55/login.html", 1),
        ("amazon-prime-refund-claim.xyz", 1),
        ("google-drive-share-document-view.biz", 1),
        ("verify-credential-update-now.info", 1),
        ("signin-mobile-banking-alert.com", 1)
    ]
    
    # Expand dataset with variations to make model slightly robust
    expanded_data = []
    for url, label in data:
        expanded_data.append((url, label))
        if label == 0:
            expanded_data.append((f"https://www.{url}", label))
            expanded_data.append((f"http://{url}/home", label))
        else:
            expanded_data.append((f"http://{url}/login", label))
            expanded_data.append((f"{url}?id=12345", label))

    print(f"📊 Dataset size: {len(expanded_data)} samples")

    # 2. Extract Features
    X = []
    y = []
    
    print("⚙️ Extracting features...")
    for url, label in expanded_data:
        try:
            vector = extractor.get_feature_vector(url)
            X.append(vector)
            y.append(label)
        except Exception as e:
            print(f"Error parsing {url}: {e}")

    # 3. Train Model
    print("🏋️ Training Random Forest Classifier...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    clf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    clf.fit(X_train, y_train)
    
    # 4. Evaluate
    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"✅ Training Complete! Accuracy: {acc*100:.2f}%")
    
    # 5. Save Model
    os.makedirs('models', exist_ok=True)
    model_path = 'models/phishing_model.joblib'
    joblib.dump(clf, model_path)
    print(f"💾 Model saved to: {model_path}")

if __name__ == "__main__":
    train_model()
