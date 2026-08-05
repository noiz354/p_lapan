"""Domain enums for Compliance Agent."""
from enum import Enum


class UserRole(str, Enum):
    COMPLIANCE_OFFICER = "compliance_officer"
    RISK_MANAGER = "risk_manager"
    ADMIN = "admin"


class SourceStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    FAILED = "failed"


class SourceFormat(str, Enum):
    JSON = "json"
    XML = "xml"
    CSV = "csv"
    HTML = "html"


class RegulationStatus(str, Enum):
    ACTIVE = "active"
    CHANGED = "changed"
    REVOKED = "revoked"
    DRAFT = "draft"


class ChangeType(str, Enum):
    NEW = "new"
    MODIFIED = "modified"
    REVOKED = "revoked"


class PolicyStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PENDING_UPDATE = "pending_update"
    ARCHIVED = "archived"


class ClauseStatus(str, Enum):
    CURRENT = "current"
    NEEDS_UPDATE = "needs_update"
    SUPERSEDED = "superseded"


class UpdateStatus(str, Enum):
    PENDING = "pending"
    CANARY = "canary"
    APPROVED = "approved"
    APPLIED = "applied"
    ROLLED_BACK = "rolled_back"
    REJECTED = "rejected"


class RuleStatus(str, Enum):
    ACTIVE = "active"
    PENDING_CHANGE = "pending_change"
    DISABLED = "disabled"


class RuleChangeStatus(str, Enum):
    STAGED = "staged"
    CANARY = "canary"
    PROMOTED = "promoted"
    ROLLED_BACK = "rolled_back"
    REJECTED = "rejected"


class FindingSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FindingStatus(str, Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"


class ScanStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AuditAction(str, Enum):
    SOURCE_REGISTER = "source_register"
    SOURCE_SUSPEND = "source_suspend"
    SCAN_START = "scan_start"
    SCAN_COMPLETE = "scan_complete"
    REGULATION_ADDED = "regulation_added"
    REGULATION_CHANGED = "regulation_changed"
    REGULATION_REVOKED = "regulation_revoked"
    POLICY_CREATED = "policy_created"
    POLICY_UPDATE_PROPOSED = "policy_update_proposed"
    POLICY_UPDATE_APPROVED = "policy_update_approved"
    POLICY_UPDATE_APPLIED = "policy_update_applied"
    POLICY_UPDATE_ROLLED_BACK = "policy_update_rolled_back"
    RULE_CHANGE_STAGED = "rule_change_staged"
    RULE_CHANGE_PROMOTED = "rule_change_promoted"
    FINDING_CREATED = "finding_created"
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
