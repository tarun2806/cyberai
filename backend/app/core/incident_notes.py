"""Analyst note operations for security incidents (tenant-safe)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from ..db.models import Incident, IncidentNote
from ..db.transaction import atomic_transaction

logger = logging.getLogger(__name__)


def add_incident_note(
    incident_id: str,
    content: str,
    author: str,
    db: Session,
    tenant_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Add an analyst note to an incident, enforcing same-tenant ownership when scoped."""
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise LookupError(f"Incident {incident_id} not found")
    if tenant_id is not None and incident.tenant_id != tenant_id:
        from ..security.tenant_context import TenantAccessError
        raise TenantAccessError("Cross-tenant incident note denied.", status_code=403)

    note = IncidentNote(
        incident_id=incident_id,
        tenant_id=incident.tenant_id,
        author=author,
        content=content,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    with atomic_transaction(db):
        db.add(note)
    db.refresh(note)

    logger.info(f"Note added to incident {incident_id} by {author}")
    return {
        "id": note.id,
        "incident_id": note.incident_id,
        "author": note.author,
        "content": note.content,
        "created_at": note.created_at.isoformat(),
    }


def get_incident_notes(incident_id: str, db: Session) -> List[Dict[str, Any]]:
    """Return all notes for an incident ordered chronologically."""
    notes = (
        db.query(IncidentNote)
        .filter(IncidentNote.incident_id == incident_id)
        .order_by(IncidentNote.created_at.asc())
        .all()
    )
    return [
        {
            "id": note.id,
            "incident_id": note.incident_id,
            "author": note.author,
            "content": note.content,
            "created_at": note.created_at.isoformat(),
        }
        for note in notes
    ]
