import joblib
import pandas as pd

def inspect():
    scaler_m = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/malware_scaler_v2.pkl')
    if hasattr(scaler_m, 'feature_names_in_'):
        print("Malware feature names count:", len(scaler_m.feature_names_in_))
        print(scaler_m.feature_names_in_[:10])
    else:
        print("Malware Scaler has no feature_names_in_")

    scaler_z = joblib.load('/Users/pc/Documents/My Projects/CyberAi/artifacts/scalers/zeroday_scaler_v2.pkl')
    if hasattr(scaler_z, 'feature_names_in_'):
        print("ZeroDay feature names count:", len(scaler_z.feature_names_in_))
        print(scaler_z.feature_names_in_[:10])
    else:
        print("ZeroDay Scaler has no feature_names_in_")

if __name__ == '__main__':
    inspect()
