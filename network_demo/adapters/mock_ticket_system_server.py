from __future__ import annotations

import argparse
import json
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


ENDPOINT_RESOURCES = {
    "/work-orders": ("work_orders", "WO"),
    "/approval-requests": ("approval_requests", "APR"),
    "/manual-dispatches": ("manual_dispatches", "DISP"),
    "/automation-dry-run": ("automation_dry_run", "DRY"),
    "/customer-updates": ("customer_update", "CUS"),
    "/verification-plans": ("verification_plan", "VER"),
    "/audit-packets": ("audit_packet", "AUD"),
}


class MockTicketSystemServer(ThreadingHTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        required_headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(server_address, MockTicketSystemHandler)
        self.required_headers = required_headers or {}
        self.received_payloads: list[dict[str, Any]] = []
        self.received_counts: dict[str, int] = {resource: 0 for resource, _prefix in ENDPOINT_RESOURCES.values()}
        self._lock = threading.Lock()


class MockTicketSystemHandler(BaseHTTPRequestHandler):
    server: MockTicketSystemServer

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path in {"", "/", "/health"}:
            self._write_json(
                {
                    "status": "ok",
                    "endpoints": sorted(ENDPOINT_RESOURCES),
                    "received_counts": dict(self.server.received_counts),
                }
            )
            return
        if path == "/received":
            self._write_json(
                {
                    "status": "ok",
                    "received_counts": dict(self.server.received_counts),
                    "received_payloads": self.server.received_payloads,
                }
            )
            return
        self._write_json({"error": "Unknown route.", "path": path}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        resource_info = ENDPOINT_RESOURCES.get(path)
        if not resource_info:
            self._write_json({"error": "Unknown handoff route.", "path": path}, HTTPStatus.NOT_FOUND)
            return

        header_errors = self._validate_required_headers()
        if header_errors:
            self._write_json(
                {"error": "Missing or invalid mock handoff headers.", "details": header_errors},
                HTTPStatus.UNAUTHORIZED,
            )
            return

        try:
            payload = self._read_json_body()
        except Exception as exc:
            self._write_json({"error": "Invalid JSON body.", "details": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        resource, prefix = resource_info
        items = payload.get("items") if isinstance(payload, dict) else None
        received_count = len(items) if isinstance(items, list) else 1
        if received_count < 1:
            received_count = 0

        with self.server._lock:
            start_index = self.server.received_counts.get(resource, 0) + 1
            self.server.received_counts[resource] = self.server.received_counts.get(resource, 0) + received_count
            submission_ids = [f"MOCK-{prefix}-{index:04d}" for index in range(start_index, start_index + received_count)]
            self.server.received_payloads.append(
                {
                    "path": path,
                    "resource": resource,
                    "received_count": received_count,
                    "submission_ids": submission_ids,
                    "payload": payload,
                }
            )

        self._write_json(
            {
                "status": "accepted",
                "resource": resource,
                "endpoint": path,
                "received_count": received_count,
                "submission_ids": submission_ids,
            }
        )

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _validate_required_headers(self) -> list[str]:
        errors = []
        for header, expected_value in self.server.required_headers.items():
            actual = self.headers.get(header)
            if actual != expected_value:
                errors.append(f"{header}={actual!r}, expected {expected_value!r}")
        return errors

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length)
        payload = json.loads(body.decode("utf-8") if body else "{}")
        if not isinstance(payload, dict):
            raise ValueError("JSON body must be an object.")
        return payload

    def _write_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def create_server(
    host: str = "127.0.0.1",
    port: int = 0,
    required_headers: dict[str, str] | None = None,
) -> MockTicketSystemServer:
    return MockTicketSystemServer((host, port), required_headers=required_headers)


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve a local mock NOC ticket and approval handoff endpoint.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--require-api-key", action="store_true")
    args = parser.parse_args()

    required_headers = {"X-NOC-Handoff-Key": "mock-handoff-key", "X-NOC-Tenant": "network-demo"} if args.require_api_key else {}
    server = create_server(args.host, args.port, required_headers=required_headers)
    host, port = server.server_address
    print(f"mock_ticket_system_server listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
