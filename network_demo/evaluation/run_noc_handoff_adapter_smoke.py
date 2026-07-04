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

from network_demo.adapters.mock_ticket_system_server import create_server
from network_demo.diagnosis import DiagnosisWorkflow


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_handoff_adapter_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_handoff_adapter_smoke.md"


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


def _expected_handoff_total(metrics: dict[str, Any]) -> int:
    return (
        int(metrics.get("handoff_work_order_count", 0) or 0)
        + int(metrics.get("approval_request_count", 0) or 0)
        + int(metrics.get("manual_dispatch_count", 0) or 0)
        + int(metrics.get("automation_dry_run_count", 0) or 0)
        + int(metrics.get("verification_plan_count", 0) or 0)
        + (1 if metrics.get("customer_update_ready") else 0)
        + (1 if metrics.get("audit_packet_ready") else 0)
    )


def _write_markdown(result: dict[str, Any], output_path: Path) -> None:
    submission = result.get("handoff_submission", {})
    closeout = result.get("verification_closeout", {})
    counts = result.get("received_counts", {})
    lines = [
        "# NOC Handoff Adapter Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- base_url: `{result.get('base_url')}`",
        f"- submission_mode: `{submission.get('mode')}`",
        f"- submission_status: `{submission.get('status')}`",
        f"- submitted_count: `{submission.get('submitted_count')}`",
        f"- failed_count: `{submission.get('failed_count')}`",
        f"- expected_total: `{result.get('expected_handoff_total')}`",
        f"- received_total: `{result.get('received_total')}`",
        f"- verification_closeout: `{closeout.get('has_verification_closeout')}`",
        f"- closeout_state: `{closeout.get('closeout_state')}`",
        f"- audit_packet_update_ready: `{closeout.get('audit_packet_update_ready')}`",
        "",
        "## Received Counts",
        "",
    ]
    for resource, count in sorted(counts.items()):
        lines.append(f"- `{resource}`: `{count}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    required_headers = {"X-NOC-Handoff-Key": "mock-handoff-key", "X-NOC-Tenant": "network-demo"}
    server = create_server("127.0.0.1", 0, required_headers=required_headers)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    base_url = f"http://{host}:{port}"

    env = {
        "NETWORK_DEMO_HANDOFF_MODE": "real_api",
        "NETWORK_DEMO_HANDOFF_BASE_URL": base_url,
        "NETWORK_DEMO_HANDOFF_API_KEY": "mock-handoff-key",
        "NETWORK_DEMO_HANDOFF_API_KEY_HEADER": "X-NOC-Handoff-Key",
        "NETWORK_DEMO_HANDOFF_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
        "NETWORK_DEMO_HANDOFF_TIMEOUT_SECONDS": "5",
    }

    try:
        with temporary_env(env):
            report = asyncio.run(DiagnosisWorkflow().run())
        metrics = report.get("acceptance_metrics", {})
        submission = report.get("noc_handoff_submission", {})
        received_counts = dict(server.received_counts)
        received_total = sum(int(value or 0) for value in received_counts.values())
        expected_total = _expected_handoff_total(metrics)

        errors = []
        if submission.get("status") != "ok":
            errors.append(f"handoff submission status is {submission.get('status')!r}, expected 'ok'.")
        if int(submission.get("failed_count", 0) or 0) != 0:
            errors.append(f"handoff failed_count is {submission.get('failed_count')}, expected 0.")
        if int(submission.get("submitted_count", 0) or 0) != expected_total:
            errors.append(
                f"submitted_count is {submission.get('submitted_count')}, expected {expected_total}."
            )
        if received_total != expected_total:
            errors.append(f"mock ticket system received {received_total} records, expected {expected_total}.")
        if not metrics.get("has_handoff_submission"):
            errors.append("workflow acceptance metrics did not mark has_handoff_submission.")
        if not metrics.get("has_verification_closeout"):
            errors.append("workflow acceptance metrics did not mark has_verification_closeout.")
        if not metrics.get("audit_packet_update_ready"):
            errors.append("workflow acceptance metrics did not mark audit_packet_update_ready.")

        result = {
            "status": "ok" if not errors else "failed",
            "errors": errors,
            "base_url": base_url,
            "workflow": {
                "scenario_id": report.get("context", {}).get("scenario_id"),
                "primary_root_cause": report.get("root_cause_analysis", {})
                .get("ranked_root_causes", [{}])[0]
                .get("root_cause"),
                "has_noc_handoff": metrics.get("has_noc_handoff"),
                "has_handoff_submission": metrics.get("has_handoff_submission"),
                "handoff_submission_status": metrics.get("handoff_submission_status"),
                "has_verification_closeout": metrics.get("has_verification_closeout"),
                "audit_packet_update_ready": metrics.get("audit_packet_update_ready"),
                "closeout_state": metrics.get("closeout_state"),
            },
            "expected_handoff_total": expected_total,
            "received_total": received_total,
            "received_counts": received_counts,
            "handoff_submission": submission,
            "verification_closeout": {
                "has_verification_closeout": metrics.get("has_verification_closeout"),
                "verification_result_count": metrics.get("verification_result_count"),
                "ticket_closeout_action_count": metrics.get("ticket_closeout_action_count"),
                "audit_packet_update_ready": metrics.get("audit_packet_update_ready"),
                "closeout_state": metrics.get("closeout_state"),
                "ready_for_auto_closure": metrics.get("ready_for_auto_closure"),
            },
        }
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    if result["status"] != "ok":
        raise AssertionError("; ".join(result["errors"]))

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(result, output_md)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NOC handoff outbound submission against a mock ticket system.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    result = run_smoke(None if args.no_output else args.output_json, None if args.no_output else args.output_md)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
