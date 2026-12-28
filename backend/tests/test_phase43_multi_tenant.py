"""Phase 4.3 — Multi-tenant isolation, RBAC, membership & migration integrity tests."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.app.core.canonical_evidence import CanonicalEvidence
from backend.app.db.models import Base, Incident, Tenant, ThreatEvent, UserTenantMembership
from backend.app.security.tenant_context import (
    TenantAccessError,
    TenantRole,
    assert_same_tenant,
    bind_evidence_tenant,
    resolve_tenant_context,
    scope_query_to_tenant,
)


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        # Seed two tenants + memberships
        t_a = Tenant(id="tenant-a", name="Org A", slug="org-a", tenant_type="organization", is_active=True)
        t_b = Tenant(id="tenant-b", name="Org B", slug="org-b", tenant_type="organization", is_active=True)
        t_off = Tenant(id="tenant-off", name="Inactive", slug="inactive", tenant_type="organization", is_active=False)
        session.add_all([t_a, t_b, t_off])
        session.add_all([
            UserTenantMembership(user_id="user-a", tenant_id="tenant-a", role="analyst", status="active"),
            UserTenantMembership(user_id="user-owner", tenant_id="tenant-a", role="owner", status="active"),
            UserTenantMembership(user_id="user-viewer", tenant_id="tenant-a", role="viewer", status="active"),
            UserTenantMembership(user_id="user-inactive", tenant_id="tenant-a", role="analyst", status="inactive"),
            UserTenantMembership(user_id="user-revoked", tenant_id="tenant-a", role="admin", status="revoked"),
            UserTenantMembership(user_id="user-b", tenant_id="tenant-b", role="owner", status="active"),
            UserTenantMembership(user_id="user-off", tenant_id="tenant-off", role="owner", status="active"),
        ])
        # Seed incidents (including an unowned legacy row with tenant_id=None)
        session.add_all([
            Incident(incident_id="INC-A1", tenant_id="tenant-a", status="OPEN", severity="HIGH", aggregate_score=0.8),
            Incident(incident_id="INC-B1", tenant_id="tenant-b", status="OPEN", severity="CRITICAL", aggregate_score=0.95),
            Incident(incident_id="INC-LEGACY", tenant_id=None, status="OPEN", severity="LOW", aggregate_score=0.2),
        ])
        session.commit()
        yield session
    finally:
        session.close()


def test_resolve_valid_membership(db_session):
    ctx = resolve_tenant_context(db_session, {"uid": "user-a"}, "tenant-a")
    assert ctx.tenant_id == "tenant-a"
    assert ctx.role == TenantRole.ANALYST


@pytest.mark.parametrize("user,tid,expected_code", [
    (None, "tenant-a", 401),
    ({"uid": "user-a"}, None, 403),
    ({"uid": "user-a"}, "", 403),
    ({"uid": "user-a"}, "tenant-b", 403),        # unauthorized org switch
    ({"uid": "user-inactive"}, "tenant-a", 403),  # inactive membership
    ({"uid": "user-revoked"}, "tenant-a", 403),   # revoked membership
    ({"uid": "user-off"}, "tenant-off", 403),     # inactive tenant
    ({"uid": "stranger"}, "tenant-a", 403),       # no membership
])
def test_resolve_rejects_unauthorized_requests(db_session, user, tid, expected_code):
    with pytest.raises(TenantAccessError) as exc:
        resolve_tenant_context(db_session, user, tid)
    assert exc.value.status_code == expected_code


def test_tenant_scoped_query_excludes_other_tenant_and_legacy_null(db_session):
    ctx_a = resolve_tenant_context(db_session, {"uid": "user-a"}, "tenant-a")
    rows = scope_query_to_tenant(db_session.query(Incident), Incident, ctx_a).all()
    assert [r.incident_id for r in rows] == ["INC-A1"]


def test_assert_same_tenant_blocks_cross_tenant_and_null(db_session):
    ctx_a = resolve_tenant_context(db_session, {"uid": "user-a"}, "tenant-a")
    assert_same_tenant("tenant-a", ctx_a)
    for bad_tid in ("tenant-b", None):
        with pytest.raises(TenantAccessError):
            assert_same_tenant(bad_tid, ctx_a)


def test_rbac_permission_matrix(db_session):
    viewer = resolve_tenant_context(db_session, {"uid": "user-viewer"}, "tenant-a")
    analyst = resolve_tenant_context(db_session, {"uid": "user-a"}, "tenant-a")
    owner = resolve_tenant_context(db_session, {"uid": "user-owner"}, "tenant-a")
    assert viewer.has_permission("view_incidents")
    assert not viewer.has_permission("update_incidents")
    assert not viewer.has_permission("manage_members")
    assert analyst.has_permission("export_reports")
    assert not analyst.has_permission("manage_members")
    assert owner.has_permission("manage_members")
    assert owner.has_permission("change_settings")


def test_canonical_evidence_tenant_binding(db_session):
    ctx_a = resolve_tenant_context(db_session, {"uid": "user-a"}, "tenant-a")
    ev = CanonicalEvidence(source_module="network", analysis_status="COMPLETE", risk_score=0.2)
    assert ev.tenant_id is None
    bound = bind_evidence_tenant(ev, ctx_a)
    assert bound.tenant_id == "tenant-a"
    with pytest.raises(TenantAccessError):
        bind_evidence_tenant(ev, None)


def test_unique_membership_constraint_enforced(db_session):
    db_session.add(UserTenantMembership(user_id="user-a", tenant_id="tenant-a", role="viewer", status="active"))
    with pytest.raises(IntegrityError):
        db_session.commit()
