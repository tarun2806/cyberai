"""
Role-Based Access Control (RBAC) for CyberAI Backend.

Provides role lookup and authorization dependencies for FastAPI endpoints.
"""

import logging
from enum import Enum
from typing import List, Optional
from functools import lru_cache

from fastapi import Request, HTTPException, Depends
import yaml
import os

logger = logging.getLogger("Cyberai.RBAC")


class Role(str, Enum):
    """System roles with hierarchical permissions."""
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"
    AGENT = "agent"


# Role hierarchy: higher roles inherit lower role permissions
ROLE_HIERARCHY = {
    Role.ADMIN: [Role.ADMIN, Role.ANALYST, Role.VIEWER, Role.AGENT],
    Role.ANALYST: [Role.ANALYST, Role.VIEWER],
    Role.VIEWER: [Role.VIEWER],
    Role.AGENT: [Role.AGENT],
}


@lru_cache(maxsize=1)
def load_role_mappings() -> dict:
    """
    Load email -> role mappings from system.yaml.
    Cached for performance.
    """
    config_path = os.path.join(
        os.path.dirname(__file__), 
        "..", 
        "config", 
        "system.yaml"
    )
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
            
        # Get role mappings from config
        rbac_config = config.get('rbac', {})
        role_mappings = rbac_config.get('users', {})
        
        logger.info(f"[RBAC] Loaded {len(role_mappings)} role mappings from config.")
        return role_mappings
        
    except FileNotFoundError:
        logger.warning("[RBAC] Config file not found. Using empty role mappings.")
        return {}
    except Exception as e:
        logger.error(f"[RBAC] Failed to load role mappings: {e}")
        return {}


def get_user_role(email: Optional[str]) -> Role:
    """
    Get the role for a user by email.
    Returns viewer role as default if email not found.
    
    Args:
        email: User's email address
        
    Returns:
        User's role (defaults to viewer)
    """
    if not email:
        return Role.VIEWER
    
    role_mappings = load_role_mappings()
    role_str = role_mappings.get(email, "viewer").lower()
    
    try:
        return Role(role_str)
    except ValueError:
        logger.warning(f"[RBAC] Invalid role '{role_str}' for {email}. Defaulting to viewer.")
        return Role.VIEWER


def get_current_user_role(request: Request) -> Role:
    """
    Extract role from the authenticated user in request.state.
    
    Args:
        request: FastAPI Request object
        
    Returns:
        User's role
    """
    user = getattr(request.state, 'user', None)
    
    if not user:
        # No authenticated user
        return Role.VIEWER
    
    email = user.get('email')
    role = get_user_role(email)
    
    # Attach role to user object for downstream use
    user['role'] = role.value
    
    return role


def require_roles(allowed_roles: List[Role]):
    """
    FastAPI dependency that enforces role-based access control.
    
    Usage:
        @router.get("/admin-only", dependencies=[Depends(require_roles([Role.ADMIN]))])
        async def admin_endpoint():
            ...
    
    Args:
        allowed_roles: List of roles that can access the endpoint
        
    Returns:
        FastAPI dependency function
    """
    async def role_checker(request: Request):
        user = getattr(request.state, 'user', None)
        
        if not user:
            logger.warning(f"[RBAC] Unauthenticated access attempt to {request.url.path}")
            raise HTTPException(
                status_code=403,
                detail="Access denied. Authentication required."
            )
        
        email = user.get('email', 'unknown')
        user_role = get_user_role(email)
        
        # Attach role to user for downstream use
        user['role'] = user_role.value
        
        # Check if user's role (or inherited roles) is in allowed_roles
        user_permissions = ROLE_HIERARCHY.get(user_role, [user_role])
        
        has_access = any(role in allowed_roles for role in user_permissions)
        
        if not has_access:
            import json as json_lib
            error_log = {
                "event": "RBAC_VIOLATION",
                "user": email,
                "role": user_role.value,
                "endpoint": request.url.path,
                "required_roles": [r.value for r in allowed_roles],
                "ip_address": request.client.host if request.client else "unknown"
            }
            logger.warning(f"AUDIT_FAILURE: {json_lib.dumps(error_log)}")
            raise HTTPException(
                status_code=403,
                detail=f"Access denied. Required role: {', '.join(r.value for r in allowed_roles)}. Your role: {user_role.value}"
            )
        
        logger.debug(f"[RBAC] Access granted: {email} ({user_role.value}) -> {request.url.path}")
        return user_role
    
    return role_checker


# Convenience dependencies for common role checks
require_admin = require_roles([Role.ADMIN])
require_analyst = require_roles([Role.ADMIN, Role.ANALYST])
require_viewer = require_roles([Role.ADMIN, Role.ANALYST, Role.VIEWER])
require_agent = require_roles([Role.ADMIN, Role.AGENT])


def clear_role_cache():
    """Clear the role mappings cache. Call after config updates."""
    load_role_mappings.cache_clear()
    logger.info("[RBAC] Role mappings cache cleared.")
