"""
HTTP Prometheus Metrics Middleware for FastAPI.

Phase 5.2: HTTP / API Observability.

Measures HTTP request counts and latency using normalized route templates
to enforce strict low cardinality (no IPs, raw IDs, query params, or secrets).
"""

import time
import re
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from ..core.metrics import HTTP_REQUESTS_TOTAL, HTTP_REQUEST_DURATION_SECONDS

# Regex patterns for route normalization
UUID_PATTERN = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
INCIDENT_ID_PATTERN = re.compile(r"INC-[A-Za-z0-9]+")
NUMERIC_ID_PATTERN = re.compile(r"/\d+(?=/|$)")


def normalize_path(path: str) -> str:
    """
    Normalize route paths to prevent metric cardinality explosion.
    
    Examples:
    /api/incidents/INC-8F12A4B9 -> /api/incidents/{incident_id}
    /api/incidents/5 -> /api/incidents/{id}
    """
    if path.startswith("/api/metrics") or path.startswith("/metrics"):
        return "/api/metrics"
    if path.startswith("/api/health") or path.startswith("/health"):
        return "/api/health"

    normalized = INCIDENT_ID_PATTERN.sub("{incident_id}", path)
    normalized = UUID_PATTERN.sub("{uuid}", normalized)
    normalized = NUMERIC_ID_PATTERN.sub("/{id}", normalized)
    return normalized


class PrometheusMetricsMiddleware(BaseHTTPMiddleware):
    """
    FastAPI HTTP Metrics Collection Middleware.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Ignore WebSocket upgrade requests to avoid state conflicts
        if request.headers.get("upgrade", "").lower() == "websocket":
            return await call_next(request)

        path = request.url.path
        if path == "/api/metrics" or path == "/metrics":
            return await call_next(request)

        method = request.method
        handler = normalize_path(path)
        start_time = time.perf_counter()

        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            status_code = 500
            raise
        finally:
            duration = time.perf_counter() - start_time
            HTTP_REQUEST_DURATION_SECONDS.labels(method=method, handler=handler).observe(duration)
            HTTP_REQUESTS_TOTAL.labels(method=method, handler=handler, status_code=str(status_code)).inc()
