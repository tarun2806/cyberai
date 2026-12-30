"""
Incident API - Phase 3D.2 Incident Management + Analyst Workflow

Provides endpoints for:
- Listing and filtering incidents
- Getting incident details
- Updating incident status
- Assigning incidents
- Adding analyst notes
- Getting incident timeline
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from typing import Optional, List
import asyncio
import logging

from ..dependencies import get_inference_engine
from ..db.session import get_db
from ..schemas import (
    IncidentStatusUpdateRequest,
    IncidentAssignmentRequest,
    IncidentNoteRequest,
    IncidentListRequest
)
from ..security.rbac import require_analyst, require_viewer
from ..core.incident_manager import IncidentManager
from ..core.audit_logger import Auditor
from ..websocket_manager import manager

router = APIRouter()
logger = logging.getLogger(__name__)


def get_incident_manager():
    """Return the IncidentManager singleton."""
    engine = get_inference_engine()
    return engine.incident_manager


@router.get("", dependencies=[Depends(require_viewer)])
def list_incidents(
    request: Request,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    assigned_to: Optional[str] = None,
    threat_type: Optional[str] = None,
    source_ip: Optional[str] = None,
    time_start: Optional[str] = None,
    time_end: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db)
):
    """
    List incidents with filtering and pagination (legacy interface).

    Delegates to the canonical Phase 5.4 search core. `time_start`/`time_end`
    retain their legacy meaning here (created_at window) via created_start/created_end.
    """
    from ..core.incident_search import search_incidents
    from ..security.tenant_context import TenantAccessError, resolve_scoped_tenant

    try:
        tenant_ctx = resolve_scoped_tenant(request, db)
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)

    result = search_incidents(
        db,
        tenant_id=tenant_ctx.tenant_id if tenant_ctx else None,
        unscoped_tenant_only=tenant_ctx is None,
        status=status,
        severity=severity,
        assigned_to=assigned_to,
        primary_threat_type=threat_type,
        source_ip=source_ip,
        created_start=time_start,
        created_end=time_end,
        page=page,
        page_size=page_size,
        sort_by="created_at",
        sort_order="desc",
    )

    return {
        "incidents": result["items"],
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
        "total_pages": result["total_pages"],
    }


# ============================================================
# PHASE 5.4: ADVANCED INCIDENT SEARCH ENDPOINT
# ============================================================

@router.get("/search", dependencies=[Depends(require_viewer)])
def search_incidents_endpoint(
    request: Request,
    q: Optional[str] = None,
    incident_id: Optional[str] = None,
    source_ip: Optional[str] = None,
    destination_ip: Optional[str] = None,
    user_id: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    primary_threat_type: Optional[str] = None,
    threat_vector: Optional[str] = None,
    mitre_technique: Optional[str] = None,
    mitre_tactic: Optional[str] = None,
    min_score: Optional[float] = None,
    max_score: Optional[float] = None,
    time_start: Optional[str] = None,
    time_end: Optional[str] = None,
    created_start: Optional[str] = None,
    created_end: Optional[str] = None,
    updated_start: Optional[str] = None,
    updated_end: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: Session = Depends(get_db)
):
    """
    Canonical advanced incident search with multi-field filtering, MITRE/vector
    filters, deterministic pagination, and allowlisted sorting.

    - Exact filters (severity, status, source_ip, ...) are exact.
    - q is a bounded free-text search over appropriate fields only.
    - min_score/max_score are numeric comparisons on aggregate_score.
    - time_start/time_end bound the incident activity window (first_seen/last_seen);
      created_*/updated_* bound created_at/updated_at respectively.
    - page_size is capped at 100; invalid ranges return HTTP 400/422.
    """
    from ..core.incident_search import search_incidents
    from ..security.tenant_context import TenantAccessError, resolve_scoped_tenant

    try:
        tenant_ctx = resolve_scoped_tenant(request, db)
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)

    result = search_incidents(
        db,
        tenant_id=tenant_ctx.tenant_id if tenant_ctx else None,
        unscoped_tenant_only=tenant_ctx is None,
        q=q,
        incident_id=incident_id,
        source_ip=source_ip,
        destination_ip=destination_ip,
        user_id=user_id,
        severity=severity,
        status=status,
        assigned_to=assigned_to,
        primary_threat_type=primary_threat_type,
        threat_vector=threat_vector,
        mitre_technique=mitre_technique,
        mitre_tactic=mitre_tactic,
        min_score=min_score,
        max_score=max_score,
        time_start=time_start,
        time_end=time_end,
        created_start=created_start,
        created_end=created_end,
        updated_start=updated_start,
        updated_end=updated_end,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    # Metrics are recorded inside the canonical search core (single source).
    return result


def _enforce_incident_tenant(request: Request, db: Session, incident):
    """Block cross-tenant IDOR on legacy /api/incidents/{id} routes when tenant_id is set.

    Returns the verified TenantContext for the incident's tenant, or None for
    legacy unscoped (tenant_id IS NULL) incidents.
    """
    if not getattr(incident, "tenant_id", None):
        return None
    from ..security.tenant_context import TenantAccessError, TenantAuthorizationService
    try:
        return TenantAuthorizationService.resolve_from_request(
            request, db, explicit_tenant_id=incident.tenant_id
        )
    except TenantAccessError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)


def _get_incident_or_404(db: Session, incident_id: str):
    from ..db.models import Incident
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


def _tenant_scoped_event_filter(incident):
    """Return a ThreatEvent tenant predicate matching the incident's tenant scope."""
    from ..db.models import ThreatEvent
    if getattr(incident, "tenant_id", None):
        return ThreatEvent.tenant_id == incident.tenant_id
    return ThreatEvent.tenant_id.is_(None)


