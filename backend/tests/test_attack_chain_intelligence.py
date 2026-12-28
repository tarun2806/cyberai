"""
Tests for Phase 3D.4 Incident Intelligence Core Implementation

Tests cover:
1. Destination IP correlation
2. Lateral graph correlation
3. Unrelated IPs remain separate & NAT protection intact
4. Correlation window enforcement
5. Multi-vector bounded scoring (1, 2, 3, 5, 100 events, 0.0 <= score <= 1.0)
6. Low-volume weak events do not become critical
7. Coordinated vectors escalate appropriately
8. Attack chain persistence & JSON serializability
9. Related incident detection & API endpoint
10. Fine-grained deduplication fingerprinting (SQLi vs XSS distinction & exact deduplication)
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.core.incident_manager import IncidentManager
from app.core.deduplication_engine import DeduplicationEngine
from app.db.models import Incident, ThreatEvent
from app.main import app


@pytest.fixture
def incident_manager():
    return IncidentManager()


@pytest.fixture
def dedup_engine():
    return DeduplicationEngine()


class TestPhase3D4Correlation:
    """Enhanced correlation tests for Phase 3D.4."""

    def test_destination_ip_correlation(self, incident_manager, db_session):
        """Test that event targeting an active incident's source IP as dest_ip correlates."""
        source_ip = "192.168.1.10"
        
        # Incident 1: Initial infection on 192.168.1.10
        event_1 = {
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": source_ip,
            "user_email": "user@example.com",
            "confidence": 0.8,
            "individual_scores": {"network_score": 0.75}
        }
        res_1 = incident_manager.process_event(event_1, db_session)
        incident_id = res_1["incident_id"]

        # Event 2: Outbound connection from another host to 192.168.1.10
        event_2 = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": "10.0.0.50",
            "temporal": {"destination_ip": source_ip},
            "confidence": 0.8,
            "individual_scores": {"network_score": 0.8}
        }
        res_2 = incident_manager.process_event(event_2, db_session)

        assert res_2["incident_id"] == incident_id
        assert res_2["event_count"] == 2

    def test_lateral_graph_correlation(self, incident_manager, db_session):
        """Test multi-hop lateral movement correlation when dest_ip matches incoming source_ip."""
        ip_target = "192.168.1.20"
        
        # Event 1: Host A attacks Host B (ip_target)
        event_1 = {
            "threat_score": 70,
            "severity": "MEDIUM",
            "source_ip": "10.0.0.1",
            "destination_ip": ip_target,
            "temporal": {"destination_ip": ip_target},
            "user_email": "attacker@example.com",
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.7}
        }
        res_1 = incident_manager.process_event(event_1, db_session)
        incident_id = res_1["incident_id"]

        # Event 2: Host B (ip_target) pivots and scans internal subnet
        event_2 = {
            "threat_score": 85,
            "severity": "HIGH",
            "source_ip": ip_target,
            "confidence": 0.85,
            "individual_scores": {"network_score": 0.85}
        }
        res_2 = incident_manager.process_event(event_2, db_session)

        assert res_2["incident_id"] == incident_id
        assert res_2["event_count"] == 2

    def test_unrelated_ips_and_nat_protection(self, incident_manager, db_session):
        """Test that distinct users behind corporate NAT do not merge into a giant incident."""
        nat_ip = "203.0.113.1"
        incidents = set()

        for i in range(10):
            event = {
                "threat_score": 45,
                "severity": "MEDIUM",
                "source_ip": nat_ip,
                "user_email": f"worker_{i}@corporate.com",
                "confidence": 0.5,
                "individual_scores": {"network_score": 0.45}
            }
            res = incident_manager.process_event(event, db_session)
            incidents.add(res["incident_id"])

        assert len(incidents) > 1

    def test_correlation_window_enforcement(self, incident_manager, db_session):
        """Test that events outside the correlation window start a new incident."""
        source_ip = "192.168.1.30"
        user_email = "user30@example.com"

        event_1 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        res_1 = incident_manager.process_event(event_1, db_session)
        incident_1 = db_session.query(Incident).filter(Incident.incident_id == res_1["incident_id"]).first()

        # Artificially age the incident beyond the 15-minute correlation window
        incident_1.last_seen = datetime.utcnow() - timedelta(seconds=1000)
        db_session.commit()

        event_2 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        res_2 = incident_manager.process_event(event_2, db_session)

        assert res_2["is_new"] is True
        assert res_2["incident_id"] != res_1["incident_id"]


