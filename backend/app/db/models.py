from sqlalchemy import Column, Integer, String, DateTime, Text, Float, JSON, Boolean, ForeignKey, Index, UniqueConstraint
from datetime import datetime, timezone
from .session import Base


class Tenant(Base):
    """Customer workspace: either a personal workspace or a multi-user organization."""
    __tablename__ = "tenants"

    id = Column(String, primary_key=True, index=True)  # UUID string
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    tenant_type = Column(String, nullable=False, default="personal")  # personal | organization
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)


class UserTenantMembership(Base):
    """Explicit membership linking a user to a tenant with a tenant-scoped role."""
    __tablename__ = "user_tenant_memberships"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False, index=True)
    role = Column(String, nullable=False, default="viewer")  # owner | admin | analyst | viewer
    status = Column(String, nullable=False, default="active", index=True)  # active | inactive | revoked
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)

    __table_args__ = (
        UniqueConstraint("user_id", "tenant_id", name="uq_user_tenant_membership"),
        Index("ix_membership_user_status", "user_id", "status"),
    )


class ThreatEvent(Base):
    __tablename__ = "threat_events"

    id = Column(Integer, primary_key=True, index=True)
    # Phase 4.3: nullable until legacy records have verified owner; NO fake default tenant.
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    threat_score = Column(Integer, index=True)
    severity = Column(String, index=True)
    action = Column(String)
    explanation = Column(Text)
    
    # Core Threat Context
    source_ip = Column(String, index=True)
    destination_ip = Column(String)
    threat_type = Column(String)
    confidence = Column(Float)
    temporal_risk = Column(String)
    
    # Audit & Tracing
    initiated_by_user = Column(String, index=True)
    initiated_by_role = Column(String, index=True)
    explanation_type = Column(String)  # FAST / SHAP
    model_versions_used = Column(JSON)
    endpoint_used = Column(String)
    request_id = Column(String, index=True)
    
    # Incident Correlation - Phase 3D.1
    incident_id = Column(String, index=True, nullable=True)  # Links to Incident.incident_id
    
    # Phase 3D.2: Deduplication fingerprint for exact duplicate detection
    fingerprint = Column(String, index=True, nullable=True)  # SHA-256 hash of identifying fields
    
    # Complex Intelligence Data
    individual_scores = Column(JSON)
    temporal_data = Column(JSON)
    agent_decision = Column(JSON)
    response_action = Column(JSON)
    raw_features = Column(JSON)
    
    # Forensic Integrity Fields
    previous_hash = Column(String, index=True)
    event_hash = Column(String, index=True)
    
    # Human-in-the-Loop Accountability
    decision_source = Column(String, default="AI") # AI, HUMAN, HYBRID
    decision_owner_id = Column(String) # User ID if Human/Hybrid
    decision_timestamp = Column(DateTime)
    attestation_signature = Column(String) # Cryptographic proof of human decision
    attestation_payload = Column(JSON) # Exact payload covered by attestation_signature (for independent verification)
    policy_snapshot = Column(JSON) # Copy of policy active at time of decision
    
    # Confidence & Governance
    ai_confidence = Column(Float) # 0.0 - 1.0
    human_confidence = Column(Float, nullable=True) # 0.0 - 1.0 (if human reviewed)
    confidence_basis = Column(JSON) # Metadata explaining the confidence (e.g., SHAP, temporal)

class DecisionOutcome(Base):
    """
    Hindsight memory: Stores final outcomes for accuracy tracking.
    Completely decoupled from the immutable ThreatEvent table.
    """
    __tablename__ = "decision_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("threat_events.id"), index=True) # Link to ThreatEvent
    
    outcome = Column(String) # CONFIRMED_THREAT, FALSE_POSITIVE, INCONCLUSIVE
    notes = Column(Text)
    
    # Timing Metrics
    resolved_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    time_to_resolution = Column(Integer) # Seconds from detection to resolution
    
    user_id = Column(String) # Analyst who resolved it

