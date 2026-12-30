"""Read-only query helpers for related incidents and canonical incident timelines."""
from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..db.models import Incident, IncidentNote, ThreatEvent


def query_related_incidents(
    incident_id: str,
    db: Session,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """Find evidence-based related incidents across distinct incident lifecycles."""
    limit = min(max(limit, 1), 50)
    target = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not target:
        raise LookupError(f"Incident {incident_id} not found")

    conditions = []
    if target.source_ip:
        conditions.append(Incident.source_ip == target.source_ip)
    if target.user_id:
        conditions.append(Incident.user_id == target.user_id)
    if target.primary_threat_type and target.primary_threat_type != "UNKNOWN":
        conditions.append(Incident.primary_threat_type == target.primary_threat_type)
    if not conditions:
        return []

    if target.tenant_id:
        tenant_filter = Incident.tenant_id == target.tenant_id
    else:
        tenant_filter = Incident.tenant_id.is_(None)

    candidates = (
        db.query(Incident)
        .filter(Incident.incident_id != incident_id)
        .filter(tenant_filter)
        .filter(or_(*conditions))
        .order_by(Incident.last_seen.desc())
        .limit(limit * 2)
        .all()
    )

    related_results: List[Dict[str, Any]] = []
    for inc in candidates:
        reasons = []
        if target.source_ip and inc.source_ip == target.source_ip:
            reasons.append("Same source IP address")
        if target.user_id and inc.user_id == target.user_id:
            reasons.append("Same user account")
        if target.primary_threat_type and inc.primary_threat_type == target.primary_threat_type:
            reasons.append(f"Shared threat vector ({inc.primary_threat_type})")
        if target.created_at and inc.created_at:
            if abs((target.created_at - inc.created_at).total_seconds()) <= 86400:
                reasons.append("Temporal proximity (within 24h)")
        if reasons:
            related_results.append(
                {
                    "incident_id": inc.incident_id,
                    "status": inc.status,
                    "severity": inc.severity,
                    "primary_threat_type": inc.primary_threat_type,
                    "source_ip": inc.source_ip,
                    "user_id": inc.user_id,
                    "aggregate_score": inc.aggregate_score,
                    "event_count": inc.event_count,
                    "created_at": inc.created_at.isoformat() if inc.created_at else None,
                    "last_seen": inc.last_seen.isoformat() if inc.last_seen else None,
                    "relationship_reason": ", ".join(reasons),
                }
            )
            if len(related_results) >= limit:
                break
    return related_results


def build_incident_timeline(incident_id: str, db: Session) -> List[Dict[str, Any]]:
    """Build a chronologically sorted timeline combining creation, events, and notes."""
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise LookupError(f"Incident {incident_id} not found")

    timeline: List[Dict[str, Any]] = [
        {
            "type": "incident_created",
            "timestamp": incident.created_at.isoformat(),
            "data": {
                "incident_id": incident.incident_id,
                "severity": incident.severity,
                "primary_threat_type": incident.primary_threat_type,
            },
        }
    ]

    if incident.tenant_id:
        event_tenant_filter = ThreatEvent.tenant_id == incident.tenant_id
    else:
        event_tenant_filter = ThreatEvent.tenant_id.is_(None)

    events = (
        db.query(ThreatEvent)
        .filter(ThreatEvent.incident_id == incident_id)
        .filter(event_tenant_filter)
        .order_by(ThreatEvent.timestamp.asc())
        .all()
    )
    for event in events:
        timeline.append(
            {
                "type": "threat_event",
                "timestamp": event.timestamp.isoformat(),
                "data": {
                    "event_id": event.id,
                    "severity": event.severity,
                    "threat_type": event.threat_type,
                    "threat_score": event.threat_score,
                    "source_ip": event.source_ip,
                },
            }
        )

    notes = (
        db.query(IncidentNote)
        .filter(IncidentNote.incident_id == incident_id)
        .order_by(IncidentNote.created_at.asc())
        .all()
    )
    for note in notes:
        timeline.append(
            {
                "type": "analyst_note",
                "timestamp": note.created_at.isoformat(),
                "data": {
                    "note_id": note.id,
                    "author": note.author,
                    "content": note.content,
                },
            }
        )

    timeline.sort(key=lambda x: x["timestamp"])
    return timeline