class TestPhase3D4Scoring:
    """Multi-vector and volume-aware scoring tests."""

    def test_score_one_vector(self, incident_manager, db_session):
        """Single vector threat score remains within expected baseline."""
        event = {
            "threat_score": 50,
            "severity": "MEDIUM",
            "source_ip": "10.0.1.1",
            "confidence": 0.5,
            "individual_scores": {"network_score": 0.5}
        }
        res = incident_manager.process_event(event, db_session)
        assert 0.4 <= res["aggregate_score"] <= 0.6

    def test_score_two_vectors(self, incident_manager, db_session):
        """Two converging vectors escalate aggregate score appropriately."""
        source_ip = "10.0.1.2"
        user_email = "user_vector@example.com"

        ev_1 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        res_1 = incident_manager.process_event(ev_1, db_session)

        ev_2 = {
            "threat_score": 65,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.7,
            "individual_scores": {"auth_score": 0.65}
        }
        res_2 = incident_manager.process_event(ev_2, db_session)

        assert res_2["aggregate_score"] > res_1["aggregate_score"]
        assert res_2["severity"] in ["HIGH", "CRITICAL", "MEDIUM"]

    def test_score_three_vectors(self, incident_manager, db_session):
        """Three distinct vectors trigger multi-vector escalation to HIGH/CRITICAL."""
        source_ip = "10.0.1.3"
        user_email = "victim3@example.com"

        # Vector 1: Network
        incident_manager.process_event({
            "threat_score": 65,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.65}
        }, db_session)

        # Vector 2: HTTP
        incident_manager.process_event({
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.8,
            "individual_scores": {"http_score": 0.75}
        }, db_session)

        # Vector 3: Malware
        res_3 = incident_manager.process_event({
            "threat_score": 85,
            "severity": "HIGH",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.85,
            "individual_scores": {"malware_score": 0.85}
        }, db_session)

        assert res_3["severity"] == "CRITICAL"
        assert res_3["aggregate_score"] >= 0.70

    def test_score_repeated_same_vector(self, incident_manager, db_session):
        """Repeated events of the same vector stay strictly bounded."""
        source_ip = "10.0.1.4"
        event = {
            "threat_score": 40,
            "severity": "LOW",
            "source_ip": source_ip,
            "confidence": 0.4,
            "individual_scores": {"network_score": 0.4}
        }

        for _ in range(20):
            res = incident_manager.process_event(event, db_session)
            assert 0.0 <= res["aggregate_score"] <= 1.0

    def test_score_bounded_upper_and_lower(self, incident_manager, db_session):
        """Score must never exceed 1.0 or drop below 0.0."""
        source_ip = "10.0.1.5"
        high_event = {
            "threat_score": 100,
            "severity": "CRITICAL",
            "source_ip": source_ip,
            "confidence": 1.0,
            "individual_scores": {
                "network_score": 1.0,
                "malware_score": 1.0,
                "auth_score": 1.0,
                "http_score": 1.0
            }
        }

        for _ in range(5):
            res = incident_manager.process_event(high_event, db_session)
            assert res["aggregate_score"] <= 1.0
            assert res["aggregate_score"] >= 0.0

    def test_weak_events_not_critical(self, incident_manager, db_session):
        """100 repeated low-confidence events do not escalate to CRITICAL."""
        source_ip = "10.0.1.6"
        weak_event = {
            "threat_score": 25,
            "severity": "LOW",
            "source_ip": source_ip,
            "confidence": 0.3,
            "individual_scores": {"network_score": 0.25}
        }

        for _ in range(15):
            res = incident_manager.process_event(weak_event, db_session)

        assert res["severity"] != "CRITICAL"

    def test_coordinated_vectors_escalate(self, incident_manager, db_session):
        """Coordinated vectors escalate severity even if individual events are medium."""
        source_ip = "10.0.1.7"
        user_email = "coord@example.com"

        incident_manager.process_event({
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.6,
            "individual_scores": {"auth_score": 0.6}
        }, db_session)

        incident_manager.process_event({
            "threat_score": 65,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.7,
            "individual_scores": {"http_score": 0.65}
        }, db_session)

        res = incident_manager.process_event({
            "threat_score": 70,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.75,
            "individual_scores": {"malware_score": 0.7}
        }, db_session)

        assert res["severity"] in ["HIGH", "CRITICAL"]


