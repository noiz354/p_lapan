"""Policy store — persistent store for policy documents."""
from __future__ import annotations

import hashlib

from domain.enums import PolicyStatus
from domain.exceptions import PolicyNotFoundError
from domain.models import PolicyClause, PolicyDocument


class PolicyStore:
    """In-memory store for policy documents and their clauses."""

    def __init__(self) -> None:
        self._policies: dict[str, PolicyDocument] = {}
        self._clauses: dict[str, list[PolicyClause]] = {}

    def create(
        self,
        workspace_id: str,
        title: str,
        sections: list[str],
    ) -> PolicyDocument:
        policy = PolicyDocument(
            workspace_id=workspace_id,
            title=title,
            status=PolicyStatus.ACTIVE,
            content_hash=self._hash_document(sections),
        )
        self._policies[policy.id] = policy
        clauses = []
        for i, text in enumerate(sections, start=1):
            clause = PolicyClause(
                policy_id=policy.id,
                section_number=str(i),
                text=text,
                content_hash=hashlib.sha256(text.strip().encode("utf-8")).hexdigest(),
            )
            clauses.append(clause)
        self._clauses[policy.id] = clauses
        return policy

    def get(self, policy_id: str) -> PolicyDocument:
        policy = self._policies.get(policy_id)
        if not policy:
            raise PolicyNotFoundError(policy_id)
        return policy

    def get_clauses(self, policy_id: str) -> list[PolicyClause]:
        return list(self._clauses.get(policy_id, []))

    def get_clause(self, policy_id: str, clause_id: str) -> PolicyClause | None:
        for clause in self._clauses.get(policy_id, []):
            if clause.id == clause_id:
                return clause
        return None

    def get_all(self) -> list[PolicyDocument]:
        return list(self._policies.values())

    def get_by_workspace(self, workspace_id: str) -> list[PolicyDocument]:
        return [p for p in self._policies.values() if p.workspace_id == workspace_id]

    def set_policy_status(self, policy_id: str, status: PolicyStatus) -> PolicyDocument:
        policy = self.get(policy_id)
        policy.status = status
        return policy

    def _hash_document(self, sections: list[str]) -> str:
        canonical = "\n".join(s.strip() for s in sections)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
