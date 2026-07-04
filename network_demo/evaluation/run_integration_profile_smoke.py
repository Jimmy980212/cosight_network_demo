from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any


try:
    from network_demo.markdown_localization import localize_markdown
except ModuleNotFoundError:
    import sys as _localize_sys
    from pathlib import Path as _LocalizePath

    for _localize_parent in _LocalizePath(__file__).resolve().parents:
        if (_localize_parent / "network_demo" / "markdown_localization.py").is_file():
            _localize_sys.path.insert(0, str(_localize_parent))
            break
    from network_demo.markdown_localization import localize_markdown
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from network_demo.adapters.mock_real_api_server import DATASET_FILES, create_server as create_data_server
from network_demo.adapters.mock_receipt_system_server import DEFAULT_RECEIPT_PATH, create_server as create_receipt_server
from network_demo.adapters.mock_ticket_system_server import create_server as create_ticket_server
from network_demo.diagnosis import DiagnosisWorkflow


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "integration_profile_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "integration_profile_smoke.md"


@contextmanager
def temporary_env(updates: dict[str, str]):
    previous = {key: os.environ.get(key) for key in updates}
    os.environ.update(updates)
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _start_server(server: Any) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread


def _stop_server(server: Any, thread: threading.Thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _base_url(server: Any) -> str:
    host, port = server.server_address
    return f"http://{host}:{port}"


def _dataset_endpoints() -> dict[str, str]:
    return {
        Path(filename).stem: f"/datasets/{filename}?page_size=5&require_headers=1&format=vendor"
        for filename in DATASET_FILES
    }


def _write_profile(path: Path, data_base_url: str, handoff_base_url: str, receipt_base_url: str) -> None:
    profile = {
        "profile_name": "mock_noc_full_loop",
        "data_sources": {
            "mode": "real_api",
            "source_system": "mock_oss_nms_profile",
            "base_url": data_base_url,
            "endpoints": _dataset_endpoints(),
            "auth": {
                "api_key": "mock-api-key",
                "api_key_header": "X-API-Key",
                "headers": {"X-NOC-Tenant": "network-demo"},
            },
            "timeout_seconds": 5,
            "max_pages": 20,
            "allow_synthetic_fallback": False,
            "field_mapping_path": "network_demo/adapters/vendor_field_mappings.json",
            "field_mapping_profile": "mock_vendor_envelope",
        },
        "handoff": {
            "mode": "real_api",
            "base_url": handoff_base_url,
            "auth": {
                "api_key": "mock-handoff-key",
                "api_key_header": "X-NOC-Handoff-Key",
                "headers": {"X-NOC-Tenant": "network-demo"},
            },
            "timeout_seconds": 5,
        },
        "receipt": {
            "mode": "real_api",
            "base_url": receipt_base_url,
            "url": "/incident-receipts/{incident_id}",
            "auth": {
                "api_key": "mock-receipt-key",
                "api_key_header": "X-NOC-Receipt-Key",
                "headers": {"X-NOC-Tenant": "network-demo"},
            },
            "timeout_seconds": 5,
        },
    }
    path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")


def _profile_only_env(profile_path: Path) -> dict[str, str]:
    env = {
        "NETWORK_DEMO_INTEGRATION_PROFILE_PATH": str(profile_path),
        "NETWORK_DEMO_DATA_MODE": "",
        "NETWORK_DEMO_REAL_API_BASE_URL": "",
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM": "",
        "NETWORK_DEMO_REAL_API_API_KEY": "",
        "NETWORK_DEMO_REAL_API_API_KEY_HEADER": "",
        "NETWORK_DEMO_REAL_API_HEADERS_JSON": "",
        "NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH": "",
        "NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE": "",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK": "",
        "NETWORK_DEMO_HANDOFF_MODE": "",
        "NETWORK_DEMO_HANDOFF_BASE_URL": "",
        "NETWORK_DEMO_HANDOFF_API_KEY": "",
        "NETWORK_DEMO_HANDOFF_API_KEY_HEADER": "",
        "NETWORK_DEMO_HANDOFF_HEADERS_JSON": "",
        "NETWORK_DEMO_RECEIPT_MODE": "",
        "NETWORK_DEMO_RECEIPT_BASE_URL": "",
        "NETWORK_DEMO_RECEIPT_URL": "",
        "NETWORK_DEMO_RECEIPT_API_KEY": "",
        "NETWORK_DEMO_RECEIPT_API_KEY_HEADER": "",
        "NETWORK_DEMO_RECEIPT_HEADERS_JSON": "",
    }
    for filename in DATASET_FILES:
        stem = Path(filename).stem.upper()
        env[f"NETWORK_DEMO_{stem}_URL"] = ""
    return env


def _write_markdown(result: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Integration Profile Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- profile_path: `{result.get('profile_path')}`",
        f"- data_base_url: `{result.get('data_base_url')}`",
        f"- handoff_base_url: `{result.get('handoff_base_url')}`",
        f"- receipt_base_url: `{result.get('receipt_base_url')}`",
        f"- source_systems: `{result.get('source_systems')}`",
        f"- handoff_submitted_count: `{result.get('handoff_submitted_count')}`",
        f"- receipt_closeout_state: `{result.get('receipt_closeout_state')}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in result.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    receipt_path: Path = DEFAULT_RECEIPT_PATH,
) -> dict[str, Any]:
    data_server = create_data_server("127.0.0.1", 0)
    handoff_server = create_ticket_server(
        "127.0.0.1",
        0,
        required_headers={"X-NOC-Handoff-Key": "mock-handoff-key", "X-NOC-Tenant": "network-demo"},
    )
    receipt_server = create_receipt_server(
        "127.0.0.1",
        0,
        receipt_path=receipt_path,
        required_headers={"X-NOC-Receipt-Key": "mock-receipt-key", "X-NOC-Tenant": "network-demo"},
    )

    threads = [_start_server(data_server), _start_server(handoff_server), _start_server(receipt_server)]
    try:
        with tempfile.TemporaryDirectory(prefix="network-demo-profile-") as temp_dir:
            profile_path = Path(temp_dir) / "mock_noc_full_loop.json"
            _write_profile(profile_path, _base_url(data_server), _base_url(handoff_server), _base_url(receipt_server))

            with temporary_env(_profile_only_env(profile_path)):
                report = asyncio.run(DiagnosisWorkflow().run())

            metrics = report.get("acceptance_metrics", {})
            submission = report.get("noc_handoff_submission", {})
            replay = report.get("noc_receipt_replay", {})
            receipt_summary = replay.get("receipt_summary", {})
            received_total = sum(int(value or 0) for value in handoff_server.received_counts.values())
            checks = {
                "data_mode_from_profile": metrics.get("data_modes") == ["real_api"],
                "source_system_from_profile": "mock_oss_nms_profile" in metrics.get("source_systems", []),
                "source_fallback_disabled": metrics.get("source_fallback_used") is False,
                "handoff_mode_from_profile": submission.get("mode") == "real_api",
                "handoff_submission_ok": submission.get("status") == "ok" and submission.get("failed_count") == 0,
                "handoff_server_received_all": received_total == submission.get("submitted_count"),
                "receipt_mode_from_profile": replay.get("mode") == "real_api",
                "receipt_applied": replay.get("status") == "applied",
                "receipt_server_called_once": len(receipt_server.received_requests) == 1,
                "receipt_close_ready": replay.get("closeout_state") == "close_ready",
                "ticket_closure_ready": receipt_summary.get("ready_for_ticket_closure") is True,
            }
            result = {
                "status": "ok" if all(checks.values()) else "failed",
                "profile_path": str(profile_path),
                "data_base_url": _base_url(data_server),
                "handoff_base_url": _base_url(handoff_server),
                "receipt_base_url": _base_url(receipt_server),
                "scenario_id": report.get("context", {}).get("scenario_id"),
                "primary_root_cause": report.get("root_cause_analysis", {})
                .get("ranked_root_causes", [{}])[0]
                .get("root_cause"),
                "data_modes": metrics.get("data_modes", []),
                "source_systems": metrics.get("source_systems", []),
                "source_datasets": metrics.get("source_datasets", []),
                "source_fallback_used": metrics.get("source_fallback_used"),
                "handoff_status": submission.get("status"),
                "handoff_submitted_count": submission.get("submitted_count"),
                "handoff_failed_count": submission.get("failed_count"),
                "handoff_received_counts": dict(handoff_server.received_counts),
                "receipt_status": replay.get("status"),
                "receipt_closeout_state": replay.get("closeout_state"),
                "receipt_applied_count": replay.get("applied_count"),
                "receipt_request_count": len(receipt_server.received_requests),
                "ready_for_ticket_closure": receipt_summary.get("ready_for_ticket_closure"),
                "checks": checks,
            }
    finally:
        _stop_server(data_server, threads[0])
        _stop_server(handoff_server, threads[1])
        _stop_server(receipt_server, threads[2])

    if result["status"] != "ok":
        failed = [name for name, ok in result["checks"].items() if not ok]
        raise AssertionError(f"Integration profile smoke failed checks: {', '.join(failed)}")

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(result, output_md)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate full NOC integration profile wiring.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--receipt-path", type=Path, default=DEFAULT_RECEIPT_PATH)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    result = run_smoke(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        receipt_path=args.receipt_path,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
