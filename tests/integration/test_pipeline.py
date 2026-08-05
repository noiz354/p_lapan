"""Integration tests: scan → detect → map → update → audit pipeline."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import json
import unittest

from scanner.source_registry import SourceRegistry
from scanner.feed_parser import FeedParser
from scanner.scan_engine import ScanEngine
from regulations.regulation_store import RegulationStore
from regulations.change_detector import ChangeDetector
from policies.policy_store import PolicyStore
from policies.clause_mapper import ClauseMapper
from policies.update_manager import UpdateManager
from audit.trail import AuditTrail
from domain.enums import AuditAction, ChangeType, UpdateStatus


def make_feed(regulations):
    return json.dumps({"regulations": regulations})


class TestFullPipeline(unittest.TestCase):
    """Full pipeline: scan → detect → map → update → audit."""

    def setUp(self):
        self.registry = SourceRegistry()
        self.source = self.registry.register("federal-register-us")
        self.store = RegulationStore()
        self.audit = AuditTrail()
        self.detector = ChangeDetector(
            regulation_store=self.store,
            source_registry=self.registry,
            audit_trail=self.audit,
        )
        self.engine = ScanEngine(
            source_registry=self.registry,
            regulation_store=self.store,
            change_detector=self.detector,
            feed_parser=FeedParser(),
            audit_trail=self.audit,
        )
        self.policy_store = PolicyStore()
        self.mapper = ClauseMapper()
        self.update_manager = UpdateManager(policy_store=self.policy_store, audit_trail=self.audit)

    def test_scan_detects_new_regulation(self):
        feed = make_feed([
            {"code": "31 CFR 1020", "title": "BSA", "body": "money laundering screening and sanctions requirements."}
        ])
        scan = self.engine.scan(self.source.id, feed, workspace_id="ws-1", user_id="u1")
        self.assertEqual(scan.new_count, 1)
        self.assertEqual(self.store.count(), 1)

    def test_scan_to_policy_update(self):
        feed = make_feed([
            {"code": "31 CFR 1020", "title": "BSA", "body": "money laundering screening requirements."}
        ])
        self.engine.scan(self.source.id, feed, workspace_id="ws-1", user_id="u1")

        reg = self.store.get_all()[0]
        policy = self.policy_store.create(
            "ws-1", "AML Policy",
            ["All transactions must be screened for money laundering risk."]
        )
        clause = self.policy_store.get_clauses(policy.id)[0]

        mapping = self.mapper.map_clause(clause, [reg])
        self.assertIsNotNone(mapping)

        change = self.detector.get_changes_for_regulation(reg.id)[0]
        update = self.update_manager.propose_update(
            policy_id=policy.id,
            clause_id=clause.id,
            regulation_change_id=change.id,
            old_text=clause.text,
            new_text="All transactions must be screened for money laundering and sanctions risk under enhanced standards.",
            rationale=f"Regulation {reg.code} updated.",
            proposed_by="officer-1",
            workspace_id="ws-1",
        )
        self.assertEqual(update.status, UpdateStatus.PENDING)

        self.update_manager.approve(update.id, "approver-1", "ws-1")
        self.update_manager.apply(update.id, "approver-1", "ws-1")

        updated = self.policy_store.get_clause(policy.id, clause.id)
        self.assertIn("enhanced standards", updated.text)

        actions = [e.action for e in self.audit.get_all_events()]
        self.assertIn(AuditAction.SCAN_COMPLETE, actions)
        self.assertIn(AuditAction.REGULATION_ADDED, actions)
        self.assertIn(AuditAction.POLICY_UPDATE_APPLIED, actions)

        integrity = self.audit.verify_integrity()
        self.assertTrue(integrity.is_valid)

    def test_scan_changed_regulation_updates_policy(self):
        feed1 = make_feed([
            {"code": "12 CFR 1026", "title": "TILA", "body": "truth in lending disclosure rules."}
        ])
        self.engine.scan(self.source.id, feed1, workspace_id="ws-1", user_id="u1")

        policy = self.policy_store.create(
            "ws-1", "Lending Policy",
            ["All lending must comply with truth in lending disclosure rules."]
        )
        clause = self.policy_store.get_clauses(policy.id)[0]
        reg = self.store.get_all()[0]
        mapping = self.mapper.map_clause(clause, [reg])
        self.assertIsNotNone(mapping)

        feed2 = make_feed([
            {"code": "12 CFR 1026", "title": "TILA", "body": "truth in lending disclosure rules with updated annual percentage rate disclosure requirements."}
        ])
        scan2 = self.engine.scan(self.source.id, feed2, workspace_id="ws-1", user_id="u1")
        self.assertEqual(scan2.changed_count, 1)


class TestNegotiationOfRevokedRegulation(unittest.TestCase):
    """Revoked regulation in feed leads to scan-level revocation."""

    def setUp(self):
        self.registry = SourceRegistry()
        self.source = self.registry.register("federal-register-us")
        self.store = RegulationStore()
        self.audit = AuditTrail()
        self.detector = ChangeDetector(
            regulation_store=self.store,
            source_registry=self.registry,
            audit_trail=self.audit,
        )
        self.engine = ScanEngine(
            source_registry=self.registry,
            regulation_store=self.store,
            change_detector=self.detector,
            feed_parser=FeedParser(),
            audit_trail=self.audit,
        )

    def test_missing_regulation_marked_revoked(self):
        feed1 = make_feed([{"code": "R-1", "body": "Body one."}, {"code": "R-2", "body": "Body two."}])
        self.engine.scan(self.source.id, feed1, workspace_id="ws-1")

        feed2 = make_feed([{"code": "R-1", "body": "Body one."}])
        scan2 = self.engine.scan(self.source.id, feed2, workspace_id="ws-1")
        self.assertEqual(scan2.revoked_count, 1)


if __name__ == "__main__":
    unittest.main()
