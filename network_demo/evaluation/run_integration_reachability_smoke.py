from __future__ import annotations

import argparse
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

from network_demo.adapters.mock_real_api_server import create_server as create_data_server
from network_demo.adapters.mock_receipt_system_server import create_server as create_receipt_server
from network_demo.adapters.mock_ticket_system_server import create_server as create_ticket_server
from network_demo.evaluation.run_integration_reachability_check import run_check as run_reachability_check
from network_demo.evaluation.run_production_readiness_gate import run_gate
from network_demo.evaluation.run_real_api_sample_onboarding_smoke import write_sample_payloads


DEFAULT_PROFILE = REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_noc_profile.env.example.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "integration_reachability_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "integration_reachability_smoke.md"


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


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Integration Reachability Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- reachability_status: `{report.get('reachability_status')}`",
        f"- production_gate_status: `{report.get('production_gate_status')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    profile_path: Path = DEFAULT_PROFILE,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    data_server = create_data_server("127.0.0.1", 0)
    handoff_server = create_ticket_server("127.0.0.1", 0)
    receipt_server = create_receipt_server("127.0.0.1", 0)
    threads = [_start_server(data_server), _start_server(handoff_server), _start_server(receipt_server)]
    try:
        env = {
            "NOC_DATA_BASE_URL": _base_url(data_server),
            "NOC_HANDOFF_BASE_URL": _base_url(handoff_server),
            "NOC_RECEIPT_BASE_URL": _base_url(receipt_server),
            "NOC_DATA_API_KEY": "mock-data-key",
            "NOC_HANDOFF_API_KEY": "mock-handoff-key",
            "NOC_RECEIPT_API_KEY": "mock-receipt-key",
        }
        with temporary_env(env):
            with tempfile.TemporaryDirectory(prefix="network_demo_reachability_samples_") as temp_dir:
                sample_dir = Path(temp_dir)
                write_sample_payloads(sample_dir)
                reachability = run_reachability_check(
                    profile_path=profile_path,
                    output_json=None,
                    output_md=None,
                )
                gate = run_gate(
                    output_json=None,
                    output_md=None,
                    production_profile=profile_path,
                    require_production_profile=True,
                    check_env=True,
                    require_endpoint_reachability=True,
                    sample_dir=sample_dir,
                    require_sample_dir=True,
                    include_sample_smoke_artifacts=False,
                )
    finally:
        _stop_server(data_server, threads[0])
        _stop_server(handoff_server, threads[1])
        _stop_server(receipt_server, threads[2])

    checks = {
        "reachability_ok": reachability.get("status") == "ok",
        "all_sections_reachable": not reachability.get("failed_sections"),
        "production_gate_blocks_local_profile": gate.get("status") == "failed",
        "local_profile_not_production_applicable": gate.get("production_applicable") is False,
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "profile_path": str(profile_path),
        "reachability_status": reachability.get("status"),
        "production_gate_status": gate.get("status"),
        "production_applicable": gate.get("production_applicable"),
        "failed_sections": reachability.get("failed_sections", []),
        "reachability_checks": reachability.get("checks", []),
        "checks": checks,
    }
    if output_json:
        _write_json(output_json, report)
    if output_md:
        _write_markdown(output_md, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test endpoint reachability with local mock NOC systems.")
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_smoke(
        profile_path=args.profile,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
