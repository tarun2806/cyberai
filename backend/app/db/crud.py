from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional, Dict, Any, List
from datetime import datetime
from .models import ThreatEvent, UserPreference, AuditLog, UserSession, AttackChain, Incident
from .transaction import atomic_transaction

# --- Threat Events ---

def save_threat_event(db: Session, event_data: Dict[str, Any]) -> ThreatEvent:
    """Save a threat event to the database with forensic SHA-256 chaining."""
    from ..core.evidence_chain import EvidenceChain
    
    # Map inference result keys to database model columns
    mapped_data = {
        "threat_score": event_data.get("threat_score"),
        "severity": event_data.get("severity"),
        "action": event_data.get("action"),
        "explanation": str(event_data.get("explanation", "")),
        "source_ip": event_data.get("source_ip"),
        "destination_ip": event_data.get("destination_ip") or (event_data.get("temporal") or {}).get("destination_ip") or (event_data.get("raw_features", {}).get("network_features") or {}).get("destination_ip"),
        "confidence": event_data.get("confidence"),
        "explanation_type": event_data.get("explanation_type"),
        "request_id": event_data.get("request_id"),
        "initiated_by_user": event_data.get("user_email"),
        "initiated_by_role": event_data.get("user_role"),
        "endpoint_used": event_data.get("endpoint"),
        "individual_scores": event_data.get("individual_scores"),
        "temporal_data": event_data.get("temporal"),
        "agent_decision": event_data.get("agent_decision"),
        "response_action": event_data.get("response_action"),
        "raw_features": event_data.get("raw_features"),
        "model_versions_used": event_data.get("model_versions_used"),
        "ai_confidence": event_data.get("ai_confidence"),
        "confidence_basis": event_data.get("confidence_basis"),
        # Phase 3D.2: Add fingerprint and incident_id
        "fingerprint": event_data.get("fingerprint"),
        "incident_id": event_data.get("incident_id")
    }
    
    # Optional fields or cleaning
    if event_data.get("timestamp"):
        try:
            mapped_data["timestamp"] = datetime.fromisoformat(event_data["timestamp"])
        except (TypeError, ValueError):
            mapped_data["timestamp"] = datetime.utcnow()
    else:
        mapped_data["timestamp"] = datetime.utcnow()
    
    # Phase 4A: Atomic transaction for threat event + hash chaining
    with atomic_transaction(db):
        # Forensic Hash Chaining
        last_event = db.query(ThreatEvent).order_by(desc(ThreatEvent.id)).first()
        prev_hash = last_event.event_hash if last_event else "GENESIS"
        
        mapped_data["previous_hash"] = prev_hash
        mapped_data["event_hash"] = EvidenceChain.calculate_event_hash(mapped_data, prev_hash)

        event = ThreatEvent(**mapped_data)
        db.add(event)
    
    db.refresh(event)
    return event

def get_threat_history(db: Session, limit: int = 50, tenant_id: Optional[str] = None) -> List[ThreatEvent]:
    """Retrieve recent threat events, scoped to tenant_id when provided."""
    query = db.query(ThreatEvent)
    if tenant_id is not None:
        query = query.filter(ThreatEvent.tenant_id == tenant_id)
    return query.order_by(desc(ThreatEvent.timestamp)).limit(limit).all()

def update_threat_event_incident(db: Session, request_id: str, incident_id: Optional[str], fingerprint: Optional[str]) -> Optional[ThreatEvent]:
    """
    Update a threat event with incident_id and fingerprint.
    Phase 3D.2: Backward compatibility - updates saved events with incident correlation data.
    """
    event = db.query(ThreatEvent).filter(ThreatEvent.request_id == request_id).first()
    if event:
        if incident_id is not None:
            event.incident_id = incident_id
        if fingerprint is not None:
            event.fingerprint = fingerprint
        db.commit()
        db.refresh(event)
        return event
    return None

# --- Attack Chains ---

