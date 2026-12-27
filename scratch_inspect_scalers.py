import joblib
import pandas as pd

def inspect():
    scaler = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/network_scaler_v2.pkl')
    print("Network Scaler:")
    print("Features expected:", scaler.n_features_in_)
    if hasattr(scaler, 'feature_names_in_'):
        print("Feature names:", scaler.feature_names_in_[:5], "...", len(scaler.feature_names_in_))
    else:
        print("No feature names saved.")

    print("\nZeroDay Scaler:")
    scaler_zd = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/zeroday_scaler_v2.pkl')
    print("Features expected:", scaler_zd.n_features_in_)

    print("\nMalware Scaler:")
    scaler_m = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/malware_scaler_v2.pkl')
    print("Features expected:", scaler_m.n_features_in_)

    print("\nPhishing Scaler:")
    scaler_p = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/phishing_url_scaler_v2.pkl')
    print("Features expected:", scaler_p.n_features_in_)
    if hasattr(scaler_p, 'feature_names_in_'):
        print("Feature names:", scaler_p.feature_names_in_)

if __name__ == '__main__':
    inspect()
