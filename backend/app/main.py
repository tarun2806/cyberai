from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import uvicorn
import logging

from .schemas import AnalysisRequest, ThreatAnalysisResponse
from .inference_engine import InferenceEngine
from .dependencies import get_inference_engine, set_inference_engine
from .websocket_manager import manager
from .db.session import get_db
from .db.crud import get_threat_history
from .api import health
from .api import agent, network, malware, phishing, forensics, decision, analytics, scenarios, user_settings as user_settings_api, incident, metrics as metrics_api, tenant as tenant_api, evidence as evidence_api
from .config.settings import settings
from .core.exceptions import cyberai_exception_handler, generic_exception_handler, CyberaiException
from .core.audit_logger import Auditor
from .security.firebase_auth import FirebaseAuthMiddleware, configure_firebase, get_firebase_status
from .security.rbac import require_analyst, require_viewer
from .security.tenant_context import TenantAccessError, TenantAuthorizationService, resolve_ingestion_tenant
from .middleware.security_headers import SecurityHeadersMiddleware
from .middleware.rate_limit import RateLimitMiddleware
from .middleware.metrics_middleware import PrometheusMetricsMiddleware
from .config.loader import get_config
from .core.redis_client import RedisClient
from sqlalchemy.orm import Session

# --- System Setup ---
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger("Cyberai")
logger.info(f"[*] SYSTEM STARTING IN MODE: {settings.MODE.upper()}")
logger.info(f"[*] Database backend: {'SQLite' if settings.is_sqlite else 'PostgreSQL'}")
logger.info(f"[*] Environment: {settings.ENVIRONMENT}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize and cleanly shut down runtime services."""
    firebase_ok = configure_firebase()
    if firebase_ok:
        logger.info("[+] Firebase authentication configured.")
    else:
        status = get_firebase_status()
        logger.error(
            "[-] CRITICAL: Firebase authentication is NOT configured. "
            "Protected endpoints will reject authentication requests. "
            f"Reason: {status.get('error')}"
        )
        import sys
        if settings.MODE == "live" and "pytest" not in sys.modules:
            raise RuntimeError(
                f"Firebase authentication is mandatory in live mode, but configuration failed: {status.get('error')}"
            )

    redis_client = RedisClient.get_instance()
    await redis_client.connect()

    if not redis_client.is_alive():
        logger.error("[-] CRITICAL: System starting without Redis. Security components may fail-closed.")
    else:
        # Phase 4B.2: Start Redis Pub/Sub listener for multi-worker WebSocket distribution
        await manager.start_pubsub_listener()

    try:
        yield
    finally:
        try:
            from .services.network_capture import get_network_capture_service
            get_network_capture_service().stop()
        except Exception:
            logger.debug("Network capture shutdown skipped")
        # Phase 4B.2: Stop Redis Pub/Sub listener before closing Redis client
        await manager.stop_pubsub_listener()
        redis_client = RedisClient.get_instance()
        await redis_client.disconnect()


# --- App Setup ---
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Production-grade AI Cybersecurity Backend",
    version=settings.VERSION,
    lifespan=lifespan,
)

# Exception Handlers
app.add_exception_handler(CyberaiException, cyberai_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Add validation error handler for better security
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"[Validation Error] {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid request data", "errors": exc.errors()}
    )

# Enable Security Headers Middleware (first, so headers are always added)
app.add_middleware(SecurityHeadersMiddleware)

# Enable Prometheus Metrics Middleware
app.add_middleware(PrometheusMetricsMiddleware)

# Enable Rate Limiting Middleware
system_config = get_config()
rate_limit_config = system_config.get('system', 'rate_limiting') or {}
app.add_middleware(
    RateLimitMiddleware,
    enabled=rate_limit_config.get('enabled', False),
    use_redis=rate_limit_config.get('use_redis', False),
    redis_host=rate_limit_config.get('redis_host', "localhost"),
    redis_port=rate_limit_config.get('redis_port', 6379),
    redis_db=rate_limit_config.get('redis_db', 0),
    redis_timeout=rate_limit_config.get('redis_timeout', 0.1),
    requests_per_minute=rate_limit_config.get('requests_per_minute', 60),
    requests_per_hour=rate_limit_config.get('requests_per_hour', 1000),
    requests_per_day=rate_limit_config.get('requests_per_day', 10000)
)

# Enable Firebase Authentication Middleware
app.add_middleware(FirebaseAuthMiddleware)

