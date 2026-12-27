import joblib
import numpy as np
import os
import sys

scaler_path = '../artifacts/scalers/malware_scaler_v2.pkl'
model_path = '../artifacts/malware/malware_xgboost_v2.pkl'
model_ember_path = '../artifacts/malware/malware_ember_baseline.pkl'

print('=== EXISTING SCALER (malware_scaler_v2.pkl) ===')
if os.path.exists(scaler_path):
    scaler = joblib.load(scaler_path)
    print(f'Type: {type(scaler).__name__}')
    if hasattr(scaler, 'feature_names_in_'):
        feats = list(scaler.feature_names_in_)
        print(f'Feature count: {len(feats)}')
        print(f'First 20: {feats[:20]}')
        print(f'Last 5: {feats[-5:]}')
    if hasattr(scaler, 'n_features_in_'):
        print(f'n_features_in_: {scaler.n_features_in_}')
    if hasattr(scaler, 'mean_'):
        print(f'mean_ shape: {scaler.mean_.shape}')
    if hasattr(scaler, 'scale_'):
        print(f'scale_ shape: {scaler.scale_.shape}')
else:
    print('NOT FOUND')

print('\n=== EXISTING MODEL (malware_xgboost_v2.pkl) ===')
if os.path.exists(model_path):
    model = joblib.load(model_path)
    print(f'Type: {type(model).__name__}')
    print(f'Module: {type(model).__module__}')
    if hasattr(model, 'n_features_in_'):
        print(f'n_features_in_: {model.n_features_in_}')
    if hasattr(model, 'feature_names_in_'):
        feats = list(model.feature_names_in_)
        print(f'Feature count: {len(feats)}')
        print(f'First 10: {feats[:10]}')
    if hasattr(model, 'classes_'):
        print(f'Classes: {model.classes_}')
    if hasattr(model, 'get_params'):
        params = model.get_params()
        print(f'Params sample (first 8): {list(params.items())[:8]}')
else:
    print('NOT FOUND')

print('\n=== BASELINE MODEL (malware_ember_baseline.pkl) ===')
if os.path.exists(model_ember_path):
    model = joblib.load(model_ember_path)
    print(f'Type: {type(model).__name__}')
    if hasattr(model, 'n_features_in_'):
        print(f'n_features_in_: {model.n_features_in_}')
    if hasattr(model, 'classes_'):
        print(f'Classes: {model.classes_}')
else:
    print('NOT FOUND')
