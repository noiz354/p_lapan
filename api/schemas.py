"""API schemas — data validation and serialization."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

from domain.models import (
    AuditEvent,
    ComplianceFinding,
    PolicyDocument,
    PolicyUpdate,
    Regulation,
    RegulationChange,
    RuleChange,
    ScanJob,
)


@dataclass
class SourceRegisterRequest:
    source_key: str
    workspace_id: str = ""
    user_id: str = ""


@dataclass
class ScanRequest:
    source_id: str
    feed_content: str
    workspace_id: str = ""
    user_id: str = ""


@dataclass
class PolicyCreateRequest:
    workspace_id: str
    title: str
    sections: list[str] = field(default_factory=list)


@dataclass
class UpdateApproveRequest:
    update_id: str
    approver: str
    workspace_id: str = ""


@dataclass
class PolicyDocumentResponse:
    id: str
    workspace_id: str
    title: str
    status: str
    created_at: str

    @classmethod
    def from_model(cls, policy: PolicyDocument) -> PolicyDocumentResponse:
        return cls(
            id=policy.id,
            workspace_id=policy.workspace_id,
            title=policy.title,
            status=policy.status.value,
            created_at=policy.created_at.isoformat(),
        )


@dataclass
class RegulationResponse:
    id: str
    source_id: str
    code: str
    title: str
    jurisdiction: str
    status: str
    content_hash: str
    effective_date: str

    @classmethod
    def from_model(cls, reg: Regulation) -> RegulationResponse:
        return cls(
            id=reg.id,
            source_id=reg.source_id,
            code=reg.code,
            title=reg.title,
            jurisdiction=reg.jurisdiction,
            status=reg.status.value,
            content_hash=reg.content_hash,
            effective_date=reg.effective_date,
        )


@dataclass
class RegulationChangeResponse:
    id: str
    regulation_id: str
    source_id: str
    change_type: str
    old_content_hash: str
    new_content_hash: str
    detected_at: str

    @classmethod
    def from_model(cls, change: RegulationChange) -> RegulationChangeResponse:
        return cls(
            id=change.id,
            regulation_id=change.regulation_id,
            source_id=change.source_id,
            change_type=change.change_type.value,
            old_content_hash=change.old_content_hash,
            new_content_hash=change.new_content_hash,
            detected_at=change.detected_at.isoformat(),
        )


@dataclass
class PolicyUpdateResponse:
    id: str
    policy_id: str
    clause_id: str
    regulation_change_id: str
    old_text: str
    new_text: str
    rationale: str
    status: str
    proposed_by: str

    @classmethod
    def from_model(cls, update: PolicyUpdate) -> PolicyUpdateResponse:
        return cls(
            id=update.id,
            policy_id=update.policy_id,
            clause_id=update.clause_id,
            regulation_change_id=update.regulation_change_id,
            old_text=update.old_text,
            new_text=update.new_text,
            rationale=update.rationale,
            status=update.status.value,
            proposed_by=update.proposed_by,
        )


@dataclass
class RuleChangeResponse:
    id: str
    rule_id: str
    old_config: str
    new_config: str
    rationale: str
    status: str
    proposed_by: str

    @classmethod
    def from_model(cls, change: RuleChange) -> RuleChangeResponse:
        return cls(
            id=change.id,
            rule_id=change.rule_id,
            old_config=change.old_config,
            new_config=change.new_config,
            rationale=change.rationale,
            status=change.status.value,
            proposed_by=change.proposed_by,
        )


@dataclass
class FindingResponse:
    id: str
    workspace_id: str
    regulation_id: str
    policy_id: str
    severity: str
    description: str
    status: str
    created_at: str

    @classmethod
    def from_model(cls, finding: ComplianceFinding) -> FindingResponse:
        return cls(
            id=finding.id,
            workspace_id=finding.workspace_id,
            regulation_id=finding.regulation_id,
            policy_id=finding.policy_id,
            severity=finding.severity.value,
            description=finding.description,
            status=finding.status.value,
            created_at=finding.created_at.isoformat(),
        )


@dataclass
class ScanResponse:
    id: str
    source_id: str
    status: str
    started_at: str
    completed_at: str | None
    new_count: int
    changed_count: int
    revoked_count: int

    @classmethod
    def from_model(cls, scan: ScanJob) -> ScanResponse:
        return cls(
            id=scan.id,
            source_id=scan.source_id,
            status=scan.status.value,
            started_at=scan.started_at.isoformat(),
            completed_at=scan.completed_at.isoformat() if scan.completed_at else None,
            new_count=scan.new_count,
            changed_count=scan.changed_count,
            revoked_count=scan.revoked_count,
        )


@dataclass
class AuditEventResponse:
    id: str
    workspace_id: str
    action: str
    details: dict[str, Any]
    user_id: str
    timestamp: str
    hash: str
    prev_hash: str

    @classmethod
    def from_model(cls, event: AuditEvent) -> AuditEventResponse:
        return cls(
            id=event.id,
            workspace_id=event.workspace_id,
            action=event.action.value,
            details=json.loads(event.details_json),
            user_id=event.user_id,
            timestamp=event.timestamp.isoformat(),
            hash=event.hash,
            prev_hash=event.prev_hash,
        )


def serialize(data: Any) -> str:
    if hasattr(data, "__dataclass_fields__"):
        return json.dumps(asdict(data), indent=2, default=str)
    if isinstance(data, list):
        return json.dumps(
            [asdict(d) if hasattr(d, "__dataclass_fields__") else d for d in data],
            indent=2,
            default=str,
        )
    return json.dumps(data, indent=2, default=str)