# Enable CORS (added LAST so it executes outermost and attaches CORS headers even on 401/403/429 responses)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Engine (singleton registered for API routers and scenarios)
inference_engine = InferenceEngine(mode=settings.MODE)
set_inference_engine(inference_engine)

# --- API Routers ---
app.include_router(health.router, prefix="/api", tags=["System"])
app.include_router(metrics_api.router, prefix="/api", tags=["Metrics"])
app.include_router(agent.router, prefix="/api/agent", tags=["Agents"])
app.include_router(network.router, prefix="/api/network", tags=["Network"])
app.include_router(malware.router, prefix="/api/malware", tags=["Malware"])
app.include_router(phishing.router, prefix="/api/phishing", tags=["Phishing"])
app.include_router(forensics.router, prefix="/api/forensics", tags=["Forensics"])
app.include_router(decision.router, prefix="/api/decision", tags=["Accountability"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Intelligence"])
app.include_router(scenarios.router, prefix="/api/scenarios", tags=["Simulation"])
app.include_router(user_settings_api.router, prefix="/api/settings", tags=["Settings"])
app.include_router(incident.router, prefix="/api/incidents", tags=["Incidents"])
app.include_router(tenant_api.router, prefix="/api/tenants", tags=["Multi-Tenant"])
app.include_router(evidence_api.router, prefix="/api/tenants", tags=["Canonical Evidence"])

# --- Core REST Routes ---

@app.get("/api/history", dependencies=[Depends(require_viewer)])
async def get_history(request: Request, limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves previous threat detections scoped to the authenticated tenant workspace."""
    from fastapi import HTTPException
    from app.security.tenant_context import TenantAccessError, TenantAuthorizationService
    try:
        ctx = TenantAuthorizationService.resolve_from_request(request, db)
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    history = get_threat_history(db, limit=limit, tenant_id=ctx.tenant_id)
    return [
        {
            "id": h.id,
            "timestamp": h.timestamp.isoformat(),
            "threat_score": h.threat_score,
            "severity": h.severity,
            "action": h.action,
            "explanation": h.explanation.split(" | ") if h.explanation else []
        } for h in history
    ]

@app.post("/api/analyze", response_model=ThreatAnalysisResponse, dependencies=[Depends(require_analyst)])
async def analyze_event(request: Request, analysis_request: AnalysisRequest, db: Session = Depends(get_db)):
    """
    Primary endpoint for real-time threat analysis.
    Orchestrates models, agents, and temporal intelligence with full audit logging.
    """
    # 0. Resolve and verify tenant context from DB membership when X-Tenant-ID is supplied
    #    (mandatory in production; never trusts client-supplied tenant_id blindly).
    try:
        tenant_ctx = resolve_ingestion_tenant(request, db)
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)

    # 1. Capture Audit Metadata (includes verified tenant_id)
    audit_metadata = Auditor.capture_metadata(request)
    if tenant_ctx is not None:
        audit_metadata["tenant_id"] = tenant_ctx.tenant_id

    # 2. Execute Inference with Audit Context and DB persistence
    result = await inference_engine.analyze_event(analysis_request, audit_metadata=audit_metadata, db=db)

    # 3. Tenant-isolated real-time broadcasting (never fan out unscoped events globally)
    if result.get("tenant_id"):
        await manager.broadcast(result, tenant_id=result["tenant_id"])

    return result

from .security.ws_auth import get_ws_authenticated_user, get_ws_authenticated_tenant_user

# --- WebSocket Hub ---

@app.websocket("/ws/threat-stream")
async def websocket_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    """
    WebSocket endpoint for real-time SOC dashboard feed.
    When ?tenant_id=<id> is supplied, enforces active tenant membership and binds
    the connection strictly to that tenant's broadcast room.
    """
    requested_tenant_id = websocket.query_params.get("tenant_id")
    tenant_id = None

    if requested_tenant_id:
        tenant_auth = await get_ws_authenticated_tenant_user(websocket, db, requested_tenant_id)
        if not tenant_auth:
            return
        user_info, tenant_ctx, protocol = tenant_auth
        tenant_id = tenant_ctx.tenant_id
    else:
        auth_result = await get_ws_authenticated_user(websocket)
        if not auth_result:
            return
        user_info, protocol = auth_result

    await websocket.accept(subprotocol=protocol)
    await manager.connect(websocket, user_info, tenant_id=tenant_id)
    try:
        while True:
            # Keepalive / Heartbeat
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"[WS] Runtime error: {e}")
        manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
