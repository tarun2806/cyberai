import os
import pandas as pd
import numpy as np
import lightgbm as lgb
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def train_network_v2():
    # Configuration & Paths
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
    
    INPUT_FILE = os.path.join(PROJECT_ROOT, "Data", "Network Anamoly", "cicids_cleaned_1M.csv")
    MODEL_OUTPUT = os.path.join(PROJECT_ROOT, "assets", "network_lightgbm_v2.pkl")
    
    print(f"[*] Starting Network Anomaly V2 Training (LightGBM)")
    print(f"[*] Input Data: {INPUT_FILE}")

    # 1. Load the cleaned CICIDS dataset
    if not os.path.exists(INPUT_FILE):
        print(f"[!] Error: Dataset not found at {INPUT_FILE}")
        return

    print("\n[-] Loading dataset...")
    df = pd.read_csv(INPUT_FILE)
    print(f"    Dataset loaded. Shape: {df.shape}")

    # 2. Separate features (X) and label (y)
    # Assuming 'target' is the label column name based on project context
    target_col = 'target' if 'target' in df.columns else df.columns[-1]
    X = df.drop(columns=[target_col])
    y = df[target_col]

    # 3. Print class distribution
    print("\n[-] Class Distribution:")
    print(y.value_counts())

    # 4. Perform stratified train-test split (80/20)
    print("\n[-] Performing 80/20 stratified split...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    # 5. Train a LightGBM classifier
    print("\n[-] Training LightGBM Classifier...")
    clf = lgb.LGBMClassifier(
        objective='binary',
        n_estimators=300,
        learning_rate=0.05,
        max_depth=-1,
        random_state=42,
        n_jobs=-1,
        verbose=-1
    )
    
    clf.fit(X_train, y_train)

    # 6. Evaluate
    print("\n[*] Evaluating Model Performance:")
    y_pred = clf.predict(X_test)
    
    metrics = {
        "Accuracy": accuracy_score(y_test, y_pred),
        "Precision": precision_score(y_test, y_pred),
        "Recall": recall_score(y_test, y_pred),
        "F1-score": f1_score(y_test, y_pred)
    }

    for name, val in metrics.items():
        print(f"    {name:10}: {val:.4f}")

    # 7. Print top 15 feature importances
    print("\n[-] Top 15 Feature Importances:")
    importances = pd.DataFrame({
        'feature': X.columns,
        'importance': clf.feature_importances_
    }).sort_values('importance', ascending=False).head(15)
    
    for i, row in importances.iterrows():
        print(f"    {row['feature']:30}: {row['importance']}")

    # 8. Save the trained model
    os.makedirs(os.path.dirname(MODEL_OUTPUT), exist_ok=True)
    joblib.dump(clf, MODEL_OUTPUT)
    print(f"\n[SUCCESS] Model saved as a NEW file at: {MODEL_OUTPUT}")

if __name__ == "__main__":
    train_network_v2()
