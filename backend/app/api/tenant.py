"""Phase 4 Multi-Tenant REST API Router (/api/tenants/...).

Every endpoint enforces server-side authentication, active tenant membership,
RBAC permissions, strict tenant_id query scoping, IDOR protection, and
sanitized tenant-tagged audit logging.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..core.incident_manager import IncidentManager
from ..core.incident_search import search_incidents
from ..core.soar.schemas import SOARActionRequest
from ..core.soar.service import SOARService
from ..db.models import AuditLog, Incident, SOARAction, ThreatEvent
from ..db.session import get_db
from ..security.tenant_context import (
    TenantAccessError,
    TenantAuthorizationService,
    TenantAwareAuditService,
    TenantMembershipService,
    TenantScopedRepository,
    scope_query_to_tenant,
)

router = APIRouter()


class TenantNoteCreateRequest(BaseModel):
    content: str


def _resolve_or_raise(request: Request, db: Session, tenant_id: str):
    try:
        return TenantAuthorizationService.resolve_from_request(
            request, db, explicit_tenant_id=tenant_id
        )
    except TenantAccessError as err:
        user = getattr(getattr(request, "state", None), "user", None) or {}
        TenantAwareAuditService.record_event(
            "TENANT_ACCESS_DENIED",
            db=db,
            tenant_id=tenant_id,
            actor_id=user.get("uid"),
            actor_email=user.get("email"),
            resource=request.url.path if getattr(request, "url", None) else tenant_id,
            success=False,
            extra={"reason": err.message},
        )
        raise HTTPException(status_code=err.status_code, detail=err.message)


@router.get("/me/memberships")
async def list_my_memberships(request: Request, db: Session = Depends(get_db)):
    user = getattr(getattr(request, "state", None), "user", None)
    if not user or not user.get("uid"):
        raise HTTPException(status_code=401, detail="Authentication required.")
    return {
        "user_id": str(user["uid"]),
        "memberships": TenantMembershipService.list_user_memberships(db, str(user["uid"])),
    }


@router.get("/{tenant_id}/incidents")
async def list_tenant_incidents(
    tenant_id: str,
    request: Request,
    q: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    ctx.require_permission("view_incidents")
    return search_incidents(
        db,
        tenant_id=ctx.tenant_id,
        q=q,
        severity=severity,
        status=status,
        page=page,
        page_size=page_size,
    )


@router.get("/{tenant_id}/incidents/{incident_id}")
async def get_tenant_incident(
    tenant_id: str,
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    ctx.require_permission("view_incidents")
    incident = TenantScopedRepository.get_scoped_by_attr(
        db, Incident, "incident_id", incident_id, ctx
    )
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {
        "incident_id": incident.incident_id,
        "tenant_id": incident.tenant_id,
        "status": incident.status,
        "severity": incident.severity,
        "primary_threat_type": incident.primary_threat_type,
        "source_ip": incident.source_ip,
        "aggregate_score": incident.aggregate_score,
        "event_count": incident.event_count,
    }


@router.post("/{tenant_id}/incidents/{incident_id}/notes")
async def add_tenant_incident_note(
    tenant_id: str,
    incident_id: str,
    body: TenantNoteCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    try:
        ctx.require_permission("update_incidents")
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    user = getattr(getattr(request, "state", None), "user", None) or {}
    mgr = IncidentManager()
    try:
        note = mgr.add_note(
            incident_id=incident_id,
            content=body.content,
            author=user.get("email") or ctx.user_id,
            db=db,
            tenant_id=ctx.tenant_id,
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found")
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)

    TenantAwareAuditService.record_event(
        "INCIDENT_NOTE_ADDED",
        db=db,
        ctx=ctx,
        actor_email=user.get("email"),
        resource=f"incident:{incident_id}",
        extra={"note_id": note["id"]},
    )
    return note


@router.get("/{tenant_id}/events")
async def list_tenant_events(
    tenant_id: str,
    request: Request,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    ctx.require_permission("view_evidence")
    rows = TenantScopedRepository.list_scoped(
        db, ThreatEvent, ctx, limit=limit, offset=offset, order_by=ThreatEvent.id.desc()
    )
    return {
        "tenant_id": ctx.tenant_id,
        "items": [
            {
                "id": r.id,
                "tenant_id": r.tenant_id,
                "incident_id": r.incident_id,
                "severity": r.severity,
                "threat_score": r.threat_score,
                "threat_type": r.threat_type,
                "source_ip": r.source_ip,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            }
            for r in rows
        ],
    }


@router.get("/{tenant_id}/soar/actions")
async def list_tenant_soar_actions(
    tenant_id: str,
    request: Request,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    ctx.require_permission("view_incidents")
    rows = TenantScopedRepository.list_scoped(
        db, SOARAction, ctx, limit=limit, order_by=SOARAction.id.desc()
    )
    return {
        "tenant_id": ctx.tenant_id,
        "items": [
            {
                "action_id": r.action_id,
                "tenant_id": r.tenant_id,
                "incident_id": r.incident_id,
                "playbook_id": r.playbook_id,
                "status": r.status,
                "dry_run": r.dry_run,
            }
            for r in rows
        ],
    }


@router.post("/{tenant_id}/incidents/{incident_id}/soar/actions")
async def create_tenant_soar_action(
    tenant_id: str,
    incident_id: str,
    body: SOARActionRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    try:
        ctx.require_permission("update_incidents")
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    user = getattr(getattr(request, "state", None), "user", None) or {}
    svc = SOARService()
    return await svc.create_action(
        incident_id=incident_id,
        request=body,
        user_email=user.get("email") or ctx.user_id,
        db=db,
        tenant_ctx=ctx,
    )


@router.get("/{tenant_id}/audit")
async def list_tenant_audit_logs(
    tenant_id: str,
    request: Request,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    ctx = _resolve_or_raise(request, db, tenant_id)
    try:
        ctx.require_permission("export_reports")
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    # Prefer the indexed tenant_id column; legacy rows (tenant_id IS NULL) may
    # still carry tenant scope inside metadata JSON — check both, bounded scan.
    from sqlalchemy import or_
    rows = (
        db.query(AuditLog)
        .filter(or_(AuditLog.tenant_id == ctx.tenant_id, AuditLog.tenant_id.is_(None)))
        .order_by(AuditLog.id.desc())
        .limit(min(max(limit * 4, 50), 400))
        .all()
    )
    scoped = [
        {
            "id": r.id,
            "tenant_id": r.tenant_id,
            "user_id": r.user_id,
            "action": r.action,
            "resource": r.resource,
            "success": r.success,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            "metadata": TenantAwareAuditService.sanitize_payload(r.metadata_),
        }
        for r in rows
        if r.tenant_id == ctx.tenant_id
        or (r.tenant_id is None and isinstance(r.metadata_, dict) and r.metadata_.get("tenant_id") == ctx.tenant_id)
    ][:limit]
    return {"tenant_id": ctx.tenant_id, "items": scoped}
