"""Workflow rule store — workflow rules that encode compliance policy."""
from __future__ import annotations

import hashlib

from domain.enums import RuleStatus
from domain.models import WorkflowRule


class RuleStore:
    """Store for workflow rules and their configurations."""

    def __init__(self) -> None:
        self._rules: dict[str, WorkflowRule] = {}

    def create(
        self,
        workspace_id: str,
        name: str,
        rule_type: str,
        condition: str,
        action: str,
    ) -> WorkflowRule:
        config = f"{condition}::=>::{action}"
        rule = WorkflowRule(
            workspace_id=workspace_id,
            name=name,
            rule_type=rule_type,
            condition=condition,
            action=action,
            status=RuleStatus.ACTIVE,
            config_hash=self._hash_config(config),
        )
        self._rules[rule.id] = rule
        return rule

    def get(self, rule_id: str) -> WorkflowRule:
        return self._rules[rule_id]

    def get_all(self) -> list[WorkflowRule]:
        return list(self._rules.values())

    def get_by_workspace(self, workspace_id: str) -> list[WorkflowRule]:
        return [r for r in self._rules.values() if r.workspace_id == workspace_id]

    def get_active(self) -> list[WorkflowRule]:
        return [r for r in self._rules.values() if r.status == RuleStatus.ACTIVE]

    def set_status(self, rule_id: str, status: RuleStatus) -> WorkflowRule:
        rule = self.get(rule_id)
        rule.status = status
        return rule

    def _hash_config(self, config: str) -> str:
        return hashlib.sha256(config.encode("utf-8")).hexdigest()
