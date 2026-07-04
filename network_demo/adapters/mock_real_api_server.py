from __future__ import annotations

import argparse
import json
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, unquote, urlparse

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from network_demo.adapters.field_mapping import build_mock_vendor_payload


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATASET_FILES = (
    "kpi_samples.json",
    "alarm_events.json",
    "topology.json",
    "config_snapshots.json",
    "tickets.json",
    "fault_cases.json",
    "business_impact.json",
    "action_policy.json",
)
DATASET_BY_STEM = {Path(filename).stem: filename for filename in DATASET_FILES}


class MockRealApiServer(ThreadingHTTPServer):
    def __init__(self, server_address: tuple[str, int], data_dir: Path) -> None:
        super().__init__(server_address, MockRealApiHandler)
        self.data_dir = data_dir
        self.failure_counts: dict[str, int] = {}
        self.failure_counts_lock = threading.Lock()


class MockRealApiHandler(BaseHTTPRequestHandler):
    server: MockRealApiServer

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path).strip("/")
        query = parse_qs(parsed.query)

        if path in {"", "health"}:
            self._write_json({"status": "ok", "datasets": list(DATASET_FILES)})
            return

        filename = self._filename_for_path(path)
        if not filename:
            self._write_json({"error": "Unknown dataset route.", "path": parsed.path}, HTTPStatus.NOT_FOUND)
            return

        injected = self._maybe_inject_failure(query, filename)
        if injected:
            return

        dataset_path = self.server.data_dir / filename
        if not dataset_path.is_file():
            self._write_json({"error": "Dataset file not found.", "filename": filename}, HTTPStatus.NOT_FOUND)
            return

        header_errors = self._validate_required_headers(query)
        if header_errors:
            self._write_json(
                {"error": "Missing or invalid mock API headers.", "details": header_errors},
                HTTPStatus.UNAUTHORIZED,
            )
            return

        payload = json.loads(dataset_path.read_text(encoding="utf-8"))
        page_payload, pagination = self._paginate_payload(payload, parsed.path, query)
        dataset_name = Path(filename).stem
        if self._query_value(query, "format", "") == "vendor":
            page_payload = build_mock_vendor_payload(dataset_name, page_payload)
        response = {
            "data": page_payload,
            "mock_source": {
                "source_system": "mock_oss_nms",
                "filename": filename,
                "route": parsed.path,
            },
        }
        response.update(pagination)
        self._write_json(response)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _filename_for_path(self, path: str) -> str | None:
        if path.startswith("datasets/"):
            candidate = path.removeprefix("datasets/").strip("/")
            if candidate in DATASET_FILES:
                return candidate
            if candidate.endswith(".json") and Path(candidate).name in DATASET_FILES:
                return Path(candidate).name
        return DATASET_BY_STEM.get(path)

    def _validate_required_headers(self, query: dict[str, list[str]]) -> list[str]:
        if self._query_value(query, "require_headers", "0") not in {"1", "true", "yes"}:
            return []

        expected = {
            "X-API-Key": "mock-api-key",
            "X-NOC-Tenant": "network-demo",
        }
        errors = []
        for header, expected_value in expected.items():
            actual = self.headers.get(header)
            if actual != expected_value:
                errors.append(f"{header}={actual!r}, expected {expected_value!r}")
        return errors

    def _maybe_inject_failure(self, query: dict[str, list[str]], filename: str) -> bool:
        fail_count = int(self._query_value(query, "fail_count", "0"))
        if fail_count <= 0:
            return False
        status_code = int(self._query_value(query, "fail_status", "503"))
        key = self._query_value(query, "failure_key", filename)
        with self.server.failure_counts_lock:
            current = self.server.failure_counts.get(key, 0)
            if current >= fail_count:
                return False
            self.server.failure_counts[key] = current + 1
            attempt = current + 1
        self._write_json(
            {
                "error": "Injected transient mock API failure.",
                "filename": filename,
                "attempt": attempt,
                "fail_count": fail_count,
            },
            HTTPStatus(status_code),
        )
        return True

    def _paginate_payload(
        self,
        payload: dict[str, Any],
        route: str,
        query: dict[str, list[str]],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        page_size = int(self._query_value(query, "page_size", "0"))
        if page_size <= 0:
            return payload, {}

        page = max(1, int(self._query_value(query, "page", "1")))
        start = (page - 1) * page_size
        end = start + page_size
        paged: dict[str, Any] = {}
        has_more = False

        for key, value in payload.items():
            if isinstance(value, list):
                paged[key] = value[start:end]
                has_more = has_more or end < len(value)
            elif page == 1:
                paged[key] = value

        pagination: dict[str, Any] = {
            "pagination": {
                "page": page,
                "page_size": page_size,
                "has_more": has_more,
            }
        }
        if has_more:
            next_query = {key: values[-1] for key, values in query.items() if values}
            next_query["page"] = str(page + 1)
            next_route = f"{route}?{urlencode(next_query)}"
            pagination["next_page"] = next_route
            pagination["pagination"]["next_page"] = next_route
        return paged, pagination

    def _query_value(self, query: dict[str, list[str]], key: str, default: str) -> str:
        values = query.get(key)
        return values[-1] if values else default

    def _write_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def create_server(host: str = "127.0.0.1", port: int = 0, data_dir: Path | None = None) -> MockRealApiServer:
    return MockRealApiServer((host, port), data_dir or DATA_DIR)


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve network_demo data through a local mock real_api endpoint.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()

    server = create_server(args.host, args.port, args.data_dir)
    host, port = server.server_address
    print(f"mock_real_api_server listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
