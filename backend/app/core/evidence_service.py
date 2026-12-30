"""Phase 7.2 — Tenant-Scoped Canonical Evidence Persistence & Retrieval Service.

Owns validation, idempotent persistence, tenant isolation, incident association,
and dashboard summary aggregation. Never commits transactions owned by callers.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple, Union

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db.models import CanonicalEvidenceRecord, Incident
from .canonical_evidence import CanonicalEvidence

MAX_JSON_KEYS = 200


class EvidenceService:
    """Service layer for CanonicalEvidenceRecord lifecycle."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _validate(evidence: Union[CanonicalEvidence, Dict[str, Any]]) -> CanonicalEvidence:
        if isinstance(evidence, CanonicalEvidence):
            return evidence
        if isinstance(evidence, dict):
            return CanonicalEvidence.model_validate(evidence)
        raise ValueError(f"Expected CanonicalEvidence or dict, got {type(evidence).__name__}")

    @staticmethod
    def _check_json_bounds(payload: Dict[str, Any], field_name: str) -> None:
        if len(payload) > MAX_JSON_KEYS:
            raise ValueError(f"{field_name} exceeds maximum allowed keys ({MAX_JSON_KEYS})")

    def get_by_id(self, evidence_id: str, tenant_id: str) -> Optional[CanonicalEvidenceRecord]:
        if not tenant_id or not evidence_id:
            return None
        return (
            self.db.query(CanonicalEvidenceRecord)
            .filter(
                CanonicalEvidenceRecord.id == str(evidence_id),
                CanonicalEvidenceRecord.tenant_id == tenant_id,
            )
            .first()
        )

    def persist(
        self,
        evidence: Union[CanonicalEvidence, Dict[str, Any]],
        tenant_id: str,
        *,
        incident_id: Optional[str] = None,
    ) -> CanonicalEvidenceRecord:
        """Validate and idempotently persist canonical evidence for trusted tenant_id."""
        if not tenant_id or not isinstance(tenant_id, str):
            raise ValueError("Trusted tenant_id is required to persist canonical evidence")

        validated = self._validate(evidence)
        if validated.tenant_id is not None and validated.tenant_id != tenant_id:
            raise PermissionError("Evidence tenant_id does not match authenticated tenant context")

        self._check_json_bounds(validated.indicators, "indicators")
        self._check_json_bounds(validated.provenance, "provenance")

        if incident_id is not None:
            inc = (
                self.db.query(Incident)
                .filter(Incident.incident_id == incident_id, Incident.tenant_id == tenant_id)
                .first()
            )
            if inc is None:
                raise PermissionError(
                    f"Incident '{incident_id}' not found in tenant '{tenant_id}'"
                )

        ev_id = str(validated.evidence_id)
        existing_any = (
            self.db.query(CanonicalEvidenceRecord)
            .filter(CanonicalEvidenceRecord.id == ev_id)
            .first()
        )
        if existing_any is not None:
            if existing_any.tenant_id != tenant_id:
                raise PermissionError("Cross-tenant evidence ID collision rejected")
            # Idempotent: never silently overwrite persisted evidence.
            return existing_any

        record = CanonicalEvidenceRecord(
            id=ev_id,
            schema_version=validated.schema_version,
            tenant_id=tenant_id,
            incident_id=incident_id,
            source_module=validated.source_module,
            source_type=validated.source_type,
            analysis_status=validated.analysis_status,
            entity_type=validated.entity_type,
            entity_reference=validated.entity_reference,
            verdict=validated.verdict,
            severity=validated.severity,
            confidence=validated.confidence,
            risk_score=validated.risk_score,
            model_name=validated.model_name,
            model_version=validated.model_version,
            feature_contract_version=validated.feature_contract_version,
            indicators=dict(validated.indicators),
            explanation=validated.explanation,
            provenance=dict(validated.provenance),
            observed_at=validated.observed_at.astimezone(timezone.utc),
            ingested_at=validated.ingested_at.astimezone(timezone.utc),
            created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        self.db.add(record)
        self.db.flush()
        return record

    def attach_to_incident(
        self, evidence_id: str, incident_id: str, tenant_id: str
    ) -> CanonicalEvidenceRecord:
        record = self.get_by_id(evidence_id, tenant_id)
        if record is None:
            raise LookupError(f"Evidence '{evidence_id}' not found in tenant '{tenant_id}'")
        inc = (
            self.db.query(Incident)
            .filter(Incident.incident_id == incident_id, Incident.tenant_id == tenant_id)
            .first()
        )
        if inc is None:
            raise PermissionError(f"Incident '{incident_id}' not found in tenant '{tenant_id}'")
        record.incident_id = incident_id
        self.db.flush()
        return record

    def list_for_tenant(
        self,
        tenant_id: str,
        *,
        source_module: Optional[str] = None,
        incident_id: Optional[str] = None,
        analysis_status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[CanonicalEvidenceRecord], int]:
        limit = max(1, min(int(limit), 200))
        offset = max(0, int(offset))
        q = self.db.query(CanonicalEvidenceRecord).filter(
            CanonicalEvidenceRecord.tenant_id == tenant_id
        )
        if source_module:
            q = q.filter(CanonicalEvidenceRecord.source_module == source_module)
        if incident_id:
            q = q.filter(CanonicalEvidenceRecord.incident_id == incident_id)
        if analysis_status:
            q = q.filter(CanonicalEvidenceRecord.analysis_status == analysis_status)
        total = q.count()
        items = (
            q.order_by(CanonicalEvidenceRecord.observed_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return items, total

    def summary_for_tenant(self, tenant_id: str) -> Dict[str, Any]:
        by_module = dict(
            self.db.query(
                CanonicalEvidenceRecord.source_module,
                func.count(CanonicalEvidenceRecord.id),
            )
            .filter(CanonicalEvidenceRecord.tenant_id == tenant_id)
            .group_by(CanonicalEvidenceRecord.source_module)
            .all()
        )
        by_status = dict(
            self.db.query(
                CanonicalEvidenceRecord.analysis_status,
                func.count(CanonicalEvidenceRecord.id),
            )
            .filter(CanonicalEvidenceRecord.tenant_id == tenant_id)
            .group_by(CanonicalEvidenceRecord.analysis_status)
            .all()
        )
        return {
            "total": sum(by_module.values()),
            "by_module": by_module,
            "by_status": by_status,
        }

    @staticmethod
    def serialize(record: CanonicalEvidenceRecord) -> Dict[str, Any]:
        return {
            "id": record.id,
            "schema_version": record.schema_version,
            "tenant_id": record.tenant_id,
            "incident_id": record.incident_id,
            "source_module": record.source_module,
            "source_type": record.source_type,
            "analysis_status": record.analysis_status,
            "entity_type": record.entity_type,
            "entity_reference": record.entity_reference,
            "verdict": record.verdict,
            "severity": record.severity,
            "confidence": record.confidence,
            "risk_score": record.risk_score,
            "model_name": record.model_name,
            "model_version": record.model_version,
            "feature_contract_version": record.feature_contract_version,
            "indicators": record.indicators or {},
            "explanation": record.explanation,
            "provenance": record.provenance or {},
            "observed_at": record.observed_at.isoformat() if record.observed_at else None,
            "ingested_at": record.ingested_at.isoformat() if record.ingested_at else None,
        }
