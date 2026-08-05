"""Scan engine — orchestrates regulatory feed scans."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from audit.trail import AuditTrail
from domain.enums import AuditAction, RegulationStatus, ScanStatus, SourceStatus
from domain.models import Regulation, RegulationChange, ScanJob
from domain.exceptions import ScanError
from regulations.change_detector import ChangeDetector
from regulations.regulation_store import RegulationStore
from scanner.feed_parser import FeedParser
from scanner.source_registry import SourceRegistry


class ScanEngine:
    """Orchestrate a full regulatory scan for a source.

    ADR-001: The scan only reads content supplied by the caller; it never
    fabricates regulation text. Every regulation is hashed and compared
    against the store by the ChangeDetector.
    ADR-002: Every scan and every detected change is written to the audit trail.
    """

    def __init__(
        self,
        source_registry: SourceRegistry | None = None,
        regulation_store: RegulationStore | None = None,
        change_detector: ChangeDetector | None = None,
        feed_parser: FeedParser | None = None,
        audit_trail: AuditTrail | None = None,
    ) -> None:
        self._source_registry = source_registry or SourceRegistry()
        self._regulation_store = regulation_store or RegulationStore()
        self._change_detector = change_detector or ChangeDetector(self._regulation_store)
        self._feed_parser = feed_parser or FeedParser()
        self._audit_trail = audit_trail or AuditTrail()

        self._scans: dict[str, ScanJob] = {}
        self._last_missing_revoked = 0

    def scan(
        self,
        source_id: str,
        feed_content: bytes | str,
        workspace_id: str = "",
        user_id: str = "",
    ) -> ScanJob:
        source = self._source_registry.get(source_id)
        if source.status != SourceStatus.ACTIVE:
            raise ScanError(source_id, f"Source is not active (status={source.status.value})")

        scan = ScanJob(source_id=source_id, status=ScanStatus.RUNNING)
        self._scans[scan.id] = scan

        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.SCAN_START,
            details={"scan_id": scan.id, "source_id": source_id},
            user_id=user_id,
        )

        try:
            records = self._feed_parser.parse(feed_content, source.format)
            records = self._feed_parser.deduplicate(records)

            new_count = 0
            changed_count = 0
            revoked_count = 0

            for rec in records:
                change = self._change_detector.ingest(rec, source_id, workspace_id, user_id)
                if change is None:
                    continue
                if change.change_type.value == "new":
                    new_count += 1
                elif change.change_type.value == "modified":
                    changed_count += 1
                elif change.change_type.value == "revoked":
                    revoked_count += 1

            self._mark_missing_as_revoked(source_id, workspace_id, user_id, records)
            revoked_count += self._last_missing_revoked

            scan.status = ScanStatus.COMPLETED
            scan.completed_at = datetime.now(timezone.utc)
            scan.new_count = new_count
            scan.changed_count = changed_count
            scan.revoked_count = revoked_count
            source.last_scan_at = scan.completed_at

            self._audit_trail.log(
                workspace_id=workspace_id,
                action=AuditAction.SCAN_COMPLETE,
                details={
                    "scan_id": scan.id,
                    "source_id": source_id,
                    "new": new_count,
                    "changed": changed_count,
                    "revoked": revoked_count,
                },
                user_id=user_id,
            )
            return scan
        except Exception as e:
            scan.status = ScanStatus.FAILED
            scan.error = str(e)
            self._source_registry.mark_failed(source_id)
            if not isinstance(e, ScanError):
                raise ScanError(source_id, str(e)) from e
            raise

    def get_scan(self, scan_id: str) -> ScanJob | None:
        return self._scans.get(scan_id)

    def get_all_scans(self) -> list[ScanJob]:
        return list(self._scans.values())

    def _mark_missing_as_revoked(
        self,
        source_id: str,
        workspace_id: str,
        user_id: str,
        present_records: list[Any],
    ) -> None:
        present_codes = {rec.code for rec in present_records if rec.code}
        existing = self._regulation_store.get_by_source(source_id)
        revoked = 0
        for reg in existing:
            if reg.status == RegulationStatus.ACTIVE and reg.code not in present_codes:
                self._change_detector.revoke(reg.id, source_id, workspace_id, user_id)
                revoked += 1
        self._last_missing_revoked = revoked
