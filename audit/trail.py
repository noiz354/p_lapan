"""Audit trail — ADR-002: every action logged, immutable, hash-chained."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from audit.hash_chain import ChainIntegrityResult, HashChain
from domain.enums import AuditAction
from domain.models import AuditEvent


class AuditTrail:
    """Immutable, hash-chained audit trail for compliance evidence.

    ADR-002: Every scan, detection, and update is logged with timestamp,
    user ID, and details. No entry can be modified or deleted.
    ADR-001: The audit trail records only metadata and content hashes — it
    never stores full regulation or policy bodies.
    """

    def __init__(self) -> None:
        self._hash_chain = HashChain()
        self._events: list[AuditEvent] = []
        self._events_by_id: dict[str, AuditEvent] = {}

    @property
    def event_count(self) -> int:
        return len(self._events)

    @property
    def is_valid(self) -> bool:
        return self.verify_integrity().is_valid

    def log(
        self,
        workspace_id: str,
        action: AuditAction,
        details: dict[str, Any],
        user_id: str = "",
    ) -> AuditEvent:
        chain_entry = self._hash_chain.add_entry(
            entry_id="",
            action=action.value,
            details=details,
            user_id=user_id,
        )

        event = AuditEvent(
            workspace_id=workspace_id,
            action=action,
            details_json=json.dumps(details),
            user_id=user_id,
            timestamp=datetime.fromisoformat(chain_entry["timestamp"]),
            hash=chain_entry["hash"],
            prev_hash=chain_entry["prev_hash"],
        )

        chain_entry["id"] = event.id
        self._events.append(event)
        self._events_by_id[event.id] = event
        return event

    def get_event(self, event_id: str) -> AuditEvent | None:
        return self._events_by_id.get(event_id)

    def get_all_events(self) -> list[AuditEvent]:
        return list(self._events)

    def get_events_for_workspace(self, workspace_id: str) -> list[AuditEvent]:
        return [e for e in self._events if e.workspace_id == workspace_id]

    def get_events_by_action(self, action: AuditAction) -> list[AuditEvent]:
        return [e for e in self._events if e.action == action]

    def verify_integrity(self) -> ChainIntegrityResult:
        return self._hash_chain.verify_integrity()

    def export(self) -> str:
        events = []
        for event in self._events:
            events.append({
                "id": event.id,
                "workspace_id": event.workspace_id,
                "action": event.action.value,
                "details": json.loads(event.details_json),
                "user_id": event.user_id,
                "timestamp": event.timestamp.isoformat(),
                "hash": event.hash,
                "prev_hash": event.prev_hash,
            })
        return json.dumps(events, indent=2)
