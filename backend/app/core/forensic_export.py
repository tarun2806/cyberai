"""
Phase 5.4: Forensic Evidence Export Service.

Generates an authoritative, in-memory ZIP forensic package for an incident.

Security & integrity rules:
- REAL backend evidence only. Never fabricates missing evidence.
- Empty categories are represented explicitly (available=false + reason).
- ZIP is generated entirely in-memory (no temp files, no disk writes).
- Archive member names are FIXED literals under an incident-sanitized prefix.
  No user-controlled archive paths, no absolute paths, no '..' traversal.
- Manifest records SHA-256 of the EXACT bytes written into the archive.
- Export NEVER mutates incidents, NEVER triggers SOAR, NEVER changes status.
- Audit trail is written through the canonical hash-chained Auditor.
- Metrics are low-cardinality (result only; no incident IDs in labels).
"""

import hashlib
import io
import json
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple

from sqlalchemy import or_, cast, String
from sqlalchemy.orm import Session

from ..db.models import Incident, ThreatEvent, IncidentNote, AuditLog, SOARAction

EXPORT_VERSION = "1.0"

_SAFE_ID = re.compile(r"[^A-Za-z0-9._-]")


def _sanitize_component(value: str) -> str:
    """Sanitize incident ID for use in archive path and download filename."""
    cleaned = _SAFE_ID.sub("_", value)
    return cleaned.strip("._") or "incident"


def _empty(category: str, reason: str = "No records available") -> Dict[str, Any]:
    return {"available": False, "reason": reason}


def _incident_payload(incident: Incident) -> Dict[str, Any]:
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
        "created_at": incident.created_at.isoformat() if incident.created_at else None,
        "updated_at": incident.updated_at.isoformat() if incident.updated_at else None,
        "first_seen": incident.first_seen.isoformat() if incident.first_seen else None,
        "last_seen": incident.last_seen.isoformat() if incident.last_seen else None,
        "correlation_reason": incident.correlation_reason,
        "summary": incident.summary,
        "evidence_hash": incident.evidence_hash,
    }


def _events_payload(db: Session, incident_id: str) -> Dict[str, Any]:
    events = (
        db.query(ThreatEvent)
        .filter(ThreatEvent.incident_id == incident_id)
        .order_by(ThreatEvent.timestamp.asc())
        .all()
    )
    if not events:
        return _empty("events")
    return {
        "available": True,
        "count": len(events),
        "events": [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                "threat_score": e.threat_score,
                "severity": e.severity,
                "threat_type": e.threat_type,
                "source_ip": e.source_ip,
                "destination_ip": e.destination_ip,
                "confidence": e.confidence,
                "action": e.action,
                "explanation": e.explanation,
                "individual_scores": e.individual_scores,
                "request_id": e.request_id,
            }
            for e in events
        ],
    }


