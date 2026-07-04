from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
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

from network_demo.adapters.mock_receipt_system_server import create_server
from network_demo.adapters.noc_receipt_adapter import apply_noc_receipts
from network_demo.diagnosis import DiagnosisWorkflow
from network_demo.evaluation.run_noc_receipt_edge_case_smoke import EDGE_CASES


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_edge_case_real_api_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_edge_case_real_api_smoke.md"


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


def _write_markdown(result: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Receipt Edge Case Real API Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- scenario_id: `{result.get('scenario_id')}`",
        f"- case_count: `{result.get('case_count')}`",
        "",
        "## Cases",
        "",
    ]
    for item in result.get("cases", []):
        lines.extend(
            [
                f"### {item.get('case_name')}",
                "",
                f"- closeout_state: `{item.get('closeout_state')}`",
                f"- receipt_status: `{item.get('receipt_status')}`",
                f"- mock_request_count: `{item.get('mock_request_count')}`",
                f"- applied_count: `{item.get('applied_count')}`",
                f"- ready_for_ticket_closure: `{item.get('ready_for_ticket_closure')}`",
                f"- approval_rejected_count: `{item.get('approval_rejected_count')}`",
                f"- approval_needs_evidence_count: `{item.get('approval_needs_evidence_count')}`",
                f"- verification_fail_count: `{item.get('verification_fail_count')}`",
                f"- execution_timeout_count: `{item.get('execution_timeout_count')}`",
                f"- execution_partial_count: `{item.get('execution_partial_count')}`",
                f"- execution_missing_after_approval_count: `{item.get('execution_missing_after_approval_count')}`",
                "",
            ]
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def _run_real_api_case(
    noc_handoff: dict[str, Any],
    verification_closeout: dict[str, Any],
    case: dict[str, Any],
) -> dict[str, Any]:
    required_headers = {"X-NOC-Receipt-Key": "mock-receipt-key", "X-NOC-Tenant": "network-demo"}
    server = create_server("127.0.0.1", 0, receipt_path=case["receipt_path"], required_headers=required_headers)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    base_url = f"http://{host}:{port}"

    env = {
        "NETWORK_DEMO_RECEIPT_MODE": "real_api",
        "NETWORK_DEMO_RECEIPT_BASE_URL": base_url,
        "NETWORK_DEMO_RECEIPT_API_KEY": "mock-receipt-key",
        "NETWORK_DEMO_RECEIPT_API_KEY_HEADER": "X-NOC-Receipt-Key",
        "NETWORK_DEMO_RECEIPT_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
        "NETWORK_DEMO_RECEIPT_TIMEOUT_SECONDS": "5",
    }

    try:
        with temporary_env(env):
            replay = apply_noc_receipts(noc_handoff, verification_closeout)
        received_requests = list(server.received_requests)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    summary = replay.get("receipt_summary", {})
    mock_request_count = len(received_requests)
    mock_request_matched = bool(received_requests and received_requests[0].get("matched"))
    checks = {
        "receipt_status_applied": replay.get("status") == "applied",
        "receipt_mode_real_api": replay.get("mode") == "real_api",
        "mock_endpoint_called_once": mock_request_count == 1,
        "mock_request_matched": mock_request_matched,
        "expected_closeout_state": replay.get("closeout_state") == case["expected_closeout_state"],
        "not_ready_for_ticket_closure": summary.get("ready_for_ticket_closure") is False,
        "expected_approval_rejected_count": summary.get("approval_rejected_count", 0)
        == case["expected_approval_rejected_count"],
        "expected_approval_needs_evidence_count": summary.get("approval_needs_evidence_count", 0)
        == case["expected_approval_needs_evidence_count"],
        "expected_verification_fail_count": summary.get("verification_fail_count", 0)
        == case["expected_verification_fail_count"],
    }
    optional_count_checks = {
        "expected_execution_timeout_count": "execution_timeout_count",
        "expected_execution_failed_count": "execution_failed_count",
        "expected_execution_partial_count": "execution_partial_count",
        "expected_execution_pending_count": "execution_pending_count",
        "expected_execution_missing_after_approval_count": "execution_missing_after_approval_count",
        "expected_verification_pending_count": "verification_pending_count",
    }
    for expected_key, summary_key in optional_count_checks.items():
        if expected_key in case:
            checks[expected_key] = summary.get(summary_key, 0) == case[expected_key]
    return {
        "case_name": case["case_name"],
        "receipt_path": str(case["receipt_path"]),
        "status": "ok" if all(checks.values()) else "failed",
        "base_url": base_url,
        "checks": checks,
        "mock_request_count": mock_request_count,
        "mock_requests": received_requests,
        "receipt_mode": replay.get("mode"),
        "receipt_status": replay.get("status"),
        "applied_count": replay.get("applied_count"),
        "closeout_state": replay.get("closeout_state"),
        "ready_for_ticket_closure": summary.get("ready_for_ticket_closure"),
        "approval_approved_count": summary.get("approval_approved_count", 0),
        "approval_rejected_count": summary.get("approval_rejected_count", 0),
        "approval_needs_evidence_count": summary.get("approval_needs_evidence_count", 0),
        "verification_pass_count": summary.get("verification_pass_count", 0),
        "verification_fail_count": summary.get("verification_fail_count", 0),
        "verification_pending_count": summary.get("verification_pending_count", 0),
        "ticket_close_ready_count": summary.get("ticket_close_ready_count", 0),
        "execution_timeout_count": summary.get("execution_timeout_count", 0),
        "execution_failed_count": summary.get("execution_failed_count", 0),
        "execution_partial_count": summary.get("execution_partial_count", 0),
        "execution_pending_count": summary.get("execution_pending_count", 0),
        "execution_missing_after_approval_count": summary.get("execution_missing_after_approval_count", 0),
        "audit_pending_records": replay.get("audit_packet_update", {}).get("pending_records", []),
    }


def _run_auth_failure_case(
    noc_handoff: dict[str, Any],
    verification_closeout: dict[str, Any],
) -> dict[str, Any]:
    required_headers = {"X-NOC-Receipt-Key": "mock-receipt-key", "X-NOC-Tenant": "network-demo"}
    server = create_server("127.0.0.1", 0, receipt_path=EDGE_CASES[0]["receipt_path"], required_headers=required_headers)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    base_url = f"http://{host}:{port}"

    env = {
        "NETWORK_DEMO_RECEIPT_MODE": "real_api",
        "NETWORK_DEMO_RECEIPT_BASE_URL": base_url,
        "NETWORK_DEMO_RECEIPT_API_KEY": "wrong-mock-receipt-key",
        "NETWORK_DEMO_RECEIPT_API_KEY_HEADER": "X-NOC-Receipt-Key",
        "NETWORK_DEMO_RECEIPT_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
        "NETWORK_DEMO_RECEIPT_TIMEOUT_SECONDS": "5",
    }

    try:
        with temporary_env(env):
            replay = apply_noc_receipts(noc_handoff, verification_closeout)
        received_requests = list(server.received_requests)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    error = str(replay.get("error") or "")
    checks = {
        "receipt_status_failed": replay.get("status") == "failed",
        "receipt_mode_real_api": replay.get("mode") == "real_api",
        "auth_error_reported": "401" in error or "Unauthorized" in error,
        "mock_payload_not_released": len(received_requests) == 0,
        "not_ready_for_ticket_closure": "receipt_summary" not in replay,
    }
    return {
        "case_name": "api_auth_failure",
        "receipt_path": str(EDGE_CASES[0]["receipt_path"]),
        "status": "ok" if all(checks.values()) else "failed",
        "base_url": base_url,
        "checks": checks,
        "mock_request_count": len(received_requests),
        "mock_requests": received_requests,
        "receipt_mode": replay.get("mode"),
        "receipt_status": replay.get("status"),
        "applied_count": replay.get("applied_count", 0),
        "closeout_state": replay.get("closeout_state"),
        "ready_for_ticket_closure": False,
        "error": error,
        "approval_approved_count": 0,
        "approval_rejected_count": 0,
        "approval_needs_evidence_count": 0,
        "verification_pass_count": 0,
        "verification_fail_count": 0,
        "verification_pending_count": 0,
        "ticket_close_ready_count": 0,
        "execution_timeout_count": 0,
        "execution_failed_count": 0,
        "execution_partial_count": 0,
        "execution_pending_count": 0,
        "execution_missing_after_approval_count": 0,
        "audit_pending_records": [],
    }


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    with temporary_env({"NETWORK_DEMO_RECEIPT_MODE": "disabled"}):
        report = asyncio.run(DiagnosisWorkflow().run())

    noc_handoff = report.get("noc_handoff", {})
    verification_closeout = report.get("verification_closeout", {})
    case_results = [_run_real_api_case(noc_handoff, verification_closeout, case) for case in EDGE_CASES]
    case_results.append(_run_auth_failure_case(noc_handoff, verification_closeout))
    failed = [item["case_name"] for item in case_results if item["status"] != "ok"]
    result = {
        "status": "ok" if not failed else "failed",
        "scenario_id": report.get("context", {}).get("scenario_id"),
        "case_count": len(case_results),
        "failed_cases": failed,
        "cases": case_results,
    }

    if failed:
        raise AssertionError(f"NOC receipt edge-case real_api smoke failed cases: {', '.join(failed)}")

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(result, output_md)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NOC receipt edge cases through mock HTTP real_api endpoints.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    result = run_smoke(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
