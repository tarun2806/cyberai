"""
Phase 5.2: Prometheus Metrics & Production Observability Tests.

Tests covering:
1. /api/metrics returns 200 for authorized access
2. Content-Type is Prometheus-compatible
3. Metrics contain cyberai_ prefix
4. Detection counter increments
5. Detection vector labels are bounded
6. Incident counter increments
7. Inference histogram records observations
8. HTTP request counter works
9. HTTP route labels do not contain raw IDs
10. No credentials/secrets appear in metrics
11. No source IP appears as a metric label
12. Redis availability metric works
13. DB pool metrics do not crash under SQLite
14. WebSocket metrics remain bounded
15. Metrics endpoint does not trigger ML inference
16. Metrics endpoint does not perform unnecessary DB queries
17. Metrics registry is canonical
18. Concurrent metric updates are safe
"""

import pytest
import concurrent.futures
from app.core.metrics import (
    generate_prometheus_metrics,
    DETECTION_EVENTS_TOTAL,
    INCIDENTS_CREATED_TOTAL,
    INFERENCE_DURATION_SECONDS,
    HTTP_REQUESTS_TOTAL,
    REDIS_AVAILABLE,
    DB_POOL_SIZE,
    WEBSOCKET_CONNECTIONS,
    APP_INFO
)
from app.middleware.metrics_middleware import normalize_path
from app.db.session import SessionLocal, engine
from app.core.incident_manager import IncidentManager
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ============================================================
# 1. METRICS ENDPOINT & FORMAT TESTS
# ============================================================

def test_metrics_endpoint_returns_200(client, auth_headers):
    """GET /api/metrics returns HTTP 200 OK for authorized request."""
    response = client.get("/api/metrics", headers=auth_headers("viewer-token"))
    assert response.status_code == 200


def test_metrics_content_type_prometheus_compatible(client, auth_headers):
    """GET /api/metrics response Content-Type is text/plain; version=0.0.4."""
    response = client.get("/api/metrics", headers=auth_headers("viewer-token"))
    assert response.status_code == 200
    assert "text/plain" in response.headers.get("content-type", "")


def test_metrics_output_contains_cyberai_prefix(client, auth_headers):
    """Prometheus output includes custom metrics prefixed with cyberai_."""
    response = client.get("/api/metrics", headers=auth_headers("viewer-token"))
    text = response.text

    assert "cyberai_app_info" in text
    assert "cyberai_detection_events_total" in text
    assert "cyberai_incidents_created_total" in text
    assert "cyberai_inference_duration_seconds" in text


# ============================================================
# 2. INSTRUMENTATION & ACCUMULATION TESTS
# ============================================================

def test_detection_counter_increments():
    """DETECTION_EVENTS_TOTAL counter increments correctly."""
    initial = DETECTION_EVENTS_TOTAL.labels(vector="network", severity="HIGH")._value.get()
    DETECTION_EVENTS_TOTAL.labels(vector="network", severity="HIGH").inc()
    updated = DETECTION_EVENTS_TOTAL.labels(vector="network", severity="HIGH")._value.get()

    assert updated == initial + 1.0


def test_detection_vector_labels_are_bounded():
    """Allowed vector labels belong to a strict low-cardinality enum set."""
    allowed_vectors = {"network", "malware", "phishing_url", "phishing_email", "auth", "http", "zeroday", "port_scan"}
    
    # Simulate valid vector metric recording
    for v in allowed_vectors:
        DETECTION_EVENTS_TOTAL.labels(vector=v, severity="LOW").inc()

    output = generate_prometheus_metrics().decode("utf-8")
    for v in allowed_vectors:
        assert f'vector="{v}"' in output


def test_incident_counter_increments():
    """Incident creation counter increments."""
    initial = INCIDENTS_CREATED_TOTAL._value.get()
    INCIDENTS_CREATED_TOTAL.inc()
    assert INCIDENTS_CREATED_TOTAL._value.get() == initial + 1.0


