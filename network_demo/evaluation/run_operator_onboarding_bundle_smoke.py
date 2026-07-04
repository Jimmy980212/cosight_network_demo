from __future__ import annotations

import argparse
import json
import os
import shutil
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
from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check
from network_demo.evaluation.run_real_api_sample_onboarding_smoke import write_sample_payloads


DEFAULT_PROFILE = REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_noc_profile.env.example.json"
DEFAULT_MANIFEST = REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_onboarding_manifest.example.json"
DEFAULT_RECEIPTS = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_smoke.md"
SANITIZED_BUNDLE_DIR = "<temporary_operator_onboarding_bundle>"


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
        "# Operator Onboarding Bundle Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- bundle_status: `{report.get('bundle_status')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- manifest_ready: `{report.get('manifest_ready')}`",
        f"- sample_redaction_ready: `{report.get('sample_redaction_ready')}`",
        f"- sample_ready: `{report.get('sample_ready')}`",
        f"- reachability_ok: `{report.get('reachability_ok')}`",
        f"- blocking_items: `{report.get('blocking_items')}`",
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
        with tempfile.TemporaryDirectory(prefix="network_demo_operator_bundle_") as temp_dir:
            bundle_dir = Path(temp_dir)
            sample_dir = bundle_dir / "samples"
            receipt_dir = bundle_dir / "receipts"
            sample_dir.mkdir(parents=True)
            receipt_dir.mkdir(parents=True)
            profile_copy = bundle_dir / "operator_noc_profile.env.json"
            manifest_copy = bundle_dir / "operator_onboarding_manifest.json"
            profile_copy.write_text(profile_path.read_text(encoding="utf-8"), encoding="utf-8")
            manifest_copy.write_text(DEFAULT_MANIFEST.read_text(encoding="utf-8"), encoding="utf-8")
            shutil.copyfile(DEFAULT_RECEIPTS, receipt_dir / "noc_receipts.json")
            write_sample_payloads(sample_dir)
            with temporary_env(env):
                bundle = run_bundle_check(
                    bundle_dir=bundle_dir,
                    check_env=True,
                    require_endpoint_reachability=True,
                    include_sample_smoke_artifacts=False,
                    output_json=None,
                    output_md=None,
                )
    finally:
        _stop_server(data_server, threads[0])
        _stop_server(handoff_server, threads[1])
        _stop_server(receipt_server, threads[2])

    blocking_items = bundle.get("blocking_items", [])
    checks = {
        "bundle_checker_ran": bundle.get("status") == "failed",
        "manifest_passed": bundle.get("manifest", {}).get("ready") is True,
        "sample_redaction_passed": bundle.get("sample_redaction", {}).get("ready") is True,
        "samples_passed": bundle.get("samples", {}).get("production_sample_ready") is True,
        "endpoints_reachable": bundle.get("reachability", {}).get("ok") is True,
        "receipt_contract_passed": "noc_receipt_contract_check"
        not in bundle.get("readiness_gate", {}).get("failed_checks", []),
        "expert_feedback_missing_visible": "expert_feedback_missing" in blocking_items
        and "noc_expert_feedback_production" in bundle.get("readiness_gate", {}).get("failed_checks", []),
        "local_profile_blocked": "profile_not_production_ready" in blocking_items,
        "gate_blocks_local_bundle": "production_readiness_gate_not_applicable" in blocking_items,
        "not_production_applicable": bundle.get("production_applicable") is False,
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "bundle_status": bundle.get("status"),
        "production_applicable": bundle.get("production_applicable"),
        "bundle_dir": SANITIZED_BUNDLE_DIR,
        "profile_source": str(profile_path),
        "manifest_ready": bundle.get("manifest", {}).get("ready"),
        "sample_redaction_ready": bundle.get("sample_redaction", {}).get("ready"),
        "sample_ready": bundle.get("samples", {}).get("production_sample_ready"),
        "reachability_ok": bundle.get("reachability", {}).get("ok"),
        "blocking_items": blocking_items,
        "checks": checks,
        "profile": {
            "status": bundle.get("profile", {}).get("status"),
            "production_ready": bundle.get("profile", {}).get("production_ready"),
            "warnings": bundle.get("profile", {}).get("warnings", []),
        },
        "manifest": bundle.get("manifest", {}),
        "sample_redaction": bundle.get("sample_redaction", {}),
        "readiness_gate": bundle.get("readiness_gate", {}),
    }
    if output_json:
        _write_json(output_json, report)
    if output_md:
        _write_markdown(output_md, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test the operator onboarding bundle checker.")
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
