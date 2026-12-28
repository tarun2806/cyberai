"""Phase 7.2 — Tenant-Scoped Canonical Evidence REST API.

All endpoints derive and verify tenant membership strictly via
TenantAuthorizationService; client-supplied tenant IDs are never trusted alone.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..core.evidence_service import EvidenceService
from ..db.session import get_db
from ..security.tenant_context import (
    TenantAccessError,
    TenantAuthorizationService,
    TenantAwareAuditService,
)

router = APIRouter()


def _resolve_tenant(request: Request, db: Session, tenant_id: str):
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


@router.get("/{tenant_id}/evidence")
async def list_tenant_evidence(
    tenant_id: str,
    request: Request,
    module: Optional[str] = None,
    incident_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    _resolve_tenant(request, db, tenant_id)
    svc = EvidenceService(db)
    items, total = svc.list_for_tenant(
        tenant_id,
        source_module=module,
        incident_id=incident_id,
        analysis_status=status,
        limit=limit,
        offset=offset,
    )
    return {
        "evidence": [svc.serialize(r) for r in items],
        "total": total,
        "limit": max(1, min(int(limit), 200)),
        "offset": max(0, int(offset)),
    }


@router.get("/{tenant_id}/evidence/summary")
async def tenant_evidence_summary(
    tenant_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    _resolve_tenant(request, db, tenant_id)
    return EvidenceService(db).summary_for_tenant(tenant_id)


@router.get("/{tenant_id}/evidence/incident/{incident_id}")
async def list_incident_evidence(
    tenant_id: str,
    incident_id: str,
    request: Request,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    _resolve_tenant(request, db, tenant_id)
    svc = EvidenceService(db)
    items, total = svc.list_for_tenant(
        tenant_id,
        incident_id=incident_id,
        limit=limit,
        offset=offset,
    )
    return {
        "incident_id": incident_id,
        "evidence": [svc.serialize(r) for r in items],
        "total": total,
    }


@router.get("/{tenant_id}/evidence/{evidence_id}")
async def get_tenant_evidence(
    tenant_id: str,
    evidence_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    _resolve_tenant(request, db, tenant_id)
    svc = EvidenceService(db)
    record = svc.get_by_id(evidence_id, tenant_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return svc.serialize(record)
