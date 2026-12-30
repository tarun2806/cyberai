"""
Rate Limiting Middleware for FastAPI.

Implements tiered, route-aware rate limiting using Redis and a sliding window algorithm.
Provides fail-closed behavior when Redis is unavailable.

Phase 4A: Extended from single-tier to three-tier rate limiting:
  - INGESTION: /api/analyze (30 req/min, 500/hour, 5000/day)
  - WRITE: POST/PATCH incident endpoints (60 req/min, 2000/hour, 10000/day)
  - READ: GET endpoints (120 req/min, 5000/hour, 30000/day)
"""

import logging
import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from ..core.redis_client import RedisClient
from typing import Dict, List, Optional, Tuple
import redis.asyncio as redis

logger = logging.getLogger("Cyberai.RateLimit")

# Rate limit tiers: (requests_per_minute, requests_per_hour, requests_per_day)
RATE_TIERS = {
    "ingestion": (30, 500, 5000),
    "write": (60, 2000, 10000),
    "read": (120, 5000, 30000),
}

# Paths exempt from rate limiting
EXEMPT_PATHS = frozenset([
    "/api/health",
    "/health",
    "/api/metrics",
    "/metrics",
    "/docs",
    "/openapi.json",
    "/redoc",
])

# Route classification for tiered limiting
INGESTION_PATHS = frozenset([
    "/api/analyze",
])

WRITE_METHODS = frozenset(["POST", "PATCH", "PUT", "DELETE"])


