import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import os

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "../data/network/network.csv")
MODEL_PATH = os.path.join(BASE_DIR, "../models/network_model.joblib")

def train_network_model():
    print("=== Starting Network Anomaly Model Training ===")
    
    if not os.path.exists(DATASET_PATH):
        print("Dataset not found.")
        return

    # Load Data
    df = pd.read_csv(DATASET_PATH)
    print(f"Dataset loaded: {len(df)} samples")
    
    target_col = 'label'
    if target_col not in df.columns:
        # Try finding case-insensitive label
        col_map = {c.lower(): c for c in df.columns}
        if 'label' in col_map:
            target_col = col_map['label']
        else:
            print("Label column not found")
            return

    X = df.drop(columns=[target_col])
    y = df[target_col]

    # Encode label if string
    le = None
    if y.dtype == 'object':
        le = LabelEncoder()
        y = le.fit_transform(y)
        print(f"Encoded labels: {le.classes_}")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Scaler
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train
    print("Training Classifier...")
    clf = RandomForestClassifier(n_estimators=50, max_depth=10, n_jobs=-1)
    clf.fit(X_train_scaled, y_train)

    # Evaluate
    predictions = clf.predict(X_test_scaled)
    print(f"Accuracy: {accuracy_score(y_test, predictions)}")

    # Save
    joblib.dump({
        'model': clf, 
        'scaler': scaler, 
        'label_encoder': le,
        'features': list(X.columns)
    }, MODEL_PATH)
    
    print(f"Model saved to {MODEL_PATH}")

if __name__ == "__main__":
    train_network_model()
