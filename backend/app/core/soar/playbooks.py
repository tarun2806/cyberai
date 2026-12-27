"""
Phase 5.3 SOAR Playbook Definitions.
"""

from typing import Dict, Optional, Any
from pydantic import BaseModel


class PlaybookDefinition(BaseModel):
    id: str
    name: str
    description: str
    action_type: str
    target_type: str  # SOURCE_IP, USER_ID, INCIDENT
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    requires_confirmation: bool = True
    supports_dry_run: bool = True
    enabled: bool = True


PLAYBOOK_REGISTRY: Dict[str, PlaybookDefinition] = {
    "IP_ISOLATION": PlaybookDefinition(
        id="IP_ISOLATION",
        name="Isolate Source IP",
        description="Isolate malicious source IP address at host/firewall boundary.",
        action_type="IP_ISOLATION",
        target_type="SOURCE_IP",
        risk_level="HIGH",
        requires_confirmation=True,
        supports_dry_run=True,
        enabled=True,
    ),
    "USER_SESSION_REVOCATION": PlaybookDefinition(
        id="USER_SESSION_REVOCATION",
        name="Revoke User Sessions",
        description="Revoke all active authentication tokens and active sessions for user.",
        action_type="USER_SESSION_REVOCATION",
        target_type="USER_ID",
        risk_level="MEDIUM",
        requires_confirmation=True,
        supports_dry_run=True,
        enabled=True,
    ),
    "CREDENTIAL_RESET_REQUEST": PlaybookDefinition(
        id="CREDENTIAL_RESET_REQUEST",
        name="Request Credential Reset",
        description="Queue mandatory password reset and identity verification request for compromised user.",
        action_type="CREDENTIAL_RESET_REQUEST",
        target_type="USER_ID",
        risk_level="MEDIUM",
        requires_confirmation=False,
        supports_dry_run=True,
        enabled=True,
    ),
    "INCIDENT_CONTAINMENT": PlaybookDefinition(
        id="INCIDENT_CONTAINMENT",
        name="Contain Incident",
        description="Apply full containment policy to incident and update incident status to CONTAINED.",
        action_type="INCIDENT_CONTAINMENT",
        target_type="INCIDENT",
        risk_level="CRITICAL",
        requires_confirmation=True,
        supports_dry_run=True,
        enabled=True,
    ),
}


def get_playbook(playbook_id: str) -> Optional[PlaybookDefinition]:
    """Retrieve playbook definition by ID."""
    return PLAYBOOK_REGISTRY.get(playbook_id)
