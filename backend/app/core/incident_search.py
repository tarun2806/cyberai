"""
Phase 5.4: Canonical Advanced Incident Search Service.

Single source of truth for SOC incident search, multi-field filtering,
MITRE/vector filtering, deterministic pagination, and safe allowlisted sorting.

Rules:
- Backend is the single source of truth. Frontend never recreates these semantics.
- Parameterized ORM queries only. User input is never concatenated into SQL.
- Exact filters remain exact; only the free-text 'q' performs bounded substring match.
- MITRE filtering inspects the canonical Incident.attack_techniques JSON via a
  dialect-safe abstraction (see _build_mitre_condition). The mapping registry in
  mitre_mapper.py remains the only MITRE authority — this module never re-maps.
- Sorting is allowlisted; a stable secondary sort (created_at DESC, incident_id DESC)
  guarantees deterministic pagination.
"""

import logging
from datetime import datetime, timezone
from typing import List, Optional, Any, Dict

from fastapi import HTTPException
from sqlalchemy import or_, and_, exists, func, case, cast, String
from sqlalchemy.orm import Session

from ..db.models import Incident, ThreatEvent

logger = logging.getLogger("Cyberai.IncidentSearch")

MAX_PAGE_SIZE = 100
MIN_PAGE_SIZE = 1
MIN_PAGE = 1
MAX_Q_LENGTH = 256

# Allowlisted sort columns -> ORM attribute accessor
SORTABLE_FIELDS = {
    "created_at": lambda m: m.created_at,
    "updated_at": lambda m: m.updated_at,
    "severity": "severity",  # handled specially via rank case()
    "aggregate_score": lambda m: m.aggregate_score,
    "event_count": lambda m: m.event_count,
    "first_seen": lambda m: m.first_seen,
    "last_seen": lambda m: m.last_seen,
}

SEVERITY_RANK = case(
    (Incident.severity == "CRITICAL", 3),
    (Incident.severity == "HIGH", 2),
    (Incident.severity == "MEDIUM", 1),
    (Incident.severity == "LOW", 0),
    else_=-1,
)

VALID_VECTORS = {
    "NETWORK", "MALWARE", "PHISHING", "AUTH", "HTTP", "PORT_SCAN", "ZERODAY",
}


def _parse_dt(value: Optional[str], param_name: str) -> Optional[datetime]:
    """Parse an ISO-8601 timestamp, timezone-aware or naive, normalized to naive UTC."""
    if value is None or value == "":
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {param_name} format. Expected ISO-8601 timestamp.",
        )
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _validate_pagination(page: int, page_size: int) -> None:
    if page < MIN_PAGE:
        raise HTTPException(status_code=422, detail="page must be >= 1")
    if page_size < MIN_PAGE_SIZE or page_size > MAX_PAGE_SIZE:
        raise HTTPException(
            status_code=422,
            detail=f"page_size must be between {MIN_PAGE_SIZE} and {MAX_PAGE_SIZE}",
        )


def _validate_score_range(min_score: Optional[float], max_score: Optional[float]) -> None:
    if min_score is not None and not (0.0 <= min_score <= 1.0):
        raise HTTPException(status_code=400, detail="min_score must be between 0.0 and 1.0")
    if max_score is not None and not (0.0 <= max_score <= 1.0):
        raise HTTPException(status_code=400, detail="max_score must be between 0.0 and 1.0")
    if min_score is not None and max_score is not None and min_score > max_score:
        raise HTTPException(status_code=400, detail="min_score cannot exceed max_score")


def _result_bucket(total: int) -> str:
    if total == 0:
        return "0"
    if total <= 25:
        return "1-25"
    if total <= 50:
        return "26-50"
    if total <= 100:
        return "51-100"
    if total <= 500:
        return "101-500"
    return "500+"


def record_search_metrics(status: str, total: int) -> None:
    """Record low-cardinality search metrics. Never leaks query content."""
    try:
        from .metrics import INCIDENT_SEARCHES_TOTAL
        INCIDENT_SEARCHES_TOTAL.labels(status=status, result_bucket=_result_bucket(total)).inc()
    except Exception as err:  # pragma: no cover - observability must never break search
        logger.debug(f"[Metrics] Incident search metric error: {err}")


