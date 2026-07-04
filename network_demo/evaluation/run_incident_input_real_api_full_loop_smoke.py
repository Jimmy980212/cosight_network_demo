from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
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


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "incident_input_real_api_full_loop_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "incident_input_real_api_full_loop_smoke.md"
TMP_DIR = REPO_ROOT / "network_demo" / "docs" / "incident_input_real_api_full_loop"
INCIDENT_JSON = TMP_DIR / "noc_incident_real_api_input.json"
MANIFEST_JSON = TMP_DIR / "incident_input_real_api_full_loop_manifest.json"
INCIDENT_ID = "INC-CASE-5G-SPEED-DROP-001"
SCENARIO_ID = "CASE-5G-SPEED-DROP-001"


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
        "profile_name": "mock_noc_incident_input_full_loop",
        "data_sources": {
            "mode": "real_api",
            "source_system": "mock_oss_nms_incident_profile",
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


def _write_incident(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "incident_id": INCIDENT_ID,
        "scenario_id": SCENARIO_ID,
        "city": "\u5357\u4eac",
        "district": "\u9f13\u697c\u533a",
        "cell_id": "NJ-GL-001-5G-01",
        "site_id": "NJ-GL-001",
        "ne_id": "PTN-NJ-GL-AGG-01",
        "service": "5G eMBB",
        "incident_time": "2026-06-17 10:00:00",
        "description": "NOC incident input for 5G downlink speed drop, requiring RCA and governed closeout.",
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _clear_network_demo_env(env: dict[str, str]) -> None:
    keys = {
        "NETWORK_DEMO_INTEGRATION_PROFILE_PATH",
        "NETWORK_DEMO_DATA_MODE",
        "NETWORK_DEMO_REAL_API_BASE_URL",
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM",
        "NETWORK_DEMO_REAL_API_API_KEY",
        "NETWORK_DEMO_REAL_API_API_KEY_HEADER",
        "NETWORK_DEMO_REAL_API_HEADERS_JSON",
        "NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH",
        "NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK",
        "NETWORK_DEMO_HANDOFF_MODE",
        "NETWORK_DEMO_HANDOFF_BASE_URL",
        "NETWORK_DEMO_HANDOFF_API_KEY",
        "NETWORK_DEMO_HANDOFF_API_KEY_HEADER",
        "NETWORK_DEMO_HANDOFF_HEADERS_JSON",
        "NETWORK_DEMO_RECEIPT_MODE",
        "NETWORK_DEMO_RECEIPT_BASE_URL",
        "NETWORK_DEMO_RECEIPT_URL",
        "NETWORK_DEMO_RECEIPT_API_KEY",
        "NETWORK_DEMO_RECEIPT_API_KEY_HEADER",
        "NETWORK_DEMO_RECEIPT_HEADERS_JSON",
        "NETWORK_DEMO_RECEIPT_PATH",
    }
    for filename in DATASET_FILES:
        stem = Path(filename).stem
        keys.add("NETWORK_DEMO_" + re.sub(r"[^A-Z0-9]+", "_", stem.upper()) + "_URL")
    for key in keys:
        env[key] = ""


def _run_demo(profile_path: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    _clear_network_demo_env(env)
    env["PYTHONIOENCODING"] = "utf-8"
    env["NETWORK_DEMO_SUPPRESS_MCP_STDERR"] = "1"
    return subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "network_demo/run_competition_demo.py",
            "--incident-json",
            str(INCIDENT_JSON),
            "--strict-incident-input",
            "--integration-profile",
            str(profile_path),
            "--data-mode",
            "real_api",
            "--handoff-mode",
            "real_api",
            "--receipt-mode",
            "real_api",
            "--manifest-json",
            str(MANIFEST_JSON),
        ],
        cwd=REPO_ROOT,
        env=env,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=240,
        check=False,
    )


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else {}


def _artifact_paths_exist(artifacts: dict[str, Any]) -> bool:
    paths = [Path(path) for path in artifacts.values() if isinstance(path, str)]
    return bool(paths) and all(path.exists() for path in paths)


def _write_markdown(result: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Incident Input Real API Full Loop Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- command_exit_code: `{result.get('command_exit_code')}`",
        f"- scenario_id: `{result.get('scenario_id')}`",
        f"- incident_id: `{result.get('incident_id')}`",
        f"- profile_path: `{result.get('profile_path')}`",
        f"- data_base_url: `{result.get('data_base_url')}`",
        f"- handoff_base_url: `{result.get('handoff_base_url')}`",
        f"- receipt_base_url: `{result.get('receipt_base_url')}`",
        f"- data_modes: `{result.get('data_modes')}`",
        f"- source_fallback_used: `{result.get('source_fallback_used')}`",
        f"- handoff_submitted_count: `{result.get('handoff_submitted_count')}`",
        f"- handoff_received_total: `{result.get('handoff_received_total')}`",
        f"- receipt_status: `{result.get('receipt_status')}`",
        f"- receipt_closeout_state: `{result.get('receipt_closeout_state')}`",
        f"- ready_for_ticket_closure: `{result.get('ready_for_ticket_closure')}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in result.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    lines.extend(
        [
            "",
            "## Artifacts",
            "",
            f"- incident_json: `{result.get('incident_json')}`",
            f"- manifest_json: `{result.get('manifest_json')}`",
            f"- report_json: `{result.get('report_json')}`",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    receipt_path: Path = DEFAULT_RECEIPT_PATH,
) -> dict[str, Any]:
    _write_incident(INCIDENT_JSON)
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
        with tempfile.TemporaryDirectory(prefix="network-demo-incident-profile-") as temp_dir:
            profile_path = Path(temp_dir) / "mock_noc_incident_input_full_loop.json"
            _write_profile(profile_path, _base_url(data_server), _base_url(handoff_server), _base_url(receipt_server))
            command_result = _run_demo(profile_path)

            manifest = _load_json(MANIFEST_JSON)
            artifacts = manifest.get("artifacts", {}) if isinstance(manifest.get("artifacts"), dict) else {}
            report_json_path = Path(str(artifacts.get("json_report") or ""))
            report = _load_json(report_json_path)

            incident = manifest.get("incident", {}) if isinstance(manifest.get("incident"), dict) else {}
            input_metadata = incident.get("input_metadata", {}) if isinstance(incident.get("input_metadata"), dict) else {}
            metrics = report.get("acceptance_metrics", {}) if isinstance(report.get("acceptance_metrics"), dict) else {}
            source_summary = (
                report.get("evidence_source_summary", {})
                if isinstance(report.get("evidence_source_summary"), dict)
                else {}
            )
            submission = (
                report.get("noc_handoff_submission", {})
                if isinstance(report.get("noc_handoff_submission"), dict)
                else {}
            )
            replay = report.get("noc_receipt_replay", {}) if isinstance(report.get("noc_receipt_replay"), dict) else {}
            receipt_summary = replay.get("receipt_summary", {}) if isinstance(replay.get("receipt_summary"), dict) else {}
            handoff_received_total = sum(int(value or 0) for value in handoff_server.received_counts.values())
            receipt_requests = list(receipt_server.received_requests)
            checks = {
                "command_succeeded": command_result.returncode == 0,
                "manifest_written": MANIFEST_JSON.exists() and manifest.get("status") == "ok",
                "scenario_preserved": manifest.get("scenario_id") == SCENARIO_ID,
                "incident_id_preserved": incident.get("incident_id") == INCIDENT_ID,
                "cell_id_preserved": incident.get("cell_id") == "NJ-GL-001-5G-01",
                "time_window_derived": incident.get("window") == [
                    "2026-06-17 09:30:00",
                    "2026-06-17 10:30:00",
                ],
                "input_metadata_recorded": input_metadata.get("schema") == "noc_event_input_v1",
                "scenario_matched_explicitly": input_metadata.get("match_reason") == "explicit_scenario_id",
                "data_mode_real_api": metrics.get("data_modes") == ["real_api"],
                "source_system_from_profile": "mock_oss_nms_incident_profile" in metrics.get("source_systems", []),
                "source_fallback_disabled": metrics.get("source_fallback_used") is False
                and source_summary.get("fallback_used") is False,
                "handoff_real_api": submission.get("mode") == "real_api",
                "handoff_submission_ok": submission.get("status") == "ok" and submission.get("failed_count") == 0,
                "handoff_server_received_all": handoff_received_total == submission.get("submitted_count"),
                "receipt_real_api": replay.get("mode") == "real_api",
                "receipt_applied": replay.get("status") == "applied",
                "receipt_server_called_once": len(receipt_requests) == 1,
                "receipt_request_matched_incident": bool(receipt_requests)
                and receipt_requests[0].get("incident_id") == INCIDENT_ID
                and receipt_requests[0].get("matched") is True,
                "receipt_close_ready": replay.get("closeout_state") == "close_ready",
                "ticket_closure_ready": receipt_summary.get("ready_for_ticket_closure") is True,
                "report_artifacts_exist": _artifact_paths_exist(artifacts),
            }
            result = {
                "status": "ok" if all(checks.values()) else "failed",
                "command_exit_code": command_result.returncode,
                "profile_path": str(profile_path),
                "data_base_url": _base_url(data_server),
                "handoff_base_url": _base_url(handoff_server),
                "receipt_base_url": _base_url(receipt_server),
                "scenario_id": manifest.get("scenario_id"),
                "incident_id": incident.get("incident_id"),
                "incident_json": str(INCIDENT_JSON),
                "manifest_json": str(MANIFEST_JSON),
                "report_json": str(report_json_path) if report_json_path else None,
                "data_modes": metrics.get("data_modes", []),
                "source_systems": metrics.get("source_systems", []),
                "source_fallback_used": metrics.get("source_fallback_used"),
                "handoff_status": submission.get("status"),
                "handoff_submitted_count": submission.get("submitted_count"),
                "handoff_failed_count": submission.get("failed_count"),
                "handoff_received_total": handoff_received_total,
                "handoff_received_counts": dict(handoff_server.received_counts),
                "receipt_status": replay.get("status"),
                "receipt_closeout_state": replay.get("closeout_state"),
                "receipt_applied_count": replay.get("applied_count"),
                "receipt_request_count": len(receipt_requests),
                "receipt_requests": receipt_requests,
                "ready_for_ticket_closure": receipt_summary.get("ready_for_ticket_closure"),
                "verification_pass_count": receipt_summary.get("verification_pass_count"),
                "ticket_close_ready_count": receipt_summary.get("ticket_close_ready_count"),
                "checks": checks,
                "manifest_snapshot": {
                    "incident": incident,
                    "runtime_overrides": manifest.get("runtime_overrides", {}),
                    "noc_handoff": manifest.get("noc_handoff", {}),
                    "noc_receipt": manifest.get("noc_receipt", {}),
                    "artifacts": artifacts,
                },
                "stdout_tail": command_result.stdout[-3000:],
                "stderr_tail": command_result.stderr[-3000:],
            }
    finally:
        _stop_server(data_server, threads[0])
        _stop_server(handoff_server, threads[1])
        _stop_server(receipt_server, threads[2])

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(result, output_md)

    if result["status"] != "ok":
        failed = [name for name, ok in result["checks"].items() if not ok]
        raise AssertionError(f"Incident input real_api full-loop smoke failed checks: {', '.join(failed)}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NOC incident input through the real_api full closed loop.")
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
