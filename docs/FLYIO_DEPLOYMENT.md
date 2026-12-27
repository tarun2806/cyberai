# 🚀 Fly.io Deployment Guide for ThreatForgeAI

This guide will deploy your ThreatForgeAI application to **Fly.io** using Docker.

---

## 📋 Prerequisites

1. A [Fly.io account](https://fly.io) (free to create, no credit card required initially)
2. Docker installed locally (optional, Fly builds remotely)
3. Your project pushed to a Git repository (optional but recommended)

---

## Part 1: Install Fly CLI

### macOS (using Homebrew)
```bash
brew install flyctl
```

### Or using the install script (any OS)
```bash
curl -L https://fly.io/install.sh | sh
```

### Verify installation
```bash
fly version
```

---

## Part 2: Login to Fly.io

```bash
fly auth login
```

This will open a browser window. Sign up or log in.

---

## Part 3: Deploy the Backend

### Step 1: Navigate to the backend folder
```bash
cd /Users/admin/Downloads/ThreatForgeAI/backend
```

### Step 2: Launch the app on Fly.io
```bash
fly launch
```

When prompted:
- **App name**: `threatforgeai-backend` (or choose your own)
- **Region**: Choose the closest to you (e.g., `sin` for Singapore, `bom` for Mumbai)
- **PostgreSQL database**: **No** (we use Firebase)
- **Redis**: **No**
- **Deploy now**: **No** (we need to add secrets first!)

### Step 3: Add your Firebase credentials as a secret

Your app needs the Firebase service account key. We'll add it as a secret file.

**Option A: Upload the JSON file directly**
```bash
fly secrets set FIREBASE_CREDENTIALS="$(cat serviceAccountKey.json)"
```

**Option B: Or set it from the file path (we'll modify code for this)**
We need to update the firebase_config.py to read from environment variable instead.

### Step 4: Deploy!
```bash
fly deploy
```

Wait for the build to complete (2-5 minutes).

### Step 5: Get your Backend URL
```bash
fly status
```

Your backend URL will be: `https://threatforgeai-backend.fly.dev`

---

## Part 4: Deploy the Frontend

### Step 1: Navigate to frontend folder
```bash
cd /Users/admin/Downloads/ThreatForgeAI/frontend
```

### Step 2: Create a Dockerfile for Frontend
The frontend needs its own Dockerfile. One has been created for you.

### Step 3: Set the Backend URL
Create/update the `.env.production` file:
```bash
echo "NEXT_PUBLIC_API_URL=https://threatforgeai-backend.fly.dev" > .env.production
```

### Step 4: Launch on Fly.io
```bash
fly launch
```

When prompted:
- **App name**: `threatforgeai-frontend`
- **Region**: Same as backend
- **Deploy now**: **Yes**

### Step 5: Get your Frontend URL
```bash
fly status
```

Your app is now live at: `https://threatforgeai-frontend.fly.dev` 🎉

---

## Part 5: Update CORS (Important!)

After deployment, update your backend to allow requests from your frontend domain.

Edit `backend/main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://threatforgeai-frontend.fly.dev",  # Add your frontend URL
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Then redeploy the backend:
```bash
cd backend
fly deploy
```

---

## 🔧 Useful Fly.io Commands

| Command | Description |
|---------|-------------|
| `fly status` | Check app status and URL |
| `fly logs` | View live logs |
| `fly ssh console` | SSH into your container |
| `fly secrets list` | List all secrets |
| `fly scale count 1` | Scale to 1 instance |
| `fly destroy` | Delete the app |

---

## 💰 Fly.io Free Tier Limits

- **3 shared-cpu-1x VMs** (256MB RAM each)
- **3GB persistent storage**
- **160GB outbound bandwidth**

Your app fits comfortably in the free tier!

---

## ⚠️ Troubleshooting

### App won't start?
```bash
fly logs
```

### Firebase credentials not working?
Make sure you set the secret correctly:
```bash
fly secrets set FIREBASE_CREDENTIALS="$(cat serviceAccountKey.json)"
```

### Need more RAM?
```bash
fly scale memory 512
```
(Note: May exceed free tier)

---

## ✅ Deployment Checklist

- [ ] Fly CLI installed
- [ ] Logged into Fly.io
- [ ] Backend deployed
- [ ] Firebase secrets added
- [ ] Frontend deployed
- [ ] Backend URL set in frontend
- [ ] CORS updated in backend
- [ ] Both apps tested and working!
