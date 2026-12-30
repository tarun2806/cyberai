from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, field_validator, constr
from datetime import datetime
import re

class NetworkEvent(BaseModel):
    """Simplified structure for common network features."""
    features: Dict[str, Any] = Field(..., description="Key-value pairs of network features")

class PhishingEvent(BaseModel):
    """Event data for phishing analysis."""
    url: Optional[constr(max_length=2048)] = Field(None, description="URL to analyze")
    email_text: Optional[constr(max_length=50000)] = Field(None, description="Email body content")
    source_ip: Optional[constr(pattern=r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$|^([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}$')] = Field(None, description="Source IP address")
    
    @field_validator('url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) == 0:
            raise ValueError('URL cannot be empty')
        return v
    
    @field_validator('email_text')
    @classmethod
    def validate_email_text(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) == 0:
            raise ValueError('Email text cannot be empty')
        return v

class AuthEvent(BaseModel):
    """Event data for authentication analysis."""
    timestamp: Optional[str] = Field(None, description="ISO-8601 timestamp")
    source_ip: Optional[constr(pattern=r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$|^([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}$')] = Field(None, description="Source IP address")
    account: Optional[str] = Field(None, description="Target username or account identifier")
    event_type: Optional[str] = Field(None, description="e.g. LOGIN_SUCCESS, LOGIN_FAILURE")
    success: Optional[bool] = Field(None, description="Whether authentication was successful")
    target_service: Optional[str] = Field(None, description="Target application or service")

class HTTPEvent(BaseModel):
    """Event data for HTTP analysis (SQLi, XSS)."""
    timestamp: Optional[str] = Field(None, description="ISO-8601 timestamp")
    source_ip: Optional[constr(pattern=r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$|^([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}$')] = Field(None, description="Source IP address")
    method: Optional[str] = Field(None, description="HTTP Method (GET, POST, etc.)")
    url: Optional[constr(max_length=4096)] = Field(None, description="Full URL")
    path: Optional[str] = Field(None, description="URL Path")
    query: Optional[str] = Field(None, description="Query string")
    headers: Optional[Dict[str, str]] = Field(None, description="HTTP Headers")
    body: Optional[str] = Field(None, description="Request body payload")
    user_agent: Optional[str] = Field(None, description="User-Agent header")
    content_type: Optional[str] = Field(None, description="Content-Type header")

class AnalysisRequest(BaseModel):
    """Request schema for the primary analysis endpoint."""
    network: Optional[NetworkEvent] = None
    phishing: Optional[PhishingEvent] = None
    malware_features: Optional[Dict[str, float]] = None
    auth: Optional[AuthEvent] = None
    http: Optional[HTTPEvent] = None
    label: Optional[str] = Field(None, description="Demo label for overriding behavior")
    explain_mode: Optional[str] = Field("fast", description="fast or SHAP mode for explanations")

class ThreatAnalysisResponse(BaseModel):
    """Response schema for threat analysis.

    Score fields are Optional to preserve fail-closed semantics: unavailable
    evidence must surface as null, never as a fabricated numeric score.
    """
    threat_score: Optional[int] = Field(None, ge=0, le=100)
    severity: str
    action: str
    explanation: Any
    individual_scores: Dict[str, Optional[float]]
    timestamp: str
    confidence: Optional[float] = None
    temporal: Optional[Dict[str, Any]] = None
    deep_explanation: Optional[Any] = None
    response_action: Optional[Dict[str, Any]] = None
    agent_decision: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
    user_email: Optional[str] = None
    model_versions_used: Optional[Dict[str, str]] = None
    attack_chain: Optional[Dict[str, Any]] = None
    # Phase 3D.1: Incident Correlation - backward-compatible addition
    incident: Optional[Dict[str, Any]] = None


# --- Agent API (/api/agent/*) ---

class ChatRequest(BaseModel):
    message: str
    context: Optional[dict] = None
    mode: Optional[str] = "analyst"


class AskRequest(BaseModel):
    context: str
    mode: Optional[str] = "analyst"


# --- Network API (/api/network/*) ---

class NetworkAnalyzeRequest(BaseModel):
    source: Optional[str] = "manual"
    payload: Dict[str, Any]


# --- Phishing API (/api/phishing/*) ---

class URLScanRequest(BaseModel):
    url: str
    source_ip: Optional[str] = None


class EmailAnalyzeRequest(BaseModel):
    content: str
    type: Optional[str] = "email"
    source_ip: Optional[str] = None


# --- User Settings API (/api/settings/*) ---

class ProfileUpdateRequest(BaseModel):
    displayName: Optional[str] = None
    phone: Optional[str] = None
    organization: Optional[str] = None


class PasswordChangeRequest(BaseModel):
    currentPassword: str
    newPassword: str


class NotificationPreferencesRequest(BaseModel):
    emailAlerts: Optional[bool] = None
    pushNotifications: Optional[bool] = None
    threatAlerts: Optional[bool] = None
    weeklyReport: Optional[bool] = None


class SecuritySettingsRequest(BaseModel):
    twoFactorEnabled: Optional[bool] = None
    sessionTimeout: Optional[int] = None
    loginAlerts: Optional[bool] = None


# --- Incident API (/api/incidents/*) - Phase 3D.2 ---

class IncidentStatusUpdateRequest(BaseModel):
    status: str

class IncidentAssignmentRequest(BaseModel):
    assigned_to: Optional[str] = None

class IncidentNoteRequest(BaseModel):
    content: constr(max_length=10000)  # Max 10k characters

class IncidentListRequest(BaseModel):
    status: Optional[str] = None
    severity: Optional[str] = None
    assigned_to: Optional[str] = None
    threat_type: Optional[str] = None
    source_ip: Optional[str] = None
    time_start: Optional[str] = None
    time_end: Optional[str] = None
    page: int = 1
    page_size: int = 50

# --- Related Incidents Schema - Phase 3D.4 ---

class RelatedIncidentResponse(BaseModel):
    incident_id: str
    status: str
    severity: str
    primary_threat_type: str
    source_ip: Optional[str] = None
    user_id: Optional[str] = None
    aggregate_score: float
    event_count: int
    created_at: Optional[str] = None
    last_seen: Optional[str] = None
    relationship_reason: str

class RelatedIncidentListResponse(BaseModel):
    incident_id: str
    related_incidents: List[RelatedIncidentResponse]
    count: int