def save_attack_chain(db: Session, chain_data: Dict[str, Any]) -> AttackChain:
    """Persists and seals a reconstructed attack chain."""
    from ..core.evidence_chain import EvidenceChain
    
    seal = EvidenceChain.calculate_chain_seal(chain_data)
    
    chain = AttackChain(
        source_ip=chain_data.get("source_ip"),
        user_id=chain_data.get("user_id"),
        narrative=chain_data.get("narrative"),
        chain_data=chain_data.get("chain"),
        confidence=chain_data.get("confidence"),
        status="FINALIZED",
        chain_hash=seal
    )
    
    # Phase 4A: Atomic transaction
    with atomic_transaction(db):
        db.add(chain)
    
    db.refresh(chain)
    return chain

def get_attack_chains(db: Session, source_ip: Optional[str] = None, limit: int = 20) -> List[AttackChain]:
    """Retrieves finalized attack chains."""
    query = db.query(AttackChain)
    if source_ip:
        query = query.filter(AttackChain.source_ip == source_ip)
    return query.order_by(desc(AttackChain.timestamp)).limit(limit).all()

# --- User Preferences ---

def get_user_preferences(db: Session, user_id: str) -> Optional[UserPreference]:
    """Get user preferences by user ID."""
    return db.query(UserPreference).filter(UserPreference.user_id == user_id).first()

def create_user_preferences(db: Session, user_id: str, preferences_data: Dict[str, Any]) -> UserPreference:
    """Create user preferences."""
    filtered_data = {k: v for k, v in preferences_data.items() if k != "user_id"}
    preferences = UserPreference(user_id=user_id, **filtered_data)
    db.add(preferences)
    db.commit()
    db.refresh(preferences)
    return preferences

def update_user_preferences(db: Session, user_id: str, preferences_data: Dict[str, Any]) -> UserPreference:
    """Update user preferences."""
    preferences = get_user_preferences(db, user_id)
    if not preferences:
        # Create if doesn't exist
        return create_user_preferences(db, user_id, preferences_data)
    
    for key, value in preferences_data.items():
        if hasattr(preferences, key) and key != "user_id":
            setattr(preferences, key, value)
    
    preferences.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(preferences)
    return preferences

# --- Audit Logs ---

def create_audit_log(db: Session, log_data: Dict[str, Any], commit: bool = True) -> AuditLog:
    """
    Create an audit log entry with SHA-256 hash-chaining.
    Protects forensic integrity by linking each record to the previous one.
    """
    import hashlib
    import json
    from contextlib import nullcontext
    
    # Phase 4A/9: Atomic transaction when caller does not own the commit boundary
    ctx = atomic_transaction(db) if commit else nullcontext()
    with ctx:
        # 1. Retrieve the latest entry to get its hash
        last_entry = db.query(AuditLog).order_by(desc(AuditLog.id)).first()
        previous_hash = last_entry.entry_hash if last_entry else "GENESIS"
        
        # 2. Set explicit timestamp if not provided to ensure it's hashed correctly
        now = datetime.utcnow()
        log_data["timestamp"] = log_data.get("timestamp", now)
        
        # 3. Prepare data for hashing (Canonical JSON: sorted keys, no whitespace)
        # This must match verification logic bit-for-bit.
        content_to_hash = {
            "user_id": log_data.get("user_id"),
            "user_email": log_data.get("user_email"),
            "action": log_data.get("action"),
            "resource": log_data.get("resource"),
            "ip_address": log_data.get("ip_address"),
            "success": bool(log_data.get("success", False)), # Force boolean consistency
            "timestamp": log_data["timestamp"].isoformat(timespec='milliseconds') if isinstance(log_data["timestamp"], datetime) else log_data["timestamp"],
            "metadata": log_data.get("metadata", {})
        }
        # canonical_json is a strictly deterministic bit-representation
        canonical_json = json.dumps(content_to_hash, sort_keys=True, separators=(',', ':'))
        
        # 4. Calculate current entry hash (SHA-256 Chain)
        # Format: H(previous_hash + current_payload)
        hash_input = f"{previous_hash}{canonical_json}"
        entry_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()
        
        # 5. Save with chaining metadata
        log_data["previous_hash"] = previous_hash
        log_data["entry_hash"] = entry_hash
        
        log = AuditLog(**log_data)
        db.add(log)
        if not commit:
            db.flush()
    
    if commit:
        db.refresh(log)
    return log

