"""Regulation store — persistent store for regulations."""
from __future__ import annotations

from domain.enums import RegulationStatus
from domain.exceptions import RegulationNotFoundError
from domain.models import Regulation


class RegulationStore:
    """In-memory store for regulations keyed by id and by source code."""

    def __init__(self) -> None:
        self._regulations: dict[str, Regulation] = {}
        self._by_source_code: dict[str, dict[str, str]] = {}

    def add(self, regulation: Regulation) -> None:
        self._regulations[regulation.id] = regulation
        self._index(regulation)

    def get(self, regulation_id: str) -> Regulation:
        reg = self._regulations.get(regulation_id)
        if not reg:
            raise RegulationNotFoundError(regulation_id)
        return reg

    def get_by_source_code(self, source_id: str, code: str) -> Regulation | None:
        code_map = self._by_source_code.get(source_id, {})
        reg_id = code_map.get(code)
        if reg_id and reg_id in self._regulations:
            return self._regulations[reg_id]
        return None

    def get_by_source(self, source_id: str) -> list[Regulation]:
        return [r for r in self._regulations.values() if r.source_id == source_id]

    def get_active(self) -> list[Regulation]:
        return [r for r in self._regulations.values() if r.status == RegulationStatus.ACTIVE]

    def get_all(self) -> list[Regulation]:
        return list(self._regulations.values())

    def count(self) -> int:
        return len(self._regulations)

    def _index(self, regulation: Regulation) -> None:
        if regulation.source_id not in self._by_source_code:
            self._by_source_code[regulation.source_id] = {}
        self._by_source_code[regulation.source_id][regulation.code] = regulation.id
