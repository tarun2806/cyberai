# ThreatForgeAI 🛡️

<div align="center">

![ThreatForgeAI](https://img.shields.io/badge/ThreatForge-AI-00f2ff?style=for-the-badge&logo=shield&logoColor=white)
![Version](https://img.shields.io/badge/version-1.0.0-purple?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)

**Advanced AI-Powered Cybersecurity Detection Platform**

[Features](#features) • [Installation](#installation) • [Usage](#usage) • [API](#api-documentation)

</div>

---

## 🚀 Features

### 🎣 Phishing Detection
- **URL Scanner** - Analyze suspicious URLs for phishing indicators
- **Email Analysis** - Detect phishing attempts in email content
- **SMS/Smishing Detection** - Identify text message scams
- AI-powered risk scoring with SHAP explainability

### 🦠 Malware Analysis
- **File Upload Scanning** - Analyze any file type for malware
- **Hash-based Detection** - MD5, SHA-256 file fingerprinting
- **Behavioral Analysis** - Sandbox execution simulation
- Feature importance visualization

### 🌐 Network Anomaly Detection
- **Live Traffic Monitoring** - Real-time packet analysis via WebSocket
- **Autoencoder-based Detection** - ML model for anomaly identification
- **Manual Packet Inspection** - Analyze individual network packets
- Visual traffic representation

### 🤖 AI Autopilot
- **Cybersecurity Chatbot** - Ask questions about security topics
- **Intelligent Responses** - Pre-trained on security best practices
- **Suggested Questions** - Quick access to common queries
- Markdown-formatted answers

### 🔐 Authentication System
- **Firebase Integration** - Secure authentication
- **Email Verification** - Account verification via email
- **Password Reset** - Self-service password recovery
- **Role-Based Access** - Admin and User roles
- **Demo Mode** - Works without Firebase (credentials: 123/123)

### ⚙️ Settings & Administration
- **Profile Management** - Update personal information
- **Security Settings** - 2FA, session management
- **Notification Preferences** - Configure alerts
- **Admin Panel** - User management (admin only)

---

## 📋 Prerequisites

- **Node.js** 18+ (Frontend)
- **Python** 3.9+ (Backend)
- **Firebase Account** (Optional - for production auth)

---

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/ThreatForgeAI.git
cd ThreatForgeAI
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 4. Firebase Configuration (Optional)
1. Create a project at [Firebase Console](https://console.firebase.google.com/)
2. Enable Email/Password authentication
3. Create a `.env.local` file in the frontend directory:
```env
NEXT_PUBLIC_FIREBASE_API_KEY=your_api_key
NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id
```

See `docs/FIREBASE_SETUP.md` for detailed instructions.

---

## ☁️ Deployment

Want to host this app? Check out our [Deployment Guide](DEPLOYMENT.md) for step-by-step instructions on hosting the Backend (Render/Railway) and Frontend (Vercel).

---

## 🚀 Quick Start

### Using the Run Script
```bash
chmod +x run_project.sh
./run_project.sh
```

### Manual Start
```bash
# Terminal 1 - Backend
cd backend && source venv/bin/activate && uvicorn main:app --reload

# Terminal 2 - Frontend
cd frontend && npm run dev
```

### Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### Demo Credentials
- **Username**: `123`
- **Password**: `123`

---

## 📁 Project Structure

```
ThreatForgeAI/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── auth.py        # Authentication endpoints
│   │   │   ├── phishing.py    # Phishing detection API
│   │   │   ├── malware.py     # Malware analysis API
│   │   │   ├── network.py     # Network monitoring API
│   │   │   └── agent.py       # AI chatbot API
│   │   ├── models/            # ML models
│   │   └── utils/             # Helper functions
│   ├── data/                  # Training datasets
│   ├── models/                # Saved ML models
│   └── main.py               # FastAPI application
│
├── frontend/
│   ├── app/
│   │   ├── (dashboard)/
│   │   │   ├── page.tsx           # Main dashboard
│   │   │   ├── phishing/          # Phishing detection page
│   │   │   ├── malware/           # Malware analysis page
│   │   │   ├── network/           # Network monitoring page
│   │   │   ├── ai-autopilot/      # AI chatbot page
│   │   │   ├── settings/          # Settings page
│   │   │   ├── admin/             # Admin panel
│   │   │   └── logs/              # Activity logs page
│   │   ├── login/                 # Authentication page
│   │   └── layout.tsx
│   ├── components/
│   │   ├── Sidebar.tsx            # Navigation sidebar
│   │   ├── AuthGuard.tsx          # Route protection
│   │   └── ui/                    # Reusable UI components
│   ├── lib/
│   │   └── firebase.ts            # Firebase configuration
│   └── contexts/
│       └── AuthContext.tsx        # Authentication context
│
└── docs/                          # Documentation
```

---

## 🔌 API Documentation

### Authentication
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/token` | POST | Login with username/password |
| `/api/v1/auth/users/me` | GET | Get current user info |

### Phishing Detection
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/phishing/scan` | POST | Scan URL for phishing |
| `/api/v1/phishing/analyze` | POST | Analyze email/SMS content |

### Malware Analysis
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/malware/scan` | POST | Upload and scan file |

### Network Monitoring
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/network/ws/monitor` | WebSocket | Live traffic stream |

### AI Agent
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/agent/chat` | POST | Chat with AI assistant |
| `/api/v1/agent/status` | GET | Get system status |
| `/api/v1/agent/threats/summary` | GET | Get threat summary |

---

## 🎨 UI Theme

ThreatForgeAI uses a modern cyberpunk-inspired dark theme:

| Color | Hex | Usage |
|-------|-----|-------|
| Cyber Cyan | `#00f2ff` | Primary accent |
| Neon Purple | `#7000ff` | Secondary accent |
| Danger Red | `#ff0055` | Alerts, threats |
| Success Green | `#00ff9d` | Safe, verified |
| Background | `#0a0e17` | Main background |

---

## 🔒 Security Features

- ✅ JWT-based authentication
- ✅ Role-based access control (RBAC)
- ✅ Email verification
- ✅ Password reset functionality
- ✅ Session management
- ✅ CORS protection
- ✅ Input validation
- ✅ Rate limiting (configurable)

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Authors

- **ThreatForge Team** - *Initial Development*

---

<div align="center">

**Built with ❤️ for Cybersecurity**

[Report Bug](https://github.com/yourusername/ThreatForgeAI/issues) • [Request Feature](https://github.com/yourusername/ThreatForgeAI/issues)

</div>
