"""
Phase 5.3: Security Orchestration, Automation and Response (SOAR) Containment Layer.
"""

from .playbooks import PLAYBOOK_REGISTRY, PlaybookDefinition
from .executor import BaseActionExecutor, SimulatedSOARExecutor
from .schemas import (
    SOARActionRequest,
    SOARActionResponse,
    SOARConfirmationRequest,
    PlaybookSummaryResponse,
)
from .service import SOARService

__all__ = [
    "PLAYBOOK_REGISTRY",
    "PlaybookDefinition",
    "BaseActionExecutor",
    "SimulatedSOARExecutor",
    "SOARActionRequest",
    "SOARActionResponse",
    "SOARConfirmationRequest",
    "PlaybookSummaryResponse",
    "SOARService",
]
