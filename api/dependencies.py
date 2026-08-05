"""API dependencies — shared state and service instances."""
from __future__ import annotations

from audit.trail import AuditTrail
from findings.finding_reporter import FindingReporter
from policies.clause_mapper import ClauseMapper
from policies.policy_store import PolicyStore
from policies.update_manager import UpdateManager
from regulations.change_detector import ChangeDetector
from regulations.regulation_store import RegulationStore
from scanner.feed_parser import FeedParser
from scanner.scan_engine import ScanEngine
from scanner.source_registry import SourceRegistry
from workflows.rule_changer import RuleChanger
from workflows.rule_store import RuleStore


class AppState:
    """Application state container for API dependencies."""

    def __init__(self) -> None:
        self.source_registry = SourceRegistry()
        self.feed_parser = FeedParser()
        self.regulation_store = RegulationStore()
        self.audit_trail = AuditTrail()
        self.change_detector = ChangeDetector(
            regulation_store=self.regulation_store,
            source_registry=self.source_registry,
            audit_trail=self.audit_trail,
        )
        self.scan_engine = ScanEngine(
            source_registry=self.source_registry,
            regulation_store=self.regulation_store,
            change_detector=self.change_detector,
            feed_parser=self.feed_parser,
            audit_trail=self.audit_trail,
        )
        self.policy_store = PolicyStore()
        self.clause_mapper = ClauseMapper()
        self.update_manager = UpdateManager(
            policy_store=self.policy_store,
            audit_trail=self.audit_trail,
        )
        self.rule_store = RuleStore()
        self.rule_changer = RuleChanger(
            rule_store=self.rule_store,
            audit_trail=self.audit_trail,
        )
        self.finding_reporter = FindingReporter()


_app_state: AppState | None = None


def get_app_state() -> AppState:
    global _app_state
    if _app_state is None:
        _app_state = AppState()
    return _app_state


def reset_app_state() -> AppState:
    global _app_state
    _app_state = AppState()
    return _app_state