def get_audit_logs(db: Session, user_id: Optional[str] = None, limit: int = 100) -> List[AuditLog]:
    """Retrieve audit logs, optionally filtered by user."""
    query = db.query(AuditLog)
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    return query.order_by(desc(AuditLog.timestamp)).limit(limit).all()

# --- Sessions ---

def create_user_session(db: Session, session_data: Dict[str, Any]) -> UserSession:
    """Create a new session."""
    user_session = UserSession(**session_data)
    db.add(user_session)
    db.commit()
    db.refresh(user_session)
    return user_session

def get_user_session(db: Session, session_id: str) -> Optional[UserSession]:
    """Get session by session ID."""
    return db.query(UserSession).filter(UserSession.session_id == session_id).first()

def update_session_activity(db: Session, session_id: str):
    """Update session last activity timestamp."""
    user_session = get_user_session(db, session_id)
    if user_session:
        user_session.last_activity = datetime.utcnow()
        db.commit()
        db.refresh(user_session)

def deactivate_session(db: Session, session_id: str):
    """Deactivate a session."""
    user_session = get_user_session(db, session_id)
    if user_session:
        user_session.is_active = False
        db.commit()

def cleanup_expired_sessions(db: Session):
    """Remove expired sessions."""
    now = datetime.utcnow()
    db.query(UserSession).filter(UserSession.expires_at < now).update({"is_active": False})
    db.commit()

# --- System Stats ---

def get_system_stats(db: Session, tenant_id: Optional[str] = None) -> Dict[str, Any]:
    """Calculate real-time status metrics for the dashboard (tenant-scoped when provided)."""
    from sqlalchemy import func
    from datetime import timedelta

    def _base():
        q = db.query(ThreatEvent)
        return q.filter(ThreatEvent.tenant_id == tenant_id) if tenant_id is not None else q

    total_threats = _base().count()
    quarantined = _base().filter(ThreatEvent.action.in_(['BLOCK_SOURCE_IP', 'QUARANTINE_HOST'])).count()

    # Today's stats
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    scans_today = _base().filter(ThreatEvent.timestamp >= today_start).count()

    # Unique users (based on initiated_by_user)
    user_q = db.query(func.count(func.distinct(ThreatEvent.initiated_by_user)))
    if tenant_id is not None:
        user_q = user_q.filter(ThreatEvent.tenant_id == tenant_id)
    users_count = user_q.scalar() or 0

    # Pie Data
    phishing_count = _base().filter(ThreatEvent.explanation.ilike('%phish%')).count()
    malware_count = _base().filter(ThreatEvent.explanation.ilike('%malware%')).count()
    network_count = _base().filter(
        ~ThreatEvent.explanation.ilike('%phish%'),
        ~ThreatEvent.explanation.ilike('%malware%')
    ).count()

    total_classified = phishing_count + malware_count + network_count
    if total_classified == 0:
        pie_data = []
    else:
        pie_data = [
            {"name": "Phishing", "value": round(phishing_count / total_classified * 100), "color": "#06b6d4"},
            {"name": "Malware", "value": round(malware_count / total_classified * 100), "color": "#6366f1"},
            {"name": "Network", "value": round(network_count / total_classified * 100), "color": "#8b5cf6"}
        ]

    # Trend Data (Last 7 Days)
    trend_data = []
    for i in range(6, -1, -1):
        day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        day_threats = _base().filter(
            ThreatEvent.timestamp >= day_start,
            ThreatEvent.timestamp < day_end
        ).count()

        day_blocked = _base().filter(
            ThreatEvent.timestamp >= day_start,
            ThreatEvent.timestamp < day_end,
            ThreatEvent.action.in_(['BLOCK_SOURCE_IP', 'QUARANTINE_HOST'])
        ).count()
        
        trend_data.append({
            "date": day_start.strftime("%a"),
            "threats": day_threats,
            "blocked": day_blocked
        })

    return {
        "threats_count": total_threats,
        "quarantined_count": quarantined,
        "scans_today": max(scans_today, 1), # Ensure non-zero for UI if possible
        "users_protected": max(users_count, 1),
        "pie_data": pie_data,
        "trend_data": trend_data
    }
