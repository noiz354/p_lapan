"""Unit tests: Change Detector."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import unittest

from scanner.source_registry import SourceRegistry
from scanner.feed_parser import FeedParser
from regulations.regulation_store import RegulationStore
from regulations.change_detector import ChangeDetector
from domain.enums import ChangeType, RegulationStatus
from audit.trail import AuditTrail


class TestChangeDetector(unittest.TestCase):
    def setUp(self):
        self.registry = SourceRegistry()
        self.source = self.registry.register("cfr-us")
        self.store = RegulationStore()
        self.audit = AuditTrail()
        self.detector = ChangeDetector(
            regulation_store=self.store,
            source_registry=self.registry,
            audit_trail=self.audit,
        )
        self.parser = FeedParser()

    def _feed(self, code, body):
        return self.parser._build(code, "Title", "US", body, "")

    def test_new_regulation(self):
        change = self.detector.ingest(self._feed("R-1", "Body."), self.source.id)
        self.assertEqual(change.change_type, ChangeType.NEW)
        self.assertEqual(self.store.count(), 1)

    def test_unchanged_regulation_no_change(self):
        self.detector.ingest(self._feed("R-1", "Same body."), self.source.id)
        change = self.detector.ingest(self._feed("R-1", "Same body."), self.source.id)
        self.assertIsNone(change)
        self.assertEqual(self.store.count(), 1)

    def test_modified_regulation(self):
        self.detector.ingest(self._feed("R-1", "Original."), self.source.id)
        change = self.detector.ingest(self._feed("R-1", "Revised."), self.source.id)
        self.assertEqual(change.change_type, ChangeType.MODIFIED)

    def test_revoke(self):
        self.detector.ingest(self._feed("R-1", "Body."), self.source.id)
        reg = self.store.get_by_source_code(self.source.id, "R-1")
        change = self.detector.revoke(reg.id, self.source.id, "ws-1", "u1")
        self.assertEqual(change.change_type, ChangeType.REVOKED)
        self.assertEqual(self.store.get(reg.id).status, RegulationStatus.REVOKED)

    def test_revoked_regulation_reactivates_as_new(self):
        self.detector.ingest(self._feed("R-1", "Body."), self.source.id)
        reg = self.store.get_by_source_code(self.source.id, "R-1")
        self.detector.revoke(reg.id, self.source.id, "ws-1", "u1")

        change = self.detector.ingest(self._feed("R-1", "Body."), self.source.id)
        self.assertEqual(change.change_type, ChangeType.NEW)
        self.assertEqual(self.store.get(reg.id).status, RegulationStatus.ACTIVE)


if __name__ == "__main__":
    unittest.main()