@router.get("/{incident_id}", dependencies=[Depends(require_viewer)])
def get_incident(
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get detailed incident information.
    """
    from ..db.models import Incident
    
    incident = db.query(Incident).filter(
        Incident.incident_id == incident_id
    ).first()
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    _enforce_incident_tenant(request, db, incident)
    
    # Generate comprehensive summary
    incident_manager = get_incident_manager()
    try:
        comprehensive_summary = incident_manager.generate_comprehensive_summary(incident_id, db)
    except LookupError:
        comprehensive_summary = incident.summary or "No summary available"
    
    return {
        "incident_id": incident.incident_id,
        "status": incident.status,
        "severity": incident.severity,
        "primary_threat_type": incident.primary_threat_type,
        "source_ip": incident.source_ip,
        "user_id": incident.user_id,
        "assigned_to": incident.assigned_to,
        "event_count": incident.event_count,
        "aggregate_score": incident.aggregate_score,
        "confidence": incident.confidence,
        "first_seen": incident.first_seen.isoformat() if incident.first_seen else None,
        "last_seen": incident.last_seen.isoformat() if incident.last_seen else None,
        "created_at": incident.created_at.isoformat() if incident.created_at else None,
        "updated_at": incident.updated_at.isoformat() if incident.updated_at else None,
        "correlation_reason": incident.correlation_reason,
        "summary": incident.summary,
        "comprehensive_summary": comprehensive_summary,
        "evidence_hash": incident.evidence_hash,
        "attack_chain": incident.attack_chain,
        "attack_techniques": incident.attack_techniques or {"tactics": [], "techniques": []}
    }


@router.get("/{incident_id}/events", dependencies=[Depends(require_viewer)])
def get_incident_events(
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get ThreatEvents associated with an incident.
    """
    from ..db.models import Incident, ThreatEvent

    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    events = db.query(ThreatEvent).filter(
        ThreatEvent.incident_id == incident_id,
        _tenant_scoped_event_filter(incident),
    ).order_by(ThreatEvent.timestamp.desc()).limit(100).all()
    
    return {
        "incident_id": incident_id,
        "events": [
            {
                "id": event.id,
                "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                "threat_score": event.threat_score,
                "severity": event.severity,
                "threat_type": event.threat_type,
                "source_ip": event.source_ip,
                "destination_ip": event.destination_ip,
                "confidence": event.confidence,
                "explanation": event.explanation,
                "individual_scores": event.individual_scores
            }
            for event in events
        ]
    }


@router.get("/{incident_id}/timeline", dependencies=[Depends(require_viewer)])
def get_incident_timeline(
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get incident timeline.
    """
    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    incident_manager = get_incident_manager()
    
    try:
        timeline = incident_manager.generate_timeline(incident_id, db)
        return {
            "incident_id": incident_id,
            "timeline": timeline
        }
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================
# PHASE 5.4: FORENSIC EVIDENCE EXPORT & INCIDENT AUDIT
# ============================================================

@router.get("/{incident_id}/export", dependencies=[Depends(require_viewer)])
def export_incident_forensics(
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Generate and download a forensic evidence package (ZIP) for an incident.

    The package is generated in-memory from REAL backend evidence, sealed with a
    SHA-256 manifest. Read-only: never mutates the incident, never triggers SOAR.
    Requires Analyst or Viewer role.
    """
    from fastapi.responses import Response
    from ..core.forensic_export import generate_forensic_export
    from ..core.audit_logger import Auditor

    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    user_email = request.state.user.get("email", "unknown") if hasattr(request.state, "user") else "unknown"
    export_id = None
    success = False
    try:
        zip_bytes, filename, export_id, note = generate_forensic_export(
            incident_id, db, generated_by=user_email
        )
        success = True

        auditor_metadata = Auditor.capture_metadata(request)
        Auditor.log_event(
            "FORENSIC_EXPORT_CREATED",
            auditor_metadata,
            db=db,
            extra={
                "resource": f"incident:{incident_id}",
                "incident_id": incident_id,
                "export_id": export_id,
                "success": success,
                "filename": filename,
                "note": note,
            },
        )

        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-Forensic-Export-Id": export_id or "",
                "Cache-Control": "no-store",
            },
        )
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"[ForensicExport] Export failed for {incident_id}: {e}")
        if export_id:
            try:
                auditor_metadata = Auditor.capture_metadata(request)
                Auditor.log_event(
                    "FORENSIC_EXPORT_FAILED",
                    auditor_metadata,
                    db=db,
                    extra={
                        "resource": f"incident:{incident_id}",
                        "incident_id": incident_id,
                        "export_id": export_id,
                        "success": False,
                    },
                )
            except Exception as audit_err:
                logger.debug(f"[ForensicExport] Audit failure log error: {audit_err}")
        raise HTTPException(status_code=500, detail="Failed to generate forensic export.")


