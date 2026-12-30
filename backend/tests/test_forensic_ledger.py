"""Unit tests for keyed HMAC-SHA256 forensic ledger, rotation, and external checkpoints."""
from dataclasses import replace

from app.core.forensic_ledger import (
    GENESIS_HASH,
    ForensicLedger,
    KeyRing,
    LedgerVerifyStatus,
)


def test_ledger_valid_chain_with_checkpoint_and_key_rotation(tmp_path):
    ring_v1 = KeyRing({"v1": "secret-key-one"}, active_version="v1")
    ledger = ForensicLedger("soc-audit", ring_v1)
    e1 = ledger.sign_entry(
        sequence=1, tenant_id="t1", actor="analyst@cyberai.io", action="SCAN", payload={"id": 1}, prev_hash=GENESIS_HASH
    )

    # Rotate active key to v2 while retaining v1 for verification
    ring_v2 = KeyRing({"v1": "secret-key-one", "v2": "secret-key-two"}, active_version="v2")
    ledger_v2 = ForensicLedger("soc-audit", ring_v2)
    e2 = ledger_v2.sign_entry(
        sequence=2, tenant_id="t1", actor="admin@cyberai.io", action="EXPORT", payload={"id": 2}, prev_hash=e1.entry_hmac
    )
    cp = ledger_v2.create_checkpoint(e2)
    ledger_v2.save_checkpoint_file(cp, tmp_path / "cp_2.json")

    res = ledger_v2.verify([e1, e2], checkpoint=cp, require_checkpoint=True)
    assert res.status == LedgerVerifyStatus.VALID
    assert res.verified_count == 2


def test_ledger_distinguishes_tamper_missing_key_missing_checkpoint_and_mismatch():
    ring = KeyRing({"v1": "secret-one"}, active_version="v1")
    ledger = ForensicLedger("soc-audit", ring)
    e1 = ledger.sign_entry(
        sequence=1, tenant_id="t1", actor="u1", action="LOGIN", payload={"ok": True}, prev_hash=GENESIS_HASH
    )
    cp = ledger.create_checkpoint(e1)

    # 1. Tampered payload -> INVALID_HMAC
    tampered = replace(e1, payload={"ok": False})
    assert ledger.verify([tampered]).status == LedgerVerifyStatus.INVALID_HMAC

    # 2. Missing signing key -> MISSING_SIGNING_KEY
    empty_ledger = ForensicLedger("soc-audit", KeyRing({}))
    assert empty_ledger.verify([e1]).status == LedgerVerifyStatus.MISSING_SIGNING_KEY

    # 3. Missing required checkpoint -> MISSING_CHECKPOINT
    assert ledger.verify([e1], checkpoint=None, require_checkpoint=True).status == LedgerVerifyStatus.MISSING_CHECKPOINT

    # 4. Validly signed checkpoint for a different hash -> CHECKPOINT_MISMATCH
    other = ledger.sign_entry(
        sequence=1, tenant_id="t1", actor="u1", action="LOGIN", payload={"ok": "other"}, prev_hash=GENESIS_HASH
    )
    cp_other = ledger.create_checkpoint(other)
    assert ledger.verify([e1], checkpoint=cp_other, require_checkpoint=True).status == LedgerVerifyStatus.CHECKPOINT_MISMATCH
