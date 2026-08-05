"""API routes — HTTP endpoints for Compliance Agent (stdlib only)."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import urlparse

from api.dependencies import AppState, get_app_state
from api.schemas import (
    AuditEventResponse,
    FindingResponse,
    PolicyDocumentResponse,
    PolicyUpdateResponse,
    RegulationChangeResponse,
    RegulationResponse,
    RuleChangeResponse,
    ScanResponse,
    serialize,
)
from domain.enums import AuditAction


class ComplianceAgentHandler(BaseHTTPRequestHandler):
    """HTTP request handler for Compliance Agent API."""

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        state = get_app_state()

        if path == "/v1/health":
            self._send_json({"status": "ok"})
        elif path == "/v1/sources":
            sources = state.source_registry.get_all()
            self._send_json([self._source_dict(s) for s in sources])
        elif path.startswith("/v1/regulations"):
            self._handle_get_regulations(state, path)
        elif path.startswith("/v1/policies"):
            self._handle_get_policies(state, path)
        elif path.startswith("/v1/updates"):
            self._handle_get_updates(state, path)
        elif path == "/v1/findings":
            findings = state.finding_reporter.get_all()
            self._send_json([FindingResponse.from_model(f) for f in findings])
        elif path == "/v1/audit":
            events = state.audit_trail.get_all_events()
            self._send_json([AuditEventResponse.from_model(e) for e in events])
        elif path == "/v1/scans":
            scans = state.scan_engine.get_all_scans()
            self._send_json([ScanResponse.from_model(s) for s in scans])
        else:
            self._send_error(404, "Not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        state = get_app_state()
        body = self._read_body()

        if path == "/v1/sources":
            self._handle_register_source(state, body)
        elif path.startswith("/v1/sources/") and path.endswith("/scan"):
            source_id = path.split("/")[3]
            self._handle_scan(state, source_id, body)
        elif path == "/v1/policies":
            self._handle_create_policy(state, body)
        elif path.startswith("/v1/updates/") and path.endswith("/approve"):
            update_id = path.split("/")[3]
            self._handle_approve_update(state, update_id, body)
        elif path.startswith("/v1/updates/") and path.endswith("/rollback"):
            update_id = path.split("/")[3]
            self._handle_rollback_update(state, update_id, body)
        else:
            self._send_error(404, "Not found")

    def _handle_get_regulations(self, state: AppState, path: str) -> None:
        if path == "/v1/regulations":
            regs = state.regulation_store.get_all()
            self._send_json([RegulationResponse.from_model(r) for r in regs])
        elif path.endswith("/changes"):
            parts = path.split("/")
            reg_id = parts[3]
            changes = state.change_detector.get_changes_for_regulation(reg_id)
            self._send_json([RegulationChangeResponse.from_model(c) for c in changes])
        else:
            parts = path.split("/")
            reg_id = parts[3]
            reg = state.regulation_store.get(reg_id)
            self._send_json(RegulationResponse.from_model(reg))

    def _handle_get_policies(self, state: AppState, path: str) -> None:
        if path == "/v1/policies":
            policies = state.policy_store.get_all()
            self._send_json([PolicyDocumentResponse.from_model(p) for p in policies])
        elif path.endswith("/updates"):
            parts = path.split("/")
            policy_id = parts[3]
            updates = state.update_manager.get_for_policy(policy_id)
            self._send_json([PolicyUpdateResponse.from_model(u) for u in updates])
        else:
            parts = path.split("/")
            policy_id = parts[3]
            policy = state.policy_store.get(policy_id)
            self._send_json(PolicyDocumentResponse.from_model(policy))

    def _handle_get_updates(self, state: AppState, path: str) -> None:
        if path == "/v1/updates":
            updates = state.update_manager.get_all()
            self._send_json([PolicyUpdateResponse.from_model(u) for u in updates])

    def _handle_register_source(self, state: AppState, body: dict[str, Any]) -> None:
        source_key = body.get("source_key", "")
        source = state.source_registry.register(source_key)
        state.audit_trail.log(
            workspace_id=body.get("workspace_id", "default"),
            action=AuditAction.SOURCE_REGISTER,
            details={"source_id": source.id, "source_key": source_key},
            user_id=body.get("user_id", "anonymous"),
        )
        self._send_json(self._source_dict(source), 201)

    def _handle_scan(self, state: AppState, source_id: str, body: dict[str, Any]) -> None:
        feed_content = body.get("feed_content", "")
        scan = state.scan_engine.scan(
            source_id=source_id,
            feed_content=feed_content,
            workspace_id=body.get("workspace_id", "default"),
            user_id=body.get("user_id", "anonymous"),
        )
        self._send_json(ScanResponse.from_model(scan))

    def _handle_create_policy(self, state: AppState, body: dict[str, Any]) -> None:
        policy = state.policy_store.create(
            workspace_id=body.get("workspace_id", "default"),
            title=body.get("title", "Untitled Policy"),
            sections=body.get("sections", []),
        )
        state.audit_trail.log(
            workspace_id=policy.workspace_id,
            action=AuditAction.POLICY_CREATED,
            details={"policy_id": policy.id, "title": policy.title},
            user_id=body.get("user_id", "anonymous"),
        )
        self._send_json(PolicyDocumentResponse.from_model(policy), 201)

    def _handle_approve_update(self, state: AppState, update_id: str, body: dict[str, Any]) -> None:
        update = state.update_manager.approve(
            update_id=update_id,
            approver=body.get("approver", "anonymous"),
            workspace_id=body.get("workspace_id", "default"),
        )
        self._send_json(PolicyUpdateResponse.from_model(update))

    def _handle_rollback_update(self, state: AppState, update_id: str, body: dict[str, Any]) -> None:
        update = state.update_manager.rollback(
            update_id=update_id,
            actor=body.get("actor", "anonymous"),
            workspace_id=body.get("workspace_id", "default"),
        )
        self._send_json(PolicyUpdateResponse.from_model(update))

    def _source_dict(self, source: Any) -> dict[str, Any]:
        return {
            "id": source.id,
            "name": source.name,
            "jurisdiction": source.jurisdiction,
            "agency": source.agency,
            "format": source.format.value,
            "status": source.status.value,
            "trust_level": source.trust_level,
            "last_scan_at": source.last_scan_at.isoformat() if source.last_scan_at else None,
        }

    def _send_json(self, data: Any, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if isinstance(data, str):
            self.wfile.write(data.encode())
        else:
            self.wfile.write(serialize(data).encode())

    def _send_error(self, status: int, message: str) -> None:
        self._send_json({"error": message}, status)

    def _read_body(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        body = self.rfile.read(content_length)
        return json.loads(body.decode())

    def log_message(self, format: str, *args: Any) -> None:
        pass


def create_server(host: str = "0.0.0.0", port: int = 8000) -> HTTPServer:
    return HTTPServer((host, port), ComplianceAgentHandler)


if __name__ == "__main__":
    server = create_server()
    print("Compliance Agent API running on http://0.0.0.0:8000")
    server.serve_forever()
