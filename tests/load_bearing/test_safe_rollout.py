"""Load-bearing tests: Safe Rollout — ADR-003.

Policy and workflow changes are staged, canaried, and rollback-capable.
Never silently applied.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import unittest

from policies.policy_store import PolicyStore
from policies.update_manager import UpdateManager
from workflows.rule_store import RuleStore
from workflows.rule_changer import RuleChanger
from domain.enums import ClauseStatus, PolicyStatus, RuleChangeStatus, RuleStatus, UpdateStatus
from domain.exceptions import SafeRolloutError


class TestPolicyUpdateLifecycle(unittest.TestCase):
    """D-TEST-001: Policy updates staged before apply."""

    def setUp(self):
        self.policy_store = PolicyStore()
        self.manager = UpdateManager(policy_store=self.policy_store)
        self.policy = self.policy_store.create(
            "ws-1", "AML Policy", ["All customers must be verified.", "Suspicious activity must be reported."]
        )
        self.clauses = self.policy_store.get_clauses(self.policy.id)

    def test_propose_creates_pending_update(self):
        clause = self.clauses[0]
        update = self.manager.propose_update(
            policy_id=self.policy.id,
            clause_id=clause.id,
            regulation_change_id="rc-1",
            old_text=clause.text,
            new_text="All customers must be verified under enhanced standards.",
            rationale="Updated AML regulation.",
            proposed_by="officer-1",
        )
        self.assertEqual(update.status, UpdateStatus.PENDING)
        self.assertEqual(self.policy_store.get(self.policy.id).status, PolicyStatus.PENDING_UPDATE)

    def test_approve_moves_to_canary(self):
        clause = self.clauses[0]
        update = self.manager.propose_update(
            self.policy.id, clause.id, "rc-1", clause.text, "New text.", "rationale", "u1"
        )
        update = self.manager.approve(update.id, "approver-1")
        self.assertEqual(update.status, UpdateStatus.CANARY)

    def test_apply_requires_canary(self):
        clause = self.clauses[0]
        update = self.manager.propose_update(
            self.policy.id, clause.id, "rc-1", clause.text, "New text.", "rationale", "u1"
        )
        with self.assertRaises(SafeRolloutError):
            self.manager.apply(update.id, "approver-1")

    def test_full_lifecycle_applies_new_text(self):
        clause = self.clauses[0]
        new_text = "Enhanced: all customers verified under latest standard."
        update = self.manager.propose_update(
            self.policy.id, clause.id, "rc-1", clause.text, new_text, "rationale", "u1"
        )
        self.manager.approve(update.id, "approver-1")
        self.manager.apply(update.id, "approver-1")

        applied = self.manager.get(update.id)
        self.assertEqual(applied.status, UpdateStatus.APPLIED)

        updated_clause = self.policy_store.get_clause(self.policy.id, clause.id)
        self.assertEqual(updated_clause.text, new_text)
        self.assertEqual(updated_clause.status, ClauseStatus.CURRENT)


class TestPolicyRollback(unittest.TestCase):
    """D-TEST-002: Rollback restores original text."""

    def setUp(self):
        self.policy_store = PolicyStore()
        self.manager = UpdateManager(policy_store=self.policy_store)
        self.policy = self.policy_store.create("ws-1", "Policy", ["Original clause text here."])
        self.clause = self.policy_store.get_clauses(self.policy.id)[0]

    def test_rollback_after_apply_restores_original(self):
        original = self.clause.text
        update = self.manager.propose_update(
            self.policy.id, self.clause.id, "rc-1", original, "New text.", "rationale", "u1"
        )
        self.manager.approve(update.id, "a1")
        self.manager.apply(update.id, "a1")

        self.assertEqual(self.policy_store.get_clause(self.policy.id, self.clause.id).text, "New text.")

        self.manager.rollback(update.id, "a1")

        updated = self.manager.get(update.id)
        self.assertEqual(updated.status, UpdateStatus.ROLLED_BACK)
        restored = self.policy_store.get_clause(self.policy.id, self.clause.id)
        self.assertEqual(restored.text, original)

    def test_rollback_before_apply_is_allowed(self):
        update = self.manager.propose_update(
            self.policy.id, self.clause.id, "rc-1", self.clause.text, "New.", "rationale", "u1"
        )
        self.manager.rollback(update.id, "a1")
        self.assertEqual(self.manager.get(update.id).status, UpdateStatus.ROLLED_BACK)


class TestRuleChangeLifecycle(unittest.TestCase):
    """D-TEST-003: Workflow rule changes staged before promotion."""

    def setUp(self):
        self.rule_store = RuleStore()
        self.changer = RuleChanger(rule_store=self.rule_store)
        self.rule = self.rule_store.create(
            "ws-1", "screening-rule", "aml_screen",
            "customer_score < 60", "require_manual_review"
        )

    def test_stage_creates_staged_change(self):
        change = self.changer.stage_change(self.rule.id, "customer_score < 75::=>::require_manual_review", "New threshold.", "u1")
        self.assertEqual(change.status, RuleChangeStatus.STAGED)

    def test_promote_requires_canary(self):
        change = self.changer.stage_change(self.rule.id, "x::=>::y", "r", "u1")
        with self.assertRaises(SafeRolloutError):
            self.changer.promote(change.id, "a1")

    def test_full_lifecycle_promotes_new_config(self):
        new_config = "customer_score < 75::=>::require_manual_review"
        change = self.changer.stage_change(self.rule.id, new_config, "Updated threshold.", "u1")
        self.changer.canary(change.id, "a1")
        self.changer.promote(change.id, "a1")

        promoted = self.changer.get(change.id)
        self.assertEqual(promoted.status, RuleChangeStatus.PROMOTED)

        updated_rule = self.rule_store.get(self.rule.id)
        self.assertEqual(updated_rule.condition, "customer_score < 75")
        self.assertEqual(updated_rule.action, "require_manual_review")
        self.assertEqual(updated_rule.status, RuleStatus.ACTIVE)


class TestNoSilentChange(unittest.TestCase):
    """D-TEST-004: No change applied without audit + staged status."""

    def test_cannot_skip_staging(self):
        rule_store = RuleStore()
        changer = RuleChanger(rule_store=rule_store)
        rule = rule_store.create("ws-1", "rule", "type", "cond", "action")

        change = changer.stage_change(rule.id, "new::=>::action", "r", "u1")
        with self.assertRaises(SafeRolloutError):
            changer.promote(change.id, "a1")


if __name__ == "__main__":
    unittest.main()
