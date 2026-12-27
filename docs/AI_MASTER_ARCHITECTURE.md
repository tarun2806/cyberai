# AI-Powered Cyber Threat Detection System: Master Architecture & Implementation Guide

This document serves as the comprehensive technical blueprint for the ThreatForgeAI platform. It details the AI integration strategies, model pipelines, full-stack implementation details, and deployment architectures for Phishing, Malware, and Network Anomaly detection.

---

## 1. 🧠 Complete AI Integration Overview

The system leverages Artificial Intelligence across three core verticals to move beyond signature-based detection into behavioral and heuristic analysis.

### 1.1 Phishing Detection Module
**Goal:** Detect zero-day phishing attacks that haven't been blacklisted yet.
*   **URL Analysis (Static):**
    *   **Feature Extraction:** Length, entropy, special characters, domain age, registrar mismatch, keyword stuffing.
    *   **AI Model:** RandomForest or XGBoost classifier trained on lexical features.
*   **Web Content Analysis (Visual/Semantic):**
    *   **Technique:** Render the URL in a headless browser (Puppeteer).
    *   **Visual:** Use **CNNs (ResNet/EfficientNet)** to compare screenshots against known branded login pages (Visual Similarity Search).
    *   **Semantic:** Use **BERT/RoBERTa** on the textual content to detect urgent language ("Verify Account Now") typical of social engineering.
*   **Email Analysis:**
    *   **Header Analysis:** Check SPF/DKIM/DMARC failures as inputs to ML.
    *   **NLP:** Transformer models to analyze email body sentiment and intent.

### 1.2 Malware Detection Module
**Goal:** Identify malicious executables and APKs without relying solely on hash matching.
*   **Static Analysis (Pre-Execution):**
    *   **PE/ELF/APK Headers:** Extract imported DLLs, API calls, permission manifests.
    *   **Model:** Deep Neural Networks (DNN) on extracted metadata vectors.
*   **Dynamic Analysis (Sandbox Behavior):**
    *   **Technique:** Execute file in a Cuckoo Sandbox / VM.
    *   **Data:** Sequence of System Calls (`NtCreateFile`, `RegOpenKey`).
    *   **Model:** **LSTMs (Long Short-Term Memory)** or **GRUs** to treat syscalls as a time-series language to detect malicious patterns (e.g., encryption sequences typical of ransomware).
*   **Visual Malware Analysis:**
    *   **Technique:** Convert binary raw bytes into Grayscale Images.
    *   **Model:** **CNN** to classify the "texture" of code sections (e.g., packed code vs. native code).

### 1.3 Network Anomaly Detection Module
**Goal:** Spot intrusion attempts (IDS) and lateral movement.
*   **Packet Analysis:**
    *   **Features:** Packet size, inter-arrival time, flow duration, flag counts (SYN, ACK).
    *   **Model:** **Autoencoders** (Unsupervised Learning). The model learns "normal" traffic patterns; high reconstruction error indicates anomalies (Zero-Day attacks).
*   **Threat Categorization:**
    *   **Model:** Multi-class Random Forest for known attacks (DDoS, Port Scan, Brute Force) using labeled datasets (CIC-IDS2017).

---

## 2. 📊 Data Strategy: Datasets & Preprocessing

### 2.1 Phishing Datasets
*   **PhishTank:** Labeled phishing URLs (constantly updated).
*   **OpenPhish:** Free feed of phishing feeds.
*   **Alexa Top 1M:** Whitelist of benign URLs.
*   **Preprocessing:**
    *   Tokenize URL by `/`, `.`, `-`.
    *   Calculate entropy of the domain string.
    *   Resolve WHOIS data (creation date).

### 2.2 Malware Datasets
*   **VirusShare:** Massive repository of malware samples (requires account).
*   **MalwareBazaar:** API-accessible malware samples.
*   **EMBER (Endgame Malware BEnchmark for Research):** Pre-extracted features from PE files (excellent for training without handling live viruses).
*   **Preprocessing:**
    *   Use `pefile` (Python) to extract header info.
    *   Use `androguard` (Python) for APK manifest analysis.

### 2.3 Network Datasets
*   **CIC-IDS2017 / CSE-CIC-IDS2018:** The gold standard for modern network attacks (pcap and CSV formats).
*   **NSL-KDD:** Older, but good for benchmarking simple models.
*   **Preprocessing:**
    *   Tools: `CicFlowMeter` or `Wireshark` (tshark) to convert PCAP → CSV flow features.
    *   Normalization: MinMax scaling (crucial for Autoencoders).

---

## 3. 🛠️ Model Designing (Full Pipelines)

### 3.1 Phishing: URL Risk Scorer (XGBoost)
*   **Features:**
    *   `url_length`, `count_dots`, `count_hyphens`, `has_ip_in_domain`.
    *   `https_token` (is it present?), `google_index` (is it indexed?).
    *   `domain_age_days`.
*   **Pipeline:**
    `Raw URL` -> `FeatureExtractor.py` -> `Scaler` -> `XGBoost Classifier` -> `Probability Score (0-1)`

