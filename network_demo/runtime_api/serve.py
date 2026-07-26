from __future__ import annotations

import argparse
import json
import sys
import tempfile
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

if __package__ in (None, ""):
    repo = Path(__file__).resolve().parents[2]
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from network_demo.runtime_api.manager import RuntimeManager
else:
    from .manager import RuntimeManager


REPO_ROOT = Path(__file__).resolve().parents[2]


def create_http_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    repo_root: Path | str = REPO_ROOT,
    promote_to_docs: bool = False,
) -> ThreadingHTTPServer:
    manager = RuntimeManager(Path(repo_root), promote_to_docs=promote_to_docs, python_executable=sys.executable)

    class RuntimeHandler(BaseHTTPRequestHandler):
        server_version = "NetSightRuntimeAPI/1.0"

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self._cors()
            self.end_headers()

        def do_GET(self) -> None:
            try:
                parsed = urlparse(self.path)
                parts = [item for item in parsed.path.split("/") if item]
                if parsed.path == "/health":
                    self._json(manager.health())
                    return
                if parsed.path == "/packages":
                    self._json({"packages": manager.list_packages()})
                    return
                if len(parts) == 2 and parts[0] == "runs":
                    self._json(manager.get_run(parts[1]).to_json())
                    return
                if len(parts) == 3 and parts[0] == "runs" and parts[2] == "events":
                    run = manager.get_run(parts[1])
                    self._json({"run_id": run.run_id, "events": run.events})
                    return
                if len(parts) == 3 and parts[0] == "runs" and parts[2] == "artifacts":
                    run = manager.get_run(parts[1])
                    self._json({"run_id": run.run_id, "artifacts": run.artifacts})
                    return
                if len(parts) == 2 and parts[0] == "artifacts":
                    self._json(manager.artifact_payload(parts[1]))
                    return
                self._error(HTTPStatus.NOT_FOUND, "not_found", f"Unknown endpoint: {parsed.path}")
            except KeyError as exc:
                self._error(HTTPStatus.NOT_FOUND, "not_found", str(exc))
            except Exception as exc:
                self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "internal_error", str(exc))

        def do_POST(self) -> None:
            try:
                parsed = urlparse(self.path)
                if parsed.path == "/packages/validate":
                    payload = self._read_json()
                    package_path = payload.get("package_path")
                    if not package_path:
                        self._error(HTTPStatus.BAD_REQUEST, "missing_package_path", "package_path is required")
                        return
                    self._json(manager.validate_path(Path(package_path)))
                    return
                if parsed.path == "/packages/upload":
                    length = int(self.headers.get("Content-Length", "0") or "0")
                    data = self.rfile.read(length)
                    filename = self.headers.get("X-Package-Filename") or self.headers.get("X-File-Name") or "package.zip"
                    record = manager.upload_zip_bytes(data, filename=filename)
                    self._json({"package": record.to_json(), "validation": record.validation})
                    return
                if parsed.path == "/packages/demo-full":
                    record, zip_path = manager.register_full_demo_package()
                    self._json(
                        {
                            "package": record.to_json(),
                            "validation": record.validation,
                            "zip_path": str(zip_path),
                            "production_applicable": False,
                        }
                    )
                    return
                if parsed.path == "/runs":
                    payload = self._read_json()
                    run = manager.start_run(payload)
                    self._json(run.to_json())
                    return
                self._error(HTTPStatus.NOT_FOUND, "not_found", f"Unknown endpoint: {parsed.path}")
            except KeyError as exc:
                self._error(HTTPStatus.NOT_FOUND, "not_found", str(exc))
            except json.JSONDecodeError as exc:
                self._error(HTTPStatus.BAD_REQUEST, "bad_json", str(exc))
            except Exception as exc:
                self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "internal_error", str(exc))

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            data = self.rfile.read(length)
            if not data:
                return {}
            payload = json.loads(data.decode("utf-8"))
            if not isinstance(payload, dict):
                raise json.JSONDecodeError("JSON body must be an object", data.decode("utf-8"), 0)
            return payload

        def _cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header(
                "Access-Control-Allow-Headers",
                "Content-Type, X-Package-Filename, X-File-Name",
            )

        def _json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _error(self, status: HTTPStatus, code: str, message: str) -> None:
            self._json({"status": "error", "error": code, "message": message}, status)

    server = ThreadingHTTPServer((host, port), RuntimeHandler)
    server.manager = manager  # type: ignore[attr-defined]
    return server


