# 🚀 Deployment Guide for ThreatForgeAI

This guide explains how to deploy the ThreatForgeAI application to the web. The application consists of two parts:
1. **Backend** (FastAPI) - Needs a Python hosting environment.
2. **Frontend** (Next.js) - Needs a Node.js hosting environment (or static edge).

---

## 🏗️ 1. Backend Deployment (Render / Railway / Cloud Run)

We recommend using **Render** or **Railway** for easiest deployment of the Python backend.

### Option A: Deploy to Render (Free Tier Available)
1. Push your code to a GitHub repository.
2. Sign up at [render.com](https://render.com).
3. Create a **New Web Service**.
4. Connect your GitHub repository.
5. Settings:
   - **Root Directory**: `backend`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. **Environment Variables**:
   - `PORT`: `8000` (Render usually sets this automatically, but good to ensure).
   - **Secret Files**: Upload your `serviceAccountKey.json` as a "Secret File" at the path `backend/serviceAccountKey.json`.
     - *Note*: You may need to adjust `firebase_config.py` to look for the file in the correct location if Render puts it in `/etc/secrets`. Easier option: Set `GOOGLE_APPLICATION_CREDENTIALS` env var to the secret file path if strictly using Google Auth libraries, but since we use `firebase_admin` with a manual path, ensuring the file exists in the root of the app is best.
     - **Alternative**: Base64 encode your `serviceAccountKey.json` and store it in an environment variable `FIREBASE_CREDENTIALS_BASE64`, then update the code to read from it.

### Option B: Deploy using Docker
You can deploy the backend using the included `Dockerfile`:
```bash
cd backend
docker build -t threatforge-backend .
docker run -p 8000:8000 threatforge-backend
```
*Note*: You need to ensure `serviceAccountKey.json` is present in the `backend/` folder before building!

---

## 🌐 2. Frontend Deployment (Vercel)

**Vercel** is the creators of Next.js and the best place to host it.

1. Push your code to GitHub.
2. Sign up at [vercel.com](https://vercel.com).
3. Click **Add New Project** and import your repository.
4. Settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Next.js`
   - **Build Command**: `next build` (default)
5. **Environment Variables**:
   - `NEXT_PUBLIC_API_URL`: **Set this to your deployed Backend URL** (e.g., `https://threatforge-backend.onrender.com`).
     - *Do not add a trailing slash.*
   - `NEXT_PUBLIC_FIREBASE_API_KEY`: Your Firebase API Key.
   - `NEXT_PUBLIC_FIREBASE_APP_ID`: Your Firebase App ID.
6. Click **Deploy**.

---

## 🔗 3. Connecting Them

Once both are deployed:
1. Get the **Backend URL** (e.g., `https://my-backend.onrender.com`).
2. Update the **Frontend Environment Variable** (`NEXT_PUBLIC_API_URL`) on Vercel with this URL.
3. Redeploy the Frontend (Vercel usually does this automatically on config change).

### CORS Configuration
If you encounter CORS errors (Frontend cannot talk to Backend):
1. Open `backend/main.py`.
2. Update the `allow_origins=["*"]` list to include your specific frontend domain for better security (e.g., `["https://my-frontend.vercel.app"]`).
3. Redeploy Backend.

## 📱 Mobile App
For the React Native mobile app (`mobile/` folder):
1. Use **Expo Application Services (EAS)** to build.
2. Run `eas build` inside the `mobile` directory.

---

## ⚡ Quick Share (Temporary Demo)

If you just want to show the project to someone remotely **without deploying to a server**, you can use the included "Go Online" script. This creates a secure tunnel from your local machine to the internet.

1. Ensure your project is running locally (both Backend and Frontend).
2. Run the script:
   ```bash
   ./go_online.sh
   ```
3. Follow the on-screen instructions. You will be given a public URL (e.g., `https://wicked-wolf-42.loca.lt`) to share.

*Note: This stops working as soon as you close your terminal or turn off your computer.*
