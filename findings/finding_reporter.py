"""Finding reporter — record and track compliance findings."""
from __future__ import annotations

from datetime import datetime, timezone

from domain.enums import FindingSeverity, FindingStatus
from domain.exceptions import FindingNotFoundError
from domain.models import ComplianceFinding


class FindingReporter:
    """Record compliance findings surfaced by scans and mappings."""

    def __init__(self) -> None:
        self._findings: dict[str, ComplianceFinding] = {}

    def report(
        self,
        workspace_id: str,
        regulation_id: str,
        policy_id: str,
        severity: FindingSeverity,
        description: str,
    ) -> ComplianceFinding:
        finding = ComplianceFinding(
            workspace_id=workspace_id,
            regulation_id=regulation_id,
            policy_id=policy_id,
            severity=severity,
            description=description,
        )
        self._findings[finding.id] = finding
        return finding

    def get(self, finding_id: str) -> ComplianceFinding:
        finding = self._findings.get(finding_id)
        if not finding:
            raise FindingNotFoundError(finding_id)
        return finding

    def get_all(self) -> list[ComplianceFinding]:
        return list(self._findings.values())

    def get_open(self) -> list[ComplianceFinding]:
        return [f for f in self._findings.values() if f.status == FindingStatus.OPEN]

    def get_by_workspace(self, workspace_id: str) -> list[ComplianceFinding]:
        return [f for f in self._findings.values() if f.workspace_id == workspace_id]

    def get_by_severity(self, severity: FindingSeverity) -> list[ComplianceFinding]:
        return [f for f in self._findings.values() if f.severity == severity]

    def resolve(self, finding_id: str, actor: str = "") -> ComplianceFinding:
        finding = self.get(finding_id)
        finding.status = FindingStatus.RESOLVED
        finding.resolved_at = datetime.now(timezone.utc)
        return finding
