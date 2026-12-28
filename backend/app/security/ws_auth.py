"""
WebSocket Authentication for CyberAI.
Verifies Firebase ID tokens provided via the Sec-WebSocket-Protocol header.
This protects against token exposure in logs and browser history.
"""

import logging
from typing import Optional, Dict, Any
from fastapi import WebSocket, status

from .firebase_auth import verify_firebase_token, extract_user_context
from .rbac import get_user_role, Role

logger = logging.getLogger("Cyberai.WSAuth")

async def get_ws_authenticated_user(websocket: WebSocket) -> Optional[tuple[Dict[str, Any], str]]:
    """
    Authenticates a WebSocket connection using a Firebase ID token 
    passed in the Sec-WebSocket-Protocol header.
    Format: Sec-WebSocket-Protocol: bearer, <token>
    
    Returns:
        (user_context, "bearer") tuple if authenticated and authorized.
        None if authentication or authorization fails.
    """
    protocol_header = websocket.headers.get("sec-websocket-protocol")
    
    if not protocol_header:
        logger.warning(f"[WS Auth] Missing Sec-WebSocket-Protocol for connection from {websocket.client}")
        # Must accept before closing to send a close code in some environments
        await websocket.accept() 
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    
    # Protocol is expected to be "bearer, <token>"
    # Browser sends this as a comma-separated list if multiple subprotocols are requested
    parts = [p.strip() for p in protocol_header.split(',')]
    if len(parts) < 2 or parts[0].lower() != "bearer":
        logger.warning("[WS Auth] Invalid Sec-WebSocket-Protocol format. Expected 'bearer, <token>'.")
        await websocket.accept()
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
        
    token = parts[1]
    
    try:
        # 1. Verify Firebase Token (No logging of the token itself)
        # Token verification handles expiration and signature
        decoded_token = verify_firebase_token(token)
        user_context = extract_user_context(decoded_token)
        
        # 2. Get and Enforce Role
        email = user_context.get("email")
        role = get_user_role(email)
        user_context["role"] = role
        
        # 3. RBAC Check (Allow Viewers read-only access to the stream)
        # All authenticated system roles (Admin, Analyst, Agent, Viewer) are allowed.
        allowed_roles = [Role.ADMIN, Role.ANALYST, Role.AGENT, Role.VIEWER]
        if role not in allowed_roles:
            logger.warning(f"[WS Auth] RBAC denied for authorized user (role: {role})")
            await websocket.accept()
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return None
            
        logger.info(f"[WS Auth] WebSocket authenticated for role: {role} (User: {email})")
        # Return "bearer" as the selected subprotocol
        return user_context, "bearer"
        
    except Exception as e:
        logger.error(f"[WS Auth] Authentication failure: {type(e).__name__}")
        try:
            # Informative close
            await websocket.accept()
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        except Exception:
            pass
        return None


async def get_ws_authenticated_tenant_user(
    websocket: WebSocket,
    db: Any,
    requested_tenant_id: Optional[str],
) -> Optional[tuple[Dict[str, Any], Any, str]]:
    """Authenticate a WebSocket connection AND verify active membership in requested_tenant_id."""
    from .tenant_context import TenantAccessError, resolve_tenant_context

    auth_result = await get_ws_authenticated_user(websocket)
    if not auth_result:
        return None
    user_context, protocol = auth_result
    try:
        tenant_ctx = resolve_tenant_context(db, user_context, requested_tenant_id)
    except TenantAccessError as err:
        logger.warning(f"[WS Auth] Tenant membership denied: {err.message}")
        try:
            await websocket.accept()
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        except Exception:
            pass
        return None
    user_context["tenant_id"] = tenant_ctx.tenant_id
    return user_context, tenant_ctx, protocol
