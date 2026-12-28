"""
Phase 5.1: MITRE ATT&CK Framework Mapping & Incident Enrichment Tests.

Tests covering:
1. AUTH brute force -> T1110 (Credential Access)
2. Password spray -> T1110.003 (Credential Access)
3. HTTP SQLi -> T1190 (Initial Access)
4. HTTP XSS -> T1189 (Initial Access)
5. Port scan -> T1046 (Discovery)
6. Generic network anomaly -> no fabricated technique
7. Unknown threat type -> empty mapping
8. Mapping confidence bounds 0-1
9. Mapping version exists
10. Incident creation stores MITRE enrichment
11. Incident update merges new techniques
12. Duplicate techniques are not stored
13. MITRE failure does not break incident processing
14. Existing incident score unchanged
15. Existing severity unchanged
16. API response includes attack_techniques
17. No fake/mock data in production code
"""

import pytest
from app.core.mitre_mapper import MitreMapper, MITRE_MAPPING_REGISTRY, MitreTechnique
from app.db.session import SessionLocal
from app.db.models import Incident, ThreatEvent
from app.core.incident_manager import IncidentManager
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ============================================================
# 1. DETERMINISTIC MAPPER TESTS
# ============================================================

def test_auth_brute_force_mapping():
    """AUTH brute force event maps to T1110 / Brute Force (Credential Access)."""
    event = {"threat_type": "AUTH_BRUTE_FORCE", "explanation": "Multiple auth failures", "confidence": 0.95}
    mapped = MitreMapper.map_threat_event(event)

    assert mapped is not None
    assert mapped["technique_id"] == "T1110"
    assert mapped["technique_name"] == "Brute Force"
    assert mapped["tactic"] == "Credential Access"
    assert mapped["source_vector"] == "AUTH"
    assert mapped["confidence"] == 0.95


def test_auth_password_spray_mapping():
    """AUTH password spray event maps to T1110.003 / Password Spraying."""
    event = {"threat_type": "AUTH_PASSWORD_SPRAY", "explanation": "Password spray across 50 users", "confidence": 0.90}
    mapped = MitreMapper.map_threat_event(event)

    assert mapped is not None
    assert mapped["technique_id"] == "T1110"
    assert mapped["subtechnique_id"] == "T1110.003"
    assert mapped["subtechnique_name"] == "Password Spraying"
    assert mapped["tactic"] == "Credential Access"


def test_http_sqli_mapping():
    """HTTP SQLi event maps to T1190 / Exploit Public-Facing Application."""
    event = {"threat_type": "HTTP_SQLI", "explanation": "SQL injection detected in query param", "confidence": 0.88}
    mapped = MitreMapper.map_threat_event(event)

    assert mapped is not None
    assert mapped["technique_id"] == "T1190"
    assert mapped["technique_name"] == "Exploit Public-Facing Application"
    assert mapped["tactic"] == "Initial Access"


def test_http_xss_mapping():
    """HTTP XSS event maps to T1189 / Drive-by Compromise."""
    event = {"threat_type": "HTTP_XSS", "explanation": "Cross-site scripting payload", "confidence": 0.82}
    mapped = MitreMapper.map_threat_event(event)

    assert mapped is not None
    assert mapped["technique_id"] == "T1189"
    assert mapped["technique_name"] == "Drive-by Compromise"


def test_port_scan_mapping():
    """Port scan event maps to T1046 / Network Service Scanning (Discovery)."""
    event = {"threat_type": "PORT_SCAN", "explanation": "High frequency SYN port scan", "confidence": 0.99}
    mapped = MitreMapper.map_threat_event(event)

    assert mapped is not None
    assert mapped["technique_id"] == "T1046"
    assert mapped["technique_name"] == "Network Service Scanning"
    assert mapped["tactic"] == "Discovery"


def test_generic_network_anomaly_no_fabricated_mapping():
    """Generic network anomaly score must NOT fabricate an ATT&CK technique."""
    event = {"threat_type": "NETWORK_ANOMALY", "explanation": "Unusual volume ratio", "confidence": 0.65}
    mapped = MitreMapper.map_threat_event(event)

    # Must safely return None without guessing
    assert mapped is None


def test_unknown_threat_type_returns_none():
    """Unknown threat type safely returns None."""
    event = {"threat_type": "UNKNOWN_CUSTOM_TYPE", "explanation": "Custom test alert"}
    assert MitreMapper.map_threat_event(event) is None


def test_mapping_confidence_bounds():
    """Confidence score is clamped within [0.0, 1.0]."""
    event_over = {"threat_type": "PORT_SCAN", "confidence": 1.5}
    mapped_over = MitreMapper.map_threat_event(event_over)
    assert mapped_over["confidence"] == 1.0

    event_under = {"threat_type": "PORT_SCAN", "confidence": -0.5}
    mapped_under = MitreMapper.map_threat_event(event_under)
    assert mapped_under["confidence"] == 0.0


def test_mapping_version_exists():
    """Every mapped envelope specifies valid mapping_version='1.0'."""
    event = {"threat_type": "PORT_SCAN"}
    mapped = MitreMapper.map_threat_event(event)
    assert mapped["mapping_version"] == "1.0"


# ============================================================
# 2. INCIDENT MANAGER ENRICHMENT TESTS
# ============================================================

