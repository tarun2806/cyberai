"""
Phase 5.3 SOAR Action Executor Abstraction.

Provides safe execution handlers without faking non-existent external firewall/IAM infrastructure.
Reports provider status as NOT_CONNECTED / SIMULATED when external hardware is unattached.
"""

from typing import Dict, Any
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger("Cyberai.SOAR.Executor")


class BaseActionExecutor(ABC):
    """Abstract Base Class for SOAR Containment Action Executors."""

    @abstractmethod
    async def execute_ip_isolation(self, target_ip: str, action_id: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def execute_session_revocation(self, target_user: str, action_id: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def execute_credential_reset(self, target_user: str, action_id: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def execute_incident_containment(self, incident_id: str, action_id: str) -> Dict[str, Any]:
        pass


class SimulatedSOARExecutor(BaseActionExecutor):
    """
    Default safe executor for CyberAI.
    
    If CyberAI does not have a live connected firewall, IAM provider, or endpoint agent,
    actions report status as NOT_CONNECTED or SIMULATED with execution details.
    """

    async def execute_ip_isolation(self, target_ip: str, action_id: str) -> Dict[str, Any]:
        logger.info(f"[SOAR Executor] Simulated IP isolation request for target IP {target_ip} (Action: {action_id})")
        return {
            "provider": "NONE",
            "execution": "SIMULATED",
            "status": "NOT_CONNECTED",
            "message": f"IP isolation request queued for IP {target_ip}. External firewall integration not connected.",
            "target": target_ip,
        }

    async def execute_session_revocation(self, target_user: str, action_id: str) -> Dict[str, Any]:
        logger.info(f"[SOAR Executor] Simulated session revocation for user {target_user} (Action: {action_id})")
        return {
            "provider": "NONE",
            "execution": "SIMULATED",
            "status": "NOT_CONNECTED",
            "message": f"User session revocation request registered for {target_user}. External Identity Provider not connected.",
            "target": target_user,
        }

    async def execute_credential_reset(self, target_user: str, action_id: str) -> Dict[str, Any]:
        logger.info(f"[SOAR Executor] Simulated credential reset request for user {target_user} (Action: {action_id})")
        return {
            "provider": "NONE",
            "execution": "SIMULATED",
            "status": "NOT_CONNECTED",
            "message": f"Credential reset request queued for user {target_user}. External IAM provider not connected.",
            "target": target_user,
        }

    async def execute_incident_containment(self, incident_id: str, action_id: str) -> Dict[str, Any]:
        logger.info(f"[SOAR Executor] Incident containment execution for incident {incident_id} (Action: {action_id})")
        return {
            "provider": "CYBERAI_INTERNAL",
            "execution": "EXECUTED",
            "status": "SUCCEEDED",
            "message": f"Incident {incident_id} moved to CONTAINED status.",
            "target": incident_id,
        }