class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True)
    display_name = Column(String)
    phone = Column(String)
    organization = Column(String)
    email_alerts = Column(Boolean, default=True)
    push_notifications = Column(Boolean, default=False)
    threat_alerts = Column(Boolean, default=True)
    weekly_report = Column(Boolean, default=True)
    two_factor_enabled = Column(Boolean, default=False)
    session_timeout = Column(Integer, default=3600)
    login_alerts = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    user_email = Column(String)
    # Trusted server-side tenant scope (NULL = legacy/unscoped record).
    # Mirrors the tenant_id also embedded in metadata JSON for backward compat.
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), index=True, nullable=True)
    action = Column(String, index=True)
    resource = Column(String)
    ip_address = Column(String)
    user_agent = Column(String)
    success = Column(Boolean)
    metadata_ = Column("metadata", JSON) # Renamed to avoid reserved keyword conflict
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    
    # Forensic Integrity Fields
    previous_hash = Column(String, index=True)
    entry_hash = Column(String, index=True)
    
    # Allow passing 'metadata' in constructor to map to 'metadata_'
    def __init__(self, **kwargs):
        if 'metadata' in kwargs:
            kwargs['metadata_'] = kwargs.pop('metadata')
        super().__init__(**kwargs)

class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    user_id = Column(String, index=True)
    ip_address = Column(String)
    user_agent = Column(String)
    last_activity = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    expires_at = Column(DateTime)
    is_active = Column(Boolean, default=True)

class AttackChain(Base):
    __tablename__ = "attack_chains"

    id = Column(Integer, primary_key=True, index=True)
    source_ip = Column(String, index=True)
    user_id = Column(String, index=True)
    narrative = Column(Text)
    chain_data = Column(JSON) # List of event stages
    confidence = Column(Float)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    status = Column(String) # FINALIZED, PARTIAL
    
    # Forensic Seal
    chain_hash = Column(String, index=True)

class Incident(Base):
    """
    Incident Model - Phase 3D.1 Incident Correlation Foundation
    
    Represents a security incident that may contain multiple related ThreatEvents.
    This is the analyst-investigatable unit, not individual alerts.
    """
    __tablename__ = "incidents"

    # Primary identifiers
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String, unique=True, index=True)  # Human-readable incident ID
    # Phase 4.3: nullable until legacy records have verified owner; NO fake default tenant.
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    first_seen = Column(DateTime, index=True)  # First event timestamp
    last_seen = Column(DateTime, index=True)   # Last event timestamp
    
    # Lifecycle
    status = Column(String, index=True, default="OPEN")  # OPEN, INVESTIGATING, CONTAINED, RESOLVED, CLOSED
    
    # Severity and scoring
    severity = Column(String, index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    aggregate_score = Column(Float, index=True)  # 0.0-1.0 aggregate threat score
    confidence = Column(Float)  # 0.0-1.0 overall confidence
    
    # Entity context
    source_ip = Column(String, index=True)
    user_id = Column(String, index=True)
    
    # Phase 3D.2: Assignment
    assigned_to = Column(String, index=True, nullable=True)  # Email of assigned analyst
    
    # Incident classification
    primary_threat_type = Column(String)  # e.g., MALWARE, PHISHING, NETWORK, MULTI_VECTOR
    event_count = Column(Integer, default=1, index=True)  # Number of events in this incident
    
    # Correlation evidence
    correlation_reason = Column(Text)  # Why these events were grouped
    summary = Column(Text)  # Incident summary for analysts
    
    # Evidence integrity
    evidence_hash = Column(String, index=True)  # Hash of incident evidence for integrity
    
    # Phase 3D.4: Reconstructed Attack Chain metadata
    attack_chain = Column(JSON, nullable=True)  # Structural kill-chain metadata
    
    # Phase 5.1: MITRE ATT&CK Intelligence Enrichment
    attack_techniques = Column(JSON, nullable=True)  # Structure: {"tactics": [...], "techniques": [...]}
    
    # Composite indexes for efficient correlation lookups
    __table_args__ = (
        Index('ix_incident_source_last_seen', 'source_ip', 'last_seen'),
        Index('ix_incident_user_last_seen', 'user_id', 'last_seen'),
        Index('ix_incident_status_last_seen', 'status', 'last_seen'),
        Index('ix_incident_assigned_last_seen', 'assigned_to', 'last_seen'),
    )

class IncidentNote(Base):
    """
    IncidentNote Model - Phase 3D.2 Incident Management
    
    Stores analyst notes for incidents.
    Append-only to preserve audit trail.
    """
    __tablename__ = "incident_notes"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=True, index=True)
    incident_id = Column(String, index=True)  # Links to Incident.incident_id
    author = Column(String, index=True)  # Email of note author
    content = Column(Text)  # Note content
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    
    # Index for efficient note retrieval
    __table_args__ = (
        Index('ix_incident_notes_incident_created', 'incident_id', 'created_at'),
    )


