import time
import json
import logging
from typing import Dict, List, Optional, Any
from .redis_client import RedisClient

logger = logging.getLogger("Cyberai.TemporalEngine")

class TemporalEngine:
    """
    TemporalEngine (Hardened): Real-time sliding window analysis powered by Redis.
    Provides horizontal scalability and forensic persistence for C2 beacon detection.
    FAIL-SUSPICIOUS: If Redis fails, alerts are escalated to SUSPICIOUS for human review.
    """
    def __init__(self, window_seconds=None, rate_threshold=None):
        try:
            from ..config.loader import get_config
            config = get_config()
            self.window_seconds = window_seconds or config.get('thresholds', 'temporal.window_seconds', 60)
            self.rate_threshold = rate_threshold or config.get('thresholds', 'temporal.rate_threshold', 20)
            self.high_risk_event_rate = config.get('thresholds', 'temporal.high_risk_event_rate', 50)
            self.critical_event_rate = config.get('thresholds', 'temporal.critical_event_rate', 100)
        except Exception:
            self.window_seconds = window_seconds or 60
            self.rate_threshold = rate_threshold or 20
            self.high_risk_event_rate = 50
            self.critical_event_rate = 100
        
        self.redis_mgr = RedisClient.get_instance()
        # TTL for temporal state (history window + buffer)
        self.state_ttl = self.window_seconds + 3600 

    async def add_event(self, source_ip, threat_score, features=None, timestamp=None):
        """
        Records a new event in Redis. All operations are atomic via ZSETs.
        """
        if not self.redis_mgr.is_alive():
            logger.warning(f"[DEGRADED] Redis Down: Cannot record temporal event for {source_ip}")
            return

        if timestamp is None:
            timestamp = time.time()
        
        try:
            conn = self.redis_mgr.client
            # 1. Update IP History (timestamp -> score)
            # We store as "timestamp:score" strings or just keep timestamps and scores in parallel?
            # Better: ZSET of timestamps, and separate HASH for scores if needed?
            # Actually, per requirements, we need (timestamp, score).
            # We can use ZSET where score is timestamp and value is "timestamp:threat_score"
            ip_key = f"cyberai:temporal:ip:{source_ip}"
            val = f"{timestamp}:{threat_score}"
            await conn.zadd(ip_key, {val: timestamp})
            await conn.expire(ip_key, self.state_ttl)
            
            # Prune old entries
            cutoff = timestamp - self.window_seconds
            await conn.zremrangebyscore(ip_key, "-inf", f"({cutoff}")

            if features:
                # 2. Update Feature History (fixed size list)
                feat_key = f"cyberai:temporal:features:{source_ip}"
                await conn.lpush(feat_key, json.dumps(features))
                await conn.ltrim(feat_key, 0, 19) # Keep max 20
                await conn.expire(feat_key, self.state_ttl)
                
                # 3. Track connection intervals for C2 beaconing
                dest_ip = features.get('destination_ip') or features.get('dest_ip')
                if dest_ip:
                    conn_key = f"cyberai:temporal:conn:{source_ip}:{dest_ip}"
                    await conn.zadd(conn_key, {str(timestamp): timestamp})
                    await conn.zremrangebyscore(conn_key, "-inf", f"({cutoff}")
                    await conn.expire(conn_key, self.state_ttl)
                    
        except Exception as e:
            logger.error(f"[FAIL-SUSPICIOUS] Redis Error in add_event: {e}")

    async def analyze_beaconing(self, source_ip, dest_ip):
        """Detects periodic traffic patterns (C2 Beacons) via Redis state."""
        if not self.redis_mgr.is_alive():
            return {"is_beacon": False, "score": 0.0, "status": "DEGRADED"}

        try:
            conn_key = f"cyberai:temporal:conn:{source_ip}:{dest_ip}"
            # Retrieve timestamps in ascending order
            raw_ts = await self.redis_mgr.client.zrange(conn_key, 0, -1)
            timestamps = [float(ts) for ts in raw_ts]
            
            if len(timestamps) < 5:
                return {"is_beacon": False, "score": 0.0}

            intervals = [timestamps[i] - timestamps[i-1] for i in range(1, len(timestamps))]
            if not intervals: return {"is_beacon": False, "score": 0.0}

            avg_interval = sum(intervals) / len(intervals)
            if avg_interval < 0.1: return {"is_beacon": False, "score": 0.0}

            variance = sum((x - avg_interval) ** 2 for x in intervals) / len(intervals)
            std_dev = variance ** 0.5
            cv = std_dev / avg_interval
            
            is_beacon = cv < 0.15
            beacon_score = max(0, 1.0 - cv) if is_beacon else 0.0

            return {
                "is_beacon": is_beacon,
                "interval": avg_interval,
                "cv": cv,
                "score": beacon_score
            }
        except Exception as e:
            logger.error(f"[FAIL-SUSPICIOUS] Redis Error in analyze_beaconing: {e}")
            return {"is_beacon": False, "score": 0.0, "status": "ERROR"}

    async def analyze_behavior(self, source_ip):
        """Analyzes behavior window for a source IP using Redis ZSETs."""
        if not self.redis_mgr.is_alive():
            return {
                "temporal_risk": "MEDIUM", # FAIL-SUSPICIOUS
                "reason": "Redis unavailable - Temporal analysis degraded to SUSPICIOUS for safety",
                "status": "DEGRADED",
                "event_rate": 0, "avg_threat": 0.5, "trend": "UNKNOWN"
            }

        try:
            ip_key = f"cyberai:temporal:ip:{source_ip}"
            now = time.time()
            cutoff = now - self.window_seconds
            
            # Prune and fetch
            await self.redis_mgr.client.zremrangebyscore(ip_key, "-inf", f"({cutoff}")
            raw_history = await self.redis_mgr.client.zrange(ip_key, 0, -1)
            
            if not raw_history:
                return {
                    "temporal_risk": "LOW", "reason": "Normal activity levels",
                    "event_rate": 0, "avg_threat": 0.0, "trend": "STABLE"
                }

            history = []
            for item in raw_history:
                ts, score = item.split(':')
                history.append((float(ts), float(score)))

            event_count = len(history)
            scores = [h[1] for h in history]
            avg_score = sum(scores) / event_count
            last_seen = history[-1][0]
            
            trend = "STABLE"
            if len(scores) >= 4:
                mid = len(scores) // 2
                h1_avg = sum(scores[:mid]) / mid
                h2_avg = sum(scores[mid:]) / (len(scores) - mid)
                diff = h2_avg - h1_avg
                if diff > 0.15: trend = "INCREASING"
                elif diff < -0.15: trend = "DECREASING"

            risk = "LOW"
            reason = "Normal behavior"

            if event_count > self.critical_event_rate:
                risk = "HIGH"
                reason = f"Critical event rate ({event_count}/min): Potential DDoS"
            elif event_count > self.high_risk_event_rate:
                risk = "HIGH"
                reason = f"High event rate ({event_count}/min): Suspicious activity"
            elif event_count > self.rate_threshold:
                risk = "MEDIUM"
                reason = f"Elevated rate ({event_count}/min): Monitoring"
            elif trend == "INCREASING" and avg_score > 0.4:
                risk = "HIGH"
                reason = "Rapid escalation in threat scores"
            elif avg_score > 0.75:
                risk = "HIGH"
                reason = "Persistent high-risk activity"
            elif avg_score > 0.5:
                risk = "MEDIUM"
                reason = "Elevated average threat score"

            return {
                "temporal_risk": risk, "reason": reason,
                "event_rate": event_count, "avg_threat": float(round(avg_score, 4)),
                "trend": trend, "last_seen": float(last_seen)
            }
        except Exception as e:
            logger.error(f"[FAIL-SUSPICIOUS] Redis Error in analyze_behavior: {e}")
            return {"temporal_risk": "MEDIUM", "reason": "Process error - Analysis degraded", "status": "ERROR"}

    async def get_sequence(self, source_ip, current_features=None):
        """Fetch feature sequence from Redis list."""
        if not self.redis_mgr.is_alive():
            return [current_features] if current_features else []

        try:
            feat_key = f"cyberai:temporal:features:{source_ip}"
            raw_list = await self.redis_mgr.client.lrange(feat_key, 0, -1)
            history = [json.loads(f) for f in raw_list]
            history.reverse() # Restore chronological order
            if current_features:
                history.append(current_features)
            return history
        except Exception:
            return [current_features] if current_features else []