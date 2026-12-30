"""
Phase 5.3 SOAR Service Layer.

Handles playbook queries, target derivation, RBAC verification, idempotency checks,
explicit confirmation flows, dry-run simulations, atomic execution, audit logging,
SOAR metrics, and WebSocket notifications.
"""

import uuid
import time
import logging
from datetime import datetime, timezone


def _utc_now() -> datetime:
    """Return naive UTC datetime matching existing SQLAlchemy DateTime columns without deprecation warnings."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
from typing import List, Optional, Dict, Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.models import Incident, SOARAction
from app.db.transaction import atomic_transaction
from app.core.audit_logger import Auditor
from app.security.rbac import get_user_role, Role
from .playbooks import PLAYBOOK_REGISTRY, get_playbook
from .executor import BaseActionExecutor, SimulatedSOARExecutor
from .schemas import (
    PlaybookSummaryResponse,
    SOARActionRequest,
    SOARActionResponse,
)

logger = logging.getLogger("Cyberai.SOAR.Service")


class SOARService:
    """SOAR Orchestration and Containment Service."""

    def __init__(self, executor: Optional[BaseActionExecutor] = None):
        self.executor = executor or SimulatedSOARExecutor()

    def _verify_analyst_access(self, user_email: str):
        """Server-side RBAC check: Viewers receive HTTP 403 Forbidden."""
        user_role = get_user_role(user_email)
        if user_role not in [Role.ADMIN, Role.ANALYST]:
            logger.warning(f"[SOAR] RBAC Violation: User {user_email} with role {user_role} attempted containment.")
            raise HTTPException(
                status_code=403,
                detail="Access denied. Only Analysts and Admins can execute SOAR containment playbooks."
            )

    def _derive_target(self, incident: Incident, target_type: str) -> str:
        """Derive authoritative target reference from trusted incident data."""
        if target_type == "SOURCE_IP":
            target = incident.source_ip
            if not target:
                raise HTTPException(status_code=400, detail="Incident does not specify a valid source IP for isolation.")
            return target
        elif target_type == "USER_ID":
            target = incident.user_id
            if not target:
                raise HTTPException(status_code=400, detail="Incident does not specify a valid User ID for session/credential action.")
            return target
        elif target_type == "INCIDENT":
            return incident.incident_id
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported target type: {target_type}")

    def get_available_playbooks(
        self,
        incident_id: str,
        db: Session,
        tenant_ctx: Optional[Any] = None,
    ) -> List[PlaybookSummaryResponse]:
        """Fetch available playbooks enriched with authoritative target data for incident."""
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found.")
        if tenant_ctx is not None:
            from app.security.tenant_context import assert_same_tenant, TenantAccessError
            try:
                assert_same_tenant(incident.tenant_id, tenant_ctx)
            except TenantAccessError as err:
                raise HTTPException(status_code=err.status_code, detail=err.message)

        summaries = []
        for p_id, p_def in PLAYBOOK_REGISTRY.items():
            target_ref = None
            try:
                target_ref = self._derive_target(incident, p_def.target_type)
            except Exception:
                pass

            summaries.append(
                PlaybookSummaryResponse(
                    id=p_def.id,
                    name=p_def.name,
                    description=p_def.description,
                    action_type=p_def.action_type,
                    target_type=p_def.target_type,
                    target_reference=target_ref,
                    risk_level=p_def.risk_level,
                    requires_confirmation=p_def.requires_confirmation,
                    supports_dry_run=p_def.supports_dry_run,
                    enabled=p_def.enabled,
                )
            )
        return summaries

    async def create_action(
        self,
        incident_id: str,
        request: SOARActionRequest,
        user_email: str,
        db: Session,
        tenant_ctx: Optional[Any] = None,
    ) -> SOARActionResponse:
        """
        Create a SOAR containment action request.
        
        Validates RBAC, tenant ownership, playbook existence, incident lifecycle,
        idempotency key, and target authority. Performs dry-run or queues for
        confirmation/execution.
        """
        # 1. RBAC Check
        self._verify_analyst_access(user_email)

        # 2. Fetch Incident & Validate Tenant + Lifecycle
        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident:
            raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found.")

        resolved_tenant_id = None
        if tenant_ctx is not None:
            from app.security.tenant_context import assert_same_tenant, TenantAccessError, TenantAwareAuditService
            try:
                assert_same_tenant(incident.tenant_id, tenant_ctx)
            except TenantAccessError as err:
                TenantAwareAuditService.record_event(
                    "SOAR_CROSS_TENANT_DENIED",
                    db=db,
                    ctx=tenant_ctx,
                    actor_email=user_email,
                    resource=f"incident:{incident_id}",
                    success=False,
                    extra={"playbook_id": request.playbook_id},
                )
                raise HTTPException(status_code=err.status_code, detail=err.message)
            resolved_tenant_id = tenant_ctx.tenant_id

        if incident.status in ["CLOSED", "RESOLVED"]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot execute containment on {incident.status} incident. Re-open incident first."
            )

        if incident.status == "CONTAINED" and request.playbook_id == "INCIDENT_CONTAINMENT":
            raise HTTPException(
                status_code=400,
                detail="Incident is already CONTAINED. Duplicate full containment is not permitted."
            )

        # 3. Fetch Playbook Definition
        playbook = get_playbook(request.playbook_id)
        if not playbook or not playbook.enabled:
            raise HTTPException(status_code=400, detail=f"Playbook '{request.playbook_id}' is invalid or disabled.")

        # 4. Authoritative Target Derivation
        target_ref = self._derive_target(incident, playbook.target_type)

        # 5. Idempotency Key Check (tenant-scoped when tenant_ctx is provided)
        base_key = request.idempotency_key or f"{incident_id}:{playbook.id}:{target_ref}:{request.dry_run}"
        idempotency_key = f"{resolved_tenant_id}:{base_key}" if resolved_tenant_id else base_key
        existing_action = db.query(SOARAction).filter(SOARAction.idempotency_key == idempotency_key).first()
        if existing_action:
            logger.info(f"[SOAR] Duplicate idempotency key '{idempotency_key}'. Returning existing action {existing_action.action_id}.")
            return SOARActionResponse.model_validate(existing_action)

        # 6. Prepare Action Model
        action_id = f"SOAR-{uuid.uuid4().hex[:8].upper()}"
        start_time = time.perf_counter()

        action = SOARAction(
            action_id=action_id,
            tenant_id=resolved_tenant_id or incident.tenant_id,
            incident_id=incident_id,
            playbook_id=playbook.id,
            action_type=playbook.action_type,
            target_type=playbook.target_type,
            target_reference=target_ref,
            requested_by=user_email,
            requested_at=_utc_now(),
            dry_run=request.dry_run,
            requires_confirmation=playbook.requires_confirmation,
            idempotency_key=idempotency_key,
        )

        # 7. Execute Flow: Dry-Run vs Confirmation vs Immediate
        if request.dry_run:
            action.status = "DRY_RUN"
            action.completed_at = _utc_now()
            action.result = {
                "provider": "SIMULATED",
                "execution": "DRY_RUN",
                "message": f"Dry-run simulation complete for {playbook.name} on target {target_ref}.",
                "target": target_ref,
            }
            self._record_metrics(playbook.id, "DRY_RUN", time.perf_counter() - start_time)
            await self._notify_websocket("soar_action_requested", action)

        elif playbook.requires_confirmation and not request.confirmation_token:
            action.status = "REQUESTED"
            action.confirmation_token = f"CONFIRM-{uuid.uuid4().hex[:12].upper()}"
            action.result = {
                "provider": "NONE",
                "execution": "PENDING_CONFIRMATION",
                "message": f"Explicit confirmation required before executing {playbook.name}.",
            }
            self._record_metrics(playbook.id, "REQUESTED", time.perf_counter() - start_time)
            await self._notify_websocket("soar_action_requested", action)

        else:
            # Execute Immediately or Confirmed
            await self._execute_playbook_action(action, playbook, target_ref, incident, db, start_time)

        # 8. Persist Action and Audit Log atomically
        with atomic_transaction(db):
            db.add(action)

        Auditor.log_event(
            f"SOAR_ACTION_{action.status}",
            {"user_email": user_email, "request_id": action.action_id},
            db=db,
            extra={
                "action_id": action.action_id,
                "incident_id": incident_id,
                "playbook_id": playbook.id,
                "target_type": playbook.target_type,
                "target_reference": target_ref,
                "dry_run": action.dry_run,
                "status": action.status,
            }
        )

        db.refresh(action)
        return SOARActionResponse.model_validate(action)

    async def confirm_action(
        self,
        incident_id: str,
        action_id: str,
        confirmation_token: str,
        user_email: str,
        db: Session
    ) -> SOARActionResponse:
        """Explicitly confirm and execute a pending SOAR action."""
        self._verify_analyst_access(user_email)

        action = db.query(SOARAction).filter(
            SOARAction.action_id == action_id,
            SOARAction.incident_id == incident_id
        ).first()

        if not action:
            raise HTTPException(status_code=404, detail=f"SOAR Action {action_id} not found.")

        if action.status != "REQUESTED":
            raise HTTPException(status_code=400, detail=f"Action {action_id} is in status '{action.status}' and cannot be confirmed.")

        if action.confirmation_token != confirmation_token:
            raise HTTPException(status_code=403, detail="Invalid confirmation token.")

        incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
        if not incident or incident.status in ["CLOSED", "RESOLVED"]:
            raise HTTPException(status_code=400, detail="Cannot confirm containment on closed/resolved incident.")

        playbook = get_playbook(action.playbook_id)
        if not playbook:
            raise HTTPException(status_code=400, detail="Playbook definition missing.")

        start_time = time.perf_counter()
        action.status = "CONFIRMED"
        action.started_at = _utc_now()

        await self._execute_playbook_action(action, playbook, action.target_reference, incident, db, start_time)

        with atomic_transaction(db):
            pass  # Update already tracked action

        Auditor.log_event(
            "SOAR_ACTION_CONFIRMED",
            {"user_email": user_email, "request_id": action_id},
            db=db,
            extra={
                "action_id": action_id,
                "incident_id": incident_id,
                "playbook_id": playbook.id,
                "status": action.status,
            }
        )

        db.refresh(action)
        return SOARActionResponse.model_validate(action)

    async def cancel_action(
        self,
        incident_id: str,
        action_id: str,
        user_email: str,
        db: Session
    ) -> SOARActionResponse:
        """Cancel a pending SOAR containment action."""
        self._verify_analyst_access(user_email)

        action = db.query(SOARAction).filter(
            SOARAction.action_id == action_id,
            SOARAction.incident_id == incident_id
        ).first()

        if not action:
            raise HTTPException(status_code=404, detail=f"SOAR Action {action_id} not found.")

        if action.status not in ["REQUESTED", "CONFIRMED"]:
            raise HTTPException(status_code=400, detail=f"Action {action_id} in status '{action.status}' cannot be cancelled.")

        action.status = "CANCELLED"
        action.completed_at = _utc_now()
        action.result = {"provider": "CYBERAI_INTERNAL", "execution": "CANCELLED", "message": "Action cancelled by analyst."}

        with atomic_transaction(db):
            pass

        self._record_metrics(action.playbook_id, "CANCELLED", 0.0)
        await self._notify_websocket("soar_action_cancelled", action)

        Auditor.log_event(
            "SOAR_ACTION_CANCELLED",
            {"user_email": user_email, "request_id": action_id},
            db=db,
            extra={"action_id": action_id, "incident_id": incident_id, "playbook_id": action.playbook_id}
        )

        db.refresh(action)
        return SOARActionResponse.model_validate(action)

    def get_action_history(
        self,
        incident_id: str,
        db: Session,
        status: Optional[str] = None,
        playbook_id: Optional[str] = None,
    ) -> List[SOARActionResponse]:
        """Fetch containment action history for incident, with optional status/playbook filters."""
        query = db.query(SOARAction).filter(SOARAction.incident_id == incident_id)
        if status:
            query = query.filter(SOARAction.status == status)
        if playbook_id:
            query = query.filter(SOARAction.playbook_id == playbook_id)
        actions = query.order_by(SOARAction.requested_at.desc()).all()

        return [SOARActionResponse.model_validate(a) for a in actions]

    # --- Private Helpers ---

    async def _execute_playbook_action(
        self,
        action: SOARAction,
        playbook: Any,
        target_ref: str,
        incident: Incident,
        db: Session,
        start_time: float
    ):
        """Invoke executor backend safely and record results."""
        action.started_at = _utc_now()
        action.status = "RUNNING"
        await self._notify_websocket("soar_action_started", action)

        try:
            if playbook.action_type == "IP_ISOLATION":
                res = await self.executor.execute_ip_isolation(target_ref, action.action_id)
            elif playbook.action_type == "USER_SESSION_REVOCATION":
                res = await self.executor.execute_session_revocation(target_ref, action.action_id)
            elif playbook.action_type == "CREDENTIAL_RESET_REQUEST":
                res = await self.executor.execute_credential_reset(target_ref, action.action_id)
            elif playbook.action_type == "INCIDENT_CONTAINMENT":
                res = await self.executor.execute_incident_containment(incident.incident_id, action.action_id)
                # Update incident status to CONTAINED via incident manager transition if permitted
                if incident.status in ["OPEN", "INVESTIGATING"]:
                    from app.core.incident_manager import IncidentManager
                    mgr = IncidentManager()
                    try:
                        mgr.update_status(incident.incident_id, "CONTAINED", action.requested_by, db)
                    except Exception as err:
                        logger.warning(f"[SOAR] Failed to transition incident to CONTAINED: {err}")
            else:
                res = {"provider": "NONE", "execution": "FAILED", "message": f"Unknown action type {playbook.action_type}"}

            action.completed_at = _utc_now()
            action.result = res
            status_res = res.get("status", "SUCCEEDED")
            action.status = status_res if status_res in ["SUCCEEDED", "SIMULATED", "NOT_CONNECTED"] else "SUCCEEDED"

            duration = time.perf_counter() - start_time
            self._record_metrics(playbook.id, action.status, duration)
            await self._notify_websocket("soar_action_completed", action)

        except Exception as e:
            logger.error(f"[SOAR] Playbook execution error: {e}")
            action.completed_at = _utc_now()
            action.status = "FAILED"
            action.error_message = str(e)
            action.result = {"provider": "ERROR", "execution": "FAILED", "message": str(e)}
            
            duration = time.perf_counter() - start_time
            self._record_metrics(playbook.id, "FAILED", duration, error=True)
            await self._notify_websocket("soar_action_failed", action)

    def _record_metrics(self, playbook_id: str, status: str, duration: float, error: bool = False):
        """Record low-cardinality SOAR metrics."""
        try:
            from app.core.metrics import (
                SOAR_ACTIONS_TOTAL,
                SOAR_ACTION_DURATION_SECONDS,
                SOAR_ACTION_ERRORS_TOTAL,
            )
            SOAR_ACTIONS_TOTAL.labels(playbook_id=playbook_id, status=status).inc()
            SOAR_ACTION_DURATION_SECONDS.labels(playbook_id=playbook_id).observe(duration)
            if error or status == "FAILED":
                SOAR_ACTION_ERRORS_TOTAL.labels(playbook_id=playbook_id).inc()
        except Exception as e:
            logger.debug(f"[Metrics] SOAR metric record error: {e}")

    async def _notify_websocket(self, event_type: str, action: SOARAction):
        """Broadcast SOAR event across cluster via Redis Pub/Sub."""
        try:
            from app.websocket_manager import manager
            payload = {
                "action_id": action.action_id,
                "incident_id": action.incident_id,
                "playbook_id": action.playbook_id,
                "action_type": action.action_type,
                "status": action.status,
                "dry_run": action.dry_run,
                "requested_by": action.requested_by,
                "timestamp": _utc_now().isoformat(),
            }
            await manager.publish_event(event_type, payload)
        except Exception as err:
            logger.debug(f"[WS] SOAR notification error: {err}")
