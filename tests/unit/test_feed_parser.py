"""Unit tests: Feed Parser."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import unittest

from scanner.feed_parser import FeedParser
from domain.enums import SourceFormat
from domain.exceptions import ScanError


class TestFeedParserJSON(unittest.TestCase):
    def setUp(self):
        self.parser = FeedParser()

    def test_parse_json_list(self):
        content = json_dumps([
            {"code": "R-1", "title": "Rule One", "body": "Body one."},
            {"code": "R-2", "title": "Rule Two", "body": "Body two."},
        ])
        records = self.parser.parse(content, SourceFormat.JSON)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].code, "R-1")

    def test_parse_json_object_with_regulations_key(self):
        content = json_dumps({"regulations": [
            {"code": "R-1", "body": "Body one."}
        ]})
        records = self.parser.parse(content, SourceFormat.JSON)
        self.assertEqual(len(records), 1)

    def test_parse_invalid_json_raises(self):
        with self.assertRaises(ScanError):
            self.parser.parse("{not valid json", SourceFormat.JSON)

    def test_content_hash_stable(self):
        content = json_dumps([{"code": "R-1", "body": "Stable body."}])
        r1 = self.parser.parse(content, SourceFormat.JSON)
        r2 = self.parser.parse(content, SourceFormat.JSON)
        self.assertEqual(r1[0].content_hash, r2[0].content_hash)

    def test_content_hash_changes_on_body_change(self):
        r1 = self.parser.parse(json_dumps([{"code": "R-1", "body": "Body A."}]), SourceFormat.JSON)
        r2 = self.parser.parse(json_dumps([{"code": "R-1", "body": "Body B."}]), SourceFormat.JSON)
        self.assertNotEqual(r1[0].content_hash, r2[0].content_hash)


class TestFeedParserXML(unittest.TestCase):
    def setUp(self):
        self.parser = FeedParser()

    def test_parse_xml(self):
        content = """<?xml version="1.0"?>
<feed>
  <regulation>
    <code>12 CFR 1026</code>
    <title>Truth in Lending</title>
    <body>Disclosure requirements.</body>
  </regulation>
</feed>"""
        records = self.parser.parse(content, SourceFormat.XML)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].code, "12 CFR 1026")

    def test_parse_invalid_xml_raises(self):
        with self.assertRaises(ScanError):
            self.parser.parse("<not-closed>", SourceFormat.XML)


class TestFeedParserCSV(unittest.TestCase):
    def setUp(self):
        self.parser = FeedParser()

    def test_parse_csv(self):
        content = "code,title,body\nR-1,Rule One,Body one.\nR-2,Rule Two,Body two.\n"
        records = self.parser.parse(content, SourceFormat.CSV)
        self.assertEqual(len(records), 2)

    def test_deduplicate_by_code(self):
        content = "code,title,body\nR-1,A,X\nR-1,A,Y\nR-2,B,Z\n"
        records = self.parser.parse(content, SourceFormat.CSV)
        deduped = self.parser.deduplicate(records)
        self.assertEqual(len(deduped), 2)


def json_dumps(obj):
    import json
    return json.dumps(obj)


if __name__ == "__main__":
    unittest.main()
