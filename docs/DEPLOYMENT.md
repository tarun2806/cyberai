# Deployment Guide

## 🚀 Deployment Options for ThreatForgeAI

Your application has two main components that need deployment:
1. **Frontend** (Next.js) - Static/SSR web application
2. **Backend** (FastAPI) - Python API with ML models

---

## 📦 Production Build

### Frontend Build
The Next.js production build is located in:
```
frontend/.next/          # Production build (used with `next start`)
frontend/.next/static/   # Static assets
```

To run production locally:
```bash
cd frontend
npm run build    # Creates .next folder
npm run start    # Starts production server on port 3000
```

### Backend Build
FastAPI doesn't need a build step. Just ensure:
- All dependencies in `requirements.txt` are installed
- ML models are in `backend/models/` folder
- Database (`threatforge.db`) is accessible

---

## 🏆 Recommended Deployment Platforms

### **Option 1: Vercel + Railway** ⭐ RECOMMENDED

| Component | Platform | Cost |
|-----------|----------|------|
| Frontend | Vercel | Free tier available |
| Backend | Railway | $5/month hobby plan |

**Why this combo?**
- Vercel is made by the Next.js team - best performance
- Railway supports Python + persistent storage
- Both have automatic CI/CD from GitHub

#### Deploy Frontend to Vercel:
```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
cd frontend
vercel
```

#### Deploy Backend to Railway:
1. Push to GitHub
2. Connect Railway to your repo
3. Set root directory to `backend/`
4. Add environment variables

---

### **Option 2: Render** (All-in-One)

| Component | Service Type | Cost |
|-----------|-------------|------|
| Frontend | Static Site | Free |
| Backend | Web Service | Free tier (sleeps after 15min) |

Good for: Testing, demos, hobby projects

---

### **Option 3: DigitalOcean App Platform**

| Component | Service | Cost |
|-----------|---------|------|
| Frontend | Static Site | $3/month |
| Backend | Web Service | $5/month |
| Database | PostgreSQL | $7/month |

Good for: Production with more control

---

### **Option 4: Self-Hosted (VPS)**

Platforms: DigitalOcean Droplet, AWS EC2, Linode

```bash
# Example: Ubuntu VPS Setup

# Install Node.js
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install Python
sudo apt install python3.11 python3.11-venv

# Clone and run
git clone <your-repo>
cd ThreatForgeAI
./run_project.sh
```

Use **PM2** (Node) and **Gunicorn** (Python) for production:
```bash
# Frontend
npm install -g pm2
pm2 start npm --name "frontend" -- start

# Backend
pip install gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8000
```

---

## 🔧 Environment Configuration

Create `.env` files for production:

### Frontend (`frontend/.env.production`):
```env
NEXT_PUBLIC_API_URL=https://your-backend-url.com
```

### Backend (`backend/.env`):
```env
DATABASE_URL=sqlite:///./threatforge.db
SECRET_KEY=your-production-secret-key
CORS_ORIGINS=https://your-frontend-url.com
```

---

## 📋 Pre-Deployment Checklist

- [ ] Build frontend: `npm run build`
- [ ] Train ML models (ensure `.joblib` files exist in `backend/models/`)
- [ ] Set environment variables
- [ ] Update CORS settings in `backend/main.py`
- [ ] Replace `localhost:8000` with production URL in frontend

---

## 🌐 Quick Deploy Commands

### Vercel (Frontend)
```bash
cd frontend
npx vercel --prod
```

### Railway (Backend)
```bash
# Create railway.json in backend/
{
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "uvicorn main:app --host 0.0.0.0 --port $PORT"
  }
}
```

---

## 💡 My Recommendation

For your ThreatForgeAI project, I recommend:

| Stage | Frontend | Backend |
|-------|----------|---------|
| **Development** | localhost:3000 | localhost:8000 |
| **Demo/Testing** | Vercel (free) | Render (free) |
| **Production** | Vercel (pro) | Railway ($5/mo) |

This gives you:
- ✅ Fast global CDN for frontend
- ✅ Automatic HTTPS
- ✅ GitHub integration for CI/CD
- ✅ Affordable pricing
- ✅ Easy scaling
