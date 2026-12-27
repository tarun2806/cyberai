import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import classification_report, accuracy_score
import os

# Configuration
# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "../data/phishing/phishing.csv")
MODEL_PATH = os.path.join(BASE_DIR, "../models/phishing_model.joblib")

def train_phishing_model():
    print("=== Starting Phishing Model Training (Feature Based) ===")
    
    if not os.path.exists(DATASET_PATH):
        print("Dataset not found.")
        return

    # Load Data
    try:
        df = pd.read_csv(DATASET_PATH)
        print(f"Dataset loaded: {len(df)} samples")
    except Exception as e:
        print(f"Failed to read CSV: {e}")
        return

    # Preprocessing
    # Target is CLASS_LABEL
    target_col = 'CLASS_LABEL'
    
    if target_col not in df.columns:
        print(f"Error: {target_col} not found in dataset")
        return

    # Drop ID if exists
    if 'id' in df.columns:
        df = df.drop(columns=['id'])
        
    # Select only URL-based features that we can extract in the backend without scraping
    url_features = [
        'NumDots', 'UrlLength', 'NumDash', 'NumDashInHostname', 'AtSymbol', 
        'TildeSymbol', 'NumUnderscore', 'NumPercent', 'NumQueryComponents', 
        'NumAmpersand', 'NumHash', 'NumNumericChars', 'NoHttps', 'IpAddress', 
        'HostnameLength', 'PathLength', 'QueryLength', 'DoubleSlashInPath', 
        'NumSensitiveWords'
    ]
    
    # Ensure columns exist
    missing_cols = [col for col in url_features if col not in df.columns]
    if missing_cols:
        print(f"Warning: Missing columns in dataset: {missing_cols}")
        # Only use present columns
        url_features = [col for col in url_features if col in df.columns]
        
    X = df[url_features]
    y = df[target_col]

    print(f"Training on {len(url_features)} URL-based features.")

    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Create Pipeline (TF-IDF + Deep Neural Network)
    print("Training Deep Neural Network (MLP)...")
    
    # MLP with 2 hidden layers (128 neurons, 64 neurons) and ReLU activation
    # This is a standard "Deep" architecture for tabular/text vector data
    model = MLPClassifier(
        hidden_layer_sizes=(128, 64), 
        activation='relu',
        solver='adam', 
        max_iter=500,
        random_state=42
    )

    model.fit(X_train, y_train)

    # Evaluate
    predictions = model.predict(X_test)
    print(f"Accuracy: {accuracy_score(y_test, predictions)}")
    # print(classification_report(y_test, predictions))

    # Save
    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")

if __name__ == "__main__":
    train_phishing_model()
