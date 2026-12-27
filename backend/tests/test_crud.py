"""
Tests for database CRUD operations.
"""
import pytest
from datetime import datetime, timedelta
from app.db.crud import (
    save_threat_event,
    get_threat_history,
    get_user_preferences,
    create_user_preferences,
    update_user_preferences,
    create_audit_log,
    get_audit_logs,
    create_user_session,
    get_user_session,
    update_session_activity,
    deactivate_session,
    cleanup_expired_sessions
)


def test_save_and_get_threat_event(db_session, sample_threat_event_data):
    """Test saving and retrieving threat events."""
    # Save event
    event = save_threat_event(db_session, sample_threat_event_data)
    assert event.id is not None
    assert event.threat_score == 85
    assert event.severity == "HIGH"
    
    # Get history
    history = get_threat_history(db_session, limit=10)
    assert len(history) >= 1
    assert history[0].threat_score == 85


def test_user_preferences_crud(db_session, sample_user_preferences_data):
    """Test user preferences CRUD operations."""
    user_id = sample_user_preferences_data["user_id"]
    
    # Create preferences
    prefs = create_user_preferences(db_session, user_id, sample_user_preferences_data)
    assert prefs.user_id == user_id
    assert prefs.display_name == "Test User"
    assert prefs.email_alerts is True
    
    # Get preferences
    retrieved = get_user_preferences(db_session, user_id)
    assert retrieved is not None
    assert retrieved.display_name == "Test User"
    
    # Update preferences
    update_data = {"display_name": "Updated Name", "email_alerts": False}
    updated = update_user_preferences(db_session, user_id, update_data)
    assert updated.display_name == "Updated Name"
    assert updated.email_alerts is False


def test_audit_log_operations(db_session):
    """Test audit log operations."""
    log_data = {
        "user_id": "test_user_123",
        "user_email": "test@example.com",
        "action": "login",
        "resource": "/api/settings/profile",
        "ip_address": "192.168.1.100",
        "user_agent": "test-agent",
        "success": True,
        "metadata": {"test": "data"}
    }
    
    # Create log
    log = create_audit_log(db_session, log_data)
    assert log.id is not None
    assert log.action == "login"
    assert log.success is True
    
    # Get logs
    logs = get_audit_logs(db_session, user_id="test_user_123")
    assert len(logs) >= 1
    assert logs[0].action == "login"


def test_session_operations(db_session):
    """Test session management operations."""
    session_data = {
        "session_id": "test_session_123",
        "user_id": "test_user_123",
        "ip_address": "192.168.1.100",
        "user_agent": "test-agent",
        "expires_at": datetime.utcnow() + timedelta(hours=1),
        "is_active": True
    }
    
    # Create session
    session = create_user_session(db_session, session_data)
    assert session.session_id == "test_session_123"
    assert session.is_active is True
    
    # Get session
    retrieved = get_user_session(db_session, "test_session_123")
    assert retrieved is not None
    assert retrieved.user_id == "test_user_123"
    
    # Update activity
    import time
    time.sleep(0.002)
    update_session_activity(db_session, "test_session_123")
    updated = get_user_session(db_session, "test_session_123")
    assert updated.last_activity >= session.last_activity
    
    # Deactivate session
    deactivate_session(db_session, "test_session_123")
    deactivated = get_user_session(db_session, "test_session_123")
    assert deactivated.is_active is False


def test_cleanup_expired_sessions(db_session):
    """Test cleanup of expired sessions."""
    # Create expired session
    expired_data = {
        "session_id": "expired_session",
        "user_id": "test_user_123",
        "expires_at": datetime.utcnow() - timedelta(hours=1),
        "is_active": True
    }
    create_user_session(db_session, expired_data)
    
    # Create active session
    active_data = {
        "session_id": "active_session",
        "user_id": "test_user_123",
        "expires_at": datetime.utcnow() + timedelta(hours=1),
        "is_active": True
    }
    create_user_session(db_session, active_data)
    
    # Cleanup expired
    cleanup_expired_sessions(db_session)
    
    # Check expired is deactivated
    expired = get_user_session(db_session, "expired_session")
    assert expired.is_active is False
    
    # Check active is still active
    active = get_user_session(db_session, "active_session")
    assert active.is_active is True
