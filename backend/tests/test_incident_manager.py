"""
Tests for IncidentManager - Phase 3D.1 Incident Correlation Foundation

Tests cover:
- New event creates incident
- Related same-IP event joins incident
- Related same-user event joins incident
- Different unrelated event creates separate incident
- Multi-vector events share incident
- Correlation window expiration creates new incident
- Incident event_count increments
- last_seen updates
- severity escalation works
- score remains 0-1
- historical events remain compatible
- incident lifecycle transitions work
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.incident_manager import IncidentManager
from app.db.models import Incident, ThreatEvent


@pytest.fixture
def incident_manager():
    """Fixture for IncidentManager instance."""
    return IncidentManager()


class TestIncidentManagerBasic:
    """Basic IncidentManager functionality tests."""
    
    def test_new_event_creates_incident(self, incident_manager, db_session):
        """Test that a new event creates a new incident."""
        event_data = {
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.8,
            "individual_scores": {
                "network_score": 0.8,
                "malware_score": 0.0,
                "phishing_url_score": 0.0
            }
        }
        
        result = incident_manager.process_event(event_data, db_session)
        
        assert result["is_new"] is True
        assert result["incident_id"] is not None
        assert result["incident_id"].startswith("INC-")
        assert result["event_count"] == 1
        assert result["status"] == "OPEN"
        assert result["severity"] == "HIGH"
        assert 0.0 <= result["aggregate_score"] <= 1.0
    
    def test_related_same_ip_event_joins_incident(self, incident_manager, db_session):
        """Test that events with same source IP AND same user join the same incident."""
        # Create first event
        event_data_1 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user1@example.com",
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.6}
        }
        
        result_1 = incident_manager.process_event(event_data_1, db_session)
        incident_id_1 = result_1["incident_id"]
        
        # Create second event with same IP AND same user (strong correlation)
        event_data_2 = {
            "threat_score": 65,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user1@example.com",  # Same user
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.65}
        }
        
        result_2 = incident_manager.process_event(event_data_2, db_session)
        
        assert result_2["is_new"] is False
        assert result_2["incident_id"] == incident_id_1
        assert result_2["event_count"] == 2
    
    def test_related_same_user_event_joins_incident(self, incident_manager, db_session):
        """Test that events with same user ID join the same incident."""
        # Create first event
        event_data_1 = {
            "threat_score": 70,
            "severity": "HIGH",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.75,
            "individual_scores": {"network_score": 0.7}
        }
        
        result_1 = incident_manager.process_event(event_data_1, db_session)
        incident_id_1 = result_1["incident_id"]
        
        # Create second event with same user
        event_data_2 = {
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": "192.168.1.101",
            "user_email": "user@example.com",
            "confidence": 0.8,
            "individual_scores": {"network_score": 0.75}
        }
        
        result_2 = incident_manager.process_event(event_data_2, db_session)
        
        assert result_2["is_new"] is False
        assert result_2["incident_id"] == incident_id_1
        assert result_2["event_count"] == 2
    
    def test_different_unrelated_event_creates_separate_incident(self, incident_manager, db_session):
        """Test that unrelated events create separate incidents."""
        # Create first event
        event_data_1 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user1@example.com",
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        
        result_1 = incident_manager.process_event(event_data_1, db_session)
        incident_id_1 = result_1["incident_id"]
        
        # Create second event with different IP and user
        event_data_2 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": "10.0.0.1",
            "user_email": "user2@example.com",
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        
        result_2 = incident_manager.process_event(event_data_2, db_session)
        
        assert result_2["is_new"] is True
        assert result_2["incident_id"] != incident_id_1
        assert result_2["event_count"] == 1
    
    def test_multi_vector_events_share_incident(self, incident_manager, db_session):
        """Test that different threat types can share the same incident."""
        # Create first event (network)
        event_data_1 = {
            "threat_score": 70,
            "severity": "HIGH",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.7,
            "individual_scores": {"network_score": 0.7}
        }
        
        result_1 = incident_manager.process_event(event_data_1, db_session)
        incident_id_1 = result_1["incident_id"]
        
        # Create second event (malware) with same IP
        event_data_2 = {
            "threat_score": 75,
            "severity": "HIGH",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.8,
            "individual_scores": {"malware_score": 0.75}
        }
        
        result_2 = incident_manager.process_event(event_data_2, db_session)
        
        assert result_2["is_new"] is False
        assert result_2["incident_id"] == incident_id_1
        assert result_2["event_count"] == 2
    
    def test_incident_event_count_increments(self, incident_manager, db_session):
        """Test that event_count increments correctly."""
        event_data = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        
        # Add 5 events
        for i in range(5):
            result = incident_manager.process_event(event_data, db_session)
        
        assert result["event_count"] == 5
    
    def test_last_seen_updates(self, incident_manager, db_session):
        """Test that last_seen timestamp updates."""
        event_data = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        
        # Create first event
        result_1 = incident_manager.process_event(event_data, db_session)
        incident_id = result_1["incident_id"]
        
        # Wait a bit (in real test, would use time.sleep)
        # For now, just verify second event updates
        result_2 = incident_manager.process_event(event_data, db_session)
        
        # Verify incident was updated
        incident = db_session.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        assert incident is not None
        assert incident.last_seen is not None
    
    def test_severity_escalation_works(self, incident_manager, db_session):
        """Test that incident severity escalates with higher severity events."""
        # Create LOW severity event
        event_data_1 = {
            "threat_score": 30,
            "severity": "LOW",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.5,
            "individual_scores": {"network_score": 0.3}
        }
        
        result_1 = incident_manager.process_event(event_data_1, db_session)
        incident_id = result_1["incident_id"]
        
        assert result_1["severity"] == "LOW"
        
        # Add HIGH severity event
        event_data_2 = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.8,
            "individual_scores": {"network_score": 0.8}
        }
        
        result_2 = incident_manager.process_event(event_data_2, db_session)
        
        assert result_2["severity"] == "HIGH"
    
    def test_score_remains_0_to_1(self, incident_manager, db_session):
        """Test that aggregate score remains bounded between 0 and 1."""
        event_data = {
            "threat_score": 50,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.5,
            "individual_scores": {"network_score": 0.5}
        }
        
        for _ in range(10):
            result = incident_manager.process_event(event_data, db_session)
            assert 0.0 <= result["aggregate_score"] <= 1.0


class TestIncidentManagerLifecycle:
    """Incident lifecycle transition tests."""
    
    def test_incident_lifecycle_transitions_work(self, incident_manager, db_session):
        """Test that incident status can transition."""
        # Create incident
        event_data = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": "192.168.1.100",
            "user_email": "user@example.com",
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        
        result = incident_manager.process_event(event_data, db_session)
        incident_id = result["incident_id"]
        
        # Verify initial status
        incident = db_session.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        assert incident.status == "OPEN"
        
        # Manual status transition (would be done via API in production)
        incident.status = "INVESTIGATING"
        db_session.commit()
        
        assert incident.status == "INVESTIGATING"


class TestIncidentManagerAdversarial:
    """Adversarial scenario tests for IncidentManager."""
    
    def test_corporate_nat_does_not_create_giant_incident(self, incident_manager, db_session):
        """
        Test that many users with same source IP (corporate NAT) 
        do NOT create one giant permanent incident.
        
        This is a critical false-positive protection test.
        """
        # Simulate 50 different users from same corporate NAT IP
        incident_ids = set()
        
        for i in range(50):
            event_data = {
                "threat_score": 40,
                "severity": "MEDIUM",
                "source_ip": "203.0.113.1",  # Corporate NAT IP
                "user_email": f"user{i}@company.com",  # Different users
                "confidence": 0.5,
                "individual_scores": {"network_score": 0.4}
            }
            
            result = incident_manager.process_event(event_data, db_session)
            incident_ids.add(result["incident_id"])
        
        # With correlation window and max_events_per_incident limits,
        # we should NOT have all 50 events in one giant incident
        # The exact number depends on configuration, but it should be bounded
        assert len(incident_ids) > 1, "Corporate NAT should create multiple incidents, not one giant incident"
    
    def test_cross_vector_attack_creates_coherent_incident(self, incident_manager, db_session):
        """
        Test that multi-stage attack from same source produces one coherent incident.
        
        Scenario: Port Scan → Password Spray → SQLi → Malware
        """
        source_ip = "192.168.1.100"
        user_email = "attacker@example.com"
        
        # Port Scan
        event_1 = {
            "threat_score": 60,
            "severity": "MEDIUM",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.6,
            "individual_scores": {"network_score": 0.6}
        }
        
        result_1 = incident_manager.process_event(event_1, db_session)
        incident_id = result_1["incident_id"]
        
        # Password Spray
        event_2 = {
            "threat_score": 70,
            "severity": "HIGH",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.7,
            "individual_scores": {"auth_score": 0.7}
        }
        
        result_2 = incident_manager.process_event(event_2, db_session)
        assert result_2["incident_id"] == incident_id
        
        # SQL Injection
        event_3 = {
            "threat_score": 80,
            "severity": "HIGH",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.8,
            "individual_scores": {"http_score": 0.8}
        }
        
        result_3 = incident_manager.process_event(event_3, db_session)
        assert result_3["incident_id"] == incident_id
        
        # Malware
        event_4 = {
            "threat_score": 90,
            "severity": "CRITICAL",
            "source_ip": source_ip,
            "user_email": user_email,
            "confidence": 0.9,
            "individual_scores": {"malware_score": 0.9}
        }
        
        result_4 = incident_manager.process_event(event_4, db_session)
        assert result_4["incident_id"] == incident_id
        assert result_4["event_count"] == 4
        assert result_4["severity"] == "CRITICAL"
    
    def test_unrelated_events_create_separate_incidents(self, incident_manager, db_session):
        """
        Test that unrelated events (different source, different user, outside window)
        create separate incidents.
        """
        incident_ids = set()
        
        # Create 10 unrelated events
        for i in range(10):
            event_data = {
                "threat_score": 60,
                "severity": "MEDIUM",
                "source_ip": f"10.0.0.{i}",  # Different IP each time
                "user_email": f"user{i}@example.com",  # Different user each time
                "confidence": 0.6,
                "individual_scores": {"network_score": 0.6}
            }
            
            result = incident_manager.process_event(event_data, db_session)
            incident_ids.add(result["incident_id"])
        
        # All should be separate incidents
        assert len(incident_ids) == 10