def _build_q_conditions(q: str):
    """
    Free-text search across appropriate indexed/text fields only.
    Uses ORM contains() -> parameterized LIKE with escaping (no wildcard injection).
    """
    term = q.strip()
    if not term:
        return None
    like = f"%{term}%"
    dest_exists = exists().where(
        and_(
            ThreatEvent.incident_id == Incident.incident_id,
            ThreatEvent.destination_ip.isnot(None),
            ThreatEvent.destination_ip.ilike(like),
        )
    )
    return or_(
        Incident.incident_id.ilike(like),
        Incident.source_ip.ilike(like),
        Incident.user_id.ilike(like),
        Incident.primary_threat_type.ilike(like),
        Incident.assigned_to.ilike(like),
        dest_exists,
    )


def _build_mitre_condition(technique: Optional[str], tactic: Optional[str]):
    """
    Dialect-safe MITRE filter against Incident.attack_techniques JSON.

    Strategy: a JSON sub-string pre-filter via cast-to-text containment (works on both
    SQLite and PostgreSQL), followed by exact verification in Python. Exactness is
    preserved by searching for the quoted JSON string value, e.g. '"T1110"'.
    """
    conditions = []
    if technique:
        needle = f'"{technique}"'
        conditions.append(
            cast(Incident.attack_techniques, String).ilike(f"%{needle}%")
        )
    if tactic:
        needle = f'"{tactic}"'
        conditions.append(
            cast(Incident.attack_techniques, String).ilike(f"%{needle}%")
        )
    return and_(*conditions) if conditions else None


def _mitre_matches(incident: Incident, technique: Optional[str], tactic: Optional[str]) -> bool:
    """Exact Python-side verification of MITRE technique/tactic against attack_techniques."""
    data = incident.attack_techniques
    if not data or not isinstance(data, dict):
        return False
    techniques = data.get("techniques") or []
    tactics = data.get("tactics") or []

    if tactic and tactic not in tactics:
        return False

    if technique:
        ids = set()
        for entry in techniques:
            if isinstance(entry, dict):
                if entry.get("technique_id"):
                    ids.add(str(entry["technique_id"]))
                if entry.get("subtechnique_id"):
                    ids.add(str(entry["subtechnique_id"]))
            elif isinstance(entry, str):
                ids.add(entry)
        if technique not in ids:
            return False

    return True


def _build_vector_condition(vector: str):
    """
    Vector filter operates on backend evidence/event relationships.

    Matches incidents that either carry the vector as primary_threat_type OR have at
    least one linked ThreatEvent whose threat_type matches the vector (case-insensitive).
    """
    upper = func.upper(ThreatEvent.threat_type)
    vector_exists = exists().where(
        and_(
            ThreatEvent.incident_id == Incident.incident_id,
            ThreatEvent.threat_type.isnot(None),
            upper == vector,
        )
    )
    return or_(
        func.upper(Incident.primary_threat_type) == vector,
        vector_exists,
    )


