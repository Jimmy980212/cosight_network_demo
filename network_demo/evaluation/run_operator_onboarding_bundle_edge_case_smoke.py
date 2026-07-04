from __future__ import annotations

import json
import sys
import tempfile
from copy import deepcopy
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

from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check
from network_demo.evaluation.run_operator_onboarding_bundle_smoke import DEFAULT_MANIFEST, DEFAULT_PROFILE
from network_demo.evaluation.run_real_api_sample_onboarding_smoke import write_sample_payloads


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_edge_case_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_edge_case_smoke.md"
SANITIZED_BUNDLE_DIR = "<temporary_operator_onboarding_bundle>"


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def _prepare_bundle(bundle_dir: Path, manifest: dict[str, Any] | None) -> None:
    sample_dir = bundle_dir / "samples"
    sample_dir.mkdir(parents=True)
    (bundle_dir / "operator_noc_profile.env.json").write_text(
        DEFAULT_PROFILE.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    if manifest is not None:
        (bundle_dir / "operator_onboarding_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    write_sample_payloads(sample_dir)


def _write_bad_receipt_sample(bundle_dir: Path) -> None:
    receipt_dir = bundle_dir / "receipts"
    receipt_dir.mkdir(parents=True)
    payload = {
        "incident_id": "INC-BAD-BUNDLE-RECEIPT",
        "source_system": "mock_bad_receipt",
        "captured_at": "2026-06-17 11:05:00",
        "work_order_receipts": [
            {
                "receipt_id": "R-WO-BUNDLE-BAD-001",
                "external_ticket_id": "NOC-WO-BUNDLE-BAD-001",
                "execution_status": "executed",
                "owner_acknowledgement": True,
            }
        ],
        "approval_receipts": [],
        "verification_receipts": [],
    }
    (receipt_dir / "noc_receipts.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _bundle_report(bundle_dir: Path) -> dict[str, Any]:
    return run_bundle_check(
        bundle_dir=bundle_dir,
        check_env=False,
        require_endpoint_reachability=False,
        include_sample_smoke_artifacts=False,
        output_json=None,
        output_md=None,
    )


def _case_summary(
    name: str,
    expected: str,
    report: dict[str, Any],
    extra_ok: bool,
    required_blocking_item: str = "manifest_not_ready",
) -> dict[str, Any]:
    manifest = report.get("manifest", {})
    sample_redaction = report.get("sample_redaction", {})
    receipts = report.get("receipts", {})
    blocking_items = report.get("blocking_items", [])
    ok = required_blocking_item in blocking_items and extra_ok
    if required_blocking_item == "manifest_not_ready":
        ok = ok and manifest.get("ready") is not True
    return {
        "case": name,
        "status": "ok" if ok else "failed",
        "expected": expected,
        "bundle_status": report.get("status"),
        "blocking_items": report.get("blocking_items", []),
        "manifest": {
            "status": manifest.get("status"),
            "ready": manifest.get("ready"),
            "errors": manifest.get("errors", []),
            "warnings": manifest.get("warnings", []),
        },
        "sample_redaction": {
            "status": sample_redaction.get("status"),
            "ready": sample_redaction.get("ready"),
            "finding_count": sample_redaction.get("finding_count"),
            "findings": sample_redaction.get("findings", []),
        },
        "sample_ready": report.get("samples", {}).get("production_sample_ready"),
        "receipts": {
            "status": receipts.get("status"),
            "ready": receipts.get("ready"),
            "contract_ready": receipts.get("contract_ready"),
            "closeout_ready": receipts.get("closeout_ready"),
            "top_level_errors": receipts.get("top_level_errors", []),
            "blocked_incidents": receipts.get("blocked_incidents", []),
        },
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Onboarding Bundle Edge Case Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- case_count: `{report.get('case_count')}`",
        f"- failed_cases: `{report.get('failed_cases')}`",
        "",
        "## Cases",
        "",
    ]
    for item in report.get("cases", []):
        lines.append(
            f"- `{item.get('case')}`: status=`{item.get('status')}`, blocking_items=`{item.get('blocking_items')}`"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    base_manifest = _load_json(DEFAULT_MANIFEST)
    cases: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="network_demo_operator_bundle_missing_manifest_") as temp_dir:
        bundle_dir = Path(temp_dir)
        _prepare_bundle(bundle_dir, manifest=None)
        report = _bundle_report(bundle_dir)
        cases.append(
            _case_summary(
                "missing_manifest",
                "bundle check fails when operator_onboarding_manifest.json is missing",
                report,
                "manifest_missing" in report.get("manifest", {}).get("errors", []),
            )
        )

    with tempfile.TemporaryDirectory(prefix="network_demo_operator_bundle_bad_manifest_") as temp_dir:
        bundle_dir = Path(temp_dir)
        bad_manifest = deepcopy(base_manifest)
        bad_manifest["health_check_policy"]["allowed_methods"] = ["GET", "POST"]
        _prepare_bundle(bundle_dir, manifest=bad_manifest)
        report = _bundle_report(bundle_dir)
        manifest_errors = report.get("manifest", {}).get("errors", [])
        cases.append(
            _case_summary(
                "unsafe_health_method",
                "bundle check fails when manifest allows a mutating health-check method",
                report,
                any("unsafe_POST" in str(error) for error in manifest_errors),
            )
        )

    with tempfile.TemporaryDirectory(prefix="network_demo_operator_bundle_leaky_samples_") as temp_dir:
        bundle_dir = Path(temp_dir)
        _prepare_bundle(bundle_dir, manifest=base_manifest)
        tickets_path = bundle_dir / "samples" / "tickets.json"
        tickets = _load_json(tickets_path)
        tickets["api_key"] = "operator-real-secret-value"
        tickets["support_email"] = "noc.owner@example.com"
        tickets["raw_subscriber_trace"] = {
            "imsi": "460001234567890",
            "imei": "861234567890123",
            "access_mac": "AA:BB:CC:DD:EE:FF",
            "user_plane_ipv6": "2409:8a20:1234:5678::1",
            "source_host": "oss-core.prod.operator.internal",
            "site_latitude": 32.0617,
            "site_longitude": 118.7778,
            "site_address": "南京市鼓楼区中山北路 99 号",
        }
        tickets_path.write_text(json.dumps(tickets, ensure_ascii=False, indent=2), encoding="utf-8")
        report = _bundle_report(bundle_dir)
        findings = report.get("sample_redaction", {}).get("findings", [])
        finding_kinds = {item.get("kind") for item in findings}
        cases.append(
            _case_summary(
                "sample_redaction_leak",
                "bundle check fails when sanitized samples contain secrets, contact data, subscriber identifiers, MAC/IP, internal hostnames, or precise location data",
                report,
                "sample_redaction_not_ready" in report.get("blocking_items", [])
                and {
                    "sensitive_key_value",
                    "email_like_value",
                    "subscriber_identifier_like_value",
                    "mac_like_value",
                    "ipv6_like_value",
                    "internal_host_like_value",
                    "location_like_value",
                }.issubset(finding_kinds)
                and "operator_sample_redaction" in report.get("readiness_gate", {}).get("failed_checks", []),
                required_blocking_item="sample_redaction_not_ready",
            )
        )

    with tempfile.TemporaryDirectory(prefix="network_demo_operator_bundle_missing_receipt_") as temp_dir:
        bundle_dir = Path(temp_dir)
        _prepare_bundle(bundle_dir, manifest=base_manifest)
        report = _bundle_report(bundle_dir)
        cases.append(
            _case_summary(
                "missing_receipt_sample",
                "bundle check blocks pilot onboarding when no external NOC receipt sample is supplied",
                report,
                "noc_receipt_contract_check" in report.get("readiness_gate", {}).get("failed_checks", []),
                required_blocking_item="receipt_sample_missing",
            )
        )

    with tempfile.TemporaryDirectory(prefix="network_demo_operator_bundle_bad_receipt_") as temp_dir:
        bundle_dir = Path(temp_dir)
        _prepare_bundle(bundle_dir, manifest=base_manifest)
        _write_bad_receipt_sample(bundle_dir)
        report = _bundle_report(bundle_dir)
        receipts = report.get("receipts", {})
        cases.append(
            _case_summary(
                "bad_receipt_sample",
                "bundle check blocks pilot onboarding when external NOC receipt sample violates the contract",
                report,
                receipts.get("status") == "failed"
                and receipts.get("ready") is False
                and "noc_receipt_contract_check" in report.get("readiness_gate", {}).get("failed_checks", []),
                required_blocking_item="receipt_sample_not_ready",
            )
        )

    failed_cases = [item["case"] for item in cases if item.get("status") != "ok"]
    report = {
        "status": "ok" if not failed_cases else "failed",
        "bundle_dir": SANITIZED_BUNDLE_DIR,
        "case_count": len(cases),
        "failed_cases": failed_cases,
        "cases": cases,
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    report = run_smoke()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
