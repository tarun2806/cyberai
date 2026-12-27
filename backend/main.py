from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import phishing, malware, network, agent, auth

from app.routers import phishing, malware, network, agent, auth
from app.database import init_db

app = FastAPI(title="ThreatForgeAI API", description="Backend for Cyber Security Detection System", version="1.0.0")

@app.on_event("startup")
def on_startup():
    init_db()

# CORS Headers for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(phishing.router, prefix="/api/v1/phishing", tags=["Phishing"])
app.include_router(malware.router, prefix="/api/v1/malware", tags=["Malware"])
app.include_router(network.router, prefix="/api/v1/network", tags=["Network"])
app.include_router(agent.router, prefix="/api/v1/agent", tags=["AI Agent"])
from app.routers import feedback
app.include_router(feedback.router, prefix="/api/v1/feedback", tags=["Active Learning"])

@app.get("/")
def read_root():
    return {"message": "ThreatForgeAI System Online", "status": "active"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