### 3.2 Malware: Hybrid API Sequence Analyzer (LSTM)
*   **Input:** Sequence of API calls: `["OpenProcess", "VirtualAllocEx", "WriteProcessMemory", "CreateRemoteThread"]`.
*   **Embedding Layer:** Convert API names to dense vectors (Word2Vec style).
*   **Architecture:**
    *   Embedding Layer (Dim=64)
    *   LSTM Layer (128 units, return_sequences=False)
    *   Dropout (0.5)
    *   Dense (Sigmoid for binary Malware/Benign)

### 3.3 Network: Anomaly Detector (Autoencoder)
*   **Architecture (Unsupervised):**
    *   Input Layer (78 flow features)
    *   Encoder: Dense(64) → ReLU → Dense(32) → ReLU
    *   Latent Space: Dense(16)
    *   Decoder: Dense(32) → ReLU → Dense(64) → ReLU → Output(78)
*   **Logic:** Train ONLY on benign traffic. In production, calculate Mean Squared Error (MSE) between Input and Output. If `MSE > Threshold`, flag as Anomaly.

---

## 4. 🏋️ Training & Evaluation Strategy

### General Practices
*   **Split:** 70% Train, 15% Validation, 15% Test.
*   **Metric Choice:**
    *   **Phishing/Malware:** Optimize for **Precision** (low false positives) because blocking legitimate user actions is worse than missing one obscure threat (in some contexts). Use **F1-Score**.
    *   **Network:** **Recall** is critical (don't miss intrusions).
*   **Hyperparameter Tuning:** Use `Optuna` or `GridSearchCV`.
*   **Versioning:** Use **MLflow** or save models with timestamped filenames (e.g., `phishing_xgb_v1.0_20241207.pkl`).

---

## 5. 🔙 Backend Integration (FastAPI)

Since we are using Python, **FastAPI** is the best choice for high-performance async inference.

### 5.1 Project Structure
```
backend/
├── app/
│   ├── main.py            # App entry point
│   ├── routers/           # API Endpoints
│   │   ├── malware.py     # /api/v1/malware
│   │   ├── phishing.py    # /api/v1/phishing
│   │   └── network.py     # /api/v1/network
│   ├── ml/                # AI Core
│   │   ├── models/        # .pkl, .h5, .onnx files
│   │   ├── scalers/       # Saved scikit-learn scalers
│   │   └── feature_eng.py # Custom feature extraction logic
│   └── services/          # Business logic
└── Dockerfile
```

### 5.2 Async Processing (Task Queues)
Malware analysis (especially sandboxing) takes time.
*   **Frontend** uploads file → **Backend** saves file and pushes task to **Celery/Redis**.
*   **Backend** returns `task_id`.
*   **Celery Worker** extracts features, runs model, saves result to DB.
*   **Frontend** polls `/api/v1/tasks/{task_id}` for status.

### 5.3 Model Loading
*   Load models **on startup** (`@app.on_event("startup")`) into a global dictionary to avoid loading latency on every request.

---

## 6. 🖼️ Frontend Integration (Next.js + Tailwind)

### 6.1 Visualization Components
*   **Threat Score Indicator:** A circular progress bar (Red/Yellow/Green) showing the model's confidence probability.
*   **Feature Importance Chart:** Use `Recharts` BarChart to show *why* a model flagged something (e.g., "High Entropy: 0.8", "Suspicious Domain Age: 2 days").
*   **Network Live View:** A streaming LineChart rendering websocket data of packet throughput.

### 6.2 Real-time Notifications
*   Use **Server-Sent Events (SSE)** or **WebSockets** for pushing alerts (e.g., "Critical: Port Scan Detected") instantly to the dashboard without refreshing.

---

## 7. 🤖 AI Security Assistant (RAG Pipeline)

Build a chatbot that explains threats.

1.  **Knowledge Base:** Index MITRE ATT&CK framework, common CVEs, and security documentation into a Vector Database (like **FAISS** or **ChromaDB**).
2.  **LLM:** Use **OpenAI GPT-4** (via API) or a local **Llama 2** model (via Ollama).
3.  **Workflow:**
    *   User asks: "Why was this IP 192.168.1.5 blocked?"
    *   **RAG:** Retrieve system logs for that IP + MITRE context on "Port Scanning".
    *   **Generation:** LLM generates: "The IP 192.168.1.5 was blocked because it attempted 500 connections in 1 second, matching the signature of a SYN Flood attack (T1498)."

---

## 8. 🚢 Deployment & MLOps

### 8.1 Docker Compose Stack
```yaml
version: '3.8'
services:
  frontend:
    build: ./frontend
    ports: ["3000:3000"]
  backend:
    build: ./backend
    ports: ["8000:8000"]
    depends_on:
      - redis
  redis:
    image: "redis:alpine" # For Celery task queue
  celery_worker:
    build: ./backend
    command: celery -A app.celery_worker worker
```

### 8.2 Optimization
*   **ONNX Runtime:** Convert all models (PyTorch/Sklearn) to **ONNX** format for 2-5x faster inference in production.
*   **Quantization:** Use `int8` quantization for neural networks to reduce memory usage on the server.

### 8.3 Monitoring
*   **Prometheus + Grafana:** Monitor API latency and "Model Drift" (if predictions start skewing too heavily towards one class, trigger retraining).
