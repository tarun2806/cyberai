"""Server-side multi-tenant context, RBAC permissions, and scoped query helpers (Phase 4.3).

Never trusts client-supplied tenant IDs without verifying an active membership
in the database. Never creates implicit default tenants or exposes unowned
legacy records (tenant_id IS NULL).
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, FrozenSet, Optional

from sqlalchemy.orm import Query, Session

from ..db.models import Tenant, UserTenantMembership


class TenantRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


TENANT_PERMISSIONS: dict[TenantRole, FrozenSet[str]] = {
    TenantRole.OWNER: frozenset({
        "view_incidents", "create_incidents", "update_incidents",
        "view_evidence", "export_reports", "manage_members", "change_settings",
    }),
    TenantRole.ADMIN: frozenset({
        "view_incidents", "create_incidents", "update_incidents",
        "view_evidence", "export_reports", "manage_members", "change_settings",
    }),
    TenantRole.ANALYST: frozenset({
        "view_incidents", "create_incidents", "update_incidents",
        "view_evidence", "export_reports",
    }),
    TenantRole.VIEWER: frozenset({
        "view_incidents", "view_evidence",
    }),
}


class TenantAccessError(Exception):
    def __init__(self, message: str, status_code: int = 403) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    role: TenantRole
    tenant_type: str

    def has_permission(self, permission: str) -> bool:
        return permission in TENANT_PERMISSIONS.get(self.role, frozenset())

    def require_permission(self, permission: str) -> None:
        if not self.has_permission(permission):
            raise TenantAccessError(
                f"Role '{self.role.value}' lacks required permission '{permission}'.",
                status_code=403,
            )


def resolve_tenant_context(
    db: Session,
    user: Optional[dict[str, Any]],
    requested_tenant_id: Optional[str],
) -> TenantContext:
    """Resolve and strictly verify authenticated user's membership in a tenant."""
    if not user or not user.get("uid"):
        raise TenantAccessError("Authentication required.", status_code=401)
    if not requested_tenant_id or not isinstance(requested_tenant_id, str) or not requested_tenant_id.strip():
        raise TenantAccessError("Explicit valid tenant_id is required.", status_code=403)

    tid = requested_tenant_id.strip()
    uid = str(user["uid"])

    tenant = db.query(Tenant).filter(Tenant.id == tid, Tenant.is_active.is_(True)).first()
    if tenant is None:
        raise TenantAccessError("Tenant not found or inactive.", status_code=403)

    membership = (
        db.query(UserTenantMembership)
        .filter(
            UserTenantMembership.user_id == uid,
            UserTenantMembership.tenant_id == tid,
            UserTenantMembership.status == "active",
        )
        .first()
    )
    if membership is None:
        raise TenantAccessError("Active membership required for requested tenant.", status_code=403)

    try:
        role = TenantRole(membership.role.lower())
    except ValueError:
        role = TenantRole.VIEWER

    return TenantContext(
        tenant_id=tenant.id,
        user_id=uid,
        role=role,
        tenant_type=tenant.tenant_type,
    )


def scope_query_to_tenant(query: Query, model: Any, ctx: TenantContext) -> Query:
    """Strictly scope a SQLAlchemy query to ctx.tenant_id (excludes NULL legacy rows)."""
    if ctx is None or not ctx.tenant_id:
        raise TenantAccessError("Verified TenantContext is required.", status_code=403)
    return query.filter(model.tenant_id == ctx.tenant_id)


def assert_same_tenant(record_tenant_id: Optional[str], ctx: TenantContext) -> None:
    """Prevent cross-tenant reads, updates, deletes, or entity references."""
    if ctx is None or not ctx.tenant_id:
        raise TenantAccessError("Verified TenantContext is required.", status_code=403)
    if record_tenant_id is None or record_tenant_id != ctx.tenant_id:
        raise TenantAccessError("Cross-tenant access denied.", status_code=403)


def bind_evidence_tenant(evidence: Any, ctx: TenantContext) -> Any:
    """Bind trusted server-side tenant_id onto a CanonicalEvidence record."""
    if ctx is None or not ctx.tenant_id:
        raise TenantAccessError("Verified TenantContext required to bind evidence.", status_code=403)
    return evidence.model_copy(update={"tenant_id": ctx.tenant_id})


