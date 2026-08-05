"""Feed parser — parse regulatory feed documents using stdlib only."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from domain.enums import SourceFormat
from domain.exceptions import ScanError


@dataclass
class FeedRegulation:
    code: str
    title: str
    jurisdiction: str
    body: str
    effective_date: str = ""
    content_hash: str = ""


class FeedParser:
    """Parse regulatory feed content into FeedRegulation records.

    ADR-001: Every parsed regulation carries a content hash derived from its
    canonical body, so the change detector can compare versions precisely.
    """

    def parse(self, raw: bytes | str, source_format: SourceFormat) -> list[FeedRegulation]:
        if isinstance(raw, bytes):
            text = raw.decode("utf-8", errors="replace")
        else:
            text = raw

        if source_format == SourceFormat.JSON:
            return self._parse_json(text)
        elif source_format == SourceFormat.XML:
            return self._parse_xml(text)
        elif source_format == SourceFormat.CSV:
            return self._parse_csv(text)
        else:
            raise ScanError("feed", f"Unsupported source format: {source_format.value}")

    def _parse_json(self, text: str) -> list[FeedRegulation]:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ScanError("feed", f"Invalid JSON: {e}") from e

        records = data if isinstance(data, list) else data.get("regulations", [])
        results = []
        for rec in records:
            if not isinstance(rec, dict):
                continue
            body = rec.get("body") or rec.get("text") or rec.get("description") or ""
            if not isinstance(body, str):
                body = json.dumps(body)
            code = rec.get("code") or rec.get("identifier") or ""
            title = rec.get("title") or rec.get("name") or ""
            if not isinstance(title, str):
                title = str(title)
            jurisdiction = rec.get("jurisdiction", "US")
            effective = rec.get("effective_date", "")
            results.append(self._build(code, title, jurisdiction, body, effective))
        return results

    def _parse_xml(self, text: str) -> list[FeedRegulation]:
        try:
            root = ET.fromstring(text)
        except ET.ParseError as e:
            raise ScanError("feed", f"Invalid XML: {e}") from e

        results = []
        for node in root.iter():
            if self._is_regulation_node(node):
                code = (node.findtext(".//code") or node.findtext(".//identifier") or "")
                title = (node.findtext(".//title") or node.findtext(".//name") or "")
                body = (node.findtext(".//body") or node.findtext(".//text") or "")
                jurisdiction = node.findtext(".//jurisdiction") or "US"
                effective = node.findtext(".//effective_date") or ""
                results.append(self._build(code, title, jurisdiction, body, effective))
        return results

    def _parse_csv(self, text: str) -> list[FeedRegulation]:
        results = []
        try:
            reader = csv.DictReader(io.StringIO(text))
            for row in reader:
                code = row.get("code") or row.get("identifier") or ""
                title = row.get("title") or row.get("name") or ""
                body = row.get("body") or row.get("text") or ""
                jurisdiction = row.get("jurisdiction", "US")
                effective = row.get("effective_date", "")
                results.append(self._build(code, title, jurisdiction, body, effective))
        except csv.Error as e:
            raise ScanError("feed", f"Invalid CSV: {e}") from e
        return results

    def _is_regulation_node(self, node: ET.Element) -> bool:
        tag = node.tag.rsplit("}", 1)[-1].lower()
        if tag in {"regulation", "rule", "item"}:
            return True
        if tag == "entry" and node.find(".//code") is not None:
            return True
        return False

    def _build(
        self,
        code: str,
        title: str,
        jurisdiction: str,
        body: str,
        effective_date: str,
    ) -> FeedRegulation:
        canonical = self._canonicalize(body)
        content_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return FeedRegulation(
            code=code,
            title=title,
            jurisdiction=jurisdiction,
            body=body,
            effective_date=effective_date,
            content_hash=content_hash,
        )

    def _canonicalize(self, body: str) -> str:
        normalized = re.sub(r"\s+", " ", body.strip())
        return normalized.lower()

    def deduplicate(self, records: list[FeedRegulation]) -> list[FeedRegulation]:
        seen: dict[str, FeedRegulation] = {}
        for rec in records:
            if rec.code and rec.code not in seen:
                seen[rec.code] = rec
        return list(seen.values())
