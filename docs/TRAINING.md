
## 1. Data Required

To train "perfect" detection models, you need to provide CSV datasets for each module.
Please place your files in the following folders:

### A. Phishing Dataset
- **Location**: `backend/datasets/phishing/phishing.csv`
- **Required Columns**:
  - `url`: The full URL string.
  - `label`: `1` for phishing, `0` for legitimate (or "bad"/"good").

### B. Malware Dataset
- **Location**: `backend/datasets/malware/malware.csv`
- **Required Columns**:
  - `features`: Various extracted features from PE files (e.g., `Machine`, `SizeOfOptionalHeader`, `Characteristics`, `MajorLinkerVersion`, etc.).
  - `label`: `1` for malware, `0` for benign.
  - *Note*: If you only have raw `.exe` files, let me know, and I can write a script to extract these features into a CSV first.

### C. Network Dataset
- **Location**: `backend/datasets/network/network.csv`
- **Required Columns**:
  - Flow features (e.g., `Destination Port`, `Flow Duration`, `Total Fwd Packets`, `Packet Length Mean`).
  - `Label`: The classification (e.g., `BENIGN`, `DDoS`, `PortScan`).

## 2. How to Train
Once you have placed the files in `backend/datasets/`, run these commands:

1. **Activate Environment**:
   ```bash
   source backend/venv/bin/activate
   ```

2. **Run Training Scripts**:
   ```bash
   cd backend/training
   python3 train_phishing.py
   python3 train_malware.py
   python3 train_network.py
   ```

3. **Verify**:
   - The trained models will appear in `backend/ml_models/`.
   - The system will automatically pick them up and switch from "Heuristic Mode" to "AI Mode".