# ============================================================
# Phase 4 Centralized Multi-Tenant Security Services
# ============================================================

_SENSITIVE_AUDIT_KEYS = frozenset({
    "password", "passwd", "secret", "token", "access_token", "refresh_token",
    "id_token", "authorization", "api_key", "apikey", "private_key", "cookie",
})


class TenantMembershipService:
    """Authoritative database service for tenants and memberships."""

    @staticmethod
    def create_tenant(
        db: Session,
        *,
        tenant_id: str,
        name: str,
        slug: str,
        tenant_type: str = "organization",
        owner_user_id: Optional[str] = None,
    ) -> Tenant:
        if tenant_type not in ("personal", "organization"):
            raise TenantAccessError("Invalid tenant_type; must be 'personal' or 'organization'.", status_code=400)
        tenant = Tenant(
            id=tenant_id,
            name=name,
            slug=slug,
            tenant_type=tenant_type,
            is_active=True,
        )
        db.add(tenant)
        db.flush()
        if owner_user_id:
            db.add(UserTenantMembership(
                user_id=str(owner_user_id),
                tenant_id=tenant.id,
                role=TenantRole.OWNER.value,
                status="active",
            ))
            db.flush()
        return tenant

    @staticmethod
    def add_member(
        db: Session,
        *,
        tenant_id: str,
        user_id: str,
        role: TenantRole,
        actor_ctx: Optional[TenantContext] = None,
    ) -> UserTenantMembership:
        if actor_ctx is not None:
            actor_ctx.require_permission("manage_members")
            assert_same_tenant(tenant_id, actor_ctx)
        membership = UserTenantMembership(
            user_id=str(user_id),
            tenant_id=tenant_id,
            role=role.value,
            status="active",
        )
        db.add(membership)
        db.flush()
        return membership

    @staticmethod
    def revoke_member(
        db: Session,
        *,
        tenant_id: str,
        user_id: str,
        actor_ctx: Optional[TenantContext] = None,
    ) -> Optional[UserTenantMembership]:
        if actor_ctx is not None:
            actor_ctx.require_permission("manage_members")
            assert_same_tenant(tenant_id, actor_ctx)
        membership = (
            db.query(UserTenantMembership)
            .filter(
                UserTenantMembership.tenant_id == tenant_id,
                UserTenantMembership.user_id == str(user_id),
            )
            .first()
        )
        if membership is not None:
            membership.status = "revoked"
            db.flush()
        return membership

    @staticmethod
    def list_user_memberships(db: Session, user_id: str) -> list[dict[str, Any]]:
        rows = (
            db.query(UserTenantMembership, Tenant)
            .join(Tenant, Tenant.id == UserTenantMembership.tenant_id)
            .filter(
                UserTenantMembership.user_id == str(user_id),
                UserTenantMembership.status == "active",
                Tenant.is_active.is_(True),
            )
            .all()
        )
        return [
            {
                "tenant_id": tenant.id,
                "name": tenant.name,
                "slug": tenant.slug,
                "tenant_type": tenant.tenant_type,
                "role": membership.role,
                "status": membership.status,
            }
            for membership, tenant in rows
        ]


class TenantAuthorizationService:
    """Centralized authorization helper for REST, WebSocket, SOAR, and jobs."""

    @staticmethod
    def require_access(
        record_tenant_id: Optional[str],
        ctx: TenantContext,
        permission: Optional[str] = None,
    ) -> None:
        if permission:
            ctx.require_permission(permission)
        assert_same_tenant(record_tenant_id, ctx)

    @staticmethod
    def resolve_from_request(
        request: Any,
        db: Session,
        explicit_tenant_id: Optional[str] = None,
    ) -> TenantContext:
        user = getattr(getattr(request, "state", None), "user", None)
        header_tenant = None
        if getattr(request, "headers", None) is not None:
            header_tenant = request.headers.get("X-Tenant-ID") or request.headers.get("x-tenant-id")
        target = explicit_tenant_id or header_tenant
        if explicit_tenant_id and header_tenant and explicit_tenant_id.strip() != header_tenant.strip():
            raise TenantAccessError("Conflicting tenant identifiers in path and X-Tenant-ID header.", status_code=403)
        return resolve_tenant_context(db, user, target)


