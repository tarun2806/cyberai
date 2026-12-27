import time
import logging
from typing import Dict, Any
from .base_agent import BaseAgent
from ..core.redis_client import RedisClient

class AuthAgent(BaseAgent):
    """
    AuthAgent: Deterministic behavioral detection for Authentication threats.
    Detects Brute Force and Credential Attacks (Password Spraying).
    """
    def __init__(self):
        super().__init__("AuthAgent")
        self.redis_mgr = RedisClient.get_instance()
        
        try:
            from ..config.loader import get_config
            config = get_config()
            self.bf_threshold = config.get('thresholds', 'authentication.brute_force_threshold', 5)
            self.bf_window = config.get('thresholds', 'authentication.brute_force_window', 300)
            self.ps_threshold = config.get('thresholds', 'authentication.password_spray_threshold', 15)
            self.ps_window = config.get('thresholds', 'authentication.password_spray_window', 600)
        except Exception:
            self.bf_threshold = 5
            self.bf_window = 300
            self.ps_threshold = 15
            self.ps_window = 600

    def observe(self, raw_data: dict) -> dict:
        """Extracts fields and handles formatting."""
        if not raw_data:
            return {}
        
        # Ensure timestamp exists and is numerical
        ts = raw_data.get('timestamp')
        if not ts:
            ts = time.time()
        elif isinstance(ts, str):
            try:
                from datetime import datetime
                ts = datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
            except ValueError:
                ts = time.time()
                
        return {
            "source_ip": raw_data.get('source_ip'),
            "account": raw_data.get('account'),
            "event_type": raw_data.get('event_type'),
            "success": raw_data.get('success', False),
            "timestamp": ts,
            "target_service": raw_data.get('target_service')
        }

    _REDIS_DEGRADED = object()  # Sentinel: Redis unavailable

    async def _record_and_count_failures(self, ip: str, account: str, ts: float):
        """
        Records failure in Redis and returns:
        - failures_for_account (int, brute force count)
        - failures_for_ip (int, unique accounts targeted = password spray count)
        - OR the sentinel _REDIS_DEGRADED if Redis is unavailable
        """
        if not self.redis_mgr.is_alive():
            self.logger.warning("[DEGRADED] Redis Down: Auth failure tracking unavailable. No detection will be made.")
            return self._REDIS_DEGRADED
            
        conn = self.redis_mgr.client
        
        # Keys
        bf_key = f"cyberai:auth:bf:{ip}:{account}"
        ps_key = f"cyberai:auth:ps:{ip}"
        
        val = str(ts)
        
        try:
            # 1. Update Brute Force history (specific account)
            await conn.zadd(bf_key, {val: ts})
            await conn.expire(bf_key, self.bf_window + 60)
            cutoff_bf = ts - self.bf_window
            await conn.zremrangebyscore(bf_key, "-inf", f"({cutoff_bf}")
            bf_count = await conn.zcard(bf_key)
            
            # 2. Update Password Spray history (all accounts from IP)
            # Store account as value in ZSET? No, ZSET needs unique values.
            # Value = "ts:account"
            ps_val = f"{ts}:{account}"
            await conn.zadd(ps_key, {ps_val: ts})
            await conn.expire(ps_key, self.ps_window + 60)
            cutoff_ps = ts - self.ps_window
            await conn.zremrangebyscore(ps_key, "-inf", f"({cutoff_ps}")
            
            # For Password Spray, count unique accounts targeted
            ps_records = await conn.zrange(ps_key, 0, -1)
            unique_accounts = {record.split(':', 1)[1] for record in ps_records if ':' in record}
            ps_count = len(unique_accounts)
            
            return bf_count, ps_count
        except Exception as e:
            self.logger.error(f"[FAIL-SUSPICIOUS] Redis Error in auth failure tracking: {e}")
            return (1, 1)

    async def _clear_failures(self, ip: str, account: str):
        """Clears brute force tracking upon successful login."""
        if not self.redis_mgr.is_alive():
            return
        try:
            conn = self.redis_mgr.client
            bf_key = f"cyberai:auth:bf:{ip}:{account}"
            await conn.delete(bf_key)
            # We don't delete PS tracking, as one success doesn't negate spraying across other accounts
        except Exception as e:
            self.logger.error(f"[FAIL-SUSPICIOUS] Redis Error in clearing auth failures: {e}")

    async def decide(self, data: dict) -> dict:
        if not data:
            return {"threat_score": 0.0, "status": "CLEAN"}
            
        ip = data.get('source_ip')
        account = data.get('account')
        success = data.get('success')
        ts = data.get('timestamp')
        event_type = data.get('event_type')
        
        if not ip or not account:
            return {"threat_score": 0.0, "status": "CLEAN"}
            
        # Clear specific account failures on success
        if success or event_type == "LOGIN_SUCCESS":
            await self.clear_failures(ip, account)
            return {"threat_score": 0.0, "status": "CLEAN", "explanation": "Successful authentication"}
            
        # Process failures
        if not success or event_type == "LOGIN_FAILURE":
            result = await self._record_and_count_failures(ip, account, ts)
            
            # Redis unavailable — cannot make a determination safely
            if result is self._REDIS_DEGRADED:
                return {
                    "threat_score": 0.0,
                    "status": "DEGRADED",
                    "confidence": 0.0,
                    "explanation": "Auth tracking degraded: Redis unavailable. No detection can be made.",
                    "evidence": {"reason": "REDIS_UNAVAILABLE"}
                }
            
            bf_count, ps_count = result
            
            # Detect Credential Attack (Password Spraying) first - higher severity
            if ps_count >= self.ps_threshold:
                return {
                    "threat_score": 0.95,
                    "status": "MALICIOUS",
                    "confidence": 0.9,
                    "explanation": f"CREDENTIAL_ATTACK: Password Spraying detected. {ps_count} unique accounts targeted from this IP in the last {self.ps_window}s.",
                    "evidence": {
                        "attack_type": "CREDENTIAL_ATTACK",
                        "unique_accounts_targeted": ps_count,
                        "time_window": self.ps_window,
                        "source_ip": ip
                    }
                }
                
            # Detect Brute Force
            if bf_count >= self.bf_threshold:
                # Confidence scales with count over threshold
                conf = min(0.95, 0.7 + ((bf_count - self.bf_threshold) * 0.05))
                threat_score = min(0.90, 0.75 + ((bf_count - self.bf_threshold) * 0.02))
                return {
                    "threat_score": threat_score,
                    "status": "MALICIOUS",
                    "confidence": conf,
                    "explanation": f"BRUTE_FORCE: {bf_count} failed login attempts in the last {self.bf_window}s.",
                    "evidence": {
                        "attack_type": "BRUTE_FORCE",
                        "failure_count": bf_count,
                        "time_window": self.bf_window,
                        "source_ip": ip,
                        "target_account": account
                    }
                }
                
            # Below thresholds
            return {
                "threat_score": 0.1 * (bf_count / self.bf_threshold), # Minor score elevation
                "status": "CLEAN",
                "confidence": 0.5,
                "explanation": f"{bf_count} failed logins. Below threshold.",
                "evidence": {
                    "failure_count": bf_count
                }
            }
            
        return {"threat_score": 0.0, "status": "CLEAN"}
        
    async def clear_failures(self, ip: str, account: str):
        await self._clear_failures(ip, account)
        
    def act(self, decision: dict) -> dict:
        """Autonomous Response for Auth threats."""
        threat = decision.get("threat_score", 0)
        action = "ALLOW"
        
        if threat > 0.85:
            action = "BLOCK_IP_AT_FIREWALL"
        elif threat > 0.60:
            action = "REQUIRE_MFA"
            
        self.logger.info(f"[*] Autonomous Action: {action} on Auth event")
        return {"action": action, "target": decision.get('evidence', {}).get('source_ip', 'unknown')}
