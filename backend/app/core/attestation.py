"""Decision attestation signing & verification (HMAC-SHA256).

Signing and verification are deliberately separate operations:
- ``sign_decision`` is used only by the attest endpoint.
- ``verify_decision`` recomputes the MAC over the *stored* payload and is
  used by the verification endpoint — callers must never treat a returned
  signature as verified without running it through ``verify_decision``.

Key management:
- ``ATTESTATION_SECRET_KEY`` is the dedicated signing key (preferred).
- When unset, a versioned subkey is derived from ``SECRET_KEY`` via HMAC
  domain separation so development/test environments keep working without
  a second secret — production should always set the dedicated key.
- ``ATTESTATION_KEY_RING`` (JSON ``{"<version>": "<key>"}``) holds retired
  keys so historical attestations remain verifiable after rotation.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
from typing import Any, Dict, Optional, Tuple

from ..config.settings import settings

logger = logging.getLogger("Cyberai.Attestation")

_ALGORITHM = "HMAC-SHA256"
_DERIVATION_LABEL = b"cyberai-decision-attestation"


def _key_ring() -> Dict[str, bytes]:
    ring: Dict[str, bytes] = {}
    raw = (settings.ATTESTATION_KEY_RING or "").strip()
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                ring = {str(k): str(v).encode("utf-8") for k, v in parsed.items()}
        except (ValueError, TypeError):
            logger.error("[ATTEST] ATTESTATION_KEY_RING is not valid JSON; ignoring")
    # Current dedicated key always wins for the active version.
    dedicated = (settings.ATTESTATION_SECRET_KEY or "").strip()
    if dedicated:
        ring[settings.ATTESTATION_KEY_VERSION] = dedicated.encode("utf-8")
    return ring


def _derived_fallback_key() -> bytes:
    base = (settings.SECRET_KEY or "").encode("utf-8")
    return hmac.new(base, _DERIVATION_LABEL + b":" + settings.ATTESTATION_KEY_VERSION.encode(), hashlib.sha256).digest()


def _key_for_version(version: str) -> Optional[bytes]:
    ring = _key_ring()
    if version in ring:
        return ring[version]
    # Fallback derivation only applies to the *current* version — retired
    # versions must have an explicit ring entry to remain verifiable.
    if version == settings.ATTESTATION_KEY_VERSION and not ring:
        return _derived_fallback_key()
    return None


def sign_decision(payload_fields: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Sign ``payload_fields`` with the active key version.

    Returns ``(signature_hex, signed_payload)`` where ``signed_payload`` is
    the exact dict that was MAC'd (augmented with ``key_version`` and
    ``algorithm``). Callers MUST persist ``signed_payload`` verbatim —
    verification recomputes the MAC over those stored bytes.
    """
    version = settings.ATTESTATION_KEY_VERSION
    key = _key_for_version(version)
    if key is None:
        raise RuntimeError("No attestation signing key available")
    payload = dict(payload_fields)
    payload["key_version"] = version
    payload["algorithm"] = _ALGORITHM
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    signature = hmac.new(key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    return signature, payload


def verify_decision(stored_payload: Dict[str, Any], signature: str) -> Dict[str, Any]:
    """Independently verify a stored attestation payload + signature.

    Returns a result dict — never raises for bad input so callers can
    surface ``valid: false`` honestly.
    """
    if not isinstance(stored_payload, dict) or not signature:
        return {"valid": False, "reason": "missing_payload_or_signature", "algorithm": _ALGORITHM}
    version = stored_payload.get("key_version")
    if not isinstance(version, str) or not version:
        return {"valid": False, "reason": "missing_key_version", "algorithm": _ALGORITHM}
    key = _key_for_version(version)
    if key is None:
        return {"valid": False, "reason": "unknown_key_version", "key_version": version, "algorithm": _ALGORITHM}
    canonical = json.dumps(stored_payload, sort_keys=True, separators=(",", ":"))
    expected = hmac.new(key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    valid = hmac.compare_digest(expected, str(signature))
    return {
        "valid": valid,
        "key_version": version,
        "algorithm": _ALGORITHM,
        "reason": None if valid else "signature_mismatch",
    }
