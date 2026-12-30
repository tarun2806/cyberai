from fastapi import APIRouter, Depends, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from ..db.session import get_db
from ..config.settings import settings
from ..model_loader import ModelLoader
from ..security.firebase_auth import get_firebase_status
import asyncio
import time

router = APIRouter()
start_time = time.time()


@router.get("/health/liveness")
async def liveness_probe():
    """
    Lightweight process liveness probe.
    MUST NOT query DB, Redis, ML models, Firebase, or external network APIs.
    Used by orchestrators (Docker/Kubernetes) to verify container process is alive.
    """
    return {"status": "alive"}


@router.get("/health/readiness")
async def readiness_probe(db: Session = Depends(get_db)):
    """
    Production readiness probe checking core database and Redis infrastructure connectivity.
    Returns HTTP 200 when ready for production traffic.
    Returns HTTP 503 when a required dependency (DB / Redis) is unavailable.
    """
    from ..core.redis_client import RedisClient

    checks = {
        "database": "unhealthy",
        "redis": "unhealthy"
    }
    is_ready = True

    # 1. Check Database
    try:
        await asyncio.to_thread(db.execute, text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"
        is_ready = False

    # 2. Check Redis
    redis_mgr = RedisClient.get_instance()
    if redis_mgr.is_alive():
        try:
            await redis_mgr.client.ping()
            checks["redis"] = "ok"
        except Exception:
            checks["redis"] = "unavailable"
            is_ready = False
    else:
        checks["redis"] = "unavailable"
        is_ready = False

    if not is_ready:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "checks": checks
            }
        )

    return {
        "status": "ready",
        "checks": checks
    }


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Legacy/Dashboard system health check with DB, Redis and Model status."""
    from ..core.redis_client import RedisClient
    
    # Check Database
    db_status = "unhealthy"
    try:
        await asyncio.to_thread(db.execute, text("SELECT 1"))
        db_status = "healthy"
    except Exception:
        pass

    # Check Redis
    redis_status = "unhealthy"
    redis_mgr = RedisClient.get_instance()
    if redis_mgr.is_alive():
        try:
            await redis_mgr.client.ping()
            redis_status = "healthy"
        except Exception:
            redis_mgr.client = None
            redis_mgr.pool = None
        
    # Check Models
    loader = ModelLoader()
    model_count = len(loader.models)

    if db_status != "healthy":
        overall_status = "unhealthy"
    elif redis_status != "healthy" or model_count == 0:
        overall_status = "degraded"
    else:
        overall_status = "healthy"
    
    return {
        "status": overall_status,
        "uptime": f"{time.time() - start_time:.2f}s",
        "database": db_status,
        "redis": redis_status,
        "models_loaded": model_count,
        "firebase": get_firebase_status(),
        "mode": settings.MODE,
        "version": settings.VERSION,
        "project": settings.PROJECT_NAME
    }
