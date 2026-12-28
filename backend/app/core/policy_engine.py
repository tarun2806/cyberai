from typing import Dict, Any, Tuple
import logging

logger = logging.getLogger("Cyberai.Policy")

# Malware detection is strictly alert-only; destructive/containment actions
# must never be auto-approved regardless of score or severity.
_MALWARE_CONTAINMENT_TOKENS = (
    "TERMINATE",
    "QUARANTINE_FILE",
    "DELETE_FILE",
    "KILL_PROCESS",
    "ISOLATE_ENDPOINT",
)


def is_malware_containment_action(action: str) -> bool:
    """Return True if action represents a malware containment or destructive action."""
    if not isinstance(action, str):
        return False
    upper = action.upper()
    return any(token in upper for token in _MALWARE_CONTAINMENT_TOKENS)


class PolicyEngine:
    """
    PolicyEngine: deterministic control over AI autonomy.
    Enforces 'Human-in-the-Loop' for critical actions and strict alert-only
    policy for malware detection.
    """
    
    # Default Policy Configuration (In prod, load from DB/Config)
    DEFAULT_POLICY = {
        "auto_block_allowed": False,   # DEFAULT TO FALSE (Safety First)
        "critical_requires_approval": True,
        "max_auto_threat_score": 90,   # Score above this always requires human eyes
        "allowed_auto_actions": ["QUARANTINE_IP", "FLAG_USER"],
        "restricted_actions": [
            "BLOCK_SUBNET",
            "DISABLE_USER_ACCOUNT",
            "WIPE_DEVICE",
            "TERMINATE_PROCESS_AND_QUARANTINE_FILE",
            "ISOLATE_ENDPOINT_NETWORK",
        ]
    }

    @classmethod
    def evaluate_action(cls, action: str, threat_score: int, severity: str) -> Tuple[str, str, Dict[str, Any]]:
        """
        Evaluates whether an AI-proposed action validates safety policy.
        Returns: (final_action, limit_reason, policy_snapshot)
        """
        policy = cls.DEFAULT_POLICY.copy()
        
        # 0. Malware Alert-Only Invariant (applies at ALL scores and severities)
        if is_malware_containment_action(action):
            return "RECOMMEND_ACTION", "MALWARE_ALERT_ONLY_POLICY", policy

        # 1. Critical Severity Check
        if severity == "CRITICAL" and policy["critical_requires_approval"]:
            return "RECOMMEND_ACTION", "CRITICAL_REQUIRES_HUMAN_APPROVAL", policy

        # 2. Risk Score Cap
        if threat_score > policy["max_auto_threat_score"]:
             return "RECOMMEND_ACTION", f"SCORE_{threat_score}_EXCEEDS_AUTO_MAX", policy

        # 3. Action Whitelist/Blacklist
        if action in policy["restricted_actions"]:
            return "RECOMMEND_ACTION", "ACTION_RESTRICTED_BY_POLICY", policy
            
        if not policy["auto_block_allowed"] and "BLOCK" in action:
             return "RECOMMEND_ACTION", "AUTO_BLOCK_DISABLED_GLOBALLY", policy

        # 4. Allowed
        return action, "APPROVED_BY_POLICY", policy

    @classmethod
    def get_active_policy(cls):
        return cls.DEFAULT_POLICY
