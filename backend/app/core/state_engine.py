import time
import json
import logging
from enum import Enum
from datetime import datetime
from typing import List, Optional, Dict, Any
from .redis_client import RedisClient

logger = logging.getLogger("Cyberai.StateEngine")

class DefconState(Enum):
    NORMAL = 5       # No significant threats
    GUARDED = 4      # General risk of attack
    ELEVATED = 3     # Specific threat identified
    HIGH = 2         # Attack is highly likely
    CRITICAL = 1     # Active major breach or ongoing attack

class StateEngine:
    """
    StateEngine (Hardened): Maintains the global system DEFCON state using Redis.
    Shared across all backend instances for consistent enterprise orchestration.
    """
    
    def __init__(self):
        self._default_state = DefconState.NORMAL
        self.window_size = 10
        self.redis_mgr = RedisClient.get_instance()
        self.namespace = "cyberai:state"

    @staticmethod
    def _ns(tenant_id: Optional[str]) -> str:
        """Per-tenant DEFCON namespace; unscoped/legacy traffic shares 'global'."""
        return f"{tenant_id}" if tenant_id else "global"

    async def update_state(self, latest_score: float, tenant_id: Optional[str] = None) -> DefconState:
        """
        Updates the tenant-scoped state based on a shared sliding window of
        threat scores in Redis. tenant_id=None tracks the global/unscoped lane.
        """
        if not self.redis_mgr.is_alive():
            logger.warning("[DEGRADED] Redis Down: Cannot update global system state.")
            return self._default_state

        try:
            conn = self.redis_mgr.client
            ns = self._ns(tenant_id)
            window_key = f"{self.namespace}:{ns}:threat_window"
            state_key = f"{self.namespace}:{ns}:current"
            transition_key = f"{self.namespace}:{ns}:last_transition"

            # 1. Update shared window
            await conn.rpush(window_key, latest_score)
            await conn.ltrim(window_key, -self.window_size, -1)

            # 2. Calculate average from shared state
            raw_window = await conn.lrange(window_key, 0, -1)
            threat_window = [float(s) for s in raw_window]
            avg_score = sum(threat_window) / len(threat_window) if threat_window else 0.0

            # 3. Transition Logic
            new_state = DefconState.NORMAL
            if avg_score > 0.85:
                new_state = DefconState.CRITICAL
            elif avg_score > 0.70:
                new_state = DefconState.HIGH
            elif avg_score > 0.45:
                new_state = DefconState.ELEVATED
            elif avg_score > 0.20:
                new_state = DefconState.GUARDED

            # 4. Compare and commit if changed (Atomic fetch)
            current_state_name = await conn.get(state_key) or DefconState.NORMAL.name
            
            if new_state.name != current_state_name:
                await conn.set(state_key, new_state.name)
                await conn.set(transition_key, datetime.now().isoformat())
                logger.info(f"[*] SYSTEM STATE TRANSITION: {current_state_name} -> {new_state.name}")

            return new_state

        except Exception as e:
            logger.error(f"[-] Redis Error in StateEngine.update_state: {e}")
            return self._default_state

    async def get_system_status(self, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Returns the current tenant-scoped (or global) state from Redis."""
        if not self.redis_mgr.is_alive():
            return {
                "state": "DEGRADED",
                "level": 0,
                "last_updated": datetime.now().isoformat(),
                "avg_threat_index": 0.5,
                "status": "REDIS_DISCONNECTED"
            }

        try:
            conn = self.redis_mgr.client
            ns = self._ns(tenant_id)
            state_name = await conn.get(f"{self.namespace}:{ns}:current") or DefconState.NORMAL.name
            last_trans = await conn.get(f"{self.namespace}:{ns}:last_transition") or datetime.now().isoformat()

            raw_window = await conn.lrange(f"{self.namespace}:{ns}:threat_window", 0, -1)
            threat_window = [float(s) for s in raw_window]
            avg_score = sum(threat_window) / max(1, len(threat_window))

            state_enum = DefconState[state_name]
            
            return {
                "state": state_name,
                "level": state_enum.value,
                "last_updated": last_trans,
                "avg_threat_index": float(round(avg_score, 4))
            }
        except Exception as e:
            logger.error(f"[-] Redis Error in StateEngine.get_system_status: {e}")
            return {"state": "ERROR", "status": str(e)}
