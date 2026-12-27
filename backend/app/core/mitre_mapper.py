"""
MITRE ATT&CK Mapping Engine for CyberAI Platform.

Phase 5.1: MITRE ATT&CK Framework Mapping and Incident Intelligence Enrichment.

Provides deterministic, explainable mapping between threat detection evidence
and standardized MITRE ATT&CK techniques (v14+).

Rules:
- Intelligence enrichment layer ONLY. Does NOT modify detection scores or weights.
- Single canonical mapping registry.
- Zero ML models for ATT&CK classification.
- Never fabricates techniques when evidence is insufficient.
"""

import logging
from typing import Dict, List, Optional, Any, Set
from pydantic import BaseModel, Field

logger = logging.getLogger("Cyberai.MitreMapper")

MAPPING_VERSION = "1.0"


class MitreTechnique(BaseModel):
    """Canonical schema for MITRE ATT&CK technique mapping."""
    technique_id: str = Field(..., description="MITRE Technique ID, e.g. T1110")
    technique_name: str = Field(..., description="MITRE Technique Name, e.g. Brute Force")
    tactic: str = Field(..., description="MITRE Tactic Name, e.g. Credential Access")
    subtechnique_id: Optional[str] = Field(None, description="Sub-technique ID, e.g. T1110.003")
    subtechnique_name: Optional[str] = Field(None, description="Sub-technique Name, e.g. Password Spraying")
    source_vector: str = Field(..., description="Detection vector source (AUTH, HTTP, NETWORK, PORT_SCAN, MALWARE, PHISHING)")
    reason: str = Field(..., description="Explainable reason for mapping")
    confidence: float = Field(1.0, ge=0.0, le=1.0, description="Mapping confidence score")
    mapping_version: str = Field(MAPPING_VERSION, description="Version of the mapping registry")


# ============================================================
# CANONICAL MITRE MAPPING REGISTRY
# ============================================================

MITRE_MAPPING_REGISTRY: Dict[str, Dict[str, Any]] = {
    "AUTH_BRUTE_FORCE": {
        "technique_id": "T1110",
        "technique_name": "Brute Force",
        "tactic": "Credential Access",
        "subtechnique_id": None,
        "subtechnique_name": None,
        "source_vector": "AUTH",
        "reason": "Multiple authentication failures targeting an account from a single source",
    },
    "AUTH_PASSWORD_SPRAY": {
        "technique_id": "T1110",
        "technique_name": "Brute Force",
        "tactic": "Credential Access",
        "subtechnique_id": "T1110.003",
        "subtechnique_name": "Password Spraying",
        "source_vector": "AUTH",
        "reason": "Multiple authentication failures from one source targeting multiple accounts",
    },
    "HTTP_SQLI": {
        "technique_id": "T1190",
        "technique_name": "Exploit Public-Facing Application",
        "tactic": "Initial Access",
        "subtechnique_id": None,
        "subtechnique_name": None,
        "source_vector": "HTTP",
        "reason": "SQL injection payload detected in HTTP request parameters/path",
    },
    "HTTP_XSS": {
        "technique_id": "T1189",
        "technique_name": "Drive-by Compromise",
        "tactic": "Initial Access",
        "subtechnique_id": None,
        "subtechnique_name": None,
        "source_vector": "HTTP",
        "reason": "Cross-site scripting (XSS) script payload detected in HTTP request parameters",
    },
    "PORT_SCAN": {
        "technique_id": "T1046",
        "technique_name": "Network Service Scanning",
        "tactic": "Discovery",
        "subtechnique_id": None,
        "subtechnique_name": None,
        "source_vector": "PORT_SCAN",
        "reason": "High-frequency probe connection attempts across multiple ports",
    },
    "MALWARE_EXPLOIT": {
        "technique_id": "T1204",
        "technique_name": "User Execution",
        "tactic": "Execution",
        "subtechnique_id": "T1204.002",
        "subtechnique_name": "Malicious File",
        "source_vector": "MALWARE",
        "reason": "Malicious binary payload or executable file structure detected",
    },
    "PHISHING_SUSPICIOUS": {
        "technique_id": "T1566",
        "technique_name": "Phishing",
        "tactic": "Initial Access",
        "subtechnique_id": "T1566.002",
        "subtechnique_name": "Spearphishing Link",
        "source_vector": "PHISHING",
        "reason": "Suspicious email content or deceptive phishing link detected",
    },
}