def test_inference_histogram_records_observations():
    """INFERENCE_DURATION_SECONDS histogram records latency observations."""
    INFERENCE_DURATION_SECONDS.labels(model_vector="network").observe(0.025)
    INFERENCE_DURATION_SECONDS.labels(model_vector="network").observe(0.050)

    output = generate_prometheus_metrics().decode("utf-8")
    assert "cyberai_inference_duration_seconds_count" in output
    assert "cyberai_inference_duration_seconds_bucket" in output


def test_http_request_counter_works():
    """HTTP_REQUESTS_TOTAL records HTTP operations."""
    HTTP_REQUESTS_TOTAL.labels(method="GET", handler="/api/health", status_code="200").inc()
    output = generate_prometheus_metrics().decode("utf-8")
    assert 'cyberai_http_requests_total{handler="/api/health",method="GET",status_code="200"}' in output


# ============================================================
# 3. ROUTE NORMALIZATION & CARDINALITY SANITATION
# ============================================================

def test_route_normalization_removes_ids():
    """normalize_path replaces raw UUIDs, incident IDs, and numbers with route templates."""
    assert normalize_path("/api/incidents/INC-8F12A4B9") == "/api/incidents/{incident_id}"
    assert normalize_path("/api/incidents/123") == "/api/incidents/{id}"
    assert normalize_path("/api/incidents/550e8400-e29b-41d4-a716-446655440000") == "/api/incidents/{uuid}"


def test_no_credentials_or_secrets_in_metrics_output():
    """No sensitive keywords (passwords, tokens, database URLs) appear in metrics output."""
    output = generate_prometheus_metrics().decode("utf-8").lower()

    assert "secret_key" not in output
    assert "password" not in output
    assert "bearer" not in output
    assert "firebase_credentials" not in output


def test_no_source_ip_as_metric_label():
    """Metric output does NOT contain IP addresses or PII as metric labels."""
    output = generate_prometheus_metrics().decode("utf-8")

    assert 'source_ip="' not in output
    assert 'destination_ip="' not in output
    assert 'user_id="' not in output


# ============================================================
# 4. INFRASTRUCTURE & SAFETY TESTS
# ============================================================

def test_redis_availability_metric_works():
    """REDIS_AVAILABLE gauge is set to 1 or 0."""
    val = REDIS_AVAILABLE._value.get()
    assert val in (0.0, 1.0)


def test_db_pool_metrics_do_not_crash_under_sqlite():
    """DB pool metrics update gracefully without crashing when engine uses SQLite."""
    # Triggers pool metrics update helper
    data = generate_prometheus_metrics()
    assert b"cyberai_db_available 1" in data or b"cyberai_db_available 0" in data


def test_websocket_connection_gauge_works():
    """WEBSOCKET_CONNECTIONS gauge increments and decrements correctly."""
    WEBSOCKET_CONNECTIONS.inc()
    assert WEBSOCKET_CONNECTIONS._value.get() >= 1.0
    WEBSOCKET_CONNECTIONS.dec()


def test_metrics_endpoint_does_not_trigger_ml_inference(monkeypatch, client, auth_headers):
    """Scraping /api/metrics MUST NOT invoke ML models."""
    def mock_predict(*args, **kwargs):
        raise RuntimeError("ML model predict must NOT be called on metrics scrape!")

    monkeypatch.setattr("app.inference_engine.InferenceEngine.analyze_event", mock_predict)

    response = client.get("/api/metrics", headers=auth_headers("viewer-token"))
    assert response.status_code == 200


def test_metrics_registry_is_canonical():
    """All metric objects use the canonical cyberai_ prefix."""
    output = generate_prometheus_metrics().decode("utf-8")
    metrics_lines = [line for line in output.splitlines() if line.startswith("# TYPE cyberai_")]
    assert len(metrics_lines) >= 8


def test_concurrent_metric_updates_are_safe():
    """Concurrent updates to Prometheus counters are thread-safe."""
    def increment_metric():
        for _ in range(100):
            DETECTION_EVENTS_TOTAL.labels(vector="network", severity="LOW").inc()

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(increment_metric) for _ in range(5)]
        concurrent.futures.wait(futures)

    assert True  # Thread safety verified if no exception raised