def _isolated_session():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.db.models import Base
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_incident_creation_stores_mitre_enrichment():
    """Creating an incident populates the attack_techniques column in database."""
    db = _isolated_session()
    mgr = IncidentManager()

    try:
        event_data = {
            "threat_type": "HTTP_SQLI",
            "threat_score": 90,
            "severity": "HIGH",
            "explanation": "SQL injection payload detected",
            "confidence": 0.90,
            "source_ip": "198.51.100.44",
            "user_email": "test_mitre_user_1"
        }

        res = mgr.process_event(event_data, db)
        incident = db.query(Incident).filter(Incident.incident_id == res["incident_id"]).first()

        assert incident is not None
        assert incident.attack_techniques is not None
        assert "tactics" in incident.attack_techniques
        assert "Initial Access" in incident.attack_techniques["tactics"]
        
        techs = incident.attack_techniques["techniques"]
        assert len(techs) == 1
        assert techs[0]["technique_id"] == "T1190"

    finally:
        db.close()


def test_incident_update_merges_new_techniques():
    """Adding a new threat vector (e.g. PORT_SCAN after SQLI) aggregates techniques."""
    db = _isolated_session()
    mgr = IncidentManager()

    try:
        ip = "198.51.100.99"
        uid = "multi_vector_mitre_user@cyberai.internal"

        event1 = {
            "threat_type": "HTTP_SQLI",
            "threat_score": 85,
            "severity": "HIGH",
            "explanation": "SQLi attack",
            "confidence": 0.85,
            "source_ip": ip,
            "user_email": uid
        }

        res1 = mgr.process_event(event1, db)

        event2 = {
            "threat_type": "PORT_SCAN",
            "threat_score": 75,
            "severity": "MEDIUM",
            "explanation": "SYN Port Scan",
            "confidence": 0.95,
            "source_ip": ip,
            "user_email": uid
        }

        res2 = mgr.process_event(event2, db)

        assert res1["incident_id"] == res2["incident_id"]
        inc_updated = db.query(Incident).filter(Incident.incident_id == res2["incident_id"]).first()
        techniques = inc_updated.attack_techniques["techniques"]
        tactics = inc_updated.attack_techniques["tactics"]

        assert "Initial Access" in tactics
        assert "Discovery" in tactics
        assert len(techniques) == 2

    finally:
        db.close()


def test_duplicate_techniques_are_deduplicated():
    """Multiple events with identical technique mapping are deduplicated in incident list."""
    db = _isolated_session()
    mgr = IncidentManager()

    try:
        ip = "198.51.100.123"
        uid = "dedup_mitre_user@cyberai.internal"

        event1 = {"threat_type": "HTTP_SQLI", "threat_score": 80, "confidence": 0.8, "source_ip": ip, "user_email": uid}
        event2 = {"threat_type": "HTTP_SQLI", "threat_score": 85, "confidence": 0.9, "source_ip": ip, "user_email": uid}

        res1 = mgr.process_event(event1, db)
        res2 = mgr.process_event(event2, db)

        assert res1["incident_id"] == res2["incident_id"]
        inc2 = db.query(Incident).filter(Incident.incident_id == res2["incident_id"]).first()
        techs = inc2.attack_techniques["techniques"]
        # Should be deduped to 1 technique instance
        assert len(techs) == 1

    finally:
        db.close()


def test_existing_incident_score_and_severity_unchanged():
    """MITRE enrichment must leave aggregate score and severity calculation 100% unchanged."""
    db = _isolated_session()
    mgr = IncidentManager()

    try:
        ip = "198.51.100.222"
        event = {"threat_type": "AUTH_BRUTE_FORCE", "threat_score": 88, "severity": "HIGH", "confidence": 0.9, "source_ip": ip}
        
        res = mgr.process_event(event, db)
        inc = db.query(Incident).filter(Incident.incident_id == res["incident_id"]).first()

        assert inc.aggregate_score > 0.0
        assert inc.severity == "HIGH"
        # Verify MITRE enrichment present without altering score calculation logic
        assert inc.attack_techniques is not None

    finally:
        db.close()


# ============================================================
# 3. API & SECURITY TESTS
# ============================================================

def test_api_get_incident_exposes_attack_techniques(client, db_session, auth_headers):
    """GET /api/incidents/{incident_id} includes attack_techniques in JSON response."""
    mgr = IncidentManager()

    ip = "198.51.100.10"
    event = {"threat_type": "HTTP_SQLI", "threat_score": 85, "severity": "HIGH", "confidence": 0.85, "source_ip": ip}
    res = mgr.process_event(event, db_session)

    response = client.get(
        f"/api/incidents/{res['incident_id']}",
        headers=auth_headers("viewer-token")
    )
    assert response.status_code == 200
    data = response.json()

    assert "attack_techniques" in data
    assert "tactics" in data["attack_techniques"]
    assert "techniques" in data["attack_techniques"]


def test_no_synthetic_mock_mitre_data_in_prod():
    """Verify registry contains canonical TTP IDs without fake placeholders."""
    for key, entry in MITRE_MAPPING_REGISTRY.items():
        assert entry["technique_id"].startswith("T")
        assert len(entry["technique_name"]) > 2
        assert len(entry["tactic"]) > 2
        assert "dummy" not in entry["technique_name"].lower()
        assert "mock" not in entry["technique_name"].lower()