def classify_request(method: str, path: str) -> str:
    """
    Classify a request into a rate limit tier.
    
    Returns: "ingestion", "write", or "read"
    """
    if path in INGESTION_PATHS:
        return "ingestion"
    
    if method.upper() in WRITE_METHODS:
        return "write"
    
    return "read"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Enterprise-grade Rate Limiting Middleware.
    Uses shared Redis state for horizontal scaling across SOC instances.
    Implements a Lua-based atomic sliding window with tiered limits.
    FAIL-CLOSED: When Redis is unavailable, requests are blocked for security.
    """
    
    def __init__(self, app, enabled: bool = True, 
                 use_redis: bool = True,
                 redis_host: str = "localhost",
                 redis_port: int = 6379,
                 redis_db: int = 0,
                 redis_timeout: float = 0.5,
                 requests_per_minute: int = 60, 
                 requests_per_hour: int = 1000, 
                 requests_per_day: int = 10000):
        super().__init__(app)
        self.enabled = enabled
        
        # Legacy single-tier defaults (used as fallback if tier lookup fails)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.requests_per_day = requests_per_day
        
        # Redis shared instance
        self.redis_mgr = RedisClient.get_instance()
        
        # Lua script for atomic sliding window check
        self.lua_script = """
        local key = KEYS[1]
        local now = tonumber(ARGV[1])
        local limit_min = tonumber(ARGV[2])
        local limit_hour = tonumber(ARGV[3])
        local limit_day = tonumber(ARGV[4])
        
        local window_min = now - 60
        local window_hour = now - 3600
        local window_day = now - 86400
        
        -- Cleanup old entries
        redis.call('ZREMRANGEBYSCORE', key, '-inf', '(' .. window_day)
        
        -- Count hits
        local count_min = redis.call('ZCOUNT', key, window_min, '+inf')
        local count_hour = redis.call('ZCOUNT', key, window_hour, '+inf')
        local count_day = redis.call('ZCARD', key)
        
        if count_min >= limit_min then
            return {0, "Too many requests per minute", count_min}
        end
        if count_hour >= limit_hour then
            return {0, "Too many requests per hour", count_hour}
        end
        if count_day >= limit_day then
            return {0, "Too many requests per day", count_day}
        end
        
        -- Add record
        redis.call('ZADD', key, now, now)
        redis.call('EXPIRE', key, 86400)
        
        return {1, "OK", count_min + 1}
        """
        self._script_sha = None

    async def _get_script_sha(self, redis_conn):
        if not self._script_sha:
            try:
                self._script_sha = await redis_conn.script_load(self.lua_script)
            except Exception as e:
                logger.error(f"[-] Failed to load Lua script: {e}")
        return self._script_sha

    def _get_client_ip(self, request: Request) -> str:
        """Return client IP, trusting forwarding headers only from explicit trusted proxies."""
        import os

        direct_host = request.client.host if request.client else "unknown"
        raw_trusted = os.getenv("TRUSTED_PROXY_IPS", "")
        trusted_proxies = {ip.strip() for ip in raw_trusted.split(",") if ip.strip()}
        if direct_host in trusted_proxies:
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                return forwarded.split(",")[0].strip()
            real_ip = request.headers.get("X-Real-IP")
            if real_ip:
                return real_ip.strip()
        return direct_host

    async def _check_rate_limit(self, ip: str, tier: str) -> Tuple[bool, str, int]:
        """
        Check rate limit using Redis with tier-specific limits.
        Fail-closed when Redis is unavailable.
        """
        if not self.redis_mgr.is_alive():
            # Fail-closed: block requests when Redis is down
            logger.warning("[RateLimit] Redis unavailable — fail-closed blocking request")
            return False, "Rate limiting service unavailable (fail-closed)", 0

        # Get tier-specific limits
        limits = RATE_TIERS.get(tier, (self.requests_per_minute, self.requests_per_hour, self.requests_per_day))
        rpm, rph, rpd = limits

        # Namespace keys by tier to avoid collisions
        key = f"cyberai:ratelimit:{tier}:{ip}"
        now = time.time()
        
        try:
            conn = self.redis_mgr.client
            sha = await self._get_script_sha(conn)
            
            if sha:
                res = await conn.evalsha(sha, 1, key, now, rpm, rph, rpd)
            else:
                res = await conn.eval(self.lua_script, 1, key, now, rpm, rph, rpd)
            
            allowed = bool(res[0])
            msg = res[1]
            current_count = res[2]
            return allowed, msg, current_count
            
        except Exception as e:
            logger.error(f"[FAIL-CLOSED] Redis Runtime Error: {e}. Blocking {ip} for safety.")
            # Attempt reconnect in background
            try:
                await self.redis_mgr.reconnect()
            except Exception:
                pass
            return False, "Internal security check failure (Rate Limiter Fail-Closed)", 0

    async def dispatch(self, request: Request, call_next):
        if not self.enabled:
            return await call_next(request)
        
        # CORS preflight requests are exempt from rate limiting
        if request.method == "OPTIONS":
            return await call_next(request)

        # Exempt paths
        if request.url.path in EXEMPT_PATHS or request.url.path.startswith("/api/health") or request.url.path.startswith("/health"):
            return await call_next(request)
        
        # WebSocket upgrades are exempt (authenticated separately)
        if request.headers.get("upgrade", "").lower() == "websocket":
            return await call_next(request)
        
        client_ip = self._get_client_ip(request)
        tier = classify_request(request.method, request.url.path)
        
        allowed, error_msg, current_count = await self._check_rate_limit(client_ip, tier)
        
        # Get limits for response headers
        limits = RATE_TIERS.get(tier, (self.requests_per_minute, self.requests_per_hour, self.requests_per_day))
        rpm = limits[0]
            
        if not allowed:
            logger.warning(f"Rate limit exceeded: {client_ip} [{tier}] | {error_msg}")
            return JSONResponse(
                status_code=429,
                content={
                    "detail": error_msg,
                    "error": "rate_limit_exceeded",
                    "tier": tier,
                    "retry_after": 60
                },
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(rpm),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Tier": tier
                }
            )
        
        response = await call_next(request)
        
        # Add headers
        response.headers["X-RateLimit-Limit"] = str(rpm)
        response.headers["X-RateLimit-Remaining"] = str(max(0, rpm - current_count))
        response.headers["X-RateLimit-Reset"] = str(int(time.time() + 60))
        response.headers["X-RateLimit-Tier"] = tier
        
        return response
