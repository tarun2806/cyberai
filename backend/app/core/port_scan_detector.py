"""
PortScanDetector: Behavioral detection for Vertical and Horizontal Port Scans.

Architecture:
    NetworkAgent.decide()
        └── PortScanDetector.analyze(source_ip, current_features)
                ├── reads temporal feature history from Redis
                ├── detects VERTICAL scan (many unique dest ports → one host)
                ├── detects HORIZONTAL scan (many unique dest hosts → one port)
                └── returns evidence dict or None

This is NOT a new Agent. It is a behavioral module embedded in the Network domain.
Port Scan evidence is returned alongside the ML anomaly score; NetworkAgent
reports the worse of the two as the final threat_score.

Redis keys:
    cyberai:network:portscan:ports:{source_ip}
        ZSET: value="{timestamp}:{dest_ip}:{dest_port}", score=timestamp
        → used for vertical scan (unique ports per dest_ip)

    cyberai:network:portscan:hosts:{source_ip}:{dest_port}
        ZSET: value="{timestamp}:{dest_ip}", score=timestamp
        → used for horizontal scan (unique hosts per port)
"""

import time
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("Cyberai.PortScanDetector")


class PortScanDetector:
    """
    Deterministic behavioral Port Scan detector.
    Operates on Redis-backed sliding window state.
    """

    # Sentinel — Redis unavailable
    _REDIS_DEGRADED = object()

    def __init__(self):
        try:
            from ..config.loader import get_config
            config = get_config()
            self.vertical_threshold = config.get(
                'thresholds', 'network.port_scan.vertical_unique_port_threshold', 15)
            self.horizontal_threshold = config.get(
                'thresholds', 'network.port_scan.horizontal_unique_host_threshold', 10)
            self.window = config.get(
                'thresholds', 'network.port_scan.time_window_seconds', 60)
        except Exception:
            self.vertical_threshold = 15
            self.horizontal_threshold = 10
            self.window = 60

        from ..core.redis_client import RedisClient
        self.redis_mgr = RedisClient.get_instance()

    async def _record(self, source_ip: str, dest_ip: Optional[str], dest_port: Optional[int], ts: float):
        """
        Records one connection attempt. Two Redis ZSETs updated atomically.
        """
        if not self.redis_mgr.is_alive():
            return self._REDIS_DEGRADED

        conn = self.redis_mgr.client
        cutoff = ts - self.window
        ttl = int(self.window) + 120

        try:
            if dest_port is not None:
                # Vertical scan key: tracks (dest_ip, dest_port) pairs per source
                v_key = f"cyberai:network:portscan:ports:{source_ip}"
                v_val = f"{ts}:{dest_ip or 'any'}:{dest_port}"
                await conn.zadd(v_key, {v_val: ts})
                await conn.expire(v_key, ttl)
                await conn.zremrangebyscore(v_key, "-inf", f"({cutoff}")

            if dest_ip is not None and dest_port is not None:
                # Horizontal scan key: tracks unique dest_ip per (source, port)
                h_key = f"cyberai:network:portscan:hosts:{source_ip}:{dest_port}"
                h_val = f"{ts}:{dest_ip}"
                await conn.zadd(h_key, {h_val: ts})
                await conn.expire(h_key, ttl)
                await conn.zremrangebyscore(h_key, "-inf", f"({cutoff}")

            return None  # success sentinel
        except Exception as e:
            logger.error(f"[FAIL-SUSPICIOUS] Redis error in PortScanDetector._record: {e}")
            return self._REDIS_DEGRADED

    async def _count_unique(self, source_ip: str, dest_ip_filter: Optional[str],
                            dest_port_filter: Optional[int], ts: float):
        """
        Returns (unique_ports, unique_hosts) within the window.
        Returns _REDIS_DEGRADED on Redis failure.
        """
        if not self.redis_mgr.is_alive():
            return self._REDIS_DEGRADED

        conn = self.redis_mgr.client
        try:
            unique_ports = 0
            unique_hosts = 0

            # Vertical: count unique (dest_ip, dest_port) pairs from port ZSET
            v_key = f"cyberai:network:portscan:ports:{source_ip}"
            raw = await conn.zrange(v_key, 0, -1)
            # value format: "{ts}:{dest_ip}:{dest_port}"
            port_pairs = set()
            for entry in raw:
                parts = entry.split(':', 2)
                if len(parts) == 3:
                    _, d_ip, d_port = parts
                    # For vertical scan, count unique (dest_ip, port) combos
                    port_pairs.add((d_ip, d_port))
            unique_ports = len(port_pairs)

            # Horizontal: count unique dest_ips from horizontal ZSET (if we have a specific port)
            if dest_port_filter is not None:
                h_key = f"cyberai:network:portscan:hosts:{source_ip}:{dest_port_filter}"
                h_raw = await conn.zrange(h_key, 0, -1)
                # value format: "{ts}:{dest_ip}"
                host_set = set()
                for entry in h_raw:
                    parts = entry.split(':', 1)
                    if len(parts) == 2:
                        host_set.add(parts[1])
                unique_hosts = len(host_set)

            return unique_ports, unique_hosts
        except Exception as e:
            logger.error(f"[FAIL-SUSPICIOUS] Redis error in PortScanDetector._count_unique: {e}")
            return self._REDIS_DEGRADED

    async def analyze(self, source_ip: str, features: dict) -> Dict[str, Any]:
        """
        Main entry point called from NetworkAgent.
        Returns a detection result dict (may be CLEAN, DEGRADED, or MALICIOUS).

        Args:
            source_ip: Source IP address of the event
            features:  Full features dict from NetworkEvent (may contain destination_port, destination_ip)
        """
        dest_port_raw = features.get('destination_port')
        dest_ip = features.get('destination_ip') or features.get('dest_ip')
        ts = time.time()

        # No port information — cannot detect port scan
        if dest_port_raw is None:
            return {
                "threat_score": 0.0,
                "status": "CLEAN",
                "explanation": "Port scan analysis skipped: destination_port not in features."
            }

        try:
            dest_port = int(dest_port_raw)
        except (TypeError, ValueError):
            return {
                "threat_score": 0.0,
                "status": "CLEAN",
                "explanation": "Port scan analysis skipped: destination_port not parseable."
            }

        # Record this connection attempt
        record_result = await self._record(source_ip, dest_ip, dest_port, ts)
        if record_result is self._REDIS_DEGRADED:
            return {
                "threat_score": 0.0,
                "status": "DEGRADED",
                "confidence": 0.0,
                "explanation": "Port scan tracking degraded: Redis unavailable. No detection can be made.",
                "evidence": {"reason": "REDIS_UNAVAILABLE"}
            }

        # Count unique ports/hosts in the window
        counts = await self._count_unique(source_ip, dest_ip, dest_port, ts)
        if counts is self._REDIS_DEGRADED:
            return {
                "threat_score": 0.0,
                "status": "DEGRADED",
                "confidence": 0.0,
                "explanation": "Port scan analysis degraded: Redis unavailable.",
                "evidence": {"reason": "REDIS_UNAVAILABLE"}
            }

        unique_ports, unique_hosts = counts

        # --- HORIZONTAL SCAN (same port, many hosts) --- check first (more alarming)
        if unique_hosts >= self.horizontal_threshold:
            conf = min(0.95, 0.70 + ((unique_hosts - self.horizontal_threshold) * 0.05))
            threat = min(0.90, 0.75 + ((unique_hosts - self.horizontal_threshold) * 0.02))
            return {
                "threat_score": threat,
                "status": "MALICIOUS",
                "confidence": conf,
                "explanation": (
                    f"PORT_SCAN (HORIZONTAL): {unique_hosts} unique destination hosts targeted "
                    f"on port {dest_port} in the last {self.window}s."
                ),
                "evidence": {
                    "attack_type": "PORT_SCAN",
                    "scan_type": "HORIZONTAL",
                    "source_ip": source_ip,
                    "destination_port": dest_port,
                    "unique_hosts": unique_hosts,
                    "time_window": self.window
                }
            }

        # --- VERTICAL SCAN (same source, many ports) ---
        if unique_ports >= self.vertical_threshold:
            conf = min(0.95, 0.70 + ((unique_ports - self.vertical_threshold) * 0.04))
            threat = min(0.90, 0.75 + ((unique_ports - self.vertical_threshold) * 0.015))
            return {
                "threat_score": threat,
                "status": "MALICIOUS",
                "confidence": conf,
                "explanation": (
                    f"PORT_SCAN (VERTICAL): {unique_ports} unique destination ports probed "
                    f"from {source_ip} in the last {self.window}s."
                ),
                "evidence": {
                    "attack_type": "PORT_SCAN",
                    "scan_type": "VERTICAL",
                    "source_ip": source_ip,
                    "destination_host": dest_ip,
                    "unique_ports": unique_ports,
                    "time_window": self.window
                }
            }

        # Below thresholds — CLEAN with minor score for awareness
        minor_score = max(
            0.05 * (unique_ports / self.vertical_threshold),
            0.05 * (unique_hosts / self.horizontal_threshold) if self.horizontal_threshold else 0
        )
        return {
            "threat_score": minor_score,
            "status": "CLEAN",
            "confidence": 0.5,
            "explanation": (
                f"Port activity: {unique_ports} unique ports, {unique_hosts} unique hosts. "
                f"Below detection thresholds."
            ),
            "evidence": {
                "unique_ports": unique_ports,
                "unique_hosts": unique_hosts
            }
        }
