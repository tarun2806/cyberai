import time
import logging
from typing import Dict, List, Any, Optional
from .redis_client import RedisClient

logger = logging.getLogger("Cyberai.LateralGraph")

class LateralGraph:
    """
    LateralGraph: Non-ML heuristic engine for detecting internal reconnaissance 
    and lateral movement patterns across a SOC environment.
    Uses Redis for shared state awareness across cluster nodes.
    """
    def __init__(self, window_seconds: int = 3600):
        self.redis_mgr = RedisClient.get_instance()
        self.window_seconds = window_seconds
        self.namespace = "cyberai:lateral"
        
        # Heuristic Thresholds
        self.host_fanout_threshold = 5  # Distinct dest IPs from one source IP
        self.user_fanout_threshold = 3  # Distinct hosts from one User ID

    async def record_activity(self, source_ip: str, dest_ip: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Records host-to-host or user-to-host activity.
        Analyzes the graph for fan-out and new edge patterns.
        """
        if not self.redis_mgr.is_alive():
            return {"risk": "UNKNOWN", "reason": "Graph state unavailable"}

        try:
            conn = self.redis_mgr.client
            now = time.time()
            results = {
                "is_new_edge": False,
                "host_fanout": 0,
                "user_fanout": 0,
                "risk": "LOW",
                "notes": []
            }

            # 1. Host-to-Host Analysis
            if source_ip and dest_ip and source_ip != dest_ip:
                edge_key = f"{self.namespace}:edges:{source_ip}"
                fanout_key = f"{self.namespace}:fanout:host:{source_ip}"

                # Check for new connection edge
                is_known = await conn.sismember(edge_key, dest_ip)
                if not is_known:
                    results["is_new_edge"] = True
                    results["notes"].append(f"New internal connection: {source_ip} -> {dest_ip}")
                    await conn.sadd(edge_key, dest_ip)
                    await conn.expire(edge_key, 86400 * 7) # Keep edges for 7 days

                    # Record new host discovery in temporal window
                    await conn.zadd(fanout_key, {dest_ip: now})
                
                # Cleanup and count host fan-out
                await conn.zremrangebyscore(fanout_key, "-inf", f"({now - self.window_seconds}")
                results["host_fanout"] = await conn.zcard(fanout_key)

            # 2. User-to-Host Analysis (Authentication Fan-out)
            if user_id and source_ip:
                user_key = f"{self.namespace}:fanout:user:{user_id}"
                await conn.zadd(user_key, {source_ip: now})
                await conn.zremrangebyscore(user_key, "-inf", f"({now - self.window_seconds}")
                results["user_fanout"] = await conn.zcard(user_key)

            # 3. Heuristic Scoring
            if results["host_fanout"] >= self.host_fanout_threshold:
                results["risk"] = "CRITICAL"
                results["notes"].append(f"CRITICAL: Host fan-out detected ({results['host_fanout']} new internal targets). Possible scanning or worm activity.")
            elif results["user_fanout"] >= self.user_fanout_threshold:
                results["risk"] = "HIGH"
                results["notes"].append(f"HIGH: User authentication fan-out ({results['user_fanout']} hosts). Possible credential compromise or lateral movement.")
            elif results["is_new_edge"]:
                results["risk"] = "MEDIUM"

            return results

        except Exception as e:
            logger.error(f"[-] LateralGraph Runtime Error: {e}")
            return {"risk": "ERROR", "reason": str(e)}

    async def reset_node(self, source_ip: str):
        """Clears graph state for a specific node (e.g. after remediation)."""
        if self.redis_mgr.is_alive():
            await self.redis_mgr.client.delete(f"{self.namespace}:edges:{source_ip}")
            await self.redis_mgr.client.delete(f"{self.namespace}:fanout:host:{source_ip}")