def _write_smoke_package(root: Path) -> None:
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    scenario = {
        "scenario_id": "CASE-RUNTIME-SMOKE-001",
        "name": "Runtime API smoke",
        "affected_object": "CELL-SMOKE-001",
        "city": "Smoke City",
        "district": "Smoke District",
        "site_id": "SITE-SMOKE",
        "ne_id": "NE-SMOKE",
        "service": "5G",
        "incident_time": "2026-07-04T10:00:00+08:00",
        "start_time": "2026-07-04T09:30:00+08:00",
        "end_time": "2026-07-04T10:30:00+08:00",
        "diagnosis_pattern": "runtime_api_smoke",
        "expected_root_cause": "runtime smoke package accepted",
        "expected_root_cause_keywords": ["runtime", "smoke"],
    }
    payloads = {
        "manifest.json": {
            "schema_version": "netsight.data_package.v1",
            "package_id": "pkg-runtime-smoke",
            "name": "Runtime API smoke package",
            "created_at": "2026-07-04T10:00:00+08:00",
            "data_boundary": "synthetic_or_sanitized_replay",
            "production_applicable": False,
        },
        "scenario_catalog.json": {"scenarios": [scenario]},
        "data/kpi_samples.json": {
            "records": [
                {
                    "timestamp": "2026-07-04T09:45:00+08:00",
                    "city": "Smoke City",
                    "district": "Smoke District",
                    "site_id": "SITE-SMOKE",
                    "cell_id": "CELL-SMOKE-001",
                    "dl_throughput_mbps": 8.2,
                    "prb_utilization_pct": 91.5,
                    "backhaul_latency_ms": 65,
                    "packet_loss_pct": 2.3,
                }
            ]
        },
        "data/alarm_events.json": {
            "records": [
                {
                    "alarm_id": "ALM-SMOKE-001",
                    "timestamp": "2026-07-04T09:48:00+08:00",
                    "severity": "major",
                    "domain": "transport",
                    "ne_id": "NE-SMOKE",
                    "site_id": "SITE-SMOKE",
                    "alarm_name": "Runtime smoke alarm",
                    "probable_cause": "transport congestion",
                    "status": "active",
                }
            ]
        },
        "data/topology.json": {"service_chains": [{"cell_id": "CELL-SMOKE-001", "service": "5G", "service_vlan": "VLAN-100", "path": ["gNodeB", "transport", "UPF"]}]},
        "data/config_snapshots.json": {
            "snapshots": [{"snapshot_id": "CFG-SMOKE-001", "timestamp": "2026-07-04T09:40:00+08:00", "ne_id": "NE-SMOKE", "cell_id": "CELL-SMOKE-001", "parameters": {"qos_profile": "gold"}}],
            "change_records": [{"change_id": "CHG-SMOKE-001", "timestamp": "2026-07-04T09:35:00+08:00", "domain": "transport", "ne_id": "NE-SMOKE", "title": "QoS policy update", "description": "Runtime smoke config change", "risk_level": "low", "status": "completed", "expected_impact": "none"}],
        },
        "data/tickets.json": {"records": [{"ticket_id": "TCK-SMOKE-001", "created_at": "2026-07-04T09:50:00+08:00", "type": "incident", "city": "Smoke City", "district": "Smoke District", "service": "5G", "description": "Runtime smoke ticket", "status": "open"}]},
        "data/business_impact.json": {"records": [{"scenario_id": "CASE-RUNTIME-SMOKE-001", "affected_users": 120, "business_priority": "P2", "sla_risk": 0.7, "mttr_saved_minutes": 18}]},
    }
    for relative, payload in payloads.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_smoke(repo_root: Path, promote_to_docs: bool = False) -> dict[str, Any]:
    manager = RuntimeManager(repo_root, promote_to_docs=promote_to_docs, python_executable=sys.executable)
    with tempfile.TemporaryDirectory() as tmp:
        package_dir = Path(tmp) / "runtime_smoke_package"
        _write_smoke_package(package_dir)
        package = manager.register_package_dir(package_dir, name="runtime_smoke_package")
        run = manager.start_run(
            {
                "package_id": package.package_id,
                "dry_run": True,
                "scenario_scope": "single",
                "scenario_id": "CASE-RUNTIME-SMOKE-001",
                "run_benchmark": True,
                "run_gate": True,
                "run_final_check": True,
            }
        )
        run = manager.wait_for_run(run.run_id, timeout=30)
    return {
        "status": "ok" if package.validation.get("valid") and run.status == "completed" else "failed",
        "package": package.to_json(),
        "run": run.to_json(),
        "event_count": len(run.events),
        "artifact_count": len(run.artifacts),
        "production_applicable": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the local NetSight runtime API.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--promote-to-docs", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()

    if args.smoke:
        report = run_smoke(args.repo_root, promote_to_docs=args.promote_to_docs)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["status"] == "ok" else 1

    server = create_http_server(
        host=args.host,
        port=args.port,
        repo_root=args.repo_root,
        promote_to_docs=args.promote_to_docs,
    )
    host, port = server.server_address
    print(
        json.dumps(
            {
                "status": "serving",
                "url": f"http://{host}:{port}",
                "health": f"http://{host}:{port}/health",
                "production_applicable": False,
                "promote_to_docs": args.promote_to_docs,
            },
            ensure_ascii=False,
            indent=2,
        ),
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        threading.Thread(target=server.server_close).start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
