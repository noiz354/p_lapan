"""Change detector — detect new, modified, and revoked regulations.

ADR-001: A regulation is only accepted if it carries a verifiable source_id
(registered in the trusted registry) and a content hash. An entry with no
source provenance is treated as fabrication and rejected.
"""
from __future__ import annotations

import hashlib

from audit.trail import AuditTrail
from domain.enums import AuditAction, ChangeType, RegulationStatus
from domain.exceptions import FabricatedRegulationError
from domain.models import Regulation, RegulationChange
from regulations.regulation_store import RegulationStore
from scanner.feed_parser import FeedRegulation
from scanner.source_registry import SourceRegistry


class ChangeDetector:
    """Detect and record regulation changes across scans."""

    def __init__(
        self,
        regulation_store: RegulationStore | None = None,
        source_registry: SourceRegistry | None = None,
        audit_trail: AuditTrail | None = None,
    ) -> None:
        self._store = regulation_store or RegulationStore()
        self._source_registry = source_registry or SourceRegistry()
        self._audit_trail = audit_trail or AuditTrail()
        self._changes: list[RegulationChange] = []

    def ingest(
        self,
        record: FeedRegulation,
        source_id: str,
        workspace_id: str = "",
        user_id: str = "",
    ) -> RegulationChange | None:
        if not source_id or not self._source_registry.is_trusted_key_for_source(source_id):
            raise FabricatedRegulationError(record.code, "Regulation has no trusted source")

        if not record.code or not record.body:
            raise FabricatedRegulationError(record.code or "<empty>", "Regulation missing code or body")

        existing = self._store.get_by_source_code(source_id, record.code)

        if existing is None:
            return self._create_new(record, source_id, workspace_id, user_id)
        elif existing.status == RegulationStatus.REVOKED:
            return self._reactivate(existing, record, source_id, workspace_id, user_id)
        elif existing.content_hash != record.content_hash:
            return self._create_modification(existing, record, source_id, workspace_id, user_id)
        return None

    def revoke(self, regulation_id: str, source_id: str, workspace_id: str, user_id: str) -> RegulationChange:
        reg = self._store.get(regulation_id)
        reg.status = RegulationStatus.REVOKED
        change = RegulationChange(
            regulation_id=reg.id,
            source_id=source_id,
            change_type=ChangeType.REVOKED,
            old_content_hash=reg.content_hash,
            new_content_hash="",
        )
        self._changes.append(change)
        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.REGULATION_REVOKED,
            details={"regulation_id": reg.id, "code": reg.code},
            user_id=user_id,
        )
        return change

    def get_changes(self) -> list[RegulationChange]:
        return list(self._changes)

    def get_changes_for_regulation(self, regulation_id: str) -> list[RegulationChange]:
        return [c for c in self._changes if c.regulation_id == regulation_id]

    def _create_new(
        self,
        record: FeedRegulation,
        source_id: str,
        workspace_id: str,
        user_id: str,
    ) -> RegulationChange:
        reg = Regulation(
            source_id=source_id,
            code=record.code,
            title=record.title,
            jurisdiction=record.jurisdiction,
            status=RegulationStatus.ACTIVE,
            content_hash=record.content_hash,
            effective_date=record.effective_date,
            body=record.body,
        )
        self._store.add(reg)
        change = RegulationChange(
            regulation_id=reg.id,
            source_id=source_id,
            change_type=ChangeType.NEW,
            old_content_hash="",
            new_content_hash=record.content_hash,
        )
        self._changes.append(change)
        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.REGULATION_ADDED,
            details={"regulation_id": reg.id, "code": reg.code, "title": reg.title},
            user_id=user_id,
        )
        return change

    def _create_modification(
        self,
        existing: Regulation,
        record: FeedRegulation,
        source_id: str,
        workspace_id: str,
        user_id: str,
    ) -> RegulationChange:
        old_hash = existing.content_hash
        existing.title = record.title
        existing.body = record.body
        existing.content_hash = record.content_hash
        existing.effective_date = record.effective_date or existing.effective_date
        existing.status = RegulationStatus.ACTIVE
        change = RegulationChange(
            regulation_id=existing.id,
            source_id=source_id,
            change_type=ChangeType.MODIFIED,
            old_content_hash=old_hash,
            new_content_hash=record.content_hash,
        )
        self._changes.append(change)
        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.REGULATION_CHANGED,
            details={
                "regulation_id": existing.id,
                "code": existing.code,
                "old_hash": old_hash,
                "new_hash": record.content_hash,
            },
            user_id=user_id,
        )
        return change

    def _reactivate(
        self,
        existing: Regulation,
        record: FeedRegulation,
        source_id: str,
        workspace_id: str,
        user_id: str,
    ) -> RegulationChange:
        existing.status = RegulationStatus.ACTIVE
        existing.body = record.body
        existing.content_hash = record.content_hash
        existing.effective_date = record.effective_date or existing.effective_date
        change = RegulationChange(
            regulation_id=existing.id,
            source_id=source_id,
            change_type=ChangeType.NEW,
            old_content_hash="",
            new_content_hash=record.content_hash,
        )
        self._changes.append(change)
        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.REGULATION_ADDED,
            details={"regulation_id": existing.id, "code": existing.code, "reactivated": True},
            user_id=user_id,
        )
        return change
