"""Rule changer — stage, canary, promote, and roll back workflow rule changes.

ADR-003 (Safe rollout): workflow rule changes are staged and promoted through
a lifecycle; they are never applied directly to a production rule.
"""
from __future__ import annotations

from datetime import datetime, timezone

from audit.trail import AuditTrail
from domain.enums import AuditAction, RuleChangeStatus, RuleStatus
from domain.exceptions import SafeRolloutError
from domain.models import RuleChange
from workflows.rule_store import RuleStore


class RuleChanger:
    """Manage the workflow rule change lifecycle."""

    def __init__(
        self,
        rule_store: RuleStore | None = None,
        audit_trail: AuditTrail | None = None,
    ) -> None:
        self._rule_store = rule_store or RuleStore()
        self._audit_trail = audit_trail or AuditTrail()
        self._changes: dict[str, RuleChange] = {}

    def stage_change(
        self,
        rule_id: str,
        new_config: str,
        rationale: str,
        proposed_by: str,
        workspace_id: str = "",
    ) -> RuleChange:
        rule = self._rule_store.get(rule_id)
        change = RuleChange(
            rule_id=rule_id,
            old_config=f"{rule.condition}::=>::{rule.action}",
            new_config=new_config,
            rationale=rationale,
            status=RuleChangeStatus.STAGED,
            proposed_by=proposed_by,
        )
        self._changes[change.id] = change
        rule.status = RuleStatus.PENDING_CHANGE

        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.RULE_CHANGE_STAGED,
            details={"change_id": change.id, "rule_id": rule_id},
            user_id=proposed_by,
        )
        return change

    def get(self, change_id: str) -> RuleChange:
        return self._changes[change_id]

    def get_all(self) -> list[RuleChange]:
        return list(self._changes.values())

    def canary(self, change_id: str, actor: str, workspace_id: str = "") -> RuleChange:
        change = self.get(change_id)
        if change.status != RuleChangeStatus.STAGED:
            raise SafeRolloutError(f"Cannot canary change in status {change.status.value}")
        change.status = RuleChangeStatus.CANARY
        return change

    def promote(self, change_id: str, actor: str, workspace_id: str = "") -> RuleChange:
        change = self.get(change_id)
        if change.status != RuleChangeStatus.CANARY:
            raise SafeRolloutError(
                f"Cannot promote change in status {change.status.value}; expected CANARY"
            )

        rule = self._rule_store.get(change.rule_id)
        condition, _, action = change.new_config.partition("::=>::")
        rule.condition = condition
        rule.action = action
        rule.status = RuleStatus.ACTIVE
        rule.config_hash = change.new_config

        change.status = RuleChangeStatus.PROMOTED
        change.resolved_at = datetime.now(timezone.utc)

        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.RULE_CHANGE_PROMOTED,
            details={"change_id": change_id, "rule_id": rule.id},
            user_id=actor,
        )
        return change

    def rollback(self, change_id: str, actor: str, workspace_id: str = "") -> RuleChange:
        change = self.get(change_id)
        if change.status not in {RuleChangeStatus.STAGED, RuleChangeStatus.CANARY}:
            raise SafeRolloutError(f"Cannot roll back change in status {change.status.value}")

        rule = self._rule_store.get(change.rule_id)
        condition, _, action = change.old_config.partition("::=>::")
        rule.condition = condition
        rule.action = action
        rule.status = RuleStatus.ACTIVE

        change.status = RuleChangeStatus.ROLLED_BACK
        change.resolved_at = datetime.now(timezone.utc)
        return change
