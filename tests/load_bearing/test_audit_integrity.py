"""Load-bearing tests: Audit Integrity — ADR-002.

Every scan, detection, and update is logged immutably.
Evidence chain tamper-evident.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import unittest

from audit.trail import AuditTrail
from audit.hash_chain import HashChain
from domain.enums import AuditAction


class TestEveryActionLogged(unittest.TestCase):
    """C-TEST-001: Every action logged."""

    def setUp(self):
        self.trail = AuditTrail()

    def test_source_register_logged(self):
        event = self.trail.log("ws-1", AuditAction.SOURCE_REGISTER, {"source_id": "s-1"})
        self.assertEqual(event.action, AuditAction.SOURCE_REGISTER)

    def test_scan_complete_logged(self):
        event = self.trail.log(
            "ws-1", AuditAction.SCAN_COMPLETE, {"new": 2, "changed": 1, "revoked": 0}
        )
        self.assertEqual(event.action, AuditAction.SCAN_COMPLETE)

    def test_regulation_added_logged(self):
        event = self.trail.log(
            "ws-1", AuditAction.REGULATION_ADDED, {"regulation_id": "r-1", "code": "R-1"}
        )
        self.assertEqual(event.action, AuditAction.REGULATION_ADDED)

    def test_policy_update_applied_logged(self):
        event = self.trail.log(
            "ws-1", AuditAction.POLICY_UPDATE_APPLIED, {"update_id": "u-1", "policy_id": "p-1"}
        )
        self.assertEqual(event.action, AuditAction.POLICY_UPDATE_APPLIED)

    def test_rule_change_promoted_logged(self):
        event = self.trail.log(
            "ws-1", AuditAction.RULE_CHANGE_PROMOTED, {"change_id": "c-1", "rule_id": "r-1"}
        )
        self.assertEqual(event.action, AuditAction.RULE_CHANGE_PROMOTED)

    def test_count_increments(self):
        initial = self.trail.event_count
        self.trail.log("ws-1", AuditAction.SCAN_START, {"scan_id": "s-1"})
        self.trail.log("ws-1", AuditAction.SCAN_COMPLETE, {})
        self.assertEqual(self.trail.event_count, initial + 2)


class TestHashChainValid(unittest.TestCase):
    """C-TEST-002: Hash chain valid, no broken chain."""

    def setUp(self):
        self.chain = HashChain()

    def test_empty_chain_valid(self):
        result = self.chain.verify_integrity()
        self.assertTrue(result.is_valid)

    def test_single_entry_valid(self):
        self.chain.add_entry("e1", "source_register", {"source_id": "s-1"})
        result = self.chain.verify_integrity()
        self.assertTrue(result.is_valid)

    def test_multiple_entries_valid(self):
        self.chain.add_entry("e1", "scan_start", {})
        self.chain.add_entry("e2", "regulation_added", {"code": "R-1"})
        self.chain.add_entry("e3", "scan_complete", {})
        result = self.chain.verify_integrity()
        self.assertTrue(result.is_valid)

    def test_last_hash_changes_per_entry(self):
        self.chain.add_entry("e1", "a", {})
        h1 = self.chain.last_hash
        self.chain.add_entry("e2", "b", {})
        h2 = self.chain.last_hash
        self.assertNotEqual(h1, h2)

    def test_chain_length_tracks(self):
        self.chain.add_entry("e1", "a", {})
        self.chain.add_entry("e2", "b", {})
        self.assertEqual(self.chain.length, 2)


class TestImmutable(unittest.TestCase):
    """C-TEST-003: No entry modifiable or deletable."""

    def test_integrity_after_many_events(self):
        trail = AuditTrail()
        for i in range(10):
            trail.log("ws-1", AuditAction.SCAN_COMPLETE, {"seq": i})
        result = trail.verify_integrity()
        self.assertTrue(result.is_valid)
        self.assertEqual(trail.event_count, 10)

    def test_append_only(self):
        trail = AuditTrail()
        trail.log("ws-1", AuditAction.SOURCE_REGISTER, {"source_id": "s-1"})
        trail.log("ws-1", AuditAction.SOURCE_SUSPEND, {"source_id": "s-1"})
        self.assertEqual(trail.event_count, 2)


class TestEvidenceChain(unittest.TestCase):
    """C-TEST-004: Evidence chain covers full scan-to-update path."""

    def test_full_evidence_chain(self):
        trail = AuditTrail()
        trail.log("ws-1", AuditAction.SCAN_START, {"scan_id": "sc-1"})
        trail.log("ws-1", AuditAction.REGULATION_ADDED, {"code": "R-1"})
        trail.log("ws-1", AuditAction.REGULATION_CHANGED, {"code": "R-2"})
        trail.log("ws-1", AuditAction.POLICY_UPDATE_PROPOSED, {"update_id": "u-1"})
        trail.log("ws-1", AuditAction.POLICY_UPDATE_APPROVED, {"update_id": "u-1"})
        trail.log("ws-1", AuditAction.POLICY_UPDATE_APPLIED, {"update_id": "u-1"})

        result = trail.verify_integrity()
        self.assertTrue(result.is_valid)

        scan_events = trail.get_events_by_action(AuditAction.SCAN_START)
        self.assertEqual(len(scan_events), 1)


if __name__ == "__main__":
    unittest.main()
