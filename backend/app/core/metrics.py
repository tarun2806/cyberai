"""
Canonical Prometheus Metrics Registry for CyberAI Platform.

Phase 5.2: Prometheus Metrics & Production Observability.

Defines low-cardinality, thread-safe, process-local Prometheus metrics.

Rules:
- Metric names MUST begin with 'cyberai_'
- NO high-cardinality labels (NO IPs, usernames, raw URLs, secrets, or incident IDs)
- Fast, non-blocking exposition
- Observe system execution without altering decision paths
"""

import time
import logging
from typing import Dict, Any, Optional
from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
    REGISTRY
)

logger = logging.getLogger("Cyberai.Metrics")

# Application Version & Mode
APP_VERSION = "1.0.0"

# ============================================================
# CANONICAL METRICS DEFINITIONS
# ============================================================

# 1. Detection Metrics
DETECTION_EVENTS_TOTAL = Counter(
    "cyberai_detection_events_total",
    "Total threat detection events analyzed by the platform",
    ["vector", "severity"]
)

DETECTION_ALERTS_TOTAL = Counter(
    "cyberai_detection_alerts_total",
    "Total threat alerts triggered above detection threshold",
    ["vector"]
)

DETECTION_ERRORS_TOTAL = Counter(
    "cyberai_detection_errors_total",
    "Total errors encountered in detection pipeline",
    ["vector"]
)

# 2. Incident Lifecycle Metrics
INCIDENTS_CREATED_TOTAL = Counter(
    "cyberai_incidents_created_total",
    "Total security incidents created"
)

INCIDENTS_UPDATED_TOTAL = Counter(
    "cyberai_incidents_updated_total",
    "Total security incidents updated with new threat events"
)

INCIDENTS_RESOLVED_TOTAL = Counter(
    "cyberai_incidents_resolved_total",
    "Total security incidents marked RESOLVED"
)

INCIDENTS_CLOSED_TOTAL = Counter(
    "cyberai_incidents_closed_total",
    "Total security incidents marked CLOSED"
)

INCIDENTS_ACTIVE = Gauge(
    "cyberai_incidents_active",
    "Current number of active (OPEN / INVESTIGATING) incidents"
)

# 3. ML Model Inference Latency & Counters
INFERENCE_DURATION_SECONDS = Histogram(
    "cyberai_inference_duration_seconds",
    "ML model inference execution duration in seconds",
    ["model_vector"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
)

INFERENCE_TOTAL = Counter(
    "cyberai_inference_total",
    "Total ML model inference executions",
    ["model_vector"]
)

INFERENCE_ERRORS_TOTAL = Counter(
    "cyberai_inference_errors_total",
    "Total ML model inference failures or fallbacks",
    ["model_vector"]
)

# 4. HTTP / API Observability Metrics
HTTP_REQUESTS_TOTAL = Counter(
    "cyberai_http_requests_total",
    "Total HTTP requests received",
    ["method", "handler", "status_code"]
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "cyberai_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "handler"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

# 5. Redis Observability Metrics
REDIS_OPERATIONS_TOTAL = Counter(
    "cyberai_redis_operations_total",
    "Total Redis operation calls",
    ["operation"]
)

REDIS_ERRORS_TOTAL = Counter(
    "cyberai_redis_errors_total",
    "Total Redis operation failures"
)

REDIS_RECONNECTS_TOTAL = Counter(
    "cyberai_redis_reconnects_total",
    "Total Redis reconnection attempts"
)

REDIS_AVAILABLE = Gauge(
    "cyberai_redis_available",
    "Redis availability status (1 = available, 0 = unavailable)"
)

# 6. Database Pool Observability Metrics
DB_POOL_SIZE = Gauge(
    "cyberai_db_pool_size",
    "Configured database connection pool size"
)

DB_POOL_CHECKED_OUT = Gauge(
    "cyberai_db_pool_checked_out",
    "Active database connections currently checked out"
)

DB_POOL_CHECKED_IN = Gauge(
    "cyberai_db_pool_checked_in",
    "Idle database connections currently checked in"
)

DB_POOL_OVERFLOW = Gauge(
    "cyberai_db_pool_overflow",
    "Database connections overflow count"
)

DB_AVAILABLE = Gauge(
    "cyberai_db_available",
    "Database engine availability status (1 = available, 0 = unavailable)"
)

# 7. WebSocket Observability Metrics
WEBSOCKET_CONNECTIONS = Gauge(
    "cyberai_websocket_connections",
    "Current active WebSocket client connections"
)

WEBSOCKET_EVENTS_TOTAL = Counter(
    "cyberai_websocket_events_total",
    "Total WebSocket events broadcasted to clients",
    ["event_type"]
)

WEBSOCKET_ERRORS_TOTAL = Counter(
    "cyberai_websocket_errors_total",
    "Total WebSocket delivery or serialization errors"
)

# 8. System & Info Metrics
APP_INFO = Gauge(
    "cyberai_app_info",
    "CyberAI application metadata and version information",
    ["version", "mode"]
)

# 9. SOAR Containment Metrics
SOAR_ACTIONS_TOTAL = Counter(
    "cyberai_soar_actions_total",
    "Total SOAR containment actions requested or executed",
    ["playbook_id", "status"]
)

SOAR_ACTION_DURATION_SECONDS = Histogram(
    "cyberai_soar_action_duration_seconds",
    "SOAR containment action execution latency in seconds",
    ["playbook_id"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
)

SOAR_ACTION_ERRORS_TOTAL = Counter(
    "cyberai_soar_action_errors_total",
    "Total SOAR containment action failures or errors",
    ["playbook_id"]
)

# 10. Phase 5.4: Incident Search & Forensic Export Metrics
SEARCH_RESULT_BUCKETS = ("0", "1-25", "26-50", "51-100", "101-500", "500+")

INCIDENT_SEARCHES_TOTAL = Counter(
    "cyberai_incident_searches_total",
    "Total incident search/filter requests performed",
    ["status", "result_bucket"]
)

FORENSIC_EXPORTS_TOTAL = Counter(
    "cyberai_forensic_exports_total",
    "Total forensic evidence package exports requested",
    ["result"]
)

FORENSIC_EXPORT_DURATION_SECONDS = Histogram(
    "cyberai_forensic_export_duration_seconds",
    "Forensic evidence package generation latency in seconds",
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
)

# Initialize static app info
APP_INFO.labels(version=APP_VERSION, mode="live").set(1)
REDIS_AVAILABLE.set(1)
DB_AVAILABLE.set(1)


def update_db_metrics():
    """Update DB pool gauges prior to scrape without executing database queries."""
    try:
        from ..db.session import engine
        pool = getattr(engine, "pool", None)
        if pool:
            if hasattr(pool, "size"):
                DB_POOL_SIZE.set(pool.size())
            if hasattr(pool, "checkedout"):
                DB_POOL_CHECKED_OUT.set(pool.checkedout())
            if hasattr(pool, "checkedin"):
                DB_POOL_CHECKED_IN.set(pool.checkedin())
            if hasattr(pool, "overflow"):
                DB_POOL_OVERFLOW.set(pool.overflow())
        DB_AVAILABLE.set(1)
    except Exception as e:
        logger.debug(f"[Metrics] DB pool metrics update error: {e}")
        DB_AVAILABLE.set(0)


def generate_prometheus_metrics() -> bytes:
    """
    Generate Prometheus text exposition bytes.
    Fast, safe, non-blocking.
    """
    update_db_metrics()
    return generate_latest(REGISTRY)
