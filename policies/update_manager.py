"""Update manager — propose, approve, apply, and roll back policy updates.

ADR-003 (Safe rollout): policy text changes are never applied silently.
Every change must pass through the status pipeline:
    PENDING → CANARY → APPROVED → APPLIED
and may be ROLLED_BACK or REJECTED at any pre-APPLIED stage.
"""
from __future__ import annotations

from datetime import datetime, timezone

from audit.trail import AuditTrail
from domain.enums import AuditAction, ClauseStatus, PolicyStatus, UpdateStatus
from domain.exceptions import SafeRolloutError, UpdateNotFoundError
from domain.models import PolicyUpdate
from policies.policy_store import PolicyStore


class UpdateManager:
    """Manage the policy update lifecycle."""

    def __init__(
        self,
        policy_store: PolicyStore | None = None,
        audit_trail: AuditTrail | None = None,
    ) -> None:
        self._policy_store = policy_store or PolicyStore()
        self._audit_trail = audit_trail or AuditTrail()
        self._updates: dict[str, PolicyUpdate] = {}

    def propose_update(
        self,
        policy_id: str,
        clause_id: str,
        regulation_change_id: str,
        old_text: str,
        new_text: str,
        rationale: str,
        proposed_by: str,
        workspace_id: str = "",
    ) -> PolicyUpdate:
        clause = self._policy_store.get_clause(policy_id, clause_id)
        if clause is None:
            raise UpdateNotFoundError(clause_id)

        update = PolicyUpdate(
            policy_id=policy_id,
            clause_id=clause_id,
            regulation_change_id=regulation_change_id,
            old_text=old_text or clause.text,
            new_text=new_text,
            rationale=rationale,
            status=UpdateStatus.PENDING,
            proposed_by=proposed_by,
        )
        self._updates[update.id] = update

        policy = self._policy_store.get(policy_id)
        policy.status = PolicyStatus.PENDING_UPDATE
        clause.status = ClauseStatus.NEEDS_UPDATE

        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.POLICY_UPDATE_PROPOSED,
            details={
                "update_id": update.id,
                "policy_id": policy_id,
                "clause_id": clause_id,
                "regulation_change_id": regulation_change_id,
            },
            user_id=proposed_by,
        )
        return update

    def get(self, update_id: str) -> PolicyUpdate:
        update = self._updates.get(update_id)
        if not update:
            raise UpdateNotFoundError(update_id)
        return update

    def get_all(self) -> list[PolicyUpdate]:
        return list(self._updates.values())

    def get_pending(self) -> list[PolicyUpdate]:
        return [u for u in self._updates.values() if u.status == UpdateStatus.PENDING]

    def get_for_policy(self, policy_id: str) -> list[PolicyUpdate]:
        return [u for u in self._updates.values() if u.policy_id == policy_id]

    def approve(self, update_id: str, approver: str, workspace_id: str = "") -> PolicyUpdate:
        update = self.get(update_id)
        if update.status != UpdateStatus.PENDING:
            raise SafeRolloutError(
                f"Cannot approve update in status {update.status.value}; expected PENDING"
            )
        update.status = UpdateStatus.CANARY
        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.POLICY_UPDATE_APPROVED,
            details={"update_id": update_id, "policy_id": update.policy_id},
            user_id=approver,
        )
        return update

    def apply(self, update_id: str, approver: str, workspace_id: str = "") -> PolicyUpdate:
        update = self.get(update_id)
        if update.status not in {UpdateStatus.CANARY, UpdateStatus.APPROVED}:
            raise SafeRolloutError(
                f"Cannot apply update in status {update.status.value}; expected CANARY or APPROVED"
            )

        clause = self._policy_store.get_clause(update.policy_id, update.clause_id)
        if clause is None:
            raise UpdateNotFoundError(update.clause_id)

        update.status = UpdateStatus.APPLIED
        update.resolved_at = datetime.now(timezone.utc)
        clause.text = update.new_text
        clause.status = ClauseStatus.CURRENT

        policy = self._policy_store.get(update.policy_id)
        policy.status = PolicyStatus.ACTIVE

        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.POLICY_UPDATE_APPLIED,
            details={"update_id": update_id, "policy_id": update.policy_id, "clause_id": clause.id},
            user_id=approver,
        )
        return update

    def rollback(self, update_id: str, actor: str, workspace_id: str = "") -> PolicyUpdate:
        update = self.get(update_id)
        if update.status not in {UpdateStatus.PENDING, UpdateStatus.CANARY, UpdateStatus.APPLIED}:
            raise SafeRolloutError(
                f"Cannot roll back update in status {update.status.value}"
            )

        clause = self._policy_store.get_clause(update.policy_id, update.clause_id)
        if clause is not None and update.old_text:
            clause.text = update.old_text
            clause.status = ClauseStatus.CURRENT

        update.status = UpdateStatus.ROLLED_BACK
        update.resolved_at = datetime.now(timezone.utc)

        policy = self._policy_store.get(update.policy_id)
        policy.status = PolicyStatus.ACTIVE

        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.POLICY_UPDATE_ROLLED_BACK,
            details={"update_id": update_id, "policy_id": update.policy_id},
            user_id=actor,
        )
        return update

    def reject(self, update_id: str, actor: str, workspace_id: str = "") -> PolicyUpdate:
        update = self.get(update_id)
        if update.status != UpdateStatus.PENDING:
            raise SafeRolloutError(
                f"Cannot reject update in status {update.status.value}; expected PENDING"
            )
        update.status = UpdateStatus.REJECTED
        update.resolved_at = datetime.now(timezone.utc)
        self._audit_trail.log(
            workspace_id=workspace_id,
            action=AuditAction.POLICY_UPDATE_PROPOSED,
            details={"update_id": update_id, "rejected": True},
            user_id=actor,
        )
        return update
