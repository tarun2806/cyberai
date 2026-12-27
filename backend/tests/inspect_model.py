import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

def inspect_model():
    model = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/malware/malware_xgboost_v2.pkl')
    print("Model type:", type(model))
    if hasattr(model, 'classes_'):
        print("Model classes:", model.classes_)
    
    # Run prediction on a dummy dataset
    print("\nRunning prediction on dummy dataset...")
    # Just to get the structure, we can use the test script's methodology
    try:
        data_path = "/Users/pc/Documents/My Projects/CyberAi/data/malware/ember_baseline_small.csv"
        df = pd.read_csv(data_path, nrows=100)
        df = df.dropna()
        y_true = df['label'].map({-1: 0, 0: 0, 1: 1}).fillna(0).astype(int)
        X = df.drop(columns=['label', 'sha256'], errors='ignore')
        
        scaler = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/malware_scaler_v2.pkl')
        feature_cols = scaler.feature_names_in_ if hasattr(scaler, 'feature_names_in_') else list(X.columns)
        
        for col in feature_cols:
            if col not in X.columns:
                X[col] = 0.0
                
        X = X[feature_cols]
        X_scaled = scaler.transform(X)
        
        y_pred = model.predict(X_scaled)
        print("\nPrediction distribution:")
        print(pd.Series(y_pred).value_counts(dropna=False))
        
        print("\nConfusion Matrix:")
        print(confusion_matrix(y_true, y_pred, labels=[0, 1]))
        
        print("\nClassification Report (Binary):")
        print(classification_report(y_true, y_pred, zero_division=0, labels=[0, 1], target_names=['Clean (0)', 'Malware (1)']))
        
        print("\nClassification Report (Macro):")
        print(classification_report(y_true, y_pred, zero_division=0, labels=[0, 1], output_dict=True)['macro avg'])
        
    except Exception as e:
        print(f"Error predicting: {e}")

if __name__ == "__main__":
    inspect_model()
