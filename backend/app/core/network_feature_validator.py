"""Strict fail-closed feature contract validator for CyberAI NetworkAgent.

Prevents silent zero-filling of missing telemetry features and ensures only
finite, numeric, contract-compliant feature vectors reach model inference.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional

NETWORK_FEATURE_CONTRACT_VERSION = "cicids_prod_78_v1"

# Metadata keys passed alongside numeric model features by API/observe layers.
ALLOWED_NON_FEATURE_METADATA_KEYS = frozenset(
    {"source_ip", "destination_ip", "source", "timestamp"}
)


class NetworkFeatureValidationError(ValueError):
    """Structured validation error raised on network feature-contract violation."""

    def __init__(
        self,
        message: str,
        *,
        missing_features: Optional[List[str]] = None,
        unexpected_features: Optional[List[str]] = None,
        invalid_values: Optional[Dict[str, str]] = None,
        contract_version: str = NETWORK_FEATURE_CONTRACT_VERSION,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.missing_features = missing_features or []
        self.unexpected_features = unexpected_features or []
        self.invalid_values = invalid_values or {}
        self.contract_version = contract_version

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": "network_feature_contract_violation",
            "message": self.message,
            "missing_features": self.missing_features,
            "unexpected_features": self.unexpected_features,
            "invalid_values": self.invalid_values,
            "feature_contract_version": self.contract_version,
        }


def validate_network_features(
    features: Any,
    required_features: Iterable[str],
    *,
    allow_metadata_keys: bool = True,
    contract_version: str = NETWORK_FEATURE_CONTRACT_VERSION,
) -> Dict[str, float]:
    """Validate and order network telemetry features strictly (fail-closed).

    Never substitutes zero for missing, null, or invalid values.
    """
    if not isinstance(features, dict):
        raise NetworkFeatureValidationError(
            "Network features must be a JSON object/dict.",
            contract_version=contract_version,
        )

    req_list = list(required_features)
    req_set = set(req_list)
    allowed_extra = ALLOWED_NON_FEATURE_METADATA_KEYS if allow_metadata_keys else frozenset()

    missing = [name for name in req_list if name not in features]
    unexpected = sorted(
        name for name in features if name not in req_set and name not in allowed_extra
    )

    if missing or unexpected:
        raise NetworkFeatureValidationError(
            "Network feature payload violates required contract.",
            missing_features=missing,
            unexpected_features=unexpected,
            contract_version=contract_version,
        )

    ordered: Dict[str, float] = {}
    invalid_values: Dict[str, str] = {}

    for name in req_list:
        value = features[name]
        if value is None:
            invalid_values[name] = "null_value"
            continue
        if isinstance(value, bool):
            invalid_values[name] = "boolean_not_allowed"
            continue
        if not isinstance(value, (int, float)):
            invalid_values[name] = f"invalid_type:{type(value).__name__}"
            continue
        fval = float(value)
        if not math.isfinite(fval):
            invalid_values[name] = "non_finite_value"
            continue
        ordered[name] = fval

    if invalid_values:
        raise NetworkFeatureValidationError(
            "Network feature payload contains invalid numeric values.",
            invalid_values=invalid_values,
            contract_version=contract_version,
        )

    return ordered
