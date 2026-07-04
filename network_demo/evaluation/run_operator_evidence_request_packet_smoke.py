from __future__ import annotations

import json
import sys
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

from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.create_operator_evidence_request_packet import build_packet
from network_demo.evaluation.run_operator_evidence_intake_audit import run_audit as run_evidence_intake_audit


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_request_packet_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_request_packet_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Evidence Request Packet Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def _action_map(packet: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("category")): item
        for item in packet.get("request_artifacts", [])
        if isinstance(item, dict)
    }


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    run_evidence_intake_audit()
    packet = build_packet()
    actions = _action_map(packet)
    sample_payloads = actions.get("sample_payloads", {})
    owner_files = [
        Path(str(item.get("path")))
        for item in packet.get("owner_request_files", [])
        if isinstance(item, dict) and item.get("path")
    ]
    owner_categories = {
        category
        for owner in packet.get("owner_requests", [])
        if isinstance(owner, dict)
        for category in owner.get("categories", [])
    }
    checks = {
        "packet_generated": packet.get("status") == "ready_for_operator_evidence_request",
        "keeps_production_false_without_operator_evidence": (
            packet.get("production_applicable") is False
            and packet.get("external_submission_allowed") is False
        ),
        "groups_owner_requests": int(packet.get("summary", {}).get("owner_count") or 0) >= 6,
        "routes_core_categories": {
            "manifest",
            "profile",
            "sample_payloads",
            "noc_receipts",
            "noc_expert_feedback",
            "pilot_authorization",
            "production_readiness_gate",
        }.issubset(owner_categories),
        "sample_payloads_request_lists_required_datasets": set(DATASET_FILES).issubset(
            set(sample_payloads.get("required_files", []))
        ),
        "sample_payloads_validation_references_contract_check": (
            "run_operator_data_contract_check.py" in str(sample_payloads.get("validation"))
            and "--mapping-profile operator_mapping_profile_draft" in str(sample_payloads.get("validation"))
            and "--mapping-path" in str(sample_payloads.get("validation"))
        ),
        "sample_payloads_validation_references_mapping_profile_template": (
            "create_operator_mapping_profile_template.py" in str(sample_payloads.get("validation"))
            and "--base-profile operator_variant_aliases" in str(sample_payloads.get("validation"))
            and "--draft-profile-name operator_mapping_profile_draft" in str(sample_payloads.get("validation"))
        ),
        "noc_receipts_validation_references_contract_check": (
            "run_noc_receipt_contract_check.py" in str(actions.get("noc_receipts", {}).get("validation"))
        ),
        "noc_expert_feedback_validation_references_audit": (
            "run_noc_expert_feedback_audit.py"
            in str(actions.get("noc_expert_feedback", {}).get("validation"))
        ),
        "production_gate_validation_references_strict_gate": (
            "run_production_readiness_gate.py"
            in str(actions.get("production_readiness_gate", {}).get("validation"))
            and "--expert-feedback-path"
            in str(actions.get("production_readiness_gate", {}).get("validation"))
            and "--require-expert-feedback"
            in str(actions.get("production_readiness_gate", {}).get("validation"))
        ),
        "production_gate_request_lists_expert_feedback_file": (
            "noc_expert_feedback.json"
            in " ".join(str(item) for item in actions.get("production_readiness_gate", {}).get("required_files", []))
        ),
        "writes_owner_request_files": bool(owner_files) and all(path.exists() for path in owner_files),
        "exposes_safety_boundary": (
            packet.get("safety_boundary", {}).get("no_raw_sensitive_data") is True
            and packet.get("safety_boundary", {}).get(
                "external_submission_blocked_until_production_gate"
            )
            is True
            and packet.get("safety_boundary", {}).get(
                "high_risk_actions_require_manual_or_dry_run"
            )
            is True
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "packet_status": packet.get("status"),
        "owner_count": packet.get("summary", {}).get("owner_count"),
        "action_count": packet.get("summary", {}).get("action_count"),
        "dataset_request_count": packet.get("summary", {}).get("dataset_request_count"),
        "owner_request_files": [str(path) for path in owner_files],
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
