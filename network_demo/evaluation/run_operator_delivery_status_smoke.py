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
from network_demo.evaluation.create_operator_delivery_status import build_status


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_delivery_status_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_delivery_status_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Delivery Status Smoke",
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


def _artifact_names(status: dict[str, Any]) -> set[str]:
    return {
        str(item.get("name"))
        for item in status.get("artifact_inventory", [])
        if isinstance(item, dict)
    }


def _validation_names(status: dict[str, Any]) -> set[str]:
    return {
        str(item.get("name"))
        for item in status.get("validation_commands", [])
        if isinstance(item, dict)
    }


def _ambiguous_production_gate_commands(status: dict[str, Any]) -> list[dict[str, Any]]:
    ambiguous = []
    for item in status.get("validation_commands", []):
        if not isinstance(item, dict):
            continue
        command = str(item.get("command") or "")
        if (
            item.get("name") == "production_readiness_gate"
            and "run_production_readiness_gate.py" in command
            and "--production-profile" in command
            and "--require-expert-feedback" not in command
        ):
            ambiguous.append(item)
    return ambiguous


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    status = build_status()
    go_no_go = status.get("go_no_go", {})
    blockers = status.get("blockers", {})
    datasets = status.get("required_file_checklist", {}).get("dataset_samples", [])
    sample_matrix = status.get("required_file_checklist", {}).get("operator_sample_quality_matrix", {})
    blocked_commands = status.get("blocked_until_operator_evidence", [])
    run_now = status.get("run_now", [])
    actor_runtime = status.get("platform_actor_runtime", {})
    artifact_names = _artifact_names(status)
    validation_names = _validation_names(status)
    ambiguous_gate_commands = _ambiguous_production_gate_commands(status)
    required_artifacts = {
        "production_readiness_gate",
        "controlled_pilot_preflight",
        "controlled_pilot_acceptance",
        "operator_evidence_intake_audit",
        "operator_evidence_request_packet",
        "operator_sample_quality_matrix",
        "operator_onboarding_bundle_check",
        "noc_pilot_evidence_pack",
        "noc_pilot_evidence_archive",
        "judge_walkthrough",
        "competition_storyboard",
        "judging_rubric_mapping",
        "safety_and_governance",
        "demo_script_3min",
        "presentation_artifacts_smoke",
        "platform_actor_smoke",
    }
    required_validation = {
        "operator_delivery_status",
        "operator_delivery_status_smoke",
        "presentation_artifacts_smoke",
        "operator_sample_quality_matrix",
        "operator_sample_quality_matrix_smoke",
        "operator_mapping_profile_template",
        "operator_mapping_profile_template_smoke",
        "controlled_pilot_preflight",
        "controlled_pilot_preflight_smoke",
        "operator_evidence_intake_audit",
        "operator_onboarding_bundle_check",
        "production_readiness_gate_profile_receipt_check",
        "strict_production_gate",
        "platform_actor_smoke",
    }
    checks = {
        "status_generated": status.get("status")
        in {
            "waiting_for_operator_evidence",
            "controlled_pilot_ready",
            "external_submission_authorized",
        },
        "keeps_production_false_without_operator_evidence": (
            status.get("production_applicable") is False
            and status.get("external_submission_allowed") is False
            and go_no_go.get("operator_evidence_ready") is False
        ),
        "tracks_go_no_go_boundary": (
            go_no_go.get("rehearsal_ready") is True
            and go_no_go.get("production_gate_ready") is False
            and go_no_go.get("external_submission_allowed") is False
            and go_no_go.get("current_phase") == "waiting_for_operator_evidence"
        ),
        "surfaces_expected_gate_warnings": {
            "real_operator_profile",
            "operator_sample_mapping",
            "noc_receipt_contract_check",
            "noc_expert_feedback_production",
        }.issubset(set(go_no_go.get("failed_gate_items", []))),
        "surfaces_noc_expert_feedback_blocker": (
            "noc_expert_feedback" in blockers.get("items", [])
            and "noc_expert_feedback"
            in blockers.get("operator_evidence_blocked_categories", [])
        ),
        "owner_progress_present": (
            int(status.get("owner_count") or 0) >= 1
            and any(
                item.get("state") == "blocked"
                for item in status.get("owner_progress", [])
                if isinstance(item, dict)
            )
        ),
        "owner_progress_has_machine_owner": (
            int(status.get("owner_count") or 0) >= 1
            and all(
                bool(str(item.get("owner") or "").strip())
                for item in status.get("owner_progress", [])
                if isinstance(item, dict)
            )
            and all(
                item.get("owner") == item.get("owner_hint")
                for item in status.get("owner_progress", [])
                if isinstance(item, dict)
            )
        ),
        "dataset_checklist_complete": (
            len(datasets) == len(DATASET_FILES)
            and {item.get("file") for item in datasets if isinstance(item, dict)}
            == set(DATASET_FILES)
        ),
        "blockers_include_operator_evidence": (
            int(blockers.get("count") or 0) >= 4
            and "real_operator_profile" in blockers.get("items", [])
            and "operator_sample_mapping" in blockers.get("items", [])
            and "noc_receipt_contract_check" in blockers.get("items", [])
            and "noc_expert_feedback" in blockers.get("items", [])
            and "noc_expert_feedback_production" in blockers.get("items", [])
        ),
        "separates_runnable_from_blocked_work": (
            any(item.get("name") == "platform_actor_smoke" for item in run_now)
            and any(item.get("name") == "controlled_pilot_preflight" for item in run_now)
            and any(item.get("name") == "strict_production_gate" for item in blocked_commands)
            and any(item.get("name") == "noc_expert_feedback_audit" for item in blocked_commands)
            and any(item.get("name") == "external_submission_demo" for item in blocked_commands)
        ),
        "blocked_commands_require_expert_feedback": (
            any(
                item.get("name") == "strict_production_gate"
                and "operator_approved_noc_expert_feedback" in item.get("requires", [])
                and "--expert-feedback-path" in item.get("command", "")
                and "--require-expert-feedback" in item.get("command", "")
                for item in blocked_commands
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "noc_expert_feedback_audit"
                and "run_noc_expert_feedback_audit.py" in item.get("command", "")
                and "--require-production-feedback" in item.get("command", "")
                for item in blocked_commands
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "controlled_pilot_acceptance"
                and "--expert-feedback-path" in item.get("command", "")
                for item in blocked_commands
                if isinstance(item, dict)
            )
        ),
        "artifact_inventory_complete": required_artifacts.issubset(artifact_names),
        "validation_commands_include_status": required_validation.issubset(validation_names),
        "presentation_artifacts_smoke_indexed": (
            "presentation_artifacts_smoke" in artifact_names
            and "presentation_artifacts_smoke" in validation_names
            and status.get("presentation_artifacts", {}).get("status") == "ok"
            and status.get("presentation_artifacts", {}).get("production_applicable") is False
            and status.get("presentation_artifacts", {}).get("checks", {}).get(
                "all_docs_reference_incident_evidence_graph"
            )
            is True
            and status.get("presentation_artifacts", {}).get("checks", {}).get(
                "all_docs_state_production_boundary"
            )
            is True
        ),
        "validation_commands_separate_profile_check_from_strict_gate": (
            not ambiguous_gate_commands
            and any(
                item.get("name") == "production_readiness_gate_profile_receipt_check"
                and "run_production_readiness_gate.py" in item.get("command", "")
                and "--production-profile" in item.get("command", "")
                and "--require-expert-feedback" not in item.get("command", "")
                for item in status.get("validation_commands", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "strict_production_gate"
                and "run_production_readiness_gate.py" in item.get("command", "")
                and "--production-profile" in item.get("command", "")
                and "--expert-feedback-path" in item.get("command", "")
                and "--require-expert-feedback" in item.get("command", "")
                for item in status.get("validation_commands", [])
                if isinstance(item, dict)
            )
        ),
        "validation_commands_include_mapping_profile_template": (
            any(
                item.get("name") == "operator_mapping_profile_template"
                and "create_operator_mapping_profile_template.py" in item.get("command", "")
                and "--base-profile operator_variant_aliases" in item.get("command", "")
                and "--draft-profile-name operator_mapping_profile_draft" in item.get("command", "")
                and "operator_mapping_profile.draft.json" in item.get("command", "")
                for item in status.get("validation_commands", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "strict_production_gate"
                and "--sample-profile operator_mapping_profile_draft" in item.get("command", "")
                and "--sample-mapping-path" in item.get("command", "")
                and "operator_mapping_profile.draft.json" in item.get("command", "")
                for item in blocked_commands
                if isinstance(item, dict)
            )
        ),
        "sample_quality_matrix_visible": (
            sample_matrix.get("status") in {"waiting_for_operator_samples", "blocked", "ready", "missing"}
            and isinstance(sample_matrix.get("go_no_go"), dict)
            and isinstance(sample_matrix.get("summary"), dict)
        ),
        "platform_actor_runtime_marked_rehearsal_only": (
            actor_runtime.get("production_evidence") is False
            and "mock services only" in str(actor_runtime.get("evidence_boundary_note"))
        ),
        "evidence_boundary_is_explicit": (
            status.get("evidence_boundary", {}).get("local_rehearsal_is_not_production_evidence")
            is True
            and status.get("evidence_boundary", {}).get(
                "external_submission_requires_operator_authorization"
            )
            is True
            and status.get("evidence_boundary", {}).get(
                "high_risk_actions_remain_manual_or_dry_run"
            )
            is True
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "delivery_status": status.get("status"),
        "production_applicable": status.get("production_applicable"),
        "external_submission_allowed": status.get("external_submission_allowed"),
        "owner_count": status.get("owner_count"),
        "dataset_count": len(datasets),
        "blocker_count": blockers.get("count"),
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
