"""Regression test for tenant-bound /ws/threat-stream WebSocket endpoint."""
from __future__ import annotations

import asyncio
import json

import pytest
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.websockets import WebSocketDisconnect as StarletteWSDisconnect

from app.db.models import Base
from app.db.session import get_db
from app.security.tenant_context import TenantMembershipService
from app.security.ws_auth import get_ws_authenticated_tenant_user
from app.websocket_manager import ConnectionManager


def test_ws_threat_stream_enforces_tenant_membership_and_isolation(monkeypatch):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    TenantMembershipService.create_tenant(db, tenant_id="ws-tenant-a", name="A", slug="a", owner_user_id="ws-user-a")
    TenantMembershipService.create_tenant(db, tenant_id="ws-tenant-b", name="B", slug="b", owner_user_id="ws-user-b")
    db.commit()

    # Map deterministic test bearer tokens to user identities via existing ws_auth verifier hook
    def fake_verify(token: str):
        if token == "tok-a":
            return {"uid": "ws-user-a", "email": "a@ws.test", "email_verified": True}
        if token == "tok-b":
            return {"uid": "ws-user-b", "email": "b@ws.test", "email_verified": True}
        raise ValueError("invalid token")

    monkeypatch.setattr("app.security.ws_auth.verify_firebase_token", fake_verify)
    monkeypatch.setattr("app.security.ws_auth.get_user_role", lambda _email: __import__("app.security.rbac", fromlist=["Role"]).Role.ANALYST)

    local_mgr = ConnectionManager()
    app = FastAPI()

    def override_db():
        yield db

    @app.websocket("/ws/threat-stream")
    async def ws_route(websocket: WebSocket, s=Depends(get_db)):
        tid = websocket.query_params.get("tenant_id")
        res = await get_ws_authenticated_tenant_user(websocket, s, tid)
        if not res:
            return
        user_info, tenant_ctx, proto = res
        await websocket.accept(subprotocol=proto)
        await local_mgr.connect(websocket, user_info, tenant_id=tenant_ctx.tenant_id)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            local_mgr.disconnect(websocket)

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # 1. Cross-tenant join rejected with WS 1008
        with pytest.raises(StarletteWSDisconnect):
            with client.websocket_connect(
                "/ws/threat-stream?tenant_id=ws-tenant-b",
                headers={"sec-websocket-protocol": "bearer, tok-a"},
            ) as ws_bad:
                ws_bad.receive_text()

        # 2. Invalid token rejected with WS 1008
        with pytest.raises(StarletteWSDisconnect):
            with client.websocket_connect(
                "/ws/threat-stream?tenant_id=ws-tenant-a",
                headers={"sec-websocket-protocol": "bearer, bad-tok"},
            ) as ws_inv:
                ws_inv.receive_text()

        # 3. Authorized A and B connect simultaneously & receive ONLY their own tenant's events
        with client.websocket_connect(
            "/ws/threat-stream?tenant_id=ws-tenant-a",
            headers={"sec-websocket-protocol": "bearer, tok-a"},
        ) as ws_a, client.websocket_connect(
            "/ws/threat-stream?tenant_id=ws-tenant-b",
            headers={"sec-websocket-protocol": "bearer, tok-b"},
        ) as ws_b:
            assert len(local_mgr.tenant_rooms.get("ws-tenant-a", ())) == 1
            assert len(local_mgr.tenant_rooms.get("ws-tenant-b", ())) == 1

            asyncio.run(local_mgr.handle_redis_event({
                "event_id": "EVT-WS-A-UNIQUE",
                "tenant_id": "ws-tenant-a",
                "payload": {"id": "EVT-WS-A-UNIQUE", "tenant_id": "ws-tenant-a"},
            }))
            asyncio.run(local_mgr.handle_redis_event({
                "event_id": "EVT-WS-B-UNIQUE",
                "tenant_id": "ws-tenant-b",
                "payload": {"id": "EVT-WS-B-UNIQUE", "tenant_id": "ws-tenant-b"},
            }))

            msg_a = json.loads(ws_a.receive_text())
            msg_b = json.loads(ws_b.receive_text())
            assert msg_a["id"] == "EVT-WS-A-UNIQUE"
            assert msg_b["id"] == "EVT-WS-B-UNIQUE"

        # 4. Disconnecting cleans up rooms
        assert "ws-tenant-a" not in local_mgr.tenant_rooms
        assert "ws-tenant-b" not in local_mgr.tenant_rooms
    finally:
        db.close()
        engine.dispose()
