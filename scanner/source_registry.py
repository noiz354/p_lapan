"""Regulatory source registry — trusted sources only."""
from __future__ import annotations

import re
from dataclasses import dataclass

from domain.enums import SourceFormat, SourceStatus
from domain.exceptions import SourceNotFoundError, UnverifiedSourceError
from domain.models import RegulatorySource


@dataclass
class TrustedSourceSpec:
    name: str
    jurisdiction: str
    agency: str
    format: SourceFormat
    host_allowlist: tuple[str, ...]
    trust_level: int = 1


TRUSTED_SOURCES: dict[str, TrustedSourceSpec] = {
    "federal-register-us": TrustedSourceSpec(
        name="US Federal Register",
        jurisdiction="US",
        agency="Office of the Federal Register",
        format=SourceFormat.JSON,
        host_allowlist=("federalregister.gov", "www.federalregister.gov"),
        trust_level=3,
    ),
    "cfr-us": TrustedSourceSpec(
        name="US Code of Federal Regulations",
        jurisdiction="US",
        agency="National Archives",
        format=SourceFormat.XML,
        host_allowlist=("ecfr.gov", "www.ecfr.gov"),
        trust_level=3,
    ),
    "fdic-us": TrustedSourceSpec(
        name="FDIC Regulatory Actions",
        jurisdiction="US",
        agency="Federal Deposit Insurance Corporation",
        format=SourceFormat.JSON,
        host_allowlist=("fdic.gov", "www.fdic.gov"),
        trust_level=3,
    ),
    "occ-us": TrustedSourceSpec(
        name="OCC Bulletins",
        jurisdiction="US",
        agency="Office of the Comptroller of the Currency",
        format=SourceFormat.JSON,
        host_allowlist=("occ.gov", "www.occ.gov"),
        trust_level=3,
    ),
    "ba-banking-eu": TrustedSourceSpec(
        name="EU Banking Authority",
        jurisdiction="EU",
        agency="European Banking Authority",
        format=SourceFormat.JSON,
        host_allowlist=("eba.europa.eu", "www.eba.europa.eu"),
        trust_level=3,
    ),
    "hipaa-us": TrustedSourceSpec(
        name="HHS HIPAA Updates",
        jurisdiction="US",
        agency="Department of Health and Human Services",
        format=SourceFormat.XML,
        host_allowlist=("hhs.gov", "www.hhs.gov"),
        trust_level=3,
    ),
    "fda-us": TrustedSourceSpec(
        name="FDA Regulatory Updates",
        jurisdiction="US",
        agency="Food and Drug Administration",
        format=SourceFormat.JSON,
        host_allowlist=("fda.gov", "www.fda.gov"),
        trust_level=3,
    ),
}


class SourceRegistry:
    """Registry of trusted regulatory sources.

    ADR-001: The system only ingests regulations from sources that are
    registered in this trusted registry. Any source not in the registry is
    rejected as unverified — this is how fabricated regulations are prevented.
    """

    def __init__(self) -> None:
        self._sources: dict[str, RegulatorySource] = {}
        self._specs: dict[str, TrustedSourceSpec] = dict(TRUSTED_SOURCES)

    def register(self, source_key: str) -> RegulatorySource:
        spec = self._specs.get(source_key)
        if not spec:
            raise UnverifiedSourceError(
                source_key,
                f"Source key '{source_key}' is not in the trusted registry",
            )
        source = RegulatorySource(
            name=spec.name,
            jurisdiction=spec.jurisdiction,
            agency=spec.agency,
            format=spec.format,
            feed_url=f"https://{spec.host_allowlist[0]}/feed",
            trust_level=spec.trust_level,
        )
        self._sources[source.id] = source
        return source

    def get(self, source_id: str) -> RegulatorySource:
        source = self._sources.get(source_id)
        if not source:
            raise SourceNotFoundError(source_id)
        return source

    def get_all(self) -> list[RegulatorySource]:
        return list(self._sources.values())

    def get_active(self) -> list[RegulatorySource]:
        return [s for s in self._sources.values() if s.status == SourceStatus.ACTIVE]

    def suspend(self, source_id: str) -> RegulatorySource:
        source = self.get(source_id)
        source.status = SourceStatus.SUSPENDED
        return source

    def activate(self, source_id: str) -> RegulatorySource:
        source = self.get(source_id)
        source.status = SourceStatus.ACTIVE
        return source

    def mark_failed(self, source_id: str) -> RegulatorySource:
        source = self.get(source_id)
        source.status = SourceStatus.FAILED
        return source

    def available_source_keys(self) -> list[str]:
        return sorted(self._specs.keys())

    def is_trusted_key(self, source_key: str) -> bool:
        return source_key in self._specs

    def is_trusted_key_for_source(self, source_id: str) -> bool:
        return source_id in self._sources

    def _extract_host(self, url: str) -> str:
        match = re.match(r"^https?://([^/]+)", url)
        return match.group(1) if match else ""
