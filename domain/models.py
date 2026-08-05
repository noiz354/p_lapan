"""Domain models for Compliance Agent."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.enums import (
    AuditAction,
    ChangeType,
    ClauseStatus,
    FindingSeverity,
    FindingStatus,
    PolicyStatus,
    RegulationStatus,
    RuleChangeStatus,
    RuleStatus,
    ScanStatus,
    SourceFormat,
    SourceStatus,
    UpdateStatus,
    UserRole,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


@dataclass
class Workspace:
    id: str = field(default_factory=_uuid)
    name: str = ""
    industry: str = "banking"
    jurisdiction: str = "US"
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class User:
    id: str = field(default_factory=_uuid)
    workspace_id: str = ""
    role: UserRole = UserRole.COMPLIANCE_OFFICER
    email: str = ""
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class RegulatorySource:
    id: str = field(default_factory=_uuid)
    name: str = ""
    jurisdiction: str = "US"
    agency: str = ""
    format: SourceFormat = SourceFormat.JSON
    feed_url: str = ""
    status: SourceStatus = SourceStatus.ACTIVE
    trust_level: int = 1
    last_scan_at: datetime | None = None
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class Regulation:
    id: str = field(default_factory=_uuid)
    source_id: str = ""
    code: str = ""
    title: str = ""
    jurisdiction: str = "US"
    status: RegulationStatus = RegulationStatus.ACTIVE
    content_hash: str = ""
    effective_date: str = ""
    body: str = ""
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)


@dataclass
class RegulationChange:
    id: str = field(default_factory=_uuid)
    regulation_id: str = ""
    source_id: str = ""
    change_type: ChangeType = ChangeType.MODIFIED
    old_content_hash: str = ""
    new_content_hash: str = ""
    detected_at: datetime = field(default_factory=_utcnow)


@dataclass
class PolicyDocument:
    id: str = field(default_factory=_uuid)
    workspace_id: str = ""
    title: str = ""
    status: PolicyStatus = PolicyStatus.DRAFT
    content_hash: str = ""
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)


@dataclass
class PolicyClause:
    id: str = field(default_factory=_uuid)
    policy_id: str = ""
    section_number: str = ""
    text: str = ""
    mapped_regulation_id: str = ""
    status: ClauseStatus = ClauseStatus.CURRENT
    content_hash: str = ""
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class PolicyUpdate:
    id: str = field(default_factory=_uuid)
    policy_id: str = ""
    clause_id: str = ""
    regulation_change_id: str = ""
    old_text: str = ""
    new_text: str = ""
    rationale: str = ""
    status: UpdateStatus = UpdateStatus.PENDING
    proposed_by: str = ""
    created_at: datetime = field(default_factory=_utcnow)
    resolved_at: datetime | None = None


@dataclass
class WorkflowRule:
    id: str = field(default_factory=_uuid)
    workspace_id: str = ""
    name: str = ""
    rule_type: str = ""
    condition: str = ""
    action: str = ""
    status: RuleStatus = RuleStatus.ACTIVE
    config_hash: str = ""
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class RuleChange:
    id: str = field(default_factory=_uuid)
    rule_id: str = ""
    old_config: str = ""
    new_config: str = ""
    rationale: str = ""
    status: RuleChangeStatus = RuleChangeStatus.STAGED
    proposed_by: str = ""
    created_at: datetime = field(default_factory=_utcnow)
    resolved_at: datetime | None = None


@dataclass
class ComplianceFinding:
    id: str = field(default_factory=_uuid)
    workspace_id: str = ""
    regulation_id: str = ""
    policy_id: str = ""
    severity: FindingSeverity = FindingSeverity.MEDIUM
    description: str = ""
    status: FindingStatus = FindingStatus.OPEN
    created_at: datetime = field(default_factory=_utcnow)
    resolved_at: datetime | None = None


@dataclass
class ScanJob:
    id: str = field(default_factory=_uuid)
    source_id: str = ""
    status: ScanStatus = ScanStatus.RUNNING
    started_at: datetime = field(default_factory=_utcnow)
    completed_at: datetime | None = None
    new_count: int = 0
    changed_count: int = 0
    revoked_count: int = 0
    error: str = ""


@dataclass
class AuditEvent:
    id: str = field(default_factory=_uuid)
    workspace_id: str = ""
    action: AuditAction = AuditAction.SCAN_START
    details_json: str = "{}"
    user_id: str = ""
    timestamp: datetime = field(default_factory=_utcnow)
    hash: str = ""
    prev_hash: str = ""
