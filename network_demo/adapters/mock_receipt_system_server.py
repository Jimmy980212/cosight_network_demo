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

DEFAULT_RECEIPT_PATH = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"


class MockReceiptSystemServer(ThreadingHTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        receipt_path: Path = DEFAULT_RECEIPT_PATH,
        required_headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(server_address, MockReceiptSystemHandler)
        self.receipt_path = receipt_path
        self.required_headers = required_headers or {}
        self.received_requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def load_receipts(self) -> Any:
        return json.loads(self.receipt_path.read_text(encoding="utf-8"))


class MockReceiptSystemHandler(BaseHTTPRequestHandler):
    server: MockReceiptSystemServer

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path in {"", "/", "/health"}:
            self._write_json(
                {
                    "status": "ok",
                    "receipt_path": str(self.server.receipt_path),
                    "received_request_count": len(self.server.received_requests),
                }
            )
            return

        prefix = "/incident-receipts/"
        if not path.startswith(prefix):
            self._write_json({"error": "Unknown receipt route.", "path": path}, HTTPStatus.NOT_FOUND)
            return

        header_errors = self._validate_required_headers()
        if header_errors:
            self._write_json(
                {"error": "Missing or invalid mock receipt headers.", "details": header_errors},
                HTTPStatus.UNAUTHORIZED,
            )
            return

        incident_id = path[len(prefix) :].strip("/")
        payload = _select_incident_payload(self.server.load_receipts(), incident_id)
        with self.server._lock:
            self.server.received_requests.append(
                {
                    "path": path,
                    "incident_id": incident_id,
                    "matched": payload is not None,
                }
            )

        if payload is None:
            self._write_json(
                {"error": "No receipt payload matched incident.", "incident_id": incident_id},
                HTTPStatus.NOT_FOUND,
            )
            return
        self._write_json(payload)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _validate_required_headers(self) -> list[str]:
        errors = []
        for header, expected_value in self.server.required_headers.items():
            actual = self.headers.get(header)
            if actual != expected_value:
                errors.append(f"{header}={actual!r}, expected {expected_value!r}")
        return errors

    def _write_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _select_incident_payload(payload: Any, incident_id: str) -> dict[str, Any] | None:
    if isinstance(payload, dict) and payload.get("incident_id") == incident_id:
        return payload
    receipts = payload.get("receipts", []) if isinstance(payload, dict) else payload
    if not isinstance(receipts, list):
        return None
    for item in receipts:
        if isinstance(item, dict) and item.get("incident_id") == incident_id:
            return item
    return None


def create_server(
    host: str = "127.0.0.1",
    port: int = 0,
    receipt_path: Path = DEFAULT_RECEIPT_PATH,
    required_headers: dict[str, str] | None = None,
) -> MockReceiptSystemServer:
    return MockReceiptSystemServer((host, port), receipt_path=receipt_path, required_headers=required_headers)


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve a local mock NOC receipt endpoint.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8020)
    parser.add_argument("--receipt-path", type=Path, default=DEFAULT_RECEIPT_PATH)
    parser.add_argument("--require-api-key", action="store_true")
    args = parser.parse_args()

    required_headers = {"X-NOC-Receipt-Key": "mock-receipt-key", "X-NOC-Tenant": "network-demo"} if args.require_api_key else {}
    server = create_server(args.host, args.port, receipt_path=args.receipt_path, required_headers=required_headers)
    host, port = server.server_address
    print(f"mock_receipt_system_server listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