class SOARAction(Base):
    """
    SOARAction Model - Phase 5.3 Security Orchestration, Automation & Response
    
    Stores analyst-authorized containment action execution records, dry-runs,
    confirmation status, results, and idempotency keys.
    """
    __tablename__ = "soar_actions"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=True, index=True)
    action_id = Column(String, unique=True, index=True)  # SOAR-XXXXXX
    incident_id = Column(String, index=True)
    playbook_id = Column(String, index=True)
    action_type = Column(String, index=True)
    target_type = Column(String)
    target_reference = Column(String)
    requested_by = Column(String, index=True)
    requested_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)
    status = Column(String, index=True)  # REQUESTED, CONFIRMED, RUNNING, SUCCEEDED, FAILED, CANCELLED, DRY_RUN, SIMULATED, NOT_CONNECTED
    dry_run = Column(Boolean, default=False)
    requires_confirmation = Column(Boolean, default=True)
    confirmation_token = Column(String, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    result = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    idempotency_key = Column(String, unique=True, index=True, nullable=True)

    __table_args__ = (
        Index('ix_soar_incident_requested', 'incident_id', 'requested_at'),
        Index('ix_soar_playbook_status', 'playbook_id', 'status'),
    )


class CanonicalEvidenceRecord(Base):
    """
    Phase 7.2 — Persisted Canonical Evidence Envelope.

    Stores validated, tenant-scoped detection evidence with full model provenance
    and idempotent UUID primary keys. Never silently overwritten.
    """
    __tablename__ = "canonical_evidence"

    id = Column(String, primary_key=True, index=True)  # CanonicalEvidence.evidence_id (UUID str)
    schema_version = Column(String, nullable=False, default="1.0")
    tenant_id = Column(String, ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False, index=True)
    incident_id = Column(String, nullable=True, index=True)

    source_module = Column(String, nullable=False, index=True)  # phishing|malware|network|auth|http|...
    source_type = Column(String, nullable=False, default="model_prediction")
    analysis_status = Column(String, nullable=False, index=True)

    entity_type = Column(String, nullable=True)
    entity_reference = Column(String, nullable=True, index=True)

    verdict = Column(String, nullable=True)
    severity = Column(String, nullable=True, index=True)
    confidence = Column(Float, nullable=True)
    risk_score = Column(Float, nullable=True)

    model_name = Column(String, nullable=True)
    model_version = Column(String, nullable=True)
    feature_contract_version = Column(String, nullable=True)

    indicators = Column(JSON, nullable=False, default=dict)
    explanation = Column(Text, nullable=True)
    provenance = Column(JSON, nullable=False, default=dict)

    observed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False, index=True)

    __table_args__ = (
        Index("ix_canonical_evidence_tenant_observed", "tenant_id", "observed_at"),
        Index("ix_canonical_evidence_tenant_incident", "tenant_id", "incident_id"),
        Index("ix_canonical_evidence_tenant_module", "tenant_id", "source_module"),
    )