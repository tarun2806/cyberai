import logging
import math
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from ..db.models import Incident, ThreatEvent, IncidentNote
from ..db.transaction import atomic_transaction
from ..config.loader import get_config

logger = logging.getLogger(__name__)


class IncidentManager:
    """
    Manages incident lifecycle and correlation.
    
    Conceptual separation:
    - Detection: "What happened?" (Agents)
    - CorrelationAgent: "How are these signals related?" (Cross-vector analysis)
    - IncidentManager: "Which analyst investigation does this belong to?" (Grouping)
    - RiskEngine: "How dangerous is it?" (Scoring)
    """
    
    def __init__(self):
        self.config = get_config()
        self._load_correlation_config()
    
    def _load_correlation_config(self):
        """Load incident correlation configuration."""
        # Incident config is in thresholds.yaml under 'incident' section
        incident_config = self.config.get('thresholds', 'incident', {})
        
        # Correlation window - how long events can be grouped together
        self.correlation_window_seconds = incident_config.get(
            'correlation_window_seconds', 
            900  # 15 minutes default
        )
        
        # Maximum events per incident to prevent unbounded growth
        self.max_events_per_incident = incident_config.get(
            'max_events_per_incident',
            1000
        )
        
        # Maximum incident age before forcing new incident
        self.max_incident_age_seconds = incident_config.get(
            'max_incident_age_seconds',
            86400  # 24 hours
        )
        
        logger.info(f"IncidentManager initialized: correlation_window={self.correlation_window_seconds}s")
        
        # Phase 3D.2: Define valid lifecycle transitions
        self.valid_transitions = {
            "OPEN": ["INVESTIGATING", "CONTAINED", "RESOLVED"],
            "INVESTIGATING": ["CONTAINED", "RESOLVED"],
            "CONTAINED": ["RESOLVED"],
            "RESOLVED": ["CLOSED"],
            "CLOSED": []  # No transitions from CLOSED (unless reopen workflow implemented)
        }
    
    def process_event(
        self,
        event_data: Dict[str, Any],
        db: Session,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process a newly analyzed ThreatEvent and determine incident assignment.
        
        Args:
            event_data: The threat event result from InferenceEngine
            db: Database session
            tenant_id: Optional verified tenant_id (strictly isolates correlation & creation)
            
        Returns:
            Dict with incident information
        """
        resolved_tenant = tenant_id if tenant_id is not None else event_data.get('tenant_id')
        source_ip = event_data.get('source_ip')
        user_id = event_data.get('user_email')  # From audit metadata
        threat_score = event_data.get('threat_score', 0)
        severity = event_data.get('severity', 'LOW')
        threat_type = self._extract_threat_type(event_data)
        
        # Normalize score to 0-1
        normalized_score = min(max(threat_score / 100.0, 0.0), 1.0)
        
        # Try to find matching incident (strictly scoped when tenant_id is provided)
        incident = self._find_matching_incident(
            source_ip=source_ip,
            user_id=user_id,
            threat_type=threat_type,
            event_data=event_data,
            db=db,
            tenant_id=resolved_tenant,
        )
        
        if incident:
            # Attach to existing incident
            self._update_incident(incident, event_data, normalized_score, db)
            is_new = False
            logger.info(f"Event attached to existing incident {incident.incident_id}")
        else:
            # Create new incident
            incident = self._create_incident(
                source_ip=source_ip,
                user_id=user_id,
                threat_type=threat_type,
                severity=severity,
                normalized_score=normalized_score,
                event_data=event_data,
                db=db,
                tenant_id=resolved_tenant,
            )
            is_new = True
            logger.info(f"Created new incident {incident.incident_id}")
        
        # Phase 3D.4: Ensure ThreatEvent is linked in DB for query consistency
        try:
            request_id = event_data.get('request_id')
            from ..db.crud import update_threat_event_incident, save_threat_event
            if request_id:
                update_threat_event_incident(db, request_id, incident.incident_id, event_data.get('fingerprint'))
            else:
                event_data_copy = dict(event_data)
                event_data_copy['incident_id'] = incident.incident_id
                if resolved_tenant is not None:
                    event_data_copy['tenant_id'] = resolved_tenant
                save_threat_event(db, event_data_copy)
        except Exception as err:
            logger.debug(f"ThreatEvent linkage in process_event skipped: {err}")
        
        return {
            "incident_id": incident.incident_id,
            "tenant_id": incident.tenant_id,
            "status": incident.status,
            "severity": incident.severity,
            "event_count": incident.event_count,
            "is_new": is_new,
            "aggregate_score": incident.aggregate_score
        }

    
    def _find_matching_incident(
        self,
        source_ip: Optional[str],
        user_id: Optional[str],
        threat_type: str,
        db: Session,
        event_data: Optional[Dict[str, Any]] = None,
        tenant_id: Optional[str] = None,
    ) -> Optional[Incident]:
        """
        Find an existing incident that the event should belong to.
        
        Phase 3D.4 Enhanced Correlation Rules:
        - Rule A: Same source IP AND same user ID (strongest correlation)
        - Rule B: Same user ID (strong correlation across roaming IPs)
        - Rule C: Same source IP ONLY (used when user_id is absent to prevent corporate NAT bloat)
        - Rule D: Threat type preference (soft preference for same threat type, but multi-vector allowed)
        - Rule E: Destination IP correlation (matches active incidents where target dest_ip == incident source_ip)
        - Rule F: Lateral Graph relationship correlation (checks if source_ip was previously targeted by an active incident)
        
        Safety Controls:
        - Must be active incident (OPEN, INVESTIGATING)
        - Must be within correlation_window_seconds (default 15 mins)
        - Must not exceed max_events_per_incident (default 1000)
        """
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.correlation_window_seconds)
        
        # Extract destination IP if available
        dest_ip = None
        if event_data:
            dest_ip = (
                event_data.get('temporal', {}).get('destination_ip') or
                event_data.get('destination_ip') or
                (event_data.get('raw_features', {}).get('network_features', {}) or {}).get('destination_ip')
            )
        
        # Build query for active incidents within correlation window
        query = db.query(Incident).filter(
            Incident.status.in_(["OPEN", "INVESTIGATING"]),
            Incident.last_seen >= window_start,
            Incident.event_count < self.max_events_per_incident
        )
        # Phase 4: Strict tenant boundary — never correlate across tenants or with legacy NULL
        if tenant_id is not None:
            query = query.filter(Incident.tenant_id == tenant_id)
        
        conditions = []
        
        # Rule A: Same source IP AND same user ID (strong correlation)
        if source_ip and user_id:
            conditions.append(and_(
                Incident.source_ip == source_ip,
                Incident.user_id == user_id
            ))
        
        # Rule B: Same user ID (strong correlation, even if IP differs)
        if user_id:
            conditions.append(Incident.user_id == user_id)
        
        # Rule C: Same source IP ONLY (weak correlation)
        # Only apply if we don't have user_id (user strengthening safeguard against corporate NAT)
        if source_ip and not user_id:
            conditions.append(Incident.source_ip == source_ip)
            
        # Rule E: Destination IP correlation
        # Safe: Connects outbound traffic / reverse connections targeting an active incident's host
        if dest_ip:
            conditions.append(Incident.source_ip == dest_ip)
            
        # Rule F: Lateral Graph multi-hop relationship correlation
        # Safe: Queries active incidents whose threat events previously targeted the current source_ip
        if source_ip:
            te_query = db.query(ThreatEvent.incident_id).filter(
                ThreatEvent.destination_ip == source_ip,
                ThreatEvent.incident_id.isnot(None),
                ThreatEvent.timestamp >= window_start
            )
            if tenant_id is not None:
                te_query = te_query.filter(ThreatEvent.tenant_id == tenant_id)
            linked_incident_ids = te_query.distinct().all()
            linked_ids = [r[0] for r in linked_incident_ids if r[0]]
            if linked_ids:
                conditions.append(Incident.incident_id.in_(linked_ids))
        
        if not conditions:
            return None
        
        # Apply conditions with OR logic (any match is sufficient)
        query = query.filter(or_(*conditions))
        
        # Prefer incidents with same threat type (Rule D - multi-vector still allowed)
        matching_incidents = query.order_by(Incident.last_seen.desc()).all()
        
        for incident in matching_incidents:
            if incident.primary_threat_type == threat_type:
                return incident
        
        # If no same-type incident, allow multi-vector (first match)
        if matching_incidents:
            return matching_incidents[0]
        
        return None
    
    def _create_incident(
        self,
        source_ip: Optional[str],
        user_id: Optional[str],
        threat_type: str,
        severity: str,
        normalized_score: float,
        event_data: Dict[str, Any],
        db: Session,
        tenant_id: Optional[str] = None,
    ) -> Incident:
        """Create a new incident."""
        from uuid import uuid4
        
        incident_id = f"INC-{str(uuid4())[:8].upper()}"
        now = datetime.utcnow()
        
        incident = Incident(
            incident_id=incident_id,
            tenant_id=tenant_id,
            created_at=now,
            updated_at=now,
            first_seen=now,
            last_seen=now,
            status="OPEN",
            severity=severity,
            aggregate_score=normalized_score,
            confidence=event_data.get('confidence', 0.5),
            source_ip=source_ip,
            user_id=user_id,
            primary_threat_type=threat_type,
            event_count=1,
            correlation_reason=self._generate_correlation_reason(event_data, is_new=True),
            summary=self._generate_summary(event_data, is_new=True),
            evidence_hash=self._compute_evidence_hash(event_data)
        )
        
        # Reconstruct and store initial attack chain
        incident.attack_chain = self._reconstruct_and_store_attack_chain(incident, db)
        
        # Phase 5.1: MITRE ATT&CK Intelligence Enrichment
        try:
            from .mitre_mapper import MitreMapper
            incident.attack_techniques = MitreMapper.enrich_incident([event_data])
        except Exception as e:
            logger.warning(f"[IncidentManager] MITRE enrichment failed on create: {e}")
            incident.attack_techniques = {"tactics": [], "techniques": []}
        
        # Phase 4A: Atomic transaction for incident creation
        with atomic_transaction(db):
            db.add(incident)
        
        # Phase 5.2: Incident Metrics
        try:
            from .metrics import INCIDENTS_CREATED_TOTAL, INCIDENTS_ACTIVE
            INCIDENTS_CREATED_TOTAL.inc()
            INCIDENTS_ACTIVE.inc()
        except Exception as metric_err:
            logger.debug(f"[Metrics] Incident create metric error: {metric_err}")

        db.refresh(incident)
        
        return incident
    
    def _update_incident(
        self,
        incident: Incident,
        event_data: Dict[str, Any],
        normalized_score: float,
        db: Session
    ):
        """
        Update an existing incident with new event.
        Phase 3D.4: Multi-vector convergence scoring, volume multipliers, and attack-chain updates.
        """
        now = datetime.utcnow()
        incident.updated_at = now
        incident.last_seen = now
        incident.event_count += 1
        
        # 1. Base EMA score calculation
        old_weight = 0.7
        new_weight = 0.3
        base_score = (incident.aggregate_score * old_weight) + (normalized_score * new_weight)
        
        # 2. Domain Vector Extraction (Centralized Vector Intelligence)
        events = db.query(ThreatEvent).filter(
            ThreatEvent.incident_id == incident.incident_id
        ).all()
        
        unique_vectors = set()
        new_threat_type = self._extract_threat_type(event_data)
        if new_threat_type and new_threat_type != 'UNKNOWN':
            unique_vectors.add(new_threat_type)
            
        for ev in events:
            if ev.threat_type and ev.threat_type != 'UNKNOWN':
                unique_vectors.add(ev.threat_type)
            if ev.individual_scores:
                for domain, score in ev.individual_scores.items():
                    if score and score > 0.30:
                        mapped = self._map_domain_to_threat_type(domain)
                        if mapped != 'UNKNOWN':
                            unique_vectors.add(mapped)
                            
        ind_scores = event_data.get('individual_scores', {})
        for domain, score in ind_scores.items():
            if score and score > 0.30:
                mapped = self._map_domain_to_threat_type(domain)
                if mapped != 'UNKNOWN':
                    unique_vectors.add(mapped)
                    
        vector_count = max(1, len(unique_vectors))
        
        # 3. Multi-Vector and Event Volume Bounded Score Multipliers
        # Formula: BaseScore * (1 + 0.15 * (Vectors - 1)) * (1 + 0.05 * log10(EventCount))
        vector_multiplier = 1.0 + (0.15 * (vector_count - 1))
        volume_multiplier = 1.0 + (0.05 * math.log10(max(1, incident.event_count)))
        
        computed_score = base_score * vector_multiplier * volume_multiplier
        
        # Bounded between 0.0 and 1.0 strictly
        final_score = min(1.0, max(0.0, float(computed_score)))
        incident.aggregate_score = final_score
        
        # 4. Multi-Vector Severity Escalation Rules
        event_severity = event_data.get('severity', 'LOW')
        current_sev = incident.severity or 'LOW'
        escalated_sev = self._escalate_severity(current_sev, event_severity)
        
        severity_ranks = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3, "SUSPICIOUS": 1}
        current_rank = severity_ranks.get(escalated_sev, 0)
        
        # Multi-vector escalation only when supported by final score
        if vector_count >= 3 and final_score >= 0.70:
            if current_rank < severity_ranks["CRITICAL"]:
                escalated_sev = "CRITICAL"
        elif vector_count >= 2 and final_score >= 0.60:
            if current_rank < severity_ranks["HIGH"]:
                escalated_sev = "HIGH"
                
        incident.severity = escalated_sev
        
        # 5. Update Threat Classification
        if vector_count > 1:
            incident.primary_threat_type = "MULTI_VECTOR"
        elif new_threat_type != 'UNKNOWN':
            incident.primary_threat_type = new_threat_type
            
        # 6. Confidence and Metadata Update
        event_confidence = event_data.get('confidence', 0.5)
        incident.confidence = (incident.confidence * old_weight) + (event_confidence * new_weight)
        incident.correlation_reason = self._generate_correlation_reason(
            event_data, is_new=False, is_multi_vector=(vector_count > 1)
        )
        incident.summary = self._generate_summary(event_data, is_new=False)
        incident.evidence_hash = self._compute_evidence_hash(event_data)
        
        # 7. Attack Chain Reconstruction & Persistence
        incident.attack_chain = self._reconstruct_and_store_attack_chain(incident, db)
        
        # Phase 5.1: MITRE ATT&CK Intelligence Enrichment
        try:
            from .mitre_mapper import MitreMapper
            existing_techs = (incident.attack_techniques or {}).get("techniques", [])
            all_events = list(events) + [event_data] + list(existing_techs)
            incident.attack_techniques = MitreMapper.enrich_incident(all_events)
        except Exception as e:
            logger.warning(f"[IncidentManager] MITRE enrichment failed on update: {e}")
        
        # Phase 4A: Atomic transaction for incident update
        with atomic_transaction(db):
            pass  # All modifications are on the already-tracked incident object
        
        # Phase 5.2: Incident Metrics
        try:
            from .metrics import INCIDENTS_UPDATED_TOTAL
            INCIDENTS_UPDATED_TOTAL.inc()
        except Exception as metric_err:
            logger.debug(f"[Metrics] Incident update metric error: {metric_err}")

        db.refresh(incident)
    
    def _map_domain_to_threat_type(self, domain: str) -> str:
        """Map domain model score key to threat classification."""
        threat_type_map = {
            'network_score': 'NETWORK',
            'malware_score': 'MALWARE',
            'phishing_url_score': 'PHISHING',
            'phishing_email_score': 'PHISHING',
            'zeroday_score': 'ZERO_DAY',
            'auth_score': 'AUTH',
            'http_score': 'HTTP'
        }
        return threat_type_map.get(domain, 'UNKNOWN')
    
    def _reconstruct_and_store_attack_chain(self, incident: Incident, db: Session) -> Dict[str, Any]:
        """
        Reconstruct and format attack-chain metadata using AttackChainEngine.
        Phase 3D.4: Deterministic, credential-free, JSON-serializable kill-chain storage.
        """
        try:
            from .attack_chain_engine import AttackChainEngine
            engine = AttackChainEngine(lookback_hours=24)
            chain_data = engine.reconstruct(db, source_ip=incident.source_ip, user_id=incident.user_id)
            
            if chain_data and chain_data.get("chain"):
                return {
                    "status": chain_data.get("status", "PARTIAL_CHAIN"),
                    "narrative": chain_data.get("narrative", ""),
                    "stages": chain_data.get("chain", []),
                    "confidence": float(chain_data.get("confidence", 0.0)),
                    "total_events": int(chain_data.get("total_events", 0))
                }
        except Exception as e:
            logger.warning(f"Failed to reconstruct attack chain for {incident.incident_id}: {e}")
            
        return {"status": "NO_CHAIN", "stages": [], "confidence": 0.0, "total_events": 0}
    
    def get_related_incidents(
        self,
        incident_id: str,
        db: Session,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get related incidents for an incident.
        Phase 3D.4: Evidence-based related incident detection across distinct incident lifecycles.
        
        Args:
            incident_id: Target incident ID
            db: Database session
            limit: Maximum related incidents to return (capped at 50)
            
        Returns:
            List of related incident summaries with relationship reasons
        """
        limit = min(max(limit, 1), 50)
        
        target = db.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        if not target:
            raise LookupError(f"Incident {incident_id} not found")
            
        query = db.query(Incident).filter(
            Incident.incident_id != incident_id
        )
        
        conditions = []
        if target.source_ip:
            conditions.append(Incident.source_ip == target.source_ip)
        if target.user_id:
            conditions.append(Incident.user_id == target.user_id)
        if target.primary_threat_type and target.primary_threat_type != 'UNKNOWN':
            conditions.append(Incident.primary_threat_type == target.primary_threat_type)
            
        if not conditions:
            return []
            
        query = query.filter(or_(*conditions))
        candidates = query.order_by(Incident.last_seen.desc()).limit(limit * 2).all()
        
        related_results = []
        for inc in candidates:
            reasons = []
            if target.source_ip and inc.source_ip == target.source_ip:
                reasons.append("Same source IP address")
            if target.user_id and inc.user_id == target.user_id:
                reasons.append("Same user account")
            if target.primary_threat_type and inc.primary_threat_type == target.primary_threat_type:
                reasons.append(f"Shared threat vector ({inc.primary_threat_type})")
                
            if target.created_at and inc.created_at:
                time_diff = abs((target.created_at - inc.created_at).total_seconds())
                if time_diff <= 86400:
                    reasons.append("Temporal proximity (within 24h)")
                    
            if reasons:
                related_results.append({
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
                    "relationship_reason": ", ".join(reasons)
                })
                if len(related_results) >= limit:
                    break
                    
        return related_results
    
    def _escalate_severity(self, current_severity: str, event_severity: str) -> str:
        """
        Escalate incident severity based on new event.
        
        Severity hierarchy: LOW < MEDIUM < HIGH < CRITICAL
        
        Policy: Incident severity is the MAX of all event severities.
        This is transparent and deterministic.
        """
        severity_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3, "SUSPICIOUS": 1}
        
        current_level = severity_order.get(current_severity, 0)
        event_level = severity_order.get(event_severity, 0)
        
        if event_level > current_level:
            return event_severity
        
        return current_severity
    
    def _extract_threat_type(self, event_data: Dict[str, Any]) -> str:
        """Extract primary threat type from event data."""
        individual_scores = event_data.get('individual_scores', {})
        
        # Find highest scoring domain
        max_score = 0
        max_domain = "UNKNOWN"
        
        for domain, score in individual_scores.items():
            if score > max_score:
                max_score = score
                max_domain = domain
        
        # Map domain names to threat types
        threat_type_map = {
            'network_score': 'NETWORK',
            'malware_score': 'MALWARE',
            'phishing_url_score': 'PHISHING',
            'phishing_email_score': 'PHISHING',
            'zeroday_score': 'ZERO_DAY',
            'auth_score': 'AUTH',
            'http_score': 'HTTP'
        }
        
        return threat_type_map.get(max_domain, 'UNKNOWN')
    
    def _generate_correlation_reason(
        self,
        event_data: Dict[str, Any],
        is_new: bool,
        is_multi_vector: bool = False
    ) -> str:
        """Generate human-readable correlation reason."""
        threat_type = self._extract_threat_type(event_data)
        
        if is_new:
            return f"Initial {threat_type} detection"
        elif is_multi_vector:
            return f"Multi-vector attack: additional {threat_type} detected"
        else:
            return f"Related {threat_type} detection within correlation window"
    
    def _generate_summary(self, event_data: Dict[str, Any], is_new: bool) -> str:
        """Generate incident summary for analysts."""
        threat_type = self._extract_threat_type(event_data)
        source_ip = event_data.get('source_ip', 'unknown')
        severity = event_data.get('severity', 'LOW')
        
        if is_new:
            return f"{severity} {threat_type} detected from {source_ip}"
        else:
            return f"Additional {threat_type} event from {source_ip}"
    
    # Phase 3D.2: Comprehensive incident summary generation
    
    def generate_comprehensive_summary(self, incident_id: str, db: Session) -> str:
        """
        Generate a comprehensive incident summary from actual incident data.
        
        This is a deterministic summary based on:
        - Incident metadata (severity, threat type, entity context)
        - Event count and timeline
        - Notes from analysts
        - Correlation evidence
        
        Args:
            incident_id: Human-readable incident ID
            db: Database session
            
        Returns:
            Comprehensive summary string
        """
        incident = db.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        if not incident:
            raise LookupError(f"Incident {incident_id} not found")
        
        # Get events
        events = db.query(ThreatEvent).filter(
            ThreatEvent.incident_id == incident_id
        ).order_by(ThreatEvent.timestamp.asc()).all()
        
        # Get notes
        notes = db.query(IncidentNote).filter(
            IncidentNote.incident_id == incident_id
        ).order_by(IncidentNote.created_at.asc()).all()
        
        # Build summary
        parts = []
        
        # Header
        entity = incident.user_id if incident.user_id else incident.source_ip
        parts.append(f"{incident.severity} {incident.primary_threat_type} incident targeting {entity}")
        
        # Timeline
        if events:
            first_event = events[0]
            last_event = events[-1]
            duration = (last_event.timestamp - first_event.timestamp).total_seconds() / 60  # minutes
            
            if duration < 60:
                duration_str = f"{int(duration)} minutes"
            elif duration < 1440:
                duration_str = f"{int(duration / 60)} hours"
            else:
                duration_str = f"{int(duration / 1440)} days"
            
            parts.append(f"Activity spanned {duration_str} with {len(events)} events")
        
        # Severity context
        if incident.aggregate_score >= 0.8:
            parts.append("High aggregate threat score indicates significant risk")
        elif incident.aggregate_score >= 0.5:
            parts.append("Moderate aggregate threat score requires investigation")
        
        # Multi-vector indicator
        if incident.primary_threat_type == "MULTI_VECTOR":
            parts.append("Multi-vector attack pattern detected")
        
        # Analyst notes
        if notes:
            parts.append(f"{len(notes)} analyst notes added")
        
        # Assignment
        if incident.assigned_to:
            parts.append(f"Assigned to {incident.assigned_to}")
        
        return ". ".join(parts) + "."
    
    def _compute_evidence_hash(self, event_data: Dict[str, Any]) -> str:
        """
        Compute hash of event evidence for integrity.
        
        Uses only non-sensitive fields for hashing.
        """
        import hashlib
        
        # Extract fields to hash (exclude raw sensitive data)
        hash_fields = {
            'threat_score': event_data.get('threat_score'),
            'severity': event_data.get('severity'),
            'source_ip': event_data.get('source_ip'),
            'threat_type': self._extract_threat_type(event_data),
            'timestamp': event_data.get('timestamp')
        }
        
        # Create deterministic string representation
        hash_string = str(sorted(hash_fields.items()))
        
        # Compute SHA-256 hash
        return hashlib.sha256(hash_string.encode()).hexdigest()
    
    # Phase 3D.2: Incident Lifecycle Management
    
    def validate_status_transition(self, current_status: str, new_status: str) -> bool:
        """
        Validate that a status transition is allowed.
        
        Args:
            current_status: Current incident status
            new_status: Desired new status
            
        Returns:
            True if transition is valid, False otherwise
        """
        allowed_transitions = self.valid_transitions.get(current_status, [])
        return new_status in allowed_transitions
    
    def update_status(
        self,
        incident_id: str,
        new_status: str,
        user_email: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Update incident status with validation.
        
        Args:
            incident_id: Human-readable incident ID
            new_status: New status to set
            user_email: Email of user making the change
            db: Database session
            
        Returns:
            Dict with updated incident information
            
        Raises:
            ValueError: If transition is invalid
            LookupError: If incident not found
        """
        incident = db.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        if not incident:
            raise LookupError(f"Incident {incident_id} not found")
        
        if not self.validate_status_transition(incident.status, new_status):
            raise ValueError(
                f"Invalid status transition: {incident.status} -> {new_status}. "
                f"Allowed transitions from {incident.status}: {self.valid_transitions.get(incident.status, [])}"
            )
        
        old_status = incident.status
        incident.status = new_status
        incident.updated_at = datetime.utcnow()

        # Phase 5.2: Status Metrics
        try:
            from .metrics import INCIDENTS_RESOLVED_TOTAL, INCIDENTS_CLOSED_TOTAL, INCIDENTS_ACTIVE
            if new_status == "RESOLVED":
                INCIDENTS_RESOLVED_TOTAL.inc()
                INCIDENTS_ACTIVE.dec()
            elif new_status == "CLOSED":
                INCIDENTS_CLOSED_TOTAL.inc()
                INCIDENTS_ACTIVE.dec()
            elif new_status == "CONTAINED" and old_status in ["OPEN", "INVESTIGATING"]:
                INCIDENTS_ACTIVE.dec()
        except Exception as metric_err:
            logger.debug(f"[Metrics] Incident status metric error: {metric_err}")
        
        # Phase 4A: Atomic transaction
        with atomic_transaction(db):
            pass  # Modifications are on the tracked incident object
        
        db.refresh(incident)
        
        logger.info(
            f"Incident {incident_id} status changed: {old_status} -> {new_status} by {user_email}"
        )
        
        return {
            "incident_id": incident.incident_id,
            "status": incident.status,
            "old_status": old_status,
            "updated_at": incident.updated_at.isoformat()
        }
    
    # Phase 3D.2: Incident Assignment
    
    def assign_incident(
        self,
        incident_id: str,
        assigned_to: str,
        user_email: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Assign an incident to an analyst.
        
        Args:
            incident_id: Human-readable incident ID
            assigned_to: Email of analyst to assign (or None to unassign)
            user_email: Email of user making the assignment
            db: Database session
            
        Returns:
            Dict with updated incident information
            
        Raises:
            LookupError: If incident not found
        """
        incident = db.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        if not incident:
            raise LookupError(f"Incident {incident_id} not found")
        
        old_assigned_to = incident.assigned_to
        incident.assigned_to = assigned_to
        incident.updated_at = datetime.utcnow()
        
        # Phase 4A: Atomic transaction
        with atomic_transaction(db):
            pass  # Modifications are on the tracked incident object
        
        db.refresh(incident)
        
        logger.info(
            f"Incident {incident_id} assigned: {old_assigned_to} -> {assigned_to} by {user_email}"
        )
        
        return {
            "incident_id": incident.incident_id,
            "assigned_to": incident.assigned_to,
            "old_assigned_to": old_assigned_to,
            "updated_at": incident.updated_at.isoformat()
        }
    
    # Phase 3D.2: Analyst Notes
    
    def add_note(
        self,
        incident_id: str,
        content: str,
        author: str,
        db: Session,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Add an analyst note to an incident.
        When tenant_id is provided, enforces same-tenant ownership and inherits tenant_id.
        """
        # Verify incident exists
        incident = db.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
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
            created_at=datetime.utcnow()
        )
        
        # Phase 4A: Atomic transaction
        with atomic_transaction(db):
            db.add(note)
        
        db.refresh(note)
        
        logger.info(f"Note added to incident {incident_id} by {author}")
        
        return {
            "id": note.id,
            "incident_id": note.incident_id,
            "author": note.author,
            "content": note.content,
            "created_at": note.created_at.isoformat()
        }
    
    def get_notes(
        self,
        incident_id: str,
        db: Session
    ) -> list:
        """
        Get all notes for an incident.
        
        Args:
            incident_id: Human-readable incident ID
            db: Database session
            
        Returns:
            List of note dictionaries
        """
        notes = db.query(IncidentNote).filter(
            IncidentNote.incident_id == incident_id
        ).order_by(IncidentNote.created_at.asc()).all()
        
        return [
            {
                "id": note.id,
                "incident_id": note.incident_id,
                "author": note.author,
                "content": note.content,
                "created_at": note.created_at.isoformat()
            }
            for note in notes
        ]
    
    # Phase 3D.2: Incident Timeline
    
    def generate_timeline(
        self,
        incident_id: str,
        db: Session
    ) -> list:
        """
        Generate a canonical incident timeline.
        
        Combines:
        - incident creation
        - ThreatEvents
        - status changes (from audit logs if available)
        - assignment changes (from audit logs if available)
        - analyst notes
        - evidence references
        
        Args:
            incident_id: Human-readable incident ID
            db: Database session
            
        Returns:
            List of timeline entries sorted chronologically
        """
        # Get incident
        incident = db.query(Incident).filter(
            Incident.incident_id == incident_id
        ).first()
        
        if not incident:
            raise LookupError(f"Incident {incident_id} not found")
        
        timeline = []
        
        # 1. Incident creation
        timeline.append({
            "type": "incident_created",
            "timestamp": incident.created_at.isoformat(),
            "data": {
                "incident_id": incident.incident_id,
                "severity": incident.severity,
                "primary_threat_type": incident.primary_threat_type
            }
        })
        
        # 2. ThreatEvents
        events = db.query(ThreatEvent).filter(
            ThreatEvent.incident_id == incident_id
        ).order_by(ThreatEvent.timestamp.asc()).all()
        
        for event in events:
            timeline.append({
                "type": "threat_event",
                "timestamp": event.timestamp.isoformat(),
                "data": {
                    "event_id": event.id,
                    "severity": event.severity,
                    "threat_type": event.threat_type,
                    "threat_score": event.threat_score,
                    "source_ip": event.source_ip
                }
            })
        
        # 3. Analyst notes
        notes = db.query(IncidentNote).filter(
            IncidentNote.incident_id == incident_id
        ).order_by(IncidentNote.created_at.asc()).all()
        
        for note in notes:
            timeline.append({
                "type": "analyst_note",
                "timestamp": note.created_at.isoformat(),
                "data": {
                    "note_id": note.id,
                    "author": note.author,
                    "content": note.content
                }
            })
        
        # Sort by timestamp
        timeline.sort(key=lambda x: x["timestamp"])
        
        return timeline
