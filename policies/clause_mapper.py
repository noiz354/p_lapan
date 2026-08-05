"""Clause mapper — map policy clauses to regulations.

The mapper uses keyword matching to find which regulations are relevant to
each policy clause. It is deterministic and offline; no LLM in the loop.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from domain.models import PolicyClause, Regulation


@dataclass
class MappingResult:
    clause_id: str
    mapped_regulation_id: str
    matched_keywords: list[str]
    confidence: float


KEYWORD_MAP: dict[str, tuple[str, ...]] = {
    "aml": ("money laundering", "aml", "anti-money", "bank secrecy", "sanction"),
    "kyc": ("know your customer", "kyc", "customer due diligence", "identity verification"),
    "data_protection": ("data protection", "privacy", "gdpr", "personal data", "pii"),
    "hipaa": ("hipaa", "health information", "protected health", "phi"),
    "bribery": ("bribery", "foreign corrupt", "anti-corruption", "fcpa"),
    "consumer_protection": ("consumer protection", "truth in lending", "fair lending", "usury"),
    "capital": ("capital adequacy", "basel", "liquidity coverage", "capital ratio"),
    "disclosure": ("disclosure", "financial statement", "reporting requirement", "public disclosure"),
    "audit": ("independent audit", "audit requirement", "internal audit", "external audit"),
    "securities": ("securities", "insider trading", "market manipulation", "registration"),
}


class ClauseMapper:
    """Map policy clauses to the regulations they must comply with."""

    def map_clause(self, clause: PolicyClause, regulations: list[Regulation]) -> MappingResult | None:
        best_regulation: Regulation | None = None
        best_keywords: list[str] = []
        best_score = 0.0

        text_lower = clause.text.lower()
        for category, keywords in KEYWORD_MAP.items():
            matched = [kw for kw in keywords if kw in text_lower]
            if not matched:
                continue
            for reg in regulations:
                reg_text = f"{reg.title} {reg.body}".lower()
                category_hits = sum(1 for kw in matched if kw in reg_text)
                score = len(matched) + category_hits
                if score > best_score:
                    best_score = score
                    best_regulation = reg
                    best_keywords = matched

        if best_regulation is None or best_score == 0:
            return None

        return MappingResult(
            clause_id=clause.id,
            mapped_regulation_id=best_regulation.id,
            matched_keywords=best_keywords,
            confidence=min(0.4 + 0.15 * best_score, 0.98),
        )

    def map_all(self, clauses: list[PolicyClause], regulations: list[Regulation]) -> list[MappingResult]:
        results = []
        for clause in clauses:
            result = self.map_clause(clause, regulations)
            if result:
                results.append(result)
        return results
