"""Seed a disposable SQLite database with deterministic E2E tenants and records.

Strictly refuses production or default developer database paths.
Usage:
    DATABASE_URL=sqlite:////tmp/cyberai_e2e.db python3 backend/scripts/seed_e2e_tenants.py
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Incident, ThreatEvent
from app.security.tenant_context import TenantAwareAuditService, TenantMembershipService


def main() -> None:
    db_url = os.getenv("DATABASE_URL", "")
    if not db_url.startswith("sqlite:////tmp/") and "e2e" not in db_url.lower():
        raise SystemExit(
            "Refusing to seed non-disposable DATABASE_URL. "
            "Use sqlite:////tmp/cyberai_e2e.db or a URL containing 'e2e'."
        )

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    try:
        TenantMembershipService.create_tenant(
            db, tenant_id="e2e-tenant-a", name="Acme E2E", slug="acme-e2e", owner_user_id="e2e-user-a"
        )
        TenantMembershipService.create_tenant(
            db, tenant_id="e2e-tenant-b", name="Beta E2E", slug="beta-e2e", owner_user_id="e2e-user-b"
        )

        for inc_id, tid, sev, ip in (
            ("INC-E2E-A1", "e2e-tenant-a", "HIGH", "10.10.1.5"),
            ("INC-E2E-B1", "e2e-tenant-b", "CRITICAL", "10.20.1.5"),
        ):
            db.add(Incident(
                incident_id=inc_id, tenant_id=tid,
                created_at=now, updated_at=now, first_seen=now, last_seen=now,
                status="OPEN", severity=sev, aggregate_score=0.85,
                source_ip=ip, primary_threat_type="NETWORK", event_count=1,
            ))
            db.add(ThreatEvent(
                tenant_id=tid, incident_id=inc_id, severity=sev,
                threat_score=85, threat_type="NETWORK", source_ip=ip, timestamp=now,
            ))
            TenantAwareAuditService.record_event(
                "E2E_SEEDED_INCIDENT",
                db=db,
                tenant_id=tid,
                actor_id="e2e-seed",
                resource=f"incident:{inc_id}",
            )

        db.commit()
        print(f"Seeded disposable E2E database: {db_url}")
    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    main()
