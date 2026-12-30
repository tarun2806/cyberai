"""
Phase 4B.2: Multi-Worker WebSocket Distribution Tests.

Tests covering:
1. Event envelope generation & unique event_id
2. Deduplication cache (RecentEventCache) behavior & TTL pruning
3. Redis Pub/Sub publishing
4. Redis Pub/Sub subscription & message handling
5. Local client delivery
6. Cross-worker event simulation
7. Rebroadcast loop prevention
8. Redis failure & degraded local fallback
9. Listener startup & shutdown lifecycle
10. Incident event compatibility (created, updated, status_changed, assigned)
11. Threat event compatibility
12. Security (no credential leak in envelope)
"""

import asyncio
import json
import time
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import WebSocket

from app.websocket_manager import ConnectionManager, RecentEventCache, WS_PUBSUB_CHANNEL


# ============================================================
# 1. DEDUPLICATION CACHE TESTS
# ============================================================

class TestRecentEventCache:
    """Verify bounded in-memory deduplication cache."""

    def test_cache_detects_duplicate(self):
        """Cache records event_id and flags subsequent occurrences as duplicate."""
        cache = RecentEventCache(max_size=10, ttl_seconds=30)
        eid = "evt-1234-abcd"

        assert cache.is_duplicate(eid) is False  # First time: not duplicate
        assert cache.is_duplicate(eid) is True   # Second time: duplicate

    def test_cache_handles_empty_event_id(self):
        """Empty event_id is ignored and returns False."""
        cache = RecentEventCache()
        assert cache.is_duplicate("") is False

    def test_cache_ttl_expiration(self):
        """Cache prunes expired entries after TTL."""
        cache = RecentEventCache(max_size=10, ttl_seconds=0.1)
        eid = "evt-expiring"

        assert cache.is_duplicate(eid) is False
        time.sleep(0.15)  # Wait for TTL to pass
        assert cache.is_duplicate(eid) is False  # Expired, so treated as new

    def test_cache_max_size_eviction(self):
        """Cache evicts oldest entries when max_size is exceeded."""
        cache = RecentEventCache(max_size=3, ttl_seconds=60)
        
        cache.is_duplicate("evt-1")
        cache.is_duplicate("evt-2")
        cache.is_duplicate("evt-3")
        
        # Adding 4th item forces eviction of oldest (evt-1)
        cache.is_duplicate("evt-4")
        
        # evt-1 was evicted, so it's no longer seen as duplicate
        assert cache.is_duplicate("evt-1") is False


# ============================================================
# 2. EVENT ENVELOPE & PUBLISHING TESTS
# ============================================================

class TestEventEnvelopeAndPublishing:
    """Verify envelope formatting, event_id generation, and Redis publishing."""

    @pytest.mark.asyncio
    async def test_publish_event_generates_unique_envelope(self):
        """publish_event wraps payload in envelope with unique event_id and timestamp."""
        mgr = ConnectionManager()
        
        mock_redis = AsyncMock()
        mock_redis.publish = AsyncMock()
        
        mgr.redis_mgr = MagicMock()
        mgr.redis_mgr.is_alive.return_value = True
        mgr.redis_mgr.client = mock_redis

        eid = await mgr.publish_event("threat_event", {"threat_score": 0.85})

        assert eid is not None
        assert len(eid) > 10
        mock_redis.publish.assert_called_once()
        
        channel, message_str = mock_redis.publish.call_args[0]
        assert channel == WS_PUBSUB_CHANNEL

        envelope = json.loads(message_str)
        assert envelope["event_type"] == "threat_event"
        assert envelope["event_id"] == eid
        assert "timestamp" in envelope
        assert envelope["payload"] == {"threat_score": 0.85}

    @pytest.mark.asyncio
    async def test_publish_degrades_to_local_when_redis_offline(self):
        """When Redis is offline, publish_event degrades safely to local delivery."""
        mgr = ConnectionManager()
        mgr.redis_mgr = MagicMock()
        mgr.redis_mgr.is_alive.return_value = False  # Redis offline

        mock_ws = AsyncMock(spec=WebSocket)
        await mgr.connect(mock_ws, {"email": "analyst@cyberai.io", "uid": "123", "role": "analyst"}, tenant_id="tenant-alpha")

        eid = await mgr.publish_event("threat_event", {"threat_score": 0.90}, tenant_id="tenant-alpha")

        assert eid is not None
        # Local WS client must receive the event via fallback
        mock_ws.send_text.assert_called_once()
        sent_data = json.loads(mock_ws.send_text.call_args[0][0])
        assert sent_data == {"threat_score": 0.90}

    @pytest.mark.asyncio
    async def test_no_credentials_in_published_envelope(self):
        """Envelope payload must not contain sensitive configuration or credentials."""
        mgr = ConnectionManager()
        mgr.redis_mgr = MagicMock()
        mgr.redis_mgr.is_alive.return_value = True
        
        published_payloads = []
        async def fake_publish(channel, msg_str):
            published_payloads.append(json.loads(msg_str))
        
        mgr.redis_mgr.client.publish = fake_publish

        await mgr.broadcast_incident_created({"incident_id": "INC-99", "severity": "HIGH"})

        assert len(published_payloads) == 1
        env = published_payloads[0]
        env_str = json.dumps(env)
        
        assert "password" not in env_str.lower()
        assert "secret_key" not in env_str.lower()
        assert "redis_password" not in env_str.lower()


# ============================================================
# 3. MULTI-WORKER REDIS PUB/SUB DISTRIBUTOR TESTS
# ============================================================