@router.get("/{incident_id}/audit", dependencies=[Depends(require_viewer)])
def get_incident_audit_log(
    incident_id: str,
    request: Request,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get the hash-chained audit log entries associated with an incident.

    Read-only view over the canonical audit_logs table (no duplicate audit system).
    Used to surface forensic export activity and lifecycle changes to analysts.
    """
    from ..db.models import AuditLog
    from sqlalchemy import or_, cast, String

    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    limit = min(max(limit, 1), 200)
    needle = incident_id

    logs = (
        db.query(AuditLog)
        .filter(
            or_(
                AuditLog.resource == f"incident:{incident_id}",
                cast(AuditLog.metadata_, String).ilike(f"%{needle}%"),
            )
        )
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )

    return {
        "incident_id": incident_id,
        "count": len(logs),
        "audit_log": [
            {
                "id": entry.id,
                "action": entry.action,
                "user_email": entry.user_email,
                "resource": entry.resource,
                "success": entry.success,
                "timestamp": entry.timestamp.isoformat() if entry.timestamp else None,
                "metadata": entry.metadata_ or {},
                "previous_hash": entry.previous_hash,
                "entry_hash": entry.entry_hash,
            }
            for entry in logs
        ],
    }


@router.get("/{incident_id}/notes", dependencies=[Depends(require_viewer)])
def get_incident_notes(
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get analyst notes for an incident.
    """
    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    incident_manager = get_incident_manager()
    
    try:
        notes = incident_manager.get_notes(incident_id, db)
        return {
            "incident_id": incident_id,
            "notes": notes
        }
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/{incident_id}/status", dependencies=[Depends(require_analyst)])
async def update_incident_status(
    incident_id: str,
    request_data: IncidentStatusUpdateRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Update incident status.
    """
    user = getattr(request.state, 'user', {})
    user_email = user.get('email', 'unknown')

    def _apply_status_update():
        incident = _get_incident_or_404(db, incident_id)
        _enforce_incident_tenant(request, db, incident)
        incident_tenant_id = getattr(incident, "tenant_id", None)

        incident_manager = get_incident_manager()

        try:
            result = incident_manager.update_status(
                incident_id=incident_id,
                new_status=request_data.status,
                user_email=user_email,
                db=db
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except LookupError as e:
            raise HTTPException(status_code=404, detail=str(e))

        # Audit log
        audit_metadata = Auditor.capture_metadata(request)
        Auditor.log_event(
            "incident_status_updated",
            audit_metadata,
            db,
            extra={
                "resource": f"incident:{incident_id}",
                "old_status": result.get("old_status"),
                "new_status": result.get("status")
            }
        )
        return result, incident_tenant_id

    result, incident_tenant_id = await asyncio.to_thread(_apply_status_update)

    # Phase 3D.2: Broadcast status change
    await manager.broadcast_incident_status_changed(
        incident_id,
        result.get("old_status"),
        result.get("status"),
        tenant_id=incident_tenant_id,
    )

    return result


@router.patch("/{incident_id}/assignment", dependencies=[Depends(require_analyst)])
async def assign_incident(
    incident_id: str,
    request_data: IncidentAssignmentRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Assign or unassign an incident to an analyst.
    """
    user = getattr(request.state, 'user', {})
    user_email = user.get('email', 'unknown')

    def _apply_assignment():
        incident = _get_incident_or_404(db, incident_id)
        _enforce_incident_tenant(request, db, incident)
        incident_tenant_id = getattr(incident, "tenant_id", None)

        incident_manager = get_incident_manager()

        try:
            result = incident_manager.assign_incident(
                incident_id=incident_id,
                assigned_to=request_data.assigned_to,
                user_email=user_email,
                db=db
            )
        except LookupError as e:
            raise HTTPException(status_code=404, detail=str(e))

        # Audit log
        audit_metadata = Auditor.capture_metadata(request)
        Auditor.log_event(
            "incident_assigned",
            audit_metadata,
            db,
            extra={
                "resource": f"incident:{incident_id}",
                "old_assigned_to": result.get("old_assigned_to"),
                "new_assigned_to": result.get("assigned_to")
            }
        )
        return result, incident_tenant_id

    result, incident_tenant_id = await asyncio.to_thread(_apply_assignment)

    # Phase 3D.2: Broadcast assignment change
    await manager.broadcast_incident_assigned(
        incident_id,
        result.get("old_assigned_to"),
        result.get("assigned_to"),
        tenant_id=incident_tenant_id,
    )

    return result


@router.post("/{incident_id}/notes", dependencies=[Depends(require_analyst)])
def add_incident_note(
    incident_id: str,
    request_data: IncidentNoteRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Add an analyst note to an incident.
    """
    user = getattr(request.state, 'user', {})
    user_email = user.get('email', 'unknown')

    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    incident_manager = get_incident_manager()

    try:
        result = incident_manager.add_note(
            incident_id=incident_id,
            content=request_data.content,
            author=user_email,
            db=db
        )
        
        # Audit log
        audit_metadata = Auditor.capture_metadata(request)
        Auditor.log_event(
            "incident_note_added",
            audit_metadata,
            db,
            extra={
                "resource": f"incident:{incident_id}",
                "note_id": result.get("id")
            }
        )
        
        return result
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{incident_id}/related", dependencies=[Depends(require_viewer)])
def get_related_incidents(
    incident_id: str,
    request: Request,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Get related incidents for an incident.
    Phase 3D.4: Evidence-based related incident detection across distinct incident lifecycles.
    """
    limit = min(max(limit, 1), 50)
    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)

    incident_manager = get_incident_manager()
    
    try:
        related = incident_manager.get_related_incidents(incident_id, db, limit=limit)
        return {
            "incident_id": incident_id,
            "related_incidents": related,
            "count": len(related)
        }
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================
# PHASE 5.3: SOAR CONTAINMENT PLAYBOOK ENDPOINTS
# ============================================================

from app.core.soar.schemas import (
    PlaybookSummaryResponse,
    SOARActionRequest,
    SOARConfirmationRequest,
    SOARActionResponse,
)
from app.core.soar.service import SOARService
from app.security.rbac import require_analyst

soar_service = SOARService()


@router.get("/{incident_id}/playbooks", response_model=List[PlaybookSummaryResponse], dependencies=[Depends(require_viewer)])
def get_incident_playbooks(
    incident_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get available SOAR containment playbooks enriched with authoritative target data for an incident.
    """
    incident = _get_incident_or_404(db, incident_id)
    tenant_ctx = _enforce_incident_tenant(request, db, incident)
    user_email = request.state.user.get("email", "unknown") if hasattr(request.state, "user") else "unknown"
    return soar_service.get_available_playbooks(incident_id, db, tenant_ctx=tenant_ctx)


@router.post("/{incident_id}/actions", response_model=SOARActionResponse, dependencies=[Depends(require_analyst)])
async def create_soar_action(
    incident_id: str,
    action_request: SOARActionRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Create a SOAR containment action or dry-run. Requires Analyst or Admin role.
    """
    def _load_authorized_incident():
        incident = _get_incident_or_404(db, incident_id)
        return _enforce_incident_tenant(request, db, incident)

    tenant_ctx = await asyncio.to_thread(_load_authorized_incident)
    user_email = request.state.user.get("email", "unknown")
    return await soar_service.create_action(incident_id, action_request, user_email, db, tenant_ctx=tenant_ctx)


@router.get("/{incident_id}/actions", response_model=List[SOARActionResponse], dependencies=[Depends(require_viewer)])
def get_soar_action_history(
    incident_id: str,
    request: Request,
    status: Optional[str] = None,
    playbook_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get containment action history for an incident, optionally filtered by status or playbook.
    """
    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)
    return soar_service.get_action_history(incident_id, db, status=status, playbook_id=playbook_id)


@router.get("/{incident_id}/actions/{action_id}", response_model=SOARActionResponse, dependencies=[Depends(require_viewer)])
def get_soar_action(
    incident_id: str,
    action_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Get details for a single SOAR containment action.
    """
    incident = _get_incident_or_404(db, incident_id)
    _enforce_incident_tenant(request, db, incident)
    actions = soar_service.get_action_history(incident_id, db)
    for act in actions:
        if act.action_id == action_id:
            return act
    raise HTTPException(status_code=404, detail=f"SOAR Action {action_id} not found.")


@router.post("/{incident_id}/actions/{action_id}/confirm", response_model=SOARActionResponse, dependencies=[Depends(require_analyst)])
async def confirm_soar_action(
    incident_id: str,
    action_id: str,
    confirmation_body: SOARConfirmationRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Explicitly confirm and execute a pending SOAR containment action. Requires Analyst or Admin role.
    """
    def _authorize_incident():
        incident = _get_incident_or_404(db, incident_id)
        _enforce_incident_tenant(request, db, incident)

    await asyncio.to_thread(_authorize_incident)
    user_email = request.state.user.get("email", "unknown")
    return await soar_service.confirm_action(
        incident_id, action_id, confirmation_body.confirmation_token, user_email, db
    )


@router.post("/{incident_id}/actions/{action_id}/cancel", response_model=SOARActionResponse, dependencies=[Depends(require_analyst)])
async def cancel_soar_action(
    incident_id: str,
    action_id: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Cancel a pending SOAR containment action. Requires Analyst or Admin role.
    """
    def _authorize_incident():
        incident = _get_incident_or_404(db, incident_id)
        _enforce_incident_tenant(request, db, incident)

    await asyncio.to_thread(_authorize_incident)
    user_email = request.state.user.get("email", "unknown")
    return await soar_service.cancel_action(incident_id, action_id, user_email, db)

