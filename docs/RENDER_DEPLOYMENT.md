# 🚀 Render.com Deployment Guide (No Credit Card Required!)

This guide deploys ThreatForgeAI to **Render.com** - completely free, no payment method needed.

---

## 📋 What You'll Get

| Component | URL | Free Tier |
|-----------|-----|-----------|
| Backend | `https://threatforgeai-backend.onrender.com` | 750 hrs/month |
| Frontend | `https://threatforgeai-frontend.onrender.com` | Unlimited static |

---

## Part 1: Prepare Your Code

### Push to GitHub (Required for Render)

```bash
cd /Users/admin/Downloads/ThreatForgeAI

# Initialize git if not already
git init

# Add all files
git add .

# Commit
git commit -m "Ready for deployment"

# Create repo on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/ThreatForgeAI.git
git push -u origin main
```

---

## Part 2: Deploy Backend to Render

1. Go to [render.com](https://render.com) and sign up (free)
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repository
4. Configure:
   - **Name**: `threatforgeai-backend`
   - **Root Directory**: `backend`
   - **Runtime**: `Docker`
   - **Instance Type**: `Free`
5. Add Environment Variables:
   - Click **"Add Secret File"**
   - **Filename**: `serviceAccountKey.json`
   - **Contents**: Paste your Firebase service account JSON
6. Click **"Create Web Service"**
7. Wait 3-5 minutes for build

Your backend URL: `https://threatforgeai-backend.onrender.com`

---

## Part 3: Deploy Frontend to Render

1. Click **"New +"** → **"Static Site"** (or Web Service for SSR)
2. Connect your GitHub repository
3. Configure:
   - **Name**: `threatforgeai-frontend`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm install && npm run build`
   - **Publish Directory**: `out` (for static) or use Docker
4. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL` = `https://threatforgeai-backend.onrender.com`
5. Click **"Create Static Site"**

Your frontend URL: `https://threatforgeai-frontend.onrender.com`

---

## ⚠️ Important Notes

1. **Cold Starts**: Free tier sleeps after 15 min of inactivity. First request takes ~30 seconds.
2. **Build Time**: First deploy takes 5-10 minutes.
3. **Auto Deploy**: Every push to GitHub triggers a new deploy.

---

## 🎉 Done!

Share your live app: `https://threatforgeai-frontend.onrender.com`
