from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64


class AuditChainError(Exception):
    """Raised when the audit log fails cryptographic chain verification."""


class HMACAuditLog:
    """Tamper-evident append-only audit log using HMAC-SHA256 chaining."""

    def __init__(
        self,
        log_file: str | Path = "logs/audit_chain.jsonl",
        secret_key: str | bytes | None = None,
    ) -> None:
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        raw_key = secret_key or os.getenv("LINELIFT_AUDIT_SECRET", "")
        if not raw_key:
            raise ValueError(
                "Audit secret key is required. Set LINELIFT_AUDIT_SECRET or pass secret_key."
            )
        self._key: bytes = (
            raw_key.encode("utf-8") if isinstance(raw_key, str) else raw_key
        )

    def _compute_hmac(self, payload: dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        return hmac.new(self._key, canonical, hashlib.sha256).hexdigest()

    def _get_last_hash(self) -> str:
        if not self.log_file.exists() or self.log_file.stat().st_size == 0:
            return GENESIS_HASH

        last_line = ""
        with self.log_file.open("r", encoding="utf-8") as f:
            for line in f:
                stripped = line.strip()
                if stripped:
                    last_line = stripped

        if not last_line:
            return GENESIS_HASH

        last_entry = json.loads(last_line)
        return str(last_entry["signature"])

    def append(
        self,
        event_type: str,
        actor: str,
        outcome: str = "SUCCESS",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Append a signed event linked to the previous entry's HMAC signature."""
        prev_hash = self._get_last_hash()
        unsigned_entry: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": event_type,
            "actor": actor,
            "outcome": outcome,
            "details": details or {},
            "prev_hash": prev_hash,
        }
        signature = self._compute_hmac(unsigned_entry)
        signed_entry = {**unsigned_entry, "signature": signature}

        with self.log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(signed_entry, sort_keys=True) + "\n")

        return signed_entry

    def verify_chain(self) -> tuple[bool, str]:
        """Verify every entry in the audit log from genesis to the latest record."""
        if not self.log_file.exists():
            return True, "Audit log does not exist yet (0 entries)."

        expected_prev_hash = GENESIS_HASH
        line_number = 0

        with self.log_file.open("r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                line_number += 1

                try:
                    entry = json.loads(line)
                except json.JSONDecodeError as exc:
                    return False, f"Corrupted JSON at entry {line_number}: {exc}"

                recorded_sig = entry.get("signature")
                recorded_prev = entry.get("prev_hash")

                if not recorded_sig or not recorded_prev:
                    return False, f"Missing signature or prev_hash at entry {line_number}."

                if not hmac.compare_digest(recorded_prev, expected_prev_hash):
                    return (
                        False,
                        f"Chain broken at entry {line_number}: prev_hash mismatch.",
                    )

                unsigned_payload = {
                    k: v for k, v in entry.items() if k != "signature"
                }
                recomputed_sig = self._compute_hmac(unsigned_payload)

                if not hmac.compare_digest(recorded_sig, recomputed_sig):
                    return (
                        False,
                        f"Tampering detected at entry {line_number}: invalid HMAC signature.",
                    )

                expected_prev_hash = recorded_sig

        return True, f"Verified {line_number} audit entries successfully."