class MitreMapper:
    """
    Deterministic MITRE ATT&CK Intelligence Mapping Service.
    """

    @staticmethod
    def map_threat_event(event_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Map a single threat event or detection dict to a MITRE ATT&CK technique.
        Returns serialized dict of MitreTechnique or None if no valid mapping.
        """
        if not isinstance(event_data, dict):
            return None

        threat_type = str(event_data.get("threat_type", "")).upper()
        explanation = str(event_data.get("explanation", "")).upper()
        confidence = float(event_data.get("confidence", 0.8))

        # Clamp confidence to [0.0, 1.0]
        confidence = max(0.0, min(1.0, confidence))

        registry_entry = None

        # 1. Check direct threat_type matches
        if "SQLI" in threat_type or "SQL INJECTION" in explanation:
            registry_entry = MITRE_MAPPING_REGISTRY["HTTP_SQLI"]
        elif "XSS" in threat_type or "CROSS-SITE" in explanation or "SCRIPT" in explanation and "HTTP" in threat_type:
            registry_entry = MITRE_MAPPING_REGISTRY["HTTP_XSS"]
        elif "PASSWORD_SPRAY" in threat_type or "PASSWORD SPRAY" in explanation:
            registry_entry = MITRE_MAPPING_REGISTRY["AUTH_PASSWORD_SPRAY"]
        elif "BRUTE_FORCE" in threat_type or "BRUTE FORCE" in explanation or "AUTH" in threat_type and "FAILED" in explanation:
            registry_entry = MITRE_MAPPING_REGISTRY["AUTH_BRUTE_FORCE"]
        elif "PORT_SCAN" in threat_type or "PORT SCAN" in explanation:
            registry_entry = MITRE_MAPPING_REGISTRY["PORT_SCAN"]
        elif "MALWARE" in threat_type:
            registry_entry = MITRE_MAPPING_REGISTRY["MALWARE_EXPLOIT"]
        elif "PHISHING" in threat_type:
            registry_entry = MITRE_MAPPING_REGISTRY["PHISHING_SUSPICIOUS"]

        if not registry_entry:
            logger.debug(f"[MitreMapper] No ATT&CK technique mapping for threat_type='{threat_type}'")
            return None

        technique = MitreTechnique(
            technique_id=registry_entry["technique_id"],
            technique_name=registry_entry["technique_name"],
            tactic=registry_entry["tactic"],
            subtechnique_id=registry_entry["subtechnique_id"],
            subtechnique_name=registry_entry["subtechnique_name"],
            source_vector=registry_entry["source_vector"],
            reason=registry_entry["reason"],
            confidence=confidence,
            mapping_version=MAPPING_VERSION
        )

        return technique.model_dump()

    @staticmethod
    def enrich_incident(events: List[Any]) -> Dict[str, Any]:
        """
        Enrich an incident by aggregating unique MITRE ATT&CK techniques across its events.
        
        Returns:
        {
          "tactics": ["Credential Access", "Initial Access"],
          "techniques": [ {MitreTechnique}, ... ]
        }
        """
        tactics_set: Set[str] = set()
        techniques_list: List[Dict[str, Any]] = []
        seen_keys: Set[str] = set()

        for evt in events:
            mapped = None
            if isinstance(evt, dict) and "technique_id" in evt and "tactic" in evt:
                mapped = evt
            elif hasattr(evt, "__dict__"):
                event_dict = {
                    "threat_type": getattr(evt, "threat_type", ""),
                    "explanation": getattr(evt, "explanation", ""),
                    "confidence": getattr(evt, "confidence", 0.8),
                }
                mapped = MitreMapper.map_threat_event(event_dict)
            elif isinstance(evt, dict):
                mapped = MitreMapper.map_threat_event(evt)
            if mapped:
                tactic = mapped["tactic"]
                tech_id = mapped["technique_id"]
                sub_id = mapped.get("subtechnique_id")
                dedup_key = f"{tech_id}:{sub_id}:{mapped['source_vector']}"

                tactics_set.add(tactic)

                if dedup_key not in seen_keys:
                    seen_keys.add(dedup_key)
                    techniques_list.append(mapped)

        return {
            "tactics": sorted(list(tactics_set)),
            "techniques": techniques_list
        }


mapper = MitreMapper()