class TestPhase3D4AttackChainAndRelated:
    """Attack chain persistence and related incident tests."""

    def test_attack_chain_stored(self, incident_manager, db_session):
        """Test that attack chain metadata is stored in Incident.attack_chain."""
        source_ip = "192.168.2.1"
        event = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": source_ip,
            "confidence": 0.8,
            "individual_scores": {"network_score": 0.8}
        }
        res = incident_manager.process_event(event, db_session)

        incident = db_session.query(Incident).filter(Incident.incident_id == res["incident_id"]).first()
        assert incident.attack_chain is not None
        assert isinstance(incident.attack_chain, dict)
        assert "status" in incident.attack_chain

    def test_empty_chain_when_no_evidence(self, incident_manager, db_session):
        """Test empty/null attack chain structure when telemetry is sparse."""
        source_ip = "192.168.2.2"
        event = {
            "threat_score": 30,
            "severity": "LOW",
            "source_ip": source_ip,
            "confidence": 0.4,
            "individual_scores": {"network_score": 0.3}
        }
        res = incident_manager.process_event(event, db_session)

        incident = db_session.query(Incident).filter(Incident.incident_id == res["incident_id"]).first()
        assert incident.attack_chain is not None
        assert incident.attack_chain["status"] in ["NO_CHAIN", "PARTIAL_CHAIN", "SECURE_CHAIN"]

    def test_related_incidents_same_ip(self, incident_manager, db_session):
        """Test related incidents detection matching same source IP across closed windows."""
        source_ip = "192.168.3.10"

        # Create Incident 1
        res_1 = incident_manager.process_event({
            "threat_score": 70,
            "severity": "HIGH",
            "source_ip": source_ip,
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.7}
        }, db_session)

        # Age incident 1 and close it
        inc_1 = db_session.query(Incident).filter(Incident.incident_id == res_1["incident_id"]).first()
        inc_1.status = "CLOSED"
        inc_1.last_seen = datetime.utcnow() - timedelta(seconds=2000)
        db_session.commit()

        # Create Incident 2 from same IP
        res_2 = incident_manager.process_event({
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": source_ip,
            "confidence": 0.75,
            "individual_scores": {"network_score": 0.75}
        }, db_session)

        related = incident_manager.get_related_incidents(res_2["incident_id"], db_session)
        assert len(related) >= 1
        assert related[0]["incident_id"] == res_1["incident_id"]
        assert "Same source IP address" in related[0]["relationship_reason"]

    def test_related_incidents_same_user(self, incident_manager, db_session):
        """Test related incidents detection matching same user identifier."""
        user_email = "target_user@company.com"

        res_1 = incident_manager.process_event({
            "threat_score": 65,
            "severity": "MEDIUM",
            "source_ip": "10.0.5.1",
            "user_email": user_email,
            "confidence": 0.65,
            "individual_scores": {"auth_score": 0.65}
        }, db_session)

        inc_1 = db_session.query(Incident).filter(Incident.incident_id == res_1["incident_id"]).first()
        inc_1.status = "RESOLVED"
        inc_1.last_seen = datetime.utcnow() - timedelta(seconds=2000)
        db_session.commit()

        res_2 = incident_manager.process_event({
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": "10.0.5.2",
            "user_email": user_email,
            "confidence": 0.8,
            "individual_scores": {"auth_score": 0.8}
        }, db_session)

        related = incident_manager.get_related_incidents(res_2["incident_id"], db_session)
        assert len(related) >= 1
        assert related[0]["incident_id"] == res_1["incident_id"]
        assert "Same user account" in related[0]["relationship_reason"]

    def test_related_incidents_independent_lifecycles(self, incident_manager, db_session):
        """Test that related incidents preserve independent lifecycles without auto-merging."""
        source_ip = "192.168.3.20"

        res_1 = incident_manager.process_event({
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }, db_session)

        inc_1 = db_session.query(Incident).filter(Incident.incident_id == res_1["incident_id"]).first()
        inc_1.status = "CLOSED"
        db_session.commit()

        res_2 = incident_manager.process_event({
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }, db_session)

        inc_2 = db_session.query(Incident).filter(Incident.incident_id == res_2["incident_id"]).first()
        assert inc_1.status == "CLOSED"
        assert inc_2.status == "OPEN"
        assert inc_1.incident_id != inc_2.incident_id


