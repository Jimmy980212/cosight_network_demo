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
from network_demo.evaluation.create_operator_onboarding_bundle_template import (
    REQUIRED_PILOT_AUTHORIZATION_FILES,
    REQUIRED_RECEIPT_SAMPLE_FILES,
)
from network_demo.evaluation.create_noc_pilot_handoff_checklist import build_checklist


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_handoff_checklist_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_handoff_checklist_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Pilot Handoff Checklist Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- checklist_status: `{report.get('checklist_status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    checklist = build_checklist()
    open_item_names = {
        item.get("name")
        for item in checklist.get("open_items", [])
        if isinstance(item, dict)
    }
    command_names = {
        item.get("name")
        for item in checklist.get("validation_commands", [])
        if isinstance(item, dict)
    }
    template_files = checklist.get("template_artifacts", {}).get("files_present", {})
    production_gate_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "production_readiness_gate"
        ),
        "",
    )
    evidence_pack_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "noc_pilot_evidence_pack"
        ),
        "",
    )
    pilot_authorization_check_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "pilot_authorization_check"
        ),
        "",
    )
    operator_evidence_audit_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "operator_evidence_intake_audit"
        ),
        "",
    )
    operator_evidence_audit_strict_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "operator_evidence_intake_audit_strict"
        ),
        "",
    )
    noc_expert_feedback_audit_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "noc_expert_feedback_audit"
        ),
        "",
    )
    operator_mapping_profile_template_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "operator_mapping_profile_template"
        ),
        "",
    )
    operator_data_contract_check_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "operator_data_contract_check"
        ),
        "",
    )
    rehearsal_bundle_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "create_noc_pilot_rehearsal_bundle"
        ),
        "",
    )
    controlled_pilot_acceptance_command = next(
        (
            item.get("command", "")
            for item in checklist.get("validation_commands", [])
            if isinstance(item, dict) and item.get("name") == "controlled_pilot_acceptance"
        ),
        "",
    )
    evidence_pack_uses_authorization_file = "--pilot-authorization-path" in evidence_pack_command
    evidence_pack_uses_authorization_flags = (
        "--pilot-approval-id" in evidence_pack_command
        and "--pilot-window-start" in evidence_pack_command
        and "--pilot-window-end" in evidence_pack_command
        and "--pilot-approver" in evidence_pack_command
    )

    checks = {
        "checklist_generated": checklist.get("status") == "ready_for_operator_handoff",
        "keeps_production_false_without_operator_inputs": checklist.get("production_applicable") is False,
        "keeps_rehearsal_ready": checklist.get("rehearsal_ready") is True,
        "tracks_real_profile_open_item": "real_operator_profile" in open_item_names,
        "tracks_sample_mapping_open_item": "operator_sample_mapping" in open_item_names,
        "tracks_expert_feedback_gate_open_item": "noc_expert_feedback_production" in open_item_names,
        "lists_all_required_samples": set(DATASET_FILES) == set(checklist.get("required_sample_files", [])),
        "template_lists_receipt_sample": set(REQUIRED_RECEIPT_SAMPLE_FILES)
        == set(checklist.get("template_artifacts", {}).get("required_receipt_sample_files", [])),
        "template_lists_pilot_authorization": set(REQUIRED_PILOT_AUTHORIZATION_FILES)
        == set(checklist.get("template_artifacts", {}).get("required_pilot_authorization_files", [])),
        "template_includes_receipts_readme": any(
            str(path).endswith("receipts\\README.md") and exists is True
            for path, exists in template_files.items()
        ),
        "template_includes_pilot_authorization_file": any(
            str(path).endswith("pilot_authorization.json") and exists is True
            for path, exists in template_files.items()
        ),
        "has_operator_inputs": len(checklist.get("operator_required_inputs", [])) >= 5,
        "lists_noc_expert_feedback_input": any(
            item.get("name") == "operator_approved_noc_expert_feedback"
            for item in checklist.get("operator_required_inputs", [])
            if isinstance(item, dict)
        ),
        "has_validation_commands": {
            "create_bundle_template",
            "create_noc_pilot_rehearsal_bundle",
            "validate_bundle",
            "operator_evidence_intake_audit",
            "operator_evidence_intake_audit_strict",
            "noc_expert_feedback_audit",
            "operator_data_contract",
            "operator_mapping_profile_template",
            "operator_data_contract_check",
            "noc_receipt_contract",
            "noc_receipt_contract_check",
            "production_readiness_receipt_edge_case_smoke",
            "pilot_authorization_check",
            "production_readiness_gate",
            "noc_pilot_evidence_pack",
            "controlled_pilot_acceptance",
            "production_like_demo",
        }.issubset(command_names),
        "links_operator_evidence_audit": checklist.get("operator_evidence_audit_artifact", {}).get("json_exists")
        is True
        and checklist.get("operator_evidence_audit_artifact", {}).get("markdown_exists") is True,
        "links_operator_data_contract": checklist.get("data_contract_artifact", {}).get("json_exists")
        is True
        and checklist.get("data_contract_artifact", {}).get("markdown_exists") is True,
        "links_noc_receipt_contract": checklist.get("receipt_contract_artifact", {}).get("json_exists")
        is True
        and checklist.get("receipt_contract_artifact", {}).get("markdown_exists") is True,
        "links_receipt_gate_edge_smoke": checklist.get("receipt_gate_edge_smoke_artifact", {}).get("json_exists")
        is True
        and checklist.get("receipt_gate_edge_smoke_artifact", {}).get("markdown_exists") is True,
        "links_noc_expert_feedback_audit": checklist.get(
            "expert_feedback_audit_artifact", {}
        ).get("json_exists")
        is True
        and checklist.get("expert_feedback_audit_artifact", {}).get("markdown_exists") is True,
        "production_gate_requires_external_evidence": (
            "--require-production-profile" in production_gate_command
            and "--require-endpoint-reachability" in production_gate_command
            and "--require-sample-dir" in production_gate_command
            and "--receipt-sample-path" in production_gate_command
            and "--require-receipt-sample" in production_gate_command
            and "--expert-feedback-path" in production_gate_command
            and "--require-expert-feedback" in production_gate_command
            and "--sample-profile operator_mapping_profile_draft" in production_gate_command
            and "--sample-mapping-path" in production_gate_command
            and "operator_mapping_profile.draft.json" in production_gate_command
        ),
        "operator_mapping_profile_template_precedes_contract_check": (
            "create_operator_mapping_profile_template.py" in operator_mapping_profile_template_command
            and "--base-profile operator_variant_aliases" in operator_mapping_profile_template_command
            and "--draft-profile-name operator_mapping_profile_draft"
            in operator_mapping_profile_template_command
            and "operator_mapping_profile.draft.json" in operator_mapping_profile_template_command
            and "run_operator_data_contract_check.py" in operator_data_contract_check_command
            and "--mapping-profile operator_mapping_profile_draft" in operator_data_contract_check_command
            and "--mapping-path" in operator_data_contract_check_command
            and "operator_mapping_profile.draft.json" in operator_data_contract_check_command
        ),
        "pilot_authorization_check_requires_authorization_file": (
            "--authorization-path" in pilot_authorization_check_command
            and "pilot_authorization.json" in pilot_authorization_check_command
            and "--allow-external-submission" in pilot_authorization_check_command
        ),
        "operator_evidence_audit_requires_core_inputs": (
            "run_operator_evidence_intake_audit.py" in operator_evidence_audit_command
            and "--profile" in operator_evidence_audit_command
            and "--sample-dir" in operator_evidence_audit_command
            and "--receipt-sample-path" in operator_evidence_audit_command
            and "--expert-feedback-path" in operator_evidence_audit_command
            and "--pilot-authorization-path" in operator_evidence_audit_command
            and "--check-env" in operator_evidence_audit_command
        ),
        "operator_evidence_audit_strict_fails_on_gaps": (
            "run_operator_evidence_intake_audit.py" in operator_evidence_audit_strict_command
            and "--profile" in operator_evidence_audit_strict_command
            and "--sample-dir" in operator_evidence_audit_strict_command
            and "--receipt-sample-path" in operator_evidence_audit_strict_command
            and "--expert-feedback-path" in operator_evidence_audit_strict_command
            and "--pilot-authorization-path" in operator_evidence_audit_strict_command
            and "--check-env" in operator_evidence_audit_strict_command
            and "--fail-on-gaps" in operator_evidence_audit_strict_command
        ),
        "noc_expert_feedback_audit_requires_production_feedback": (
            "run_noc_expert_feedback_audit.py" in noc_expert_feedback_audit_command
            and "--feedback-path" in noc_expert_feedback_audit_command
            and "--require-production-feedback" in noc_expert_feedback_audit_command
        ),
        "includes_rehearsal_bundle_command": (
            "create_noc_pilot_rehearsal_bundle.py" in rehearsal_bundle_command
            and "--force" in rehearsal_bundle_command
        ),
        "evidence_pack_requires_external_submission_confirmation": (
            "--run-demo" in evidence_pack_command
            and "--allow-external-submission" in evidence_pack_command
        ),
        "evidence_pack_requires_pilot_authorization_metadata": (
            evidence_pack_uses_authorization_file or evidence_pack_uses_authorization_flags
        ),
        "evidence_pack_accepts_pilot_authorization_file": (
            evidence_pack_uses_authorization_file
        ),
        "controlled_pilot_acceptance_requires_full_external_evidence": (
            "run_controlled_pilot_acceptance.py" in controlled_pilot_acceptance_command
            and "--profile" in controlled_pilot_acceptance_command
            and "--sample-dir" in controlled_pilot_acceptance_command
            and "--receipt-sample-path" in controlled_pilot_acceptance_command
            and "--expert-feedback-path" in controlled_pilot_acceptance_command
            and "--pilot-authorization-path" in controlled_pilot_acceptance_command
            and "--run-demo" in controlled_pilot_acceptance_command
            and "--allow-external-submission" in controlled_pilot_acceptance_command
        ),
        "acceptance_requires_production_applicability_blockers_cleared": (
            "production_readiness_gate.production_applicability_blockers_cleared=true"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_operator_evidence_audit": (
            "operator_evidence_intake_audit.ready=true"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_operator_evidence_strict_gate": (
            "operator_evidence_intake_audit_strict exits 0 before pilot execution"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_operator_evidence_gap_report": (
            "operator_evidence_intake_audit lists missing/invalid profile, samples, receipts, and authorization before pilot"
            in checklist.get("acceptance_criteria", [])
            or "operator_evidence_intake_audit lists missing/invalid profile, samples, receipts, expert feedback, and authorization before pilot"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_noc_expert_feedback": (
            "noc_expert_feedback_audit.production_feedback_evidence=true"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_pilot_authorization": (
            "production-like demo requires --allow-external-submission plus pilot_authorization.json or equivalent pilot approval metadata"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_pilot_authorization_check": (
            "pilot_authorization_check.status=ok"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_receipt_contract": (
            "noc_receipt_contract_check.closeout_ready=true"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_receipt_gate_edges": (
            "production_readiness_receipt_edge_case_smoke.status=ok"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_requires_controlled_pilot_go_no_go": (
            "controlled_pilot_acceptance.status=controlled_pilot_ready before claiming an operator-facing pilot"
            in checklist.get("acceptance_criteria", [])
        ),
        "acceptance_blocks_rehearsal_only_materials": (
            "controlled_pilot_acceptance blocks rehearsal-only bundles and authorization-only inputs"
            in checklist.get("acceptance_criteria", [])
        ),
    }

    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "checklist_status": checklist.get("status"),
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "open_items": sorted(name for name in open_item_names if name),
        "required_sample_files": list(DATASET_FILES),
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
