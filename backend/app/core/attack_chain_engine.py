import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db.models import ThreatEvent

logger = logging.getLogger("Cyberai.AttackChain")

class AttackChainEngine:
    """
    AttackChainEngine: Forensic reconstruction of multi-stage attack patterns.
    Links isolated threat events into a cohesive directed graph (kill-chain).
    Deterministic logic maps events to MITRE ATT&CK stages.
    """
    
    STAGES = {
        "INITIAL_ACCESS": ["PHISHING", "EXPLOIT_EXTERNAL"],
        "EXECUTION": ["MALWARE_RUN", "SCRIPT_EXEC"],
        "PERSISTENCE": ["MALWARE_PERSIST", "REGISTRY_MOD"],
        "COMMAND_AND_CONTROL": ["C2_BEACON", "REVERSE_SHELL"],
        "LATERAL_MOVEMENT": ["LATERAL_MOVE", "CREDENTIAL_DRIVE"],
        "IMPACT": ["DDOS", "DATA_EXFIL", "ENCRYPTION"]
    }

    def __init__(self, lookback_hours: int = 24):
        self.lookback_hours = lookback_hours

    def reconstruct(self, db: Session, source_ip: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Builds an attack chain for a specific host or user by querying historical alerts.
        """
        # 1. Fetch historical events for this pivot
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=self.lookback_hours)
        
        query = db.query(ThreatEvent).filter(
            ThreatEvent.timestamp >= cutoff
        ).filter(
            (ThreatEvent.source_ip == source_ip) | 
            (ThreatEvent.initiated_by_user == user_id if user_id else False)
        ).order_by(ThreatEvent.timestamp.asc())
        
        historical_events = query.all()
        
        if not historical_events:
            return {
                "status": "NO_CHAIN",
                "narrative": "No correlated historical events found for this source.",
                "stages": [],
                "confidence": 0.0
            }

        # 2. Map events to Kill-Chain Stages
        chain = []
        seen_stages = set()
        
        for event in historical_events:
            stage_entry = self._map_event_to_stage(event)
            if stage_entry:
                chain.append(stage_entry)
                seen_stages.add(stage_entry["stage"])

        # 3. Generate Narrative
        narrative = self._generate_narrative(chain)
        
        # 4. Calculate Confidence (higher based on sequence completeness)
        # Sequence heuristic: Initial Access -> Execution -> ... -> Impact
        confidence = self._calculate_confidence(seen_stages)

        return {
            "status": "SECURE_CHAIN" if confidence > 0.8 else "PARTIAL_CHAIN",
            "narrative": narrative,
            "chain": chain,
            "confidence": confidence,
            "total_events": len(historical_events)
        }

    def _map_event_to_stage(self, event: ThreatEvent) -> Optional[Dict[str, Any]]:
        """Maps an individual ThreatEvent to a MITRE ATT&CK stage."""
        stage = "UNKNOWN"
        reason = "Behavioral anomaly"
        
        # Heuristic mapping based on scores and types
        if event.individual_scores.get('phishing_url_score', 0) > 0.6 or event.individual_scores.get('phishing_email_score', 0) > 0.6:
            stage = "INITIAL_ACCESS"
            reason = "Phishing delivery detected"
        elif event.individual_scores.get('malware_score', 0) > 0.7:
            stage = "EXECUTION"
            reason = "Suspicious process/file activity detected"
        elif "C2 BEACON" in (event.explanation or ""):
            stage = "COMMAND_AND_CONTROL"
            reason = "Highly periodic network heartbeat detected"
        elif "Lateral Movement" in (event.explanation or ""):
            stage = "LATERAL_MOVEMENT"
            reason = "Internal host discovery/fan-out detected"
        elif event.threat_score > 90 and event.severity == "CRITICAL":
            stage = "IMPACT"
            reason = "Critical system impact or anomaly"
        
        if stage == "UNKNOWN":
            return None

        return {
            "stage": stage,
            "timestamp": event.timestamp.isoformat(),
            "event_id": event.id,
            "threat_score": event.threat_score,
            "reason": reason,
            "explanation": event.explanation
        }

    def _generate_narrative(self, chain: List[Dict[str, Any]]) -> str:
        """Constructs a human-readable summary of the attack timeline."""
        if not chain:
            return "Inconclusive telemetry."

        steps = []
        for entry in chain:
            time_str = datetime.fromisoformat(entry["timestamp"]).strftime("%H:%M")
            steps.append(f"Stage [{entry['stage']}] detected at {time_str} ({entry['reason']}).")
        
        prefix = "Attack Chain Reconstruction:\n"
        return prefix + "\n".join(steps)

    def _calculate_confidence(self, seen_stages: set) -> float:
        """Estimates chain confidence based on structural integrity."""
        score = 0.0
        # If we have initial access + any later stage, confidence jumps
        if "INITIAL_ACCESS" in seen_stages:
            score += 0.3
            if any(s in seen_stages for s in ["EXECUTION", "PERSISTENCE"]):
                score += 0.3
            if any(s in seen_stages for s in ["COMMAND_AND_CONTROL", "LATERAL_MOVEMENT", "IMPACT"]):
                score += 0.3
        
        # Direct C2 or Lateral with high scores also boosts confidence
        elif any(s in seen_stages for s in ["COMMAND_AND_CONTROL", "LATERAL_MOVEMENT"]):
            score += 0.6
            
        return min(1.0, score)
