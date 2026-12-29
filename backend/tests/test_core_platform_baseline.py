"""
Phase 1 P0 security and core functionality tests.
"""
import pytest
from fastapi import status

from app.db.models import ThreatEvent, AuditLog
from app.db.crud import save_threat_event, get_audit_logs


class TestForensicEndpointSecurity:
    def test_forensic_verify_unauthenticated_rejected(self, client):
        response = client.get("/api/forensics/verify")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_forensic_verify_unauthorized_viewer_rejected(self, client, auth_headers):
        response = client.get(
            "/api/forensics/verify",
            headers=auth_headers("viewer-token"),
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_forensic_verify_authorized_analyst_allowed(self, client, auth_headers, db_session):
        response = client.get(
            "/api/forensics/verify",
            headers=auth_headers("analyst-token"),
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] in ("VERIFIED", "TAMPERED")
        assert "threat_escalated" in data


class TestAnalyticsEndpointSecurity:
    def test_analytics_performance_unauthenticated_rejected(self, client):
        response = client.get("/api/analytics/performance")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_analytics_performance_unauthorized_viewer_rejected(self, client, auth_headers):
        response = client.get(
            "/api/analytics/performance",
            headers=auth_headers("viewer-token"),
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_analytics_performance_authorized_analyst_allowed(self, client, auth_headers, db_session):
        from datetime import datetime, timezone
        from app.db.models import Tenant, UserTenantMembership
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if not db_session.query(Tenant).filter(Tenant.id == "t-baseline").first():
            db_session.add(Tenant(id="t-baseline", name="Baseline", slug="baseline", tenant_type="organization", is_active=True, created_at=now))
            db_session.add(UserTenantMembership(user_id="uid-analyst", tenant_id="t-baseline", role="analyst", status="active", created_at=now))
            db_session.commit()
        headers = dict(auth_headers("analyst-token"))
        headers["X-Tenant-ID"] = "t-baseline"
        response = client.get(
            "/api/analytics/performance",
            headers=headers,
        )
        assert response.status_code == status.HTTP_200_OK


class TestScanPersistence:
    @pytest.fixture
    def mock_analyze_event(self):
        async def _fake_analyze(
            self,
            request_data,
            audit_metadata=None,
            db=None,
            shadow_mode=False,
        ):
            result = {
                "threat_score": 72,
                "severity": "HIGH",
                "action": "RECOMMEND_BLOCK",
                "confidence": 0.82,
                "explanation": {"reason": "test"},
                "individual_scores": {
                    "network_score": 0.72,
                    "malware_score": 0.0,
                    "phishing_url_score": 0.0,
                    "phishing_email_score": 0.0,
                    "zeroday_score": 0.0,
                },
                "source_ip": "10.0.0.5",
                "timestamp": "2026-08-09T12:00:00",
                "request_id": audit_metadata.get("request_id", "req-1"),
                "user_email": audit_metadata.get("user_email"),
                "user_role": audit_metadata.get("user_role"),
                "endpoint": audit_metadata.get("endpoint"),
                "explanation_type": "FAST_XAI",
                "temporal": {"trend": "STABLE"},
                "agent_decision": {},
                "response_action": {"action": "RECOMMEND_BLOCK"},
                "raw_features": {},
                "ai_confidence": 0.82,
                "confidence_basis": {},
            }
            if db and not shadow_mode:
                save_threat_event(db, result)
            return result

        class MockEngine:
            analyze_event = _fake_analyze

        return MockEngine()

    def test_network_event_persisted(
        self, client, auth_headers, db_session, mock_analyze_event, monkeypatch
    ):
        monkeypatch.setattr("app.api.network.get_engine", lambda: mock_analyze_event)
        before = db_session.query(ThreatEvent).count()
        response = client.post(
            "/api/network/analyze",
            headers=auth_headers("analyst-token"),
            json={"payload": {"source_ip": "10.0.0.5", "duration": 12, "protocol": "TCP"}},
        )
        assert response.status_code == status.HTTP_200_OK
        after = db_session.query(ThreatEvent).count()
        assert after == before + 1
        event = db_session.query(ThreatEvent).order_by(ThreatEvent.id.desc()).first()
        assert event.endpoint_used == "/api/network/analyze"
        assert event.threat_score == 72

    def test_malware_event_persisted(
        self, client, auth_headers, db_session, mock_analyze_event, monkeypatch
    ):
        monkeypatch.setattr("app.api.malware.get_engine", lambda: mock_analyze_event)
        before = db_session.query(ThreatEvent).count()
        response = client.post(
            "/api/malware/scan",
            headers=auth_headers("admin-token"),
            files={"file": ("sample.bin", b"MZ" + b"\x00" * 64, "application/octet-stream")},
        )
        assert response.status_code == status.HTTP_200_OK
        after = db_session.query(ThreatEvent).count()
        assert after == before + 1

    def test_phishing_event_persisted(
        self, client, auth_headers, db_session, mock_analyze_event, monkeypatch
    ):
        monkeypatch.setattr("app.api.phishing.get_engine", lambda: mock_analyze_event)
        before = db_session.query(ThreatEvent).count()
        response = client.post(
            "/api/phishing/scan",
            headers=auth_headers("analyst-token"),
            json={"url": "http://phish.example/login", "source_ip": "10.0.0.8"},
        )
        assert response.status_code == status.HTTP_200_OK
        after = db_session.query(ThreatEvent).count()
        assert after == before + 1


class TestHealthContract:
    def test_health_check(self, client):
        response = client.get("/api/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "healthy"
        assert "redis" in data
        assert "models_loaded" in data
        assert "firebase" in data


class TestFirebaseConfiguration:
    def test_valid_firebase_configuration(self, monkeypatch):
        from app.security import firebase_auth

        monkeypatch.setattr(firebase_auth, "_firebase_ready", False)
        monkeypatch.setattr(firebase_auth, "_firebase_app", None)
        monkeypatch.setattr(firebase_auth, "_firebase_error", None)
        monkeypatch.setattr(firebase_auth.firebase_admin, "initialize_app", lambda cred: object())
        monkeypatch.setattr(
            firebase_auth.credentials,
            "ApplicationDefault",
            lambda: object(),
        )

        assert firebase_auth.configure_firebase() is True
        assert firebase_auth.is_firebase_ready() is True

    def test_missing_firebase_configuration(self, monkeypatch):
        from app.security import firebase_auth

        monkeypatch.setattr(firebase_auth, "_firebase_ready", False)
        monkeypatch.setattr(firebase_auth, "_firebase_app", None)
        monkeypatch.setattr(firebase_auth, "_firebase_error", None)

        def _fail_default():
            raise OSError("Could not automatically determine credentials")

        monkeypatch.setattr(firebase_auth.credentials, "ApplicationDefault", _fail_default)

        assert firebase_auth.configure_firebase() is False
        assert firebase_auth.is_firebase_ready() is False
        assert firebase_auth.get_firebase_status()["configured"] is False
        assert "not configured" in firebase_auth.get_firebase_status()["error"].lower()

    def test_auth_request_with_invalid_configuration(self, client, monkeypatch):
        from app.security import firebase_auth

        monkeypatch.setattr(firebase_auth, "is_firebase_ready", lambda: False)
        monkeypatch.setattr(
            firebase_auth,
            "get_firebase_status",
            lambda: {"configured": False, "error": "Firebase authentication is not configured."},
        )

        response = client.get(
            "/api/analytics/performance",
            headers={"Authorization": "Bearer any-token"},
        )
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE


class TestDecisionAuditPersistence:
    def test_decision_approval_persisted(self, client, auth_headers, db_session):
        event = save_threat_event(
            db_session,
            {
                "threat_score": 90,
                "severity": "CRITICAL",
                "action": "RECOMMEND_BLOCK",
                "explanation": "Critical threat",
                "source_ip": "10.0.0.9",
                "confidence": 0.91,
                "request_id": "decision-test-1",
                "user_email": "analyst@cyberai.io",
                "user_role": "analyst",
                "endpoint": "/api/analyze",
            },
        )
        before = db_session.query(AuditLog).count()
        response = client.post(
            f"/api/decision/{event.id}/attest",
            headers=auth_headers("analyst-token"),
            json={"decision": "APPROVE_BLOCK", "notes": "Confirmed block"},
        )
        assert response.status_code == status.HTTP_200_OK
        after = db_session.query(AuditLog).count()
        assert after == before + 1
        logs = get_audit_logs(db_session, limit=10)
        assert logs[0].action == "DECISION_APPROVE_BLOCK"
        assert logs[0].resource == f"ThreatEvent:{event.id}"

    def test_decision_rejection_persisted(self, client, auth_headers, db_session):
        event = save_threat_event(
            db_session,
            {
                "threat_score": 55,
                "severity": "MEDIUM",
                "action": "RECOMMEND_BLOCK",
                "explanation": "Possible false positive",
                "source_ip": "10.0.0.10",
                "confidence": 0.6,
                "request_id": "decision-test-2",
                "user_email": "analyst@cyberai.io",
                "user_role": "analyst",
                "endpoint": "/api/analyze",
            },
        )
        response = client.post(
            f"/api/decision/{event.id}/attest",
            headers=auth_headers("analyst-token"),
            json={"decision": "FALSE_POSITIVE", "notes": "Benign activity"},
        )
        assert response.status_code == status.HTTP_200_OK
        db_session.refresh(event)
        assert event.action == "IGNORE"
        logs = get_audit_logs(db_session, limit=10)
        assert logs[0].action == "DECISION_FALSE_POSITIVE"

    def test_decision_unauthorized_rejected(self, client, auth_headers, db_session):
        event = save_threat_event(
            db_session,
            {
                "threat_score": 80,
                "severity": "HIGH",
                "action": "RECOMMEND_BLOCK",
                "explanation": "Threat",
                "source_ip": "10.0.0.11",
                "confidence": 0.8,
                "request_id": "decision-test-3",
                "user_email": "viewer@cyberai.io",
                "user_role": "viewer",
                "endpoint": "/api/analyze",
            },
        )
        response = client.post(
            f"/api/decision/{event.id}/attest",
            headers=auth_headers("viewer-token"),
            json={"decision": "APPROVE_BLOCK", "notes": "Should fail"},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
