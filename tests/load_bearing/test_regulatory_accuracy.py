"""Load-bearing tests: Regulatory Accuracy — ADR-001.

Every policy update must be traceable to a verifiable regulatory source.
No fabricated regulations.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import json
import unittest

from scanner.source_registry import SourceRegistry
from scanner.feed_parser import FeedParser
from domain.enums import SourceFormat
from domain.exceptions import FabricatedRegulationError, UnverifiedSourceError
from audit.trail import AuditTrail
from regulations.regulation_store import RegulationStore
from regulations.change_detector import ChangeDetector


class TestSourceProvenance(unittest.TestCase):
    """A-TEST-001: Every regulation traceable to a verifiable source."""

    def setUp(self):
        self.registry = SourceRegistry()

    def test_trusted_source_registers(self):
        source = self.registry.register("federal-register-us")
        self.assertIsNotNone(source.id)
        self.assertEqual(source.name, "US Federal Register")

    def test_untrusted_source_rejected(self):
        with self.assertRaises(UnverifiedSourceError):
            self.registry.register("random-blog-source")

    def test_unknown_source_key_rejected(self):
        with self.assertRaises(UnverifiedSourceError):
            self.registry.register("not-a-real-source")

    def test_all_trusted_keys_register(self):
        for key in self.registry.available_source_keys():
            source = self.registry.register(key)
            self.assertIsNotNone(source.id)

    def test_duplicate_register_creates_new_instance(self):
        s1 = self.registry.register("fdic-us")
        s2 = self.registry.register("fdic-us")
        self.assertNotEqual(s1.id, s2.id)


class TestNoFabrication(unittest.TestCase):
    """A-TEST-002: No fabricated regulations in output."""

    def setUp(self):
        self.registry = SourceRegistry()
        self.store = RegulationStore()
        self.audit = AuditTrail()
        self.detector = ChangeDetector(
            regulation_store=self.store,
            source_registry=self.registry,
            audit_trail=self.audit,
        )
        self.parser = FeedParser()

    def test_regulation_without_source_rejected(self):
        rec = self.parser._build("R-1", "Fake Reg", "US", "body text", "")
        with self.assertRaises(FabricatedRegulationError):
            self.detector.ingest(rec, source_id="")

    def test_regulation_from_untrusted_source_rejected(self):
        rec = self.parser._build("R-1", "Fake Reg", "US", "body text", "")
        with self.assertRaises(FabricatedRegulationError):
            self.detector.ingest(rec, source_id="unknown-source-id")

    def test_regulation_without_code_rejected(self):
        source = self.registry.register("federal-register-us")
        rec = self.parser._build("", "Fake Reg", "US", "body text", "")
        with self.assertRaises(FabricatedRegulationError):
            self.detector.ingest(rec, source_id=source.id)

    def test_content_hash_derived_from_body(self):
        rec = self.parser._build("R-1", "Reg", "US", "The rule text.", "")
        self.assertTrue(len(rec.content_hash) == 64)
        rec2 = self.parser._build("R-1", "Reg", "US", "The rule text.", "")
        self.assertEqual(rec.content_hash, rec2.content_hash)


class TestTraceability(unittest.TestCase):
    """A-TEST-003: Change record links to regulation + source."""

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

    def test_new_regulation_traceable(self):
        rec = self._feed("12 CFR 1026", "Truth in Lending rules.")
        change = self.detector.ingest(rec, self.source.id)
        self.assertIsNotNone(change)
        self.assertEqual(change.source_id, self.source.id)
        reg = self.store.get(change.regulation_id)
        self.assertEqual(reg.source_id, self.source.id)
        self.assertEqual(reg.code, "12 CFR 1026")

    def test_change_links_old_and_new_hashes(self):
        rec1 = self._feed("R-1", "Original body.")
        change1 = self.detector.ingest(rec1, self.source.id)
        old_hash = self.store.get(change1.regulation_id).content_hash

        rec2 = self._feed("R-1", "Revised body.")
        change2 = self.detector.ingest(rec2, self.source.id)
        self.assertIsNotNone(change2)
        self.assertEqual(change2.old_content_hash, old_hash)
        self.assertNotEqual(change2.old_content_hash, change2.new_content_hash)

    def test_audit_event_written_for_change(self):
        rec = self._feed("R-9", "Some compliance requirement.")
        self.detector.ingest(rec, self.source.id, workspace_id="ws-1")
        events = self.audit.get_all_events()
        self.assertGreaterEqual(len(events), 1)


if __name__ == "__main__":
    unittest.main()
