"""Hash chain — ADR-002: immutable, hash-chained audit trail."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


class HashChain:
    """Append-only hash chain for audit trail integrity.

    ADR-002: Every entry is hash-chained. No entry can be modified or deleted.
    The chain provides tamper-evident audit logging for compliance evidence.
    """

    def __init__(self) -> None:
        self._chain: list[dict[str, Any]] = []

    @property
    def length(self) -> int:
        return len(self._chain)

    @property
    def last_hash(self) -> str:
        if not self._chain:
            return "genesis"
        return self._chain[-1]["hash"]

    def add_entry(
        self,
        entry_id: str,
        action: str,
        details: dict[str, Any],
        user_id: str = "",
    ) -> dict[str, Any]:
        prev_hash = self.last_hash
        timestamp = datetime.now(timezone.utc).isoformat()

        entry_data = {
            "action": action,
            "details": details,
            "user_id": user_id,
            "timestamp": timestamp,
            "prev_hash": prev_hash,
        }

        entry_hash = self._compute_hash(entry_data)
        entry_data["hash"] = entry_hash
        entry_data["id"] = entry_id

        self._chain.append(entry_data)
        return entry_data

    def get_all_entries(self) -> list[dict[str, Any]]:
        return list(self._chain)

    def verify_integrity(self) -> ChainIntegrityResult:
        if not self._chain:
            return ChainIntegrityResult(is_valid=True, broken_at=None, message="Empty chain is valid")

        genesis = self._chain[0]
        if genesis["prev_hash"] != "genesis":
            return ChainIntegrityResult(
                is_valid=False,
                broken_at=genesis["id"],
                message=f"First entry prev_hash is not genesis: {genesis['prev_hash']}",
            )

        for i in range(1, len(self._chain)):
            current = self._chain[i]
            previous = self._chain[i - 1]

            if current["prev_hash"] != previous["hash"]:
                return ChainIntegrityResult(
                    is_valid=False,
                    broken_at=current["id"],
                    message=(
                        f"Chain broken at entry {current['id']}: "
                        f"prev_hash={current['prev_hash']} != "
                        f"previous_hash={previous['hash']}"
                    ),
                )

            recomputed = self._compute_hash({
                "action": current["action"],
                "details": current["details"],
                "user_id": current["user_id"],
                "timestamp": current["timestamp"],
                "prev_hash": current["prev_hash"],
            })
            if recomputed != current["hash"]:
                return ChainIntegrityResult(
                    is_valid=False,
                    broken_at=current["id"],
                    message=(
                        f"Hash mismatch at entry {current['id']}: "
                        f"stored={current['hash']} recomputed={recomputed}"
                    ),
                )

        return ChainIntegrityResult(is_valid=True, broken_at=None, message="Chain is valid")

    def export_chain(self) -> str:
        return json.dumps(self._chain, indent=2, default=str)

    def _compute_hash(self, data: dict[str, Any]) -> str:
        canonical = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ChainIntegrityResult:
    def __init__(self, is_valid: bool, broken_at: str | None, message: str) -> None:
        self.is_valid = is_valid
        self.broken_at = broken_at
        self.message = message

    def __repr__(self) -> str:
        status = "VALID" if self.is_valid else f"BROKEN at {self.broken_at}"
        return f"ChainIntegrityResult({status}: {self.message})"
