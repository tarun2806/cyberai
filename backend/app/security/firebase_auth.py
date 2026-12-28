"""
Firebase Authentication Middleware for FastAPI.

Verifies Firebase ID tokens and extracts user context.
Attaches authenticated user to request.state.user.
"""

import logging
import os
from typing import Optional, Dict, Any

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

import firebase_admin
from firebase_admin import credentials, auth
from firebase_admin.auth import InvalidIdTokenError, ExpiredIdTokenError, RevokedIdTokenError


logger = logging.getLogger("Cyberai.Auth")

# --- Firebase Admin SDK Singleton Initialization ---
_firebase_app: Optional[firebase_admin.App] = None
_firebase_ready: bool = False
_firebase_error: Optional[str] = None


def is_firebase_ready() -> bool:
    """Return True when Firebase Admin SDK is configured and ready."""
    return _firebase_ready


def get_firebase_status() -> Dict[str, Any]:
    """Return safe Firebase configuration status (no secrets)."""
    return {
        "configured": _firebase_ready,
        "error": _firebase_error,
    }


def configure_firebase() -> bool:
    """
    Initialize Firebase Admin SDK from environment configuration.
    Returns True on success, False on failure with a safe error message stored.
    """
    global _firebase_app, _firebase_ready, _firebase_error

    if _firebase_ready and _firebase_app is not None:
        return True

    from ..config.settings import settings

    try:
        emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
        if emulator_host and settings.ENVIRONMENT.lower() != "production":
            project_id = os.getenv("FIREBASE_PROJECT_ID", "demo-cyberai")
            _firebase_app = firebase_admin.initialize_app(options={"projectId": project_id})
            _firebase_ready = True
            _firebase_error = None
            logger.info(f"[Firebase Auth] Admin SDK initialized in EMULATOR mode (project={project_id}).")
            return True

        if settings.FIREBASE_CREDENTIALS_PATH:
            cred_path = settings.FIREBASE_CREDENTIALS_PATH
            if not os.path.isfile(cred_path):
                _firebase_error = (
                    "Firebase credentials file not found at the configured FIREBASE_CREDENTIALS_PATH."
                )
                logger.error(f"[Firebase Auth] {_firebase_error}")
                return False
            cred = credentials.Certificate(cred_path)
        else:
            cred = credentials.ApplicationDefault()

        _firebase_app = firebase_admin.initialize_app(cred)
        _firebase_ready = True
        _firebase_error = None
        logger.info("[Firebase Auth] Admin SDK initialized successfully.")
        return True
    except Exception as e:
        _firebase_ready = False
        _firebase_error = (
            "Firebase authentication is not configured. "
            "Set FIREBASE_CREDENTIALS_PATH or GOOGLE_APPLICATION_CREDENTIALS."
        )
        logger.error(
            f"[Firebase Auth] Failed to initialize Admin SDK: {type(e).__name__}"
        )
        return False


def get_firebase_app() -> firebase_admin.App:
    """
    Returns the Firebase Admin App instance.
    Raises RuntimeError when Firebase is not configured.
    """
    if not _firebase_ready or _firebase_app is None:
        raise RuntimeError(_firebase_error or "Firebase Admin SDK is not initialized.")
    return _firebase_app


# --- Public Paths (No Auth Required) ---
PUBLIC_PATHS = frozenset([
    "/docs",
    "/openapi.json",
    "/redoc",
    "/health",
    "/api/health",
])


def is_public_path(path: str) -> bool:
    """Check if the request path is publicly accessible."""
    return path in PUBLIC_PATHS or path.startswith("/docs") or path.startswith("/openapi") or path.startswith("/api/health") or path.startswith("/health")


def verify_firebase_token(id_token: str) -> Dict[str, Any]:
    """
    Verifies a Firebase ID token and returns the decoded claims.

    Raises:
        HTTPException: If Firebase is not configured or token is invalid.
    """
    if not is_firebase_ready():
        raise HTTPException(
            status_code=503,
            detail=_firebase_error or "Authentication service unavailable. Firebase is not configured.",
        )

    try:
        get_firebase_app()
        decoded_token = auth.verify_id_token(id_token, check_revoked=True)
        return decoded_token
    except ExpiredIdTokenError:
        raise HTTPException(status_code=401, detail="Token expired. Please sign in again.")
    except RevokedIdTokenError:
        raise HTTPException(status_code=401, detail="Token revoked. Please sign in again.")
    except InvalidIdTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"[Firebase Auth] Token verification failed: {type(e).__name__}")
        raise HTTPException(status_code=401, detail="Authentication failed.")


def extract_user_context(decoded_token: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extracts relevant user context from decoded Firebase token.
    """
    firebase_info = decoded_token.get("firebase", {})
    sign_in_provider = firebase_info.get("sign_in_provider", "unknown")

    return {
        "uid": decoded_token.get("uid"),
        "email": decoded_token.get("email"),
        "verified": decoded_token.get("email_verified", False),
        "provider": sign_in_provider,
    }


class FirebaseAuthMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware that validates Firebase Authentication tokens.

    - Extracts Bearer token from Authorization header
    - Verifies token with Firebase Admin SDK
    - Attaches user context to request.state.user
    - Returns 401/503 for unauthorized or misconfigured auth
    """

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        if is_public_path(request.url.path):
            return await call_next(request)

        if request.headers.get("upgrade", "").lower() == "websocket":
            return await call_next(request)

        if not is_firebase_ready():
            logger.warning(
                f"[Firebase Auth] Rejecting request to {request.url.path}: Firebase not configured."
            )
            return JSONResponse(
                status_code=503,
                content={
                    "detail": _firebase_error
                    or "Authentication service unavailable. Firebase is not configured.",
                },
            )

        auth_header = request.headers.get("Authorization")

        if not auth_header:
            logger.debug(f"[Firebase Auth] Missing Authorization header for {request.url.path}")
            return JSONResponse(
                status_code=401,
                content={"detail": "Authorization header required."},
            )

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            logger.debug("[Firebase Auth] Invalid Authorization header format.")
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid Authorization header format. Use: Bearer <token>"},
            )

        id_token = parts[1]

        try:
            decoded_token = verify_firebase_token(id_token)
            user_context = extract_user_context(decoded_token)
            request.state.user = user_context
            logger.debug(f"[Firebase Auth] Authenticated user: {user_context.get('uid')}")

        except HTTPException as e:
            import json as json_lib
            error_log = {
                "event": "AUTH_FAILURE",
                "endpoint": request.url.path,
                "error": e.detail,
                "status_code": e.status_code,
                "ip_address": request.client.host if request.client else "unknown",
            }
            logger.warning(f"AUDIT_FAILURE: {json_lib.dumps(error_log)}")
            return JSONResponse(status_code=e.status_code, content={"detail": e.detail})

        response = await call_next(request)
        return response