class TestMultiWorkerDistribution:
    """Simulate cross-worker Pub/Sub event delivery between two Gunicorn workers."""

    @pytest.mark.asyncio
    async def test_cross_worker_delivery_simulation(self):
        """
        Simulate Worker 1 publishing an event that Worker 2 receives via Pub/Sub.
        Worker 2 delivers to its connected local WebSocket client.
        """
        # Worker 1 (Publisher)
        worker1_mgr = ConnectionManager()
        
        # Worker 2 (Subscriber)
        worker2_mgr = ConnectionManager()
        worker2_ws = AsyncMock(spec=WebSocket)
        await worker2_mgr.connect(worker2_ws, {"email": "soc_analyst@cyberai.io", "uid": "w2", "role": "analyst"}, tenant_id="tenant-alpha")

        # Shared Redis channel bus simulation
        channel_bus = []

        async def worker1_publish(channel, msg_str):
            channel_bus.append(msg_str)

        worker1_mgr.redis_mgr = MagicMock()
        worker1_mgr.redis_mgr.is_alive.return_value = True
        worker1_mgr.redis_mgr.client.publish = worker1_publish

        # Worker 1 publishes an incident assignment update
        eid = await worker1_mgr.broadcast_incident_assigned("INC-404", "unassigned", "analyst_alice", tenant_id="tenant-alpha")

        assert len(channel_bus) == 1
        
        # Worker 2 consumes the message from Redis Pub/Sub channel
        received_envelope = json.loads(channel_bus[0])
        await worker2_mgr.handle_redis_event(received_envelope)

        # Worker 2's local WebSocket client receives the incident assignment message
        worker2_ws.send_text.assert_called_once()
        ws_msg = json.loads(worker2_ws.send_text.call_args[0][0])
        
        assert ws_msg["type"] == "incident_assigned"
        assert ws_msg["incident_id"] == "INC-404"
        assert ws_msg["data"]["new_assigned_to"] == "analyst_alice"

    @pytest.mark.asyncio
    async def test_duplicate_event_suppression_across_workers(self):
        """Worker 2 ignores identical event_id if received multiple times."""
        worker2_mgr = ConnectionManager()
        worker2_ws = AsyncMock(spec=WebSocket)
        await worker2_mgr.connect(worker2_ws, {"email": "soc@cyberai.io", "uid": "w2", "role": "analyst"}, tenant_id="tenant-alpha")

        envelope = {
            "event_type": "incident_created",
            "event_id": "duplicate-uuid-9999",
            "tenant_id": "tenant-alpha",
            "timestamp": "2026-08-13T12:00:00Z",
            "payload": {"type": "incident_created", "data": {"incident_id": "INC-777"}}
        }

        # Deliver first time -> accepted
        await worker2_mgr.handle_redis_event(envelope)
        assert worker2_ws.send_text.call_count == 1

        # Deliver second time with same event_id -> suppressed
        await worker2_mgr.handle_redis_event(envelope)
        assert worker2_ws.send_text.call_count == 1  # Still 1, not 2

    @pytest.mark.asyncio
    async def test_no_rebroadcast_loop(self):
        """handle_redis_event must not call publish_event to prevent infinite loops."""
        mgr = ConnectionManager()
        mgr.publish_event = AsyncMock()

        envelope = {
            "event_type": "threat_event",
            "event_id": "loop-test-111",
            "payload": {"threat_score": 0.5}
        }

        await mgr.handle_redis_event(envelope)
        
        # Must NOT publish back to Redis
        mgr.publish_event.assert_not_called()


# ============================================================
# 4. BACKWARD COMPATIBILITY & LIFECYCLE TESTS
# ============================================================

class TestBackwardCompatibilityAndLifecycle:
    """Verify all Phase 3D broadcast methods remain compatible and lifecycle works."""

    @pytest.mark.asyncio
    async def test_all_incident_broadcast_methods(self):
        """Verify created, updated, status_changed, assigned methods all format correctly."""
        mgr = ConnectionManager()
        published_events = []

        async def capture_publish(event_type, payload, event_id=None):
            published_events.append((event_type, payload))
            return "eid-123"

        mgr.publish_event = capture_publish

        await mgr.broadcast_incident_created({"incident_id": "INC-01"})
        await mgr.broadcast_incident_updated("INC-01", {"note": "investigating"})
        await mgr.broadcast_incident_status_changed("INC-01", "OPEN", "INVESTIGATING")
        await mgr.broadcast_incident_assigned("INC-01", "none", "bob")

        assert len(published_events) == 4
        assert published_events[0][0] == "incident_created"
        assert published_events[1][0] == "incident_updated"
        assert published_events[2][0] == "incident_status_changed"
        assert published_events[3][0] == "incident_assigned"

    @pytest.mark.asyncio
    async def test_listener_startup_and_shutdown_lifecycle(self):
        """start_pubsub_listener and stop_pubsub_listener start and cancel task cleanly."""
        mgr = ConnectionManager()
        mgr.redis_mgr = MagicMock()
        mgr.redis_mgr.is_alive.return_value = True

        mock_pubsub = AsyncMock()
        mock_pubsub.subscribe = AsyncMock()
        mock_pubsub.get_message = AsyncMock(return_value=None)
        mock_pubsub.unsubscribe = AsyncMock()
        mock_pubsub.close = AsyncMock()

        mock_conn = MagicMock()
        mock_conn.pubsub.return_value = mock_pubsub
        mgr.redis_mgr.client = mock_conn

        # Start listener
        await mgr.start_pubsub_listener()
        assert mgr._pubsub_task is not None
        assert not mgr._pubsub_task.done()

        # Calling start again should be a no-op
        await mgr.start_pubsub_listener()

        # Stop listener
        await mgr.stop_pubsub_listener()
        assert mgr._pubsub_task is None
