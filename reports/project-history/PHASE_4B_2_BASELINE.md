# CYBERAI — PHASE 4B.2 WEBSOCKET BASELINE AUDIT

**Date:** August 13, 2026  
**Auditor:** CyberAI System Architecture Auditor (Antigravity AI)  

---

## 1. Current WebSocket Architecture

Currently, WebSocket state and connections are managed in `backend/app/websocket_manager.py` by `ConnectionManager`.

- **Connection Storage:** Connections are stored in-process in `self.active_connections: Dict[WebSocket, Dict[str, Any]]`.
- **Broadcast Origin Points:**
  1. `analyze_event` in `backend/app/main.py`: `await manager.broadcast(result)`
  2. `create_incident` in `backend/app/api/incident.py`: `await manager.broadcast_incident_created(inc_dict)`
  3. `update_incident_status` in `backend/app/api/incident.py`: `await manager.broadcast_incident_status_changed(...)`
  4. `assign_incident` in `backend/app/api/incident.py`: `await manager.broadcast_incident_assigned(...)`
  5. `add_incident_note` in `backend/app/api/incident.py`: `await manager.broadcast_incident_updated(...)`
- **Events Broadcast:**
  - Raw threat analysis results (dict with `threat_score`, `severity`, `explanation`, `source_ip`, etc.)
  - `incident_created`
  - `incident_updated`
  - `incident_status_changed`
  - `incident_assigned`

---

## 2. Identified Multi-Worker Vulnerability

Because `active_connections` is an in-memory dictionary in Python process memory, running FastAPI under Gunicorn with multiple worker processes (e.g. 4 workers) creates separate connection registries per process worker.

If worker worker-1 receives an API request or threat detection, its call to `manager.broadcast()` only sends text to WebSockets connected to worker-1. WebSockets connected to worker-2, worker-3, or worker-4 will **never receive the message**.

---

## 3. Redis Access & Lifecycle

- **Redis Manager:** Singleton `RedisClient` in `backend/app/core/redis_client.py` using `redis.asyncio`.
- **Lifecycle Hooks:** `startup_event` in `main.py` connects to Redis (`await redis_client.connect()`), and `shutdown_event` disconnects (`await redis_client.disconnect()`).
- **Pub/Sub Channel Design Target:** `cyberai:ws:events`.

---

## 4. Requirement for Phase 4B.2 Implementation

1. Extend `ConnectionManager` in `websocket_manager.py` to maintain a Pub/Sub Redis listener task (`self._pubsub_task`).
2. Wrap broadcast events in a structured envelope with a unique `event_id` (UUID4).
3. Implement bounded in-memory deduplication cache (`_RecentEventCache`) to suppress duplicate deliveries.
4. When any worker triggers a broadcast, it publishes the envelope to Redis channel `cyberai:ws:events`.
5. The Pub/Sub listener task on every worker receives the envelope, checks local deduplication, and broadcasts to its local connected WebSockets.
6. Prevent rebroadcast loops: messages consumed from Redis are delivered locally only, never re-published to Redis.
7. Graceful degradation: If Redis is unavailable, manager degrades gracefully to local-worker broadcast without crashing the worker or throwing uncaught exceptions.
