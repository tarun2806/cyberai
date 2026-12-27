"""
WebSocket Manager for CyberAI Infrastructure.

Manages active local WebSocket connections and coordinates real-time event distribution
across multiple backend workers using Redis Pub/Sub.

Phase 4B.2: Multi-Worker WebSocket Distribution
- Cross-worker event distribution via Redis Pub/Sub channel 'cyberai:ws:events'
- Bounded in-memory event deduplication to suppress duplicate deliveries
- Safe degradation when Redis is offline (falls back to local-only broadcast)
- Rebroadcast loop prevention
"""

from fastapi import WebSocket
from typing import List, Dict, Any, Optional, Tuple
import json
import logging
import uuid
import time
import asyncio
from datetime import datetime

from .core.redis_client import RedisClient

logger = logging.getLogger("Cyberai.WSManager")

# Pub/Sub Channel for cross-worker WebSocket distribution
WS_PUBSUB_CHANNEL = "cyberai:ws:events"


class RecentEventCache:
    """
    Bounded in-memory cache for event deduplication.
    Prevents duplicate delivery of Pub/Sub events across workers.
    """
    def __init__(self, max_size: int = 1000, ttl_seconds: float = 30.0):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        # Maps event_id -> expiration_timestamp
        self._cache: Dict[str, float] = {}

    def is_duplicate(self, event_id: str) -> bool:
        """
        Check if event_id has been seen recently.
        If not seen, records event_id and returns False.
        If seen (and not expired), returns True.
        """
        if not event_id:
            return False

        now = time.time()
        self.prune(now)

        if event_id in self._cache:
            return True

        # Evict oldest entries if cache exceeds max size
        if len(self._cache) >= self.max_size:
            oldest_key = min(self._cache, key=self._cache.get)
            self._cache.pop(oldest_key, None)

        self._cache[event_id] = now + self.ttl_seconds
        return False

    def prune(self, now: Optional[float] = None):
        """Remove expired entries from the cache."""
        now = now or time.time()
        expired = [k for k, exp in self._cache.items() if exp <= now]
        for k in expired:
            self._cache.pop(k, None)

    def clear(self):
        """Clear cache."""
        self._cache.clear()


