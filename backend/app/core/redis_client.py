"""
Redis Client for CyberAI Infrastructure.

Provides a shared async Redis connection pool with:
- Bounded reconnect with exponential backoff
- Configurable timeouts
- Optional Sentinel support (config-driven)
- Graceful degradation — never crashes the API

Phase 4A: Production Security & Reliability Hardening
"""

import os
import logging
import asyncio
from typing import Optional

import redis.asyncio as redis

logger = logging.getLogger("Cyberai.Redis")

# Reconnect configuration
_MAX_RECONNECT_ATTEMPTS = 3
_RECONNECT_BASE_BACKOFF_S = 0.5  # 500ms, 1s, 2s


class RedisClient:
    """
    Shared Async Redis Client for CyberAI Infrastructure.
    Ensures a single connection pool is shared across the application.
    """
    _instance: Optional['RedisClient'] = None
    
    def __init__(self):
        self.host = os.getenv("REDIS_HOST", "localhost")
        self.port = int(os.getenv("REDIS_PORT", 6379))
        self.db = int(os.getenv("REDIS_DB", 0))
        self.password = os.getenv("REDIS_PASSWORD", None)
        self.socket_timeout = float(os.getenv("REDIS_TIMEOUT", 1.0))
        self.socket_connect_timeout = float(os.getenv("REDIS_CONNECT_TIMEOUT", 2.0))
        self.client: Optional[redis.Redis] = None
        self.pool: Optional[redis.ConnectionPool] = None
        
        # Sentinel configuration (optional)
        self._sentinel_hosts = os.getenv("REDIS_SENTINEL_HOSTS", "")  # "host1:port1,host2:port2"
        self._sentinel_service = os.getenv("REDIS_SENTINEL_SERVICE", "mymaster")
        
        # Track connection state
        self._reconnect_in_progress = False

    @classmethod
    def get_instance(cls) -> 'RedisClient':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def connect(self):
        """
        Initialize the Redis connection pool and verify connectivity.
        Supports both direct connection and Sentinel-based discovery.
        """
        try:
            if self.client and await self._ping_safe():
                try:
                    from .metrics import REDIS_AVAILABLE
                    REDIS_AVAILABLE.set(1)
                except Exception:
                    pass
                return  # Already connected and healthy
            
            # Close stale connection if exists
            if self.client:
                await self._close_pool_safe()
            
            if self._sentinel_hosts:
                await self._connect_sentinel()
            else:
                await self._connect_direct()
                
            try:
                from .metrics import REDIS_AVAILABLE, REDIS_RECONNECTS_TOTAL
                REDIS_AVAILABLE.set(1)
                REDIS_RECONNECTS_TOTAL.inc()
            except Exception:
                pass

        except Exception as e:
            logger.error(f"[-] CRITICAL: Failed to connect to Redis: {e}")
            self.client = None
            try:
                from .metrics import REDIS_AVAILABLE, REDIS_ERRORS_TOTAL
                REDIS_AVAILABLE.set(0)
                REDIS_ERRORS_TOTAL.inc()
            except Exception:
                pass

    async def _connect_direct(self):
        """Direct single-host Redis connection."""
        logger.info(f"[*] Initializing Redis connection pool: {self.host}:{self.port}")
        self.pool = redis.ConnectionPool(
            host=self.host,
            port=self.port,
            db=self.db,
            password=self.password,
            decode_responses=True,
            socket_timeout=self.socket_timeout,
            socket_connect_timeout=self.socket_connect_timeout,
            retry_on_timeout=True,
            max_connections=20,
        )
        self.client = redis.Redis(connection_pool=self.pool)
        # Verify connection immediately
        await self.client.ping()
        logger.info("[+] Redis connection pool verified.")

    async def _connect_sentinel(self):
        """
        Redis Sentinel connection for high-availability.
        
        Requires REDIS_SENTINEL_HOSTS environment variable in format:
            "host1:26379,host2:26379,host3:26379"
        
        And REDIS_SENTINEL_SERVICE for the monitored service name (default: "mymaster").
        
        NOTE: Requires deployed Redis Sentinel infrastructure. Falls back to
        direct Redis connection if no valid sentinel hosts are parsed.
        See docs/ARCHITECTURE.md and docs/DEVELOPMENT_GUIDE.md for Redis setup.
        """
        try:
            from redis.asyncio.sentinel import Sentinel
            
            sentinel_list = []
            for host_port in self._sentinel_hosts.split(","):
                host_port = host_port.strip()
                if ":" in host_port:
                    h, p = host_port.rsplit(":", 1)
                    sentinel_list.append((h, int(p)))
            
            if not sentinel_list:
                logger.warning("[Sentinel] No valid sentinel hosts parsed, falling back to direct")
                await self._connect_direct()
                return
            
            logger.info(f"[*] Connecting via Redis Sentinel: {sentinel_list}")
            sentinel = Sentinel(
                sentinel_list,
                socket_timeout=self.socket_timeout,
                password=self.password,
            )
            self.client = sentinel.master_for(
                self._sentinel_service,
                socket_timeout=self.socket_timeout,
                decode_responses=True,
            )
            await self.client.ping()
            logger.info(f"[+] Redis Sentinel connection verified (service: {self._sentinel_service})")
            
        except ImportError:
            logger.warning("[Sentinel] redis.asyncio.sentinel not available, falling back to direct")
            await self._connect_direct()
        except Exception as e:
            logger.error(f"[-] Sentinel connection failed: {e}. Falling back to direct connection.")
            await self._connect_direct()

    async def reconnect(self):
        """
        Attempt to reconnect to Redis with bounded exponential backoff.
        
        Called when operations detect a stale or broken connection.
        Thread-safe via _reconnect_in_progress flag.
        """
        if self._reconnect_in_progress:
            return  # Another coroutine is already reconnecting
        
        self._reconnect_in_progress = True
        try:
            for attempt in range(_MAX_RECONNECT_ATTEMPTS):
                backoff = _RECONNECT_BASE_BACKOFF_S * (2 ** attempt)
                logger.warning(
                    f"[Redis] Reconnect attempt {attempt + 1}/{_MAX_RECONNECT_ATTEMPTS} "
                    f"(backoff: {backoff:.1f}s)"
                )
                await asyncio.sleep(backoff)
                
                try:
                    await self._close_pool_safe()
                    await self.connect()
                    if self.is_alive():
                        logger.info("[Redis] Reconnection successful")
                        return
                except Exception as e:
                    logger.warning(f"[Redis] Reconnect attempt {attempt + 1} failed: {e}")
            
            logger.error(
                f"[Redis] All {_MAX_RECONNECT_ATTEMPTS} reconnect attempts failed. "
                "System will operate in degraded mode."
            )
        finally:
            self._reconnect_in_progress = False

    async def disconnect(self):
        """Gracefully close the Redis connection pool."""
        await self._close_pool_safe()

    async def _close_pool_safe(self):
        """Safely close pool, suppressing errors."""
        try:
            if self.pool:
                logger.info("[*] Closing Redis connection pool...")
                await self.pool.disconnect()
        except Exception as e:
            logger.debug(f"[Redis] Pool close error (suppressed): {e}")
        finally:
            self.client = None
            self.pool = None

    async def _ping_safe(self) -> bool:
        """Attempt a ping, return False on any error."""
        try:
            if self.client:
                await self.client.ping()
                return True
        except Exception:
            pass
        return False

    def is_alive(self) -> bool:
        """Check if the Redis client is initialized and active."""
        return self.client is not None


# Global helper for accessing the redis client
async def get_redis():
    client = RedisClient.get_instance()
    if not client.is_alive():
        await client.connect()
    return client.client
