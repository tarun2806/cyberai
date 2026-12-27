"""
Prometheus Metrics API Endpoint for CyberAI Platform.

Phase 5.2: Prometheus Metrics & Production Observability.

Exposes GET /api/metrics in Prometheus text exposition format.
"""

from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST
from ..core.metrics import generate_prometheus_metrics
from ..security.rbac import require_viewer

router = APIRouter(tags=["Metrics"])


@router.get(
    "/metrics",
    response_class=Response,
    dependencies=[Depends(require_viewer)],
    summary="Get Prometheus metrics",
    description="Returns CyberAI system and threat metrics in Prometheus text exposition format."
)
async def get_metrics():
    """
    Expose Prometheus text exposition format metrics.
    Fast, non-blocking, safe under repeated scraping.
    """
    metrics_data = generate_prometheus_metrics()
    return Response(content=metrics_data, media_type=CONTENT_TYPE_LATEST)
