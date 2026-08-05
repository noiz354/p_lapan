"""Domain exceptions for Compliance Agent."""
from __future__ import annotations


class ComplianceError(Exception):
    """Base exception for Compliance Agent."""

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class RegulationNotVerifiableError(ComplianceError):
    """Raised when a regulation cannot be traced to a verifiable source."""

    def __init__(self, regulation_id: str, message: str = "Regulation not verifiable") -> None:
        super().__init__(message, code="REGULATION_NOT_VERIFIABLE")
        self.regulation_id = regulation_id


class FabricatedRegulationError(ComplianceError):
    """Raised when a regulation is detected as fabricated / unsourced."""

    def __init__(self, code: str, message: str = "Fabricated regulation detected") -> None:
        super().__init__(message, code="FABRICATED_REGULATION")
        self.code = code


class UnverifiedSourceError(ComplianceError):
    """Raised when a regulatory source is not in the trusted registry."""

    def __init__(self, source: str, message: str = "Unverified regulatory source") -> None:
        super().__init__(message, code="UNVERIFIED_SOURCE")
        self.source = source


class SourceNotFoundError(ComplianceError):
    """Raised when a regulatory source is not found."""

    def __init__(self, source_id: str) -> None:
        super().__init__(f"Source {source_id} not found", code="SOURCE_NOT_FOUND")
        self.source_id = source_id


class RegulationNotFoundError(ComplianceError):
    """Raised when a regulation is not found."""

    def __init__(self, regulation_id: str) -> None:
        super().__init__(f"Regulation {regulation_id} not found", code="REGULATION_NOT_FOUND")
        self.regulation_id = regulation_id


class PolicyNotFoundError(ComplianceError):
    """Raised when a policy document is not found."""

    def __init__(self, policy_id: str) -> None:
        super().__init__(f"Policy {policy_id} not found", code="POLICY_NOT_FOUND")
        self.policy_id = policy_id


class UpdateNotFoundError(ComplianceError):
    """Raised when a policy update is not found."""

    def __init__(self, update_id: str) -> None:
        super().__init__(f"Update {update_id} not found", code="UPDATE_NOT_FOUND")
        self.update_id = update_id


class UnstagedChangeError(ComplianceError):
    """Raised when an operation would apply a change without staging."""

    def __init__(self, message: str = "Change must be staged before promotion") -> None:
        super().__init__(message, code="UNSTAGED_CHANGE")


class SafeRolloutError(ComplianceError):
    """Raised when a safe-rollout invariant is violated."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="SAFE_ROLLOUT_VIOLATION")


class AuditTrailError(ComplianceError):
    """Raised when audit trail integrity is compromised."""

    def __init__(self, message: str = "Audit trail integrity compromised") -> None:
        super().__init__(message, code="AUDIT_TRAIL_ERROR")


class HashChainBrokenError(AuditTrailError):
    """Raised when hash chain is broken."""

    def __init__(self, event_id: str, message: str = "Hash chain broken") -> None:
        super().__init__(message)
        self.code = "HASH_CHAIN_BROKEN"
        self.event_id = event_id


class FindingNotFoundError(ComplianceError):
    """Raised when a finding is not found."""

    def __init__(self, finding_id: str) -> None:
        super().__init__(f"Finding {finding_id} not found", code="FINDING_NOT_FOUND")
        self.finding_id = finding_id


class ScanError(ComplianceError):
    """Raised when a regulatory scan fails."""

    def __init__(self, source_id: str, reason: str = "Scan failed") -> None:
        super().__init__(f"Scan for {source_id} failed: {reason}", code="SCAN_ERROR")
        self.source_id = source_id
        self.reason = reason