def _notes_payload(db: Session, incident_id: str) -> Dict[str, Any]:
    notes = (
        db.query(IncidentNote)
        .filter(IncidentNote.incident_id == incident_id)
        .order_by(IncidentNote.created_at.asc())
        .all()
    )
    if not notes:
        return _empty("analyst_notes")
    return {
        "available": True,
        "count": len(notes),
        "notes": [
            {
                "id": n.id,
                "author": n.author,
                "content": n.content,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notes
        ],
    }


def _audit_payload(db: Session, incident_id: str) -> Dict[str, Any]:
    needle = incident_id
    logs = (
        db.query(AuditLog)
        .filter(
            or_(
                AuditLog.resource == f"incident:{incident_id}",
                cast(AuditLog.metadata_, String).ilike(f"%{needle}%"),
            )
        )
        .order_by(AuditLog.timestamp.asc())
        .all()
    )
    if not logs:
        return _empty("audit_log")
    return {
        "available": True,
        "count": len(logs),
        "audit_log": [
            {
                "id": a.id,
                "action": a.action,
                "user_email": a.user_email,
                "resource": a.resource,
                "success": a.success,
                "timestamp": a.timestamp.isoformat() if a.timestamp else None,
                "metadata": a.metadata_ or {},
                "previous_hash": a.previous_hash,
                "entry_hash": a.entry_hash,
            }
            for a in logs
        ],
    }


def _soar_payload(db: Session, incident_id: str) -> Dict[str, Any]:
    actions = (
        db.query(SOARAction)
        .filter(SOARAction.incident_id == incident_id)
        .order_by(SOARAction.requested_at.asc())
        .all()
    )
    if not actions:
        return _empty("soar_actions")
    return {
        "available": True,
        "count": len(actions),
        "actions": [
            {
                "action_id": a.action_id,
                "playbook_id": a.playbook_id,
                "action_type": a.action_type,
                "target_type": a.target_type,
                "target_reference": a.target_reference,
                "requested_by": a.requested_by,
                "requested_at": a.requested_at.isoformat() if a.requested_at else None,
                "status": a.status,
                "dry_run": a.dry_run,
                "requires_confirmation": a.requires_confirmation,
                "started_at": a.started_at.isoformat() if a.started_at else None,
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
                "result": a.result,
                "error_message": a.error_message,
                "idempotency_key": a.idempotency_key,
            }
            for a in actions
        ],
    }


def _timeline_payload(db: Session, incident_id: str) -> Dict[str, Any]:
    try:
        from .incident_manager import IncidentManager
        timeline = IncidentManager().generate_timeline(incident_id, db)
    except LookupError:
        return _empty("timeline", "Incident timeline unavailable")
    if not timeline:
        return _empty("timeline")
    return {"available": True, "count": len(timeline), "timeline": timeline}


def _build_package_files(db: Session, incident: Incident) -> List[Tuple[str, bytes, str, int]]:
    """
    Build the ordered data files for the archive.

    Returns list of (relative_path, raw_bytes, category, record_count).
    'category' is the manifest category label; count is None for empty categories.
    """
    incident_id = incident.incident_id

    files: List[Tuple[str, bytes, str, int]] = []

    incident_json = json.dumps(
        {"available": True, "incident": _incident_payload(incident)},
        indent=2, sort_keys=True,
    ).encode("utf-8")
    files.append(("incident.json", incident_json, "incident", 1))

    chain = incident.attack_chain
    if chain:
        chain_bytes = json.dumps({"available": True, "attack_chain": chain}, indent=2, sort_keys=True).encode("utf-8")
        files.append(("attack_chain.json", chain_bytes, "attack_chain", 1))
    else:
        files.append(("attack_chain.json", json.dumps(_empty("attack_chain"), indent=2).encode("utf-8"), "attack_chain", 0))

    tech = incident.attack_techniques
    if tech:
        tech_bytes = json.dumps({"available": True, "attack_techniques": tech}, indent=2, sort_keys=True).encode("utf-8")
        files.append(("attack_techniques.json", tech_bytes, "attack_techniques", len(tech.get("techniques") or [])))
    else:
        files.append(("attack_techniques.json", json.dumps(_empty("attack_techniques"), indent=2).encode("utf-8"), "attack_techniques", 0))

    events = _events_payload(db, incident_id)
    events_bytes = json.dumps(events, indent=2, sort_keys=True).encode("utf-8")
    files.append(("events.json", events_bytes, "events", events.get("count") or 0))

    timeline = _timeline_payload(db, incident_id)
    timeline_bytes = json.dumps(timeline, indent=2, sort_keys=True).encode("utf-8")
    files.append(("timeline.json", timeline_bytes, "timeline", timeline.get("count") or 0))

    notes = _notes_payload(db, incident_id)
    notes_bytes = json.dumps(notes, indent=2, sort_keys=True).encode("utf-8")
    files.append(("analyst_notes.json", notes_bytes, "analyst_notes", notes.get("count") or 0))

    audit = _audit_payload(db, incident_id)
    audit_bytes = json.dumps(audit, indent=2, sort_keys=True).encode("utf-8")
    files.append(("audit_log.json", audit_bytes, "audit_log", audit.get("count") or 0))

    soar = _soar_payload(db, incident_id)
    soar_bytes = json.dumps(soar, indent=2, sort_keys=True).encode("utf-8")
    files.append(("soar_actions.json", soar_bytes, "soar_actions", soar.get("count") or 0))

    return files


def _build_manifest(
    incident_id: str,
    generated_by: str,
    files: List[Tuple[str, bytes, str, int]],
) -> Tuple[Dict[str, Any], bytes, str]:
    """Build manifest dict, serialize to bytes, and compute its SHA-256."""
    export_id = f"EXPORT-{uuid.uuid4().hex[:8].upper()}"
    generated_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z"

    file_entries = []
    for path, raw, category, count in files:
        file_entries.append({
            "path": path,
            "category": category,
            "record_count": count,
            "size_bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        })

    manifest = {
        "export_version": EXPORT_VERSION,
        "export_id": export_id,
        "incident_id": incident_id,
        "generated_at": generated_at,
        "generated_by": generated_by,
        "files": file_entries,
    }

    manifest_bytes = json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8")
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    manifest["manifest_sha256"] = manifest_sha256

    return manifest, manifest_bytes, export_id


def generate_forensic_export(
    incident_id: str,
    db: Session,
    generated_by: str = "system",
) -> Tuple[bytes, str, str, str]:
    """
    Generate an in-memory forensic ZIP package.

    Returns (zip_bytes, filename, export_id, audit_note).

    Raises LookupError if the incident does not exist.
    """
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise LookupError(f"Incident {incident_id} not found")

    start = time.perf_counter()
    safe_id = _sanitize_component(incident_id)
    prefix = f"incident_{safe_id}"
    timestamp = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y%m%dT%H%M%S")

    try:
        files = _build_package_files(db, incident)
        manifest, manifest_bytes, export_id = _build_manifest(incident_id, generated_by, files)

        # Write every file (including manifest last) into an in-memory ZIP.
        buffer = io.BytesIO()
        import zipfile
        with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path, raw, _category, _count in files:
                zf.writestr(f"{prefix}/{path}", raw)
            zf.writestr(f"{prefix}/manifest.json", manifest_bytes)
        zip_bytes = buffer.getvalue()

        filename = f"cyberai_{safe_id}_forensic_{timestamp}.zip"

        _record_export_metrics("success", time.perf_counter() - start)
        return zip_bytes, filename, export_id, f"Forensic package exported ({len(files)} evidence files)."
    except Exception:
        _record_export_metrics("failure", time.perf_counter() - start)
        raise


def _record_export_metrics(result: str, duration: float) -> None:
    try:
        from .metrics import FORENSIC_EXPORTS_TOTAL, FORENSIC_EXPORT_DURATION_SECONDS
        FORENSIC_EXPORTS_TOTAL.labels(result=result).inc()
        FORENSIC_EXPORT_DURATION_SECONDS.observe(duration)
    except Exception as err:  # pragma: no cover - observability must never break export
        logger.debug(f"[Metrics] Forensic export metric error: {err}")


logger = __import__("logging").getLogger("Cyberai.ForensicExport")
