"""Keyed HMAC-SHA256 forensic ledger with key versioning and external checkpoint anchoring.

Upgrades unkeyed SHA-256 hash chaining so an attacker with DB write access alone
cannot forge historical entries or recompute subsequent chain hashes.

Verification returns explicit distinct states:
- VALID
- INVALID_HMAC
- MISSING_SIGNING_KEY
- MISSING_CHECKPOINT
- CHECKPOINT_MISMATCH
- VERIFICATION_UNAVAILABLE
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

GENESIS_HASH = "0" * 64


class LedgerVerifyStatus(str, Enum):
    VALID = "VALID"
    INVALID_HMAC = "INVALID_HMAC"
    MISSING_SIGNING_KEY = "MISSING_SIGNING_KEY"
    MISSING_CHECKPOINT = "MISSING_CHECKPOINT"
    CHECKPOINT_MISMATCH = "CHECKPOINT_MISMATCH"
    VERIFICATION_UNAVAILABLE = "VERIFICATION_UNAVAILABLE"


@dataclass(frozen=True)
class LedgerEntry:
    ledger_id: str
    sequence: int
    tenant_id: str
    actor: str
    action: str
    timestamp: str
    payload: Dict[str, Any]
    prev_hash: str
    key_version: str
    entry_hmac: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LedgerCheckpoint:
    ledger_id: str
    latest_sequence: int
    latest_hash: str
    checkpoint_ts: str
    key_version: str
    signature: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VerificationResult:
    status: LedgerVerifyStatus
    message: str
    verified_count: int = 0
    failed_sequence: Optional[int] = None


def _canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _compute_hmac(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


class KeyRing:
    """External signing key ring supporting key rotation (never stored in DB).

    Reads from:
    - FORENSIC_HMAC_KEYS (JSON dict: {"v1": "secret1", "v2": "secret2"})
    - FORENSIC_HMAC_ACTIVE_KEY_VERSION (default: latest/only key)
    - or single FORENSIC_HMAC_KEY (assigned version "v1")
    """

    def __init__(self, keys: Dict[str, str], active_version: Optional[str] = None) -> None:
        self._keys = {k: v for k, v in keys.items() if k and v}
        if active_version and active_version in self._keys:
            self.active_version = active_version
        elif self._keys:
            self.active_version = sorted(self._keys.keys())[-1]
        else:
            self.active_version = ""

    @classmethod
    def from_env(cls) -> "KeyRing":
        raw_map = os.getenv("FORENSIC_HMAC_KEYS", "").strip()
        active = os.getenv("FORENSIC_HMAC_ACTIVE_KEY_VERSION", "").strip() or None
        if raw_map:
            parsed = json.loads(raw_map)
            if isinstance(parsed, dict):
                return cls({str(k): str(v) for k, v in parsed.items()}, active_version=active)
        single = os.getenv("FORENSIC_HMAC_KEY", "").strip()
        if single:
            return cls({"v1": single}, active_version="v1")
        return cls({})

    def get(self, version: str) -> Optional[str]:
        return self._keys.get(version)

    @property
    def has_active_key(self) -> bool:
        return bool(self.active_version and self.active_version in self._keys)


class ForensicLedger:
    """Keyed HMAC-SHA256 append-only ledger with independent checkpoint anchoring."""

    def __init__(self, ledger_id: str, keyring: KeyRing) -> None:
        self.ledger_id = ledger_id
        self.keyring = keyring

    def _entry_message(
        self,
        *,
        sequence: int,
        tenant_id: str,
        actor: str,
        action: str,
        timestamp: str,
        payload: Dict[str, Any],
        prev_hash: str,
        key_version: str,
    ) -> bytes:
        return _canonical_json(
            {
                "ledger_id": self.ledger_id,
                "sequence": sequence,
                "tenant_id": tenant_id,
                "actor": actor,
                "action": action,
                "timestamp": timestamp,
                "payload": payload,
                "prev_hash": prev_hash,
                "key_version": key_version,
            }
        )

    def sign_entry(
        self,
        *,
        sequence: int,
        tenant_id: str,
        actor: str,
        action: str,
        payload: Dict[str, Any],
        prev_hash: str = GENESIS_HASH,
        timestamp: Optional[str] = None,
    ) -> LedgerEntry:
        if not self.keyring.has_active_key:
            raise RuntimeError("Missing active forensic HMAC signing key.")
        kv = self.keyring.active_version
        secret = self.keyring.get(kv)
        assert secret is not None
        ts = timestamp or datetime.now(timezone.utc).isoformat()
        msg = self._entry_message(
            sequence=sequence,
            tenant_id=tenant_id,
            actor=actor,
            action=action,
            timestamp=ts,
            payload=payload,
            prev_hash=prev_hash,
            key_version=kv,
        )
        return LedgerEntry(
            ledger_id=self.ledger_id,
            sequence=sequence,
            tenant_id=tenant_id,
            actor=actor,
            action=action,
            timestamp=ts,
            payload=payload,
            prev_hash=prev_hash,
            key_version=kv,
            entry_hmac=_compute_hmac(secret, msg),
        )

    def create_checkpoint(self, latest_entry: LedgerEntry) -> LedgerCheckpoint:
        if not self.keyring.has_active_key:
            raise RuntimeError("Missing active forensic HMAC signing key.")
        kv = self.keyring.active_version
        secret = self.keyring.get(kv)
        assert secret is not None
        ts = datetime.now(timezone.utc).isoformat()
        msg = _canonical_json(
            {
                "ledger_id": self.ledger_id,
                "latest_sequence": latest_entry.sequence,
                "latest_hash": latest_entry.entry_hmac,
                "checkpoint_ts": ts,
                "key_version": kv,
            }
        )
        return LedgerCheckpoint(
            ledger_id=self.ledger_id,
            latest_sequence=latest_entry.sequence,
            latest_hash=latest_entry.entry_hmac,
            checkpoint_ts=ts,
            key_version=kv,
            signature=_compute_hmac(secret, msg),
        )

    def save_checkpoint_file(self, checkpoint: LedgerCheckpoint, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(checkpoint.to_dict(), indent=2), encoding="utf-8")
        try:
            os.chmod(path, 0o444)  # read-only local anchor hint
        except OSError:
            pass

    def verify(
        self,
        entries: List[LedgerEntry],
        checkpoint: Optional[LedgerCheckpoint] = None,
        *,
        require_checkpoint: bool = False,
    ) -> VerificationResult:
        try:
            expected_prev = GENESIS_HASH
            for idx, entry in enumerate(entries):
                secret = self.keyring.get(entry.key_version)
                if secret is None:
                    return VerificationResult(
                        status=LedgerVerifyStatus.MISSING_SIGNING_KEY,
                        message=f"Missing verification key for version {entry.key_version!r}.",
                        verified_count=idx,
                        failed_sequence=entry.sequence,
                    )
                if entry.prev_hash != expected_prev:
                    return VerificationResult(
                        status=LedgerVerifyStatus.INVALID_HMAC,
                        message=f"Broken chain link at sequence {entry.sequence}.",
                        verified_count=idx,
                        failed_sequence=entry.sequence,
                    )
                msg = self._entry_message(
                    sequence=entry.sequence,
                    tenant_id=entry.tenant_id,
                    actor=entry.actor,
                    action=entry.action,
                    timestamp=entry.timestamp,
                    payload=entry.payload,
                    prev_hash=entry.prev_hash,
                    key_version=entry.key_version,
                )
                expected_hmac = _compute_hmac(secret, msg)
                if not hmac.compare_digest(expected_hmac, entry.entry_hmac):
                    return VerificationResult(
                        status=LedgerVerifyStatus.INVALID_HMAC,
                        message=f"HMAC mismatch at sequence {entry.sequence}.",
                        verified_count=idx,
                        failed_sequence=entry.sequence,
                    )
                expected_prev = entry.entry_hmac

            if checkpoint is None:
                if require_checkpoint:
                    return VerificationResult(
                        status=LedgerVerifyStatus.MISSING_CHECKPOINT,
                        message="External signed checkpoint is required but missing.",
                        verified_count=len(entries),
                    )
                return VerificationResult(
                    status=LedgerVerifyStatus.VALID,
                    message="All ledger HMACs verified (no external checkpoint supplied).",
                    verified_count=len(entries),
                )

            cp_secret = self.keyring.get(checkpoint.key_version)
            if cp_secret is None:
                return VerificationResult(
                    status=LedgerVerifyStatus.MISSING_SIGNING_KEY,
                    message=f"Missing checkpoint key version {checkpoint.key_version!r}.",
                    verified_count=len(entries),
                )
            cp_msg = _canonical_json(
                {
                    "ledger_id": checkpoint.ledger_id,
                    "latest_sequence": checkpoint.latest_sequence,
                    "latest_hash": checkpoint.latest_hash,
                    "checkpoint_ts": checkpoint.checkpoint_ts,
                    "key_version": checkpoint.key_version,
                }
            )
            if not hmac.compare_digest(_compute_hmac(cp_secret, cp_msg), checkpoint.signature):
                return VerificationResult(
                    status=LedgerVerifyStatus.INVALID_HMAC,
                    message="External checkpoint signature is invalid.",
                    verified_count=len(entries),
                )

            matching = [e for e in entries if e.sequence == checkpoint.latest_sequence]
            if not matching or not hmac.compare_digest(matching[0].entry_hmac, checkpoint.latest_hash):
                return VerificationResult(
                    status=LedgerVerifyStatus.CHECKPOINT_MISMATCH,
                    message="Ledger entries do not match anchored external checkpoint.",
                    verified_count=len(entries),
                    failed_sequence=checkpoint.latest_sequence,
                )

            return VerificationResult(
                status=LedgerVerifyStatus.VALID,
                message="Ledger HMAC chain and external checkpoint verified.",
                verified_count=len(entries),
            )
        except Exception as exc:
            return VerificationResult(
                status=LedgerVerifyStatus.VERIFICATION_UNAVAILABLE,
                message=f"Verification unavailable: {type(exc).__name__}",
            )