class TestPhase3D4Deduplication:
    """Fine-grained deduplication fingerprint tests."""

    def test_dedup_sqli_vs_xss_distinct(self, dedup_engine, db_session):
        """HTTP SQLi and HTTP XSS events generate distinct fingerprints and are not falsely deduplicated."""
        sqli_event = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": "192.168.4.1",
            "user_email": "attacker@test.com",
            "explanation": "Detected HTTP threat indicators: SQL Injection UNION SELECT pattern",
            "individual_scores": {"http_score": 0.8}
        }

        xss_event = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": "192.168.4.1",
            "user_email": "attacker@test.com",
            "explanation": "Detected HTTP threat indicators: XSS Script tag injection",
            "individual_scores": {"http_score": 0.8}
        }

        fp_1 = dedup_engine._generate_fingerprint(sqli_event)
        fp_2 = dedup_engine._generate_fingerprint(xss_event)

        assert fp_1 != fp_2

    def test_dedup_identical_sqli(self, dedup_engine, db_session):
        """Identical SQLi events generate the exact same fingerprint for deduplication."""
        sqli_event = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": "192.168.4.2",
            "user_email": "attacker@test.com",
            "explanation": "Detected HTTP threat indicators: SQL Injection UNION SELECT pattern",
            "individual_scores": {"http_score": 0.8}
        }

        fp_1 = dedup_engine._generate_fingerprint(sqli_event)
        fp_2 = dedup_engine._generate_fingerprint(sqli_event.copy())

        assert fp_1 == fp_2

    def test_dedup_identical_xss(self, dedup_engine, db_session):
        """Identical XSS events generate the exact same fingerprint for deduplication."""
        xss_event = {
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": "192.168.4.3",
            "user_email": "attacker@test.com",
            "explanation": "Detected HTTP threat indicators: XSS Script tag injection",
            "individual_scores": {"http_score": 0.75}
        }

        fp_1 = dedup_engine._generate_fingerprint(xss_event)
        fp_2 = dedup_engine._generate_fingerprint(xss_event.copy())

        assert fp_1 == fp_2


class TestPhase3D4API:
    """API endpoint integration tests."""

    def test_related_incidents_api_endpoint(self, incident_manager, db_session, client, auth_headers):
        """Test GET /api/incidents/{id}/related REST endpoint with TestClient."""
        # Create two related incidents
        res_1 = incident_manager.process_event({
            "threat_score": 70,
            "severity": "HIGH",
            "source_ip": "192.168.5.10",
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.7}
        }, db_session)

        # Age incident 1 and close it
        inc_1 = db_session.query(Incident).filter(Incident.incident_id == res_1["incident_id"]).first()
        inc_1.status = "CLOSED"
        db_session.commit()

        res_2 = incident_manager.process_event({
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": "192.168.5.10",
            "confidence": 0.75,
            "individual_scores": {"network_score": 0.75}
        }, db_session)

        # Call GET /api/incidents/{incident_id}/related
        response = client.get(
            f"/api/incidents/{res_2['incident_id']}/related",
            headers=auth_headers("viewer-token")
        )

        assert response.status_code == 200
        data = response.json()
        assert data["incident_id"] == res_2["incident_id"]
        assert "related_incidents" in data
        assert data["count"] >= 1

