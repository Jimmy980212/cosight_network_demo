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

from network_demo.adapters.mock_receipt_system_server import DEFAULT_RECEIPT_PATH, create_server
from network_demo.diagnosis import DiagnosisWorkflow


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_real_api_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_real_api_smoke.md"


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
        "# NOC Receipt Real API Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- base_url: `{result.get('base_url')}`",
        f"- scenario_id: `{result.get('scenario_id')}`",
        f"- receipt_mode: `{result.get('receipt_mode')}`",
        f"- receipt_status: `{result.get('receipt_status')}`",
        f"- mock_request_count: `{result.get('mock_request_count')}`",
        f"- applied_count: `{result.get('applied_count')}`",
        f"- post_receipt_closeout_state: `{result.get('post_receipt_closeout_state')}`",
        f"- ready_for_ticket_closure: `{result.get('ready_for_ticket_closure')}`",
        f"- verification_pass_count: `{result.get('verification_pass_count')}`",
        f"- verification_fail_count: `{result.get('verification_fail_count')}`",
        f"- ticket_close_ready_count: `{result.get('ticket_close_ready_count')}`",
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
    required_headers = {"X-NOC-Receipt-Key": "mock-receipt-key", "X-NOC-Tenant": "network-demo"}
    server = create_server("127.0.0.1", 0, receipt_path=receipt_path, required_headers=required_headers)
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
            report = asyncio.run(DiagnosisWorkflow().run())

        metrics = report.get("acceptance_metrics", {})
        replay = report.get("noc_receipt_replay", {})
        receipt_summary = replay.get("receipt_summary", {})
        mock_request_count = len(server.received_requests)
        checks = {
            "receipt_real_api_applied": metrics.get("has_noc_receipt_replay") is True,
            "receipt_status_applied": metrics.get("noc_receipt_replay_status") == "applied",
            "receipt_mode_real_api": replay.get("mode") == "real_api",
            "mock_endpoint_called_once": mock_request_count == 1,
            "ready_for_ticket_closure": metrics.get("post_receipt_ready_for_ticket_closure") is True,
            "all_verifications_passed": metrics.get("post_receipt_verification_pass_count") == metrics.get("verification_result_count"),
            "no_verification_failures": metrics.get("post_receipt_verification_fail_count") == 0,
            "all_tickets_close_ready": metrics.get("post_receipt_ticket_close_ready_count") == metrics.get("ticket_closeout_action_count"),
        }
        result = {
            "status": "ok" if all(checks.values()) else "failed",
            "base_url": base_url,
            "scenario_id": report.get("context", {}).get("scenario_id"),
            "primary_root_cause": report.get("root_cause_analysis", {})
            .get("ranked_root_causes", [{}])[0]
            .get("root_cause"),
            "receipt_mode": replay.get("mode"),
            "receipt_status": replay.get("status"),
            "mock_request_count": mock_request_count,
            "mock_requests": list(server.received_requests),
            "applied_count": replay.get("applied_count"),
            "post_receipt_closeout_state": replay.get("closeout_state"),
            "ready_for_ticket_closure": receipt_summary.get("ready_for_ticket_closure"),
            "verification_pass_count": receipt_summary.get("verification_pass_count"),
            "verification_fail_count": receipt_summary.get("verification_fail_count"),
            "verification_pending_count": receipt_summary.get("verification_pending_count"),
            "ticket_close_ready_count": receipt_summary.get("ticket_close_ready_count"),
            "ticket_closeout_action_count": receipt_summary.get("ticket_closeout_action_count"),
            "checks": checks,
            "acceptance_metrics": {
                "has_noc_receipt_replay": metrics.get("has_noc_receipt_replay"),
                "noc_receipt_replay_mode": metrics.get("noc_receipt_replay_mode"),
                "noc_receipt_replay_status": metrics.get("noc_receipt_replay_status"),
                "post_receipt_ready_for_ticket_closure": metrics.get("post_receipt_ready_for_ticket_closure"),
                "post_receipt_verification_pass_count": metrics.get("post_receipt_verification_pass_count"),
                "post_receipt_verification_fail_count": metrics.get("post_receipt_verification_fail_count"),
                "post_receipt_ticket_close_ready_count": metrics.get("post_receipt_ticket_close_ready_count"),
            },
        }
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    if result["status"] != "ok":
        failed = [name for name, ok in result["checks"].items() if not ok]
        raise AssertionError(f"NOC receipt real_api smoke failed checks: {', '.join(failed)}")

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(result, output_md)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NOC receipt ingestion through a mock HTTP real_api endpoint.")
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
