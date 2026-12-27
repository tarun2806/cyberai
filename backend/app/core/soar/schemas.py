"""
Phase 5.3 SOAR Pydantic Schemas.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime


class PlaybookSummaryResponse(BaseModel):
    id: str = Field(..., description="Unique playbook identifier")
    name: str = Field(..., description="Human readable playbook name")
    description: str = Field(..., description="Description of containment action")
    action_type: str = Field(..., description="Type of action (IP_ISOLATION, USER_SESSION_REVOCATION, etc.)")
    target_type: str = Field(..., description="Type of target (SOURCE_IP, USER_ID, INCIDENT)")
    target_reference: Optional[str] = Field(None, description="Authoritative target derived from incident")
    risk_level: str = Field(..., description="Risk level (LOW, MEDIUM, HIGH, CRITICAL)")
    requires_confirmation: bool = Field(True, description="Whether analyst confirmation is required")
    supports_dry_run: bool = Field(True, description="Whether dry-run mode is supported")
    enabled: bool = Field(True, description="Whether playbook is available for execution")


class SOARActionRequest(BaseModel):
    playbook_id: str = Field(..., description="ID of playbook to execute")
    dry_run: bool = Field(False, description="Run in dry-run mode without external execution")
    idempotency_key: Optional[str] = Field(None, description="Client or server idempotency key")
    confirmation_token: Optional[str] = Field(None, description="Explicit confirmation token if previously generated")


class SOARConfirmationRequest(BaseModel):
    confirmation_token: str = Field(..., description="Confirmation token provided by initial action request")


class SOARActionResponse(BaseModel):
    action_id: str = Field(..., description="Unique action record ID (SOAR-XXXXXX)")
    incident_id: str = Field(..., description="Target incident ID")
    playbook_id: str = Field(..., description="Playbook ID")
    action_type: str = Field(..., description="Type of containment action")
    target_type: str = Field(..., description="Type of target")
    target_reference: Optional[str] = Field(None, description="Target value (IP, User ID, Incident ID)")
    requested_by: str = Field(..., description="Email of analyst requesting action")
    requested_at: datetime = Field(..., description="Timestamp of action request")
    status: str = Field(..., description="Status (REQUESTED, CONFIRMED, RUNNING, SUCCEEDED, FAILED, CANCELLED, DRY_RUN, SIMULATED, NOT_CONNECTED)")
    dry_run: bool = Field(False, description="Dry-run flag")
    requires_confirmation: bool = Field(True, description="Confirmation requirement flag")
    confirmation_token: Optional[str] = Field(None, description="Confirmation token if pending confirmation")
    started_at: Optional[datetime] = Field(None, description="Execution start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Execution completion timestamp")
    result: Optional[Dict[str, Any]] = Field(None, description="Execution result dictionary")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    idempotency_key: Optional[str] = Field(None, description="Idempotency key")

    class Config:
        from_attributes = True