def resolve_scoped_tenant(request: Any, db: Session) -> Optional[TenantContext]:
    """Resolve tenant context from the X-Tenant-ID header when present.

    Returns None when no tenant header is supplied (legacy/unscoped mode).
    Raises TenantAccessError when a header IS supplied but membership
    verification fails — callers must convert to HTTP 401/403.
    """
    headers = getattr(request, "headers", None)
    header = headers.get("x-tenant-id") if headers is not None else None
    if not header:
        return None
    return TenantAuthorizationService.resolve_from_request(request, db)


def resolve_ingestion_tenant(request: Any, db: Session) -> Optional[TenantContext]:
    """Resolve and attach verified TenantContext for ingestion/analysis routes.

    - If X-Tenant-ID is supplied: ALWAYS verify active DB membership (401/403 on failure).
    - Never trusts client-supplied tenant_id without DB verification.
    - If X-Tenant-ID is omitted:
      * In production: fails closed with 403 (explicit tenant context required).
      * In non-production: returns None only for legacy unscoped compatibility (never
        invents a fake tenant or picks arbitrarily among multiple memberships).
    """
    from ..config.settings import settings

    ctx = resolve_scoped_tenant(request, db)
    if ctx is None:
        if settings.is_production:
            raise TenantAccessError("Explicit valid X-Tenant-ID header is required.", status_code=403)
        return None

    state = getattr(request, "state", None)
    if state is not None:
        state.tenant_context = ctx
        user = getattr(state, "user", None)
        if isinstance(user, dict):
            user["tenant_id"] = ctx.tenant_id
            user["tenant_role"] = ctx.role.value
    return ctx


class TenantScopedRepository:
    """Generic repository helpers enforcing strict tenant_id filtering."""

    @staticmethod
    def list_scoped(
        db: Session,
        model: Any,
        ctx: TenantContext,
        *,
        limit: int = 50,
        offset: int = 0,
        order_by: Any = None,
    ) -> list[Any]:
        q = scope_query_to_tenant(db.query(model), model, ctx)
        if order_by is not None:
            q = q.order_by(order_by)
        return q.offset(max(offset, 0)).limit(min(max(limit, 1), 200)).all()

    @staticmethod
    def get_scoped_by_attr(
        db: Session,
        model: Any,
        attr_name: str,
        value: Any,
        ctx: TenantContext,
    ) -> Optional[Any]:
        attr = getattr(model, attr_name)
        q = scope_query_to_tenant(db.query(model).filter(attr == value), model, ctx)
        return q.first()


class TenantAwareAuditService:
    """Sanitized, tenant-tagged audit logging wrapper over Auditor."""

    @staticmethod
    def sanitize_payload(data: Optional[dict[str, Any]]) -> dict[str, Any]:
        if not data:
            return {}
        clean: dict[str, Any] = {}
        for k, v in data.items():
            if str(k).lower() in _SENSITIVE_AUDIT_KEYS:
                clean[k] = "[REDACTED]"
            elif isinstance(v, dict):
                clean[k] = TenantAwareAuditService.sanitize_payload(v)
            else:
                clean[k] = v
        return clean

    @staticmethod
    def record_event(
        event_name: str,
        *,
        db: Optional[Session] = None,
        ctx: Optional[TenantContext] = None,
        tenant_id: Optional[str] = None,
        actor_id: Optional[str] = None,
        actor_email: Optional[str] = None,
        resource: Optional[str] = None,
        request_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        success: bool = True,
        extra: Optional[dict[str, Any]] = None,
        commit: bool = True,
    ) -> dict[str, Any]:
        from ..core.audit_logger import Auditor

        resolved_tid = ctx.tenant_id if ctx is not None else tenant_id
        resolved_actor = ctx.user_id if ctx is not None else actor_id
        sanitized_extra = TenantAwareAuditService.sanitize_payload(extra)
        if resolved_tid:
            sanitized_extra["tenant_id"] = resolved_tid
        if request_id:
            sanitized_extra["request_id"] = request_id
        sanitized_extra["outcome"] = "SUCCESS" if success else "DENIED"

        metadata = {
            "user_id": resolved_actor,
            "user_email": actor_email,
            "resource": resource,
            "request_id": request_id,
            "ip_address": ip_address,
            "success": success,
            "tenant_id": resolved_tid,
        }
        Auditor.log_event(event_name, metadata, db=db, extra=sanitized_extra, commit=commit)
        return sanitized_extra
