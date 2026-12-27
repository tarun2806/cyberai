# ThreatForgeAI - Project Walkthrough

## 1. System Architecture
ThreatForgeAI is a comprehensive cybersecurity platform designed to detect and manage threats across multiple vectors.
- **Frontend**: Next.js 14 (React) with a custom Glassmorphism UI kit.
- **Backend**: FastAPI (Python) serving as the central intelligence hub.
- **Real-time Engine**: WebSockets for live network monitoring.
- **AI Agent**: Rule-based heuristic agent (extensible to LLMs) for decision support.

## 2. Core Modules
### A. Dashboard
- **Live Stats**: Real-time counters for active threats, quarantined IPs, and network load.
- **Activity Feed**: Live log of all system events (Phishing scans, Malware alerts, Network anomalies).
- **AI Insight**: Dynamic recommendations based on current threat levels.

### B. Phishing Detection
- **Input**: accepts URLs or Email content.
- **Analysis**: Checks for:
  - Suspicious keywords (e.g., "verify", "banking").
  - URL length and obfuscation patterns.
  - TLD reputation (.xyz, .top).
  - Host type (IP vs Domain).
- **Output**: Risk Score (0-100) and detailed breakdown.

### C. Malware Analysis
- **Input**: Uploads for PDF, EXE, Images.
- **Analysis**:
  - Hash Calculation (MD5/SHA256).
  - Threat Intel DB Lookup (Simulated).
  - PE Header Analysis (for executables).
- **Output**: Verdict (Clean/Malicious), File Metadata, and IoCs (Indicators of Compromise).

### D. Network Monitor
- **Input**: Live system network interfaces (via `psutil`).
- **Display**: Visual traffic waterfall and packet logs.
- **Detection**: Anomaly detection logic filters for non-standard ports or suspicious external connections.

### E. AI Security Agent
- **Interface**: Chat-based command center.
- **Capabilities**:
  - `status`: Reports system health.
  - `block <IP>`: Adds IPs to the quarantine list.
  - General queries: Provides context-aware security advice.

## 3. How to Run
1. **Prerequisites**: Ensure you have `node`, `npm`, and `python3` installed.
2. **Start System**:
   Run the all-in-one startup script in the root directory:
   ```bash
   ./run_project.sh
   ```
   This will:
   - Create a Python virtual environment and install dependencies.
   - Start the FastAPI backend on port 8000.
   - Start the Next.js frontend on port 3000.

3. **Access**:
   - Open your browser to `http://localhost:3000`.
   - **Login**:
     - Username: `admin`
     - Password: `secret`

## 4. Developer Notes
- **State Management**: The backend uses an in-memory state (`app.state`) to share data between routers. In production, replace this with Redis/PostgreSQL.
- **Authentication**: JWT-based auth is implemented. The default token expiry is 30 minutes.
- **Extensibility**: The `state.py` file is the central place to add new global event types or integrate with external SIEMs.