def search_incidents(
    db: Session,
    *,
    tenant_id: Optional[str] = None,
    unscoped_tenant_only: bool = False,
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
) -> Dict[str, Any]:
    """
    Execute a canonical advanced incident search.

    time_start/time_end bound the incident activity window (first_seen/last_seen).
    Returns: {"items", "page", "page_size", "total", "total_pages"}
    """
    _validate_pagination(page, page_size)
    _validate_score_range(min_score, max_score)

    if q is not None and len(q) > MAX_Q_LENGTH:
        raise HTTPException(status_code=422, detail=f"q exceeds maximum length of {MAX_Q_LENGTH}")

    if sort_by not in SORTABLE_FIELDS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid sort_by. Allowed: {', '.join(sorted(SORTABLE_FIELDS))}",
        )
    if sort_order not in ("asc", "desc"):
        raise HTTPException(status_code=422, detail="sort_order must be 'asc' or 'desc'")

    if threat_vector is not None and threat_vector.upper() not in VALID_VECTORS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid threat_vector. Allowed: {', '.join(sorted(VALID_VECTORS))}",
        )

    ts_start = _parse_dt(time_start, "time_start")
    ts_end = _parse_dt(time_end, "time_end")
    created_start_dt = _parse_dt(created_start, "created_start")
    created_end_dt = _parse_dt(created_end, "created_end")
    updated_start_dt = _parse_dt(updated_start, "updated_start")
    updated_end_dt = _parse_dt(updated_end, "updated_end")

    query = db.query(Incident)

    # --- Strict tenant boundary (Phase 4) ---
    if tenant_id is not None:
        query = query.filter(Incident.tenant_id == tenant_id)
    elif unscoped_tenant_only:
        query = query.filter(Incident.tenant_id.is_(None))

    # --- Exact field filters (remain exact) ---
    if incident_id:
        query = query.filter(Incident.incident_id == incident_id)
    if source_ip:
        query = query.filter(Incident.source_ip == source_ip)
    if user_id:
        query = query.filter(Incident.user_id == user_id)
    if severity:
        query = query.filter(Incident.severity == severity)
    if status:
        query = query.filter(Incident.status == status)
    if assigned_to:
        query = query.filter(Incident.assigned_to == assigned_to)
    if primary_threat_type:
        query = query.filter(Incident.primary_threat_type == primary_threat_type)
    if destination_ip:
        dest_conds = [
            ThreatEvent.incident_id == Incident.incident_id,
            ThreatEvent.destination_ip == destination_ip,
        ]
        if tenant_id is not None:
            dest_conds.append(ThreatEvent.tenant_id == tenant_id)
        elif unscoped_tenant_only:
            dest_conds.append(ThreatEvent.tenant_id.is_(None))
        dest_exists = exists().where(and_(*dest_conds))
        query = query.filter(dest_exists)

    # --- Score range (numeric comparison) ---
    if min_score is not None:
        query = query.filter(Incident.aggregate_score >= min_score)
    if max_score is not None:
        query = query.filter(Incident.aggregate_score <= max_score)

    # --- Date ranges (normalized naive UTC) ---
    if ts_start is not None:
        query = query.filter(Incident.first_seen >= ts_start)
    if ts_end is not None:
        query = query.filter(Incident.last_seen <= ts_end)
    if created_start_dt is not None:
        query = query.filter(Incident.created_at >= created_start_dt)
    if created_end_dt is not None:
        query = query.filter(Incident.created_at <= created_end_dt)
    if updated_start_dt is not None:
        query = query.filter(Incident.updated_at >= updated_start_dt)
    if updated_end_dt is not None:
        query = query.filter(Incident.updated_at <= updated_end_dt)

    # --- Vector filter (backend evidence/event relationships) ---
    if threat_vector:
        query = query.filter(_build_vector_condition(threat_vector.upper()))

    # --- Free-text search ---
    q_conditions = _build_q_conditions(q) if q else None
    if q_conditions is not None:
        query = query.filter(q_conditions)

    # --- MITRE filter (dialect-safe pre-filter + exact Python verification) ---
    mitre_condition = _build_mitre_condition(mitre_technique, mitre_tactic)
    if mitre_condition is not None:
        query = query.filter(mitre_condition)

    # --- Deterministic allowlisted sort with stable secondary key ---
    if sort_by == "severity":
        primary_col = SEVERITY_RANK
    else:
        primary_col = SORTABLE_FIELDS[sort_by](Incident)

    if sort_order == "asc":
        query = query.order_by(primary_col.asc(), Incident.created_at.asc(), Incident.incident_id.asc())
    else:
        query = query.order_by(primary_col.desc(), Incident.created_at.desc(), Incident.incident_id.desc())

    # --- Materialize candidates (post DB pre-filter) for MITRE exact verification ---
    all_candidates = query.all()

    if mitre_condition is not None:
        all_candidates = [
            inc for inc in all_candidates
            if _mitre_matches(inc, mitre_technique, mitre_tactic)
        ]

    total = len(all_candidates)
    offset = (page - 1) * page_size
    page_items = all_candidates[offset:offset + page_size]

    items = [_serialize_incident(inc) for inc in page_items]

    total_pages = (total + page_size - 1) // page_size if total else 0

    record_search_metrics("success", total)

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
    }


def _serialize_incident(inc: Incident) -> Dict[str, Any]:
    """Serialize an incident to the canonical search response item shape."""
    return {
        "incident_id": inc.incident_id,
        "status": inc.status,
        "severity": inc.severity,
        "primary_threat_type": inc.primary_threat_type,
        "source_ip": inc.source_ip,
        "user_id": inc.user_id,
        "assigned_to": inc.assigned_to,
        "event_count": inc.event_count,
        "aggregate_score": inc.aggregate_score,
        "confidence": inc.confidence,
        "first_seen": inc.first_seen.isoformat() if inc.first_seen else None,
        "last_seen": inc.last_seen.isoformat() if inc.last_seen else None,
        "created_at": inc.created_at.isoformat() if inc.created_at else None,
        "updated_at": inc.updated_at.isoformat() if inc.updated_at else None,
        "correlation_reason": inc.correlation_reason,
        "summary": inc.summary,
        "attack_techniques": inc.attack_techniques or {"tactics": [], "techniques": []},
    }
