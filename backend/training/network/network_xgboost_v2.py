import os
import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def train_network_xgboost_v2():
    # Detect Project Root (assuming script is in Backend/models/)
    # PROJECT/Backend/models/ -> PROJECT
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_dir))
    
    # Paths
    input_file = os.path.join(project_root, "Data", "Network Anamoly", "cicids_cleaned_1M.csv")
    model_output = os.path.join(project_root, "assets", "network_xgboost_v2.pkl")
    
    print(f"[*] Starting Network Anomaly V2 Training (XGBoost)")
    print(f"[*] Input: {input_file}")
    
    # 1. Load dataset
    if not os.path.exists(input_file):
        # Fallback to absolute path search if project root detection fails in specific environments
        alternative_path = "/Users/pc/Documents/My Projects/Cyber_ai/Data/Network Anamoly/cicids_cleaned_1M.csv"
        if os.path.exists(alternative_path):
            input_file = alternative_path
        else:
            print(f"[!] Error: Dataset not found.")
            return

    df = pd.read_csv(input_file)
    
    # 2. Split features and label
    target_col = 'target' if 'target' in df.columns else df.columns[-1]
    X = df.drop(columns=[target_col])
    y = df[target_col]
    
    # 3. Stratified train-test split (80/20)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )
    
    # 4. Train XGBoost classifier
    print("[-] Training XGBoost Classifier...")
    # Parameters as per prompt
    clf = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        use_label_encoder=False,
        eval_metric='logloss',
        n_jobs=-1
    )
    
    clf.fit(X_train, y_train)
    
    # 5. Evaluate
    print("[*] Evaluation Results:")
    y_pred = clf.predict(X_test)
    
    print(f"    Accuracy  : {accuracy_score(y_test, y_pred):.4f}")
    print(f"    Precision : {precision_score(y_test, y_pred):.4f}")
    print(f"    Recall    : {recall_score(y_test, y_pred):.4f}")
    print(f"    F1-Score  : {f1_score(y_test, y_pred):.4f}")
    
    # 6. Save model
    os.makedirs(os.path.dirname(model_output), exist_ok=True)
    joblib.dump(clf, model_output)
    print(f"[SUCCESS] Model saved to: {model_output}")

if __name__ == "__main__":
    train_network_xgboost_v2()