class ConnectionManager:
    """
    Manages active WebSocket connections and cross-worker Pub/Sub distribution.
    
    Architecture:
      Local Event / API -> publish_event() -> Redis Pub/Sub ('cyberai:ws:events')
                                                   │
                                     ┌─────────────┴─────────────┐
                                     ▼                           ▼
                             Worker 1 Listener           Worker 2 Listener
                                     │                           │
                        handle_redis_event()        handle_redis_event()
                                     │                           │
                                     ▼                           ▼
                             Local WS Clients            Local WS Clients
    """

    def __init__(self):
        # Store connections as { websocket: user_info }
        self.active_connections: Dict[WebSocket, Dict[str, Any]] = {}
        
        # Redis shared instance
        self.redis_mgr = RedisClient.get_instance()
        
        # Deduplication cache
        self.event_cache = RecentEventCache(max_size=1000, ttl_seconds=30.0)
        
        # Background Pub/Sub listener task
        self._pubsub_task: Optional[asyncio.Task] = None
        self._listener_running = False

    async def connect(self, websocket: WebSocket, user_info: Dict[str, Any]):
        """Track user metadata for an accepted connection."""
        connection_id = str(uuid.uuid4())
        
        user_metadata = {
            "connection_id": connection_id,
            "email": user_info.get("email"),
            "uid": user_info.get("uid"),
            "role": user_info.get("role"),
        }
        
        self.active_connections[websocket] = user_metadata
        try:
            from .core.metrics import WEBSOCKET_CONNECTIONS
            WEBSOCKET_CONNECTIONS.inc()
        except Exception:
            pass
        logger.info(f"[WS] New connection: {user_metadata['email']} (ID: {connection_id})")

    def disconnect(self, websocket: WebSocket):
        """Remove connection and log closure."""
        if websocket in self.active_connections:
            user_metadata = self.active_connections.pop(websocket)
            try:
                from .core.metrics import WEBSOCKET_CONNECTIONS
                WEBSOCKET_CONNECTIONS.dec()
            except Exception:
                pass
            logger.info(f"[WS] Connection closed: {user_metadata['email']} (ID: {user_metadata['connection_id']})")

    async def _send_local_text(self, message_str: str):
        """Send raw JSON text to all local connected WebSocket clients."""
        connections = list(self.active_connections.items())
        for ws, user_metadata in connections:
            try:
                await ws.send_text(message_str)
            except Exception as e:
                try:
                    from .core.metrics import WEBSOCKET_ERRORS_TOTAL
                    WEBSOCKET_ERRORS_TOTAL.inc()
                except Exception:
                    pass
                logger.debug(f"[WS] Local send failed for {user_metadata['email']}: {e}")
                self.disconnect(ws)

    # --- Pub/Sub Event Publishing ---

    async def publish_event(self, event_type: str, payload: dict, event_id: Optional[str] = None) -> str:
        """
        Publish an event to the Redis Pub/Sub channel for distribution across all workers.
        
        - Wraps payload in a structured envelope with a unique event_id
        - Publishes to 'cyberai:ws:events'
        - If Redis is unavailable, degrades safely to local-worker delivery
        """
        try:
            from .core.metrics import WEBSOCKET_EVENTS_TOTAL
            WEBSOCKET_EVENTS_TOTAL.labels(event_type=event_type).inc()
        except Exception:
            pass
        eid = event_id or str(uuid.uuid4())
        
        envelope = {
            "event_type": event_type,
            "event_id": eid,
            "timestamp": datetime.utcnow().isoformat(),
            "payload": payload
        }

        envelope_str = json.dumps(envelope)

        if self.redis_mgr.is_alive():
            try:
                conn = self.redis_mgr.client
                await conn.publish(WS_PUBSUB_CHANNEL, envelope_str)
                logger.debug(f"[WS-PubSub] Published '{event_type}' (ID: {eid}) to Redis")
                return eid
            except Exception as e:
                logger.warning(f"[WS-PubSub] Redis publish failed: {e}. Falling back to local delivery.")

        # Degraded fallback: deliver locally if Redis publish failed or Redis offline
        await self.handle_redis_event(envelope)
        return eid

    async def handle_redis_event(self, envelope: dict):
        """
        Handle an event received from Redis Pub/Sub.
        
        - Checks event_id against local deduplication cache
        - Delivers payload to local WebSocket connections
        - PREVENTS REBROADCAST LOOPS: does NOT publish back to Redis
        """
        eid = envelope.get("event_id")
        
        # Deduplication check: ignore if already processed locally
        if eid and self.event_cache.is_duplicate(eid):
            logger.debug(f"[WS-PubSub] Duplicate event suppressed (ID: {eid})")
            return

        payload = envelope.get("payload", {})
        message_str = json.dumps(payload)
        await self._send_local_text(message_str)

    # --- Background Redis Pub/Sub Listener ---

    async def start_pubsub_listener(self):
        """Start the background Redis Pub/Sub listener task for this worker."""
        if self._listener_running or (self._pubsub_task and not self._pubsub_task.done()):
            return

        self._listener_running = True
        self._pubsub_task = asyncio.create_task(self._pubsub_listener_loop())
        logger.info("[WS-PubSub] Started background Pub/Sub listener loop")

    async def stop_pubsub_listener(self):
        """Cancel and clean up the background listener task on worker shutdown."""
        self._listener_running = False
        if self._pubsub_task:
            self._pubsub_task.cancel()
            try:
                await self._pubsub_task
            except asyncio.CancelledError:
                pass
            self._pubsub_task = None
            logger.info("[WS-PubSub] Stopped background Pub/Sub listener loop")

    async def _pubsub_listener_loop(self):
        """
        Background coroutine that subscribes to 'cyberai:ws:events' and processes incoming envelopes.
        Includes bounded exponential backoff on connection loss.
        """
        backoff = 0.5
        while self._listener_running:
            if not self.redis_mgr.is_alive():
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 10.0)
                continue

            pubsub = None
            try:
                conn = self.redis_mgr.client
                pubsub = conn.pubsub()
                await pubsub.subscribe(WS_PUBSUB_CHANNEL)
                logger.info(f"[WS-PubSub] Subscribed to Redis channel '{WS_PUBSUB_CHANNEL}'")
                backoff = 0.5  # Reset backoff on successful subscribe

                while self._listener_running:
                    try:
                        message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                        if message and message.get("type") == "message":
                            data_str = message.get("data")
                            if data_str:
                                if isinstance(data_str, bytes):
                                    data_str = data_str.decode("utf-8")
                                envelope = json.loads(data_str)
                                await self.handle_redis_event(envelope)
                    except asyncio.CancelledError:
                        raise
                    except Exception as e:
                        logger.error(f"[WS-PubSub] Error processing Pub/Sub message: {e}")
                        await asyncio.sleep(0.1)

            except asyncio.CancelledError:
                logger.info("[WS-PubSub] Pub/Sub listener task cancelled")
                break
            except Exception as e:
                logger.warning(f"[WS-PubSub] Redis Pub/Sub connection error: {e}. Reconnecting in {backoff:.1f}s...")
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 10.0)
            finally:
                if pubsub:
                    try:
                        await pubsub.unsubscribe(WS_PUBSUB_CHANNEL)
                        await pubsub.close()
                    except Exception:
                        pass

    # --- Backward-Compatible Public Broadcast Methods ---

    async def broadcast(self, message: dict):
        """Send a threat alert to all authorized SOC clients across all workers."""
        await self.publish_event(event_type="threat_event", payload=message)

    async def broadcast_incident_created(self, incident_data: dict):
        """Broadcast incident creation event across all workers."""
        payload = {
            "type": "incident_created",
            "data": incident_data
        }
        await self.publish_event(event_type="incident_created", payload=payload)
        logger.info(f"[WS] Incident created broadcast published: {incident_data.get('incident_id')}")

    async def broadcast_incident_updated(self, incident_id: str, update_data: dict):
        """Broadcast incident update event across all workers."""
        payload = {
            "type": "incident_updated",
            "incident_id": incident_id,
            "data": update_data
        }
        await self.publish_event(event_type="incident_updated", payload=payload)
        logger.info(f"[WS] Incident updated broadcast published: {incident_id}")

    async def broadcast_incident_status_changed(self, incident_id: str, old_status: str, new_status: str):
        """Broadcast incident status change event across all workers."""
        payload = {
            "type": "incident_status_changed",
            "incident_id": incident_id,
            "data": {
                "old_status": old_status,
                "new_status": new_status
            }
        }
        await self.publish_event(event_type="incident_status_changed", payload=payload)
        logger.info(f"[WS] Incident status changed broadcast published: {incident_id} {old_status} -> {new_status}")

    async def broadcast_incident_assigned(self, incident_id: str, old_assigned: str, new_assigned: str):
        """Broadcast incident assignment event across all workers."""
        payload = {
            "type": "incident_assigned",
            "incident_id": incident_id,
            "data": {
                "old_assigned_to": old_assigned,
                "new_assigned_to": new_assigned
            }
        }
        await self.publish_event(event_type="incident_assigned", payload=payload)
        logger.info(f"[WS] Incident assigned broadcast published: {incident_id} {old_assigned} -> {new_assigned}")


manager = ConnectionManager()
