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

from network_demo.evaluation.create_noc_pilot_evidence_archive import build_archive
from network_demo.evaluation.create_operator_delivery_status import build_status
from network_demo.evaluation.run_controlled_pilot_preflight import run_preflight


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_archive_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_archive_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Pilot Evidence Archive Smoke",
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


def _artifact_names(archive: dict[str, Any]) -> set[str]:
    return {
        str(item.get("name"))
        for item in archive.get("artifact_index", [])
        if isinstance(item, dict)
    }


def _artifact_by_name(archive: dict[str, Any], name: str) -> dict[str, Any]:
    for item in archive.get("artifact_index", []):
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return {}


def _category_gap(archive: dict[str, Any], name: str) -> dict[str, Any]:
    for item in archive.get("operator_evidence_gaps", {}).get("category_gaps", []):
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return {}


def _ambiguous_production_gate_commands(archive: dict[str, Any]) -> list[dict[str, Any]]:
    ambiguous = []
    for item in archive.get("validation_commands", []):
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
    run_preflight()
    build_status()
    archive = build_archive()
    artifact_names = _artifact_names(archive)
    required_artifacts = {
        "scorecard",
        "competition_manifest",
        "competition_report",
        "competition_dashboard",
        "judge_walkthrough",
        "competition_storyboard",
        "judging_rubric_mapping",
        "safety_and_governance",
        "demo_script_3min",
        "presentation_artifacts_smoke",
        "replay_trace",
        "production_readiness_gate",
        "controlled_pilot_preflight",
        "controlled_pilot_acceptance",
        "operator_evidence_intake_audit",
        "operator_evidence_request_packet",
        "operator_delivery_status",
        "operator_data_contract_check",
        "operator_sample_quality_matrix",
        "operator_mapping_profile_template_smoke",
        "incident_evidence_graph_smoke",
        "noc_pilot_handoff_checklist",
        "noc_pilot_evidence_pack",
        "noc_pilot_runbook",
        "platform_actor_real_api_runtime",
        "platform_actor_real_api_profile",
        "noc_handoff_outbox",
        "local_replay_receipts",
        "real_operator_profile",
        "operator_payload_samples",
        "external_noc_receipt_samples",
        "operator_approved_noc_expert_feedback",
        "pilot_authorization",
    }
    metrics = archive.get("business_metrics", {})
    gaps = archive.get("operator_evidence_gaps", {})
    action_queue = {
        item.get("category"): item
        for item in gaps.get("owner_action_queue", [])
        if isinstance(item, dict)
    }
    contract = archive.get("operator_data_contract_diagnostics", {})
    authorization_scope = archive.get("pilot_authorization_scope", {})
    platform_actor_runtime = archive.get("platform_actor_runtime", {})
    incident_evidence_graph = archive.get("incident_evidence_graph", {})
    sample_payload_gap = _category_gap(archive, "sample_payloads")
    go_no_go = archive.get("go_no_go", {})
    ambiguous_gate_commands = _ambiguous_production_gate_commands(archive)
    local_artifacts_not_production = all(
        _artifact_by_name(archive, name).get("production_evidence") is False
        for name in (
            "scorecard",
            "competition_manifest",
            "noc_handoff_outbox",
            "local_replay_receipts",
            "platform_actor_real_api_runtime",
            "platform_actor_real_api_profile",
            "operator_delivery_status",
            "controlled_pilot_preflight",
        )
    )
    checks = {
        "archive_generated": archive.get("status") == "ready_for_operator_handoff_archive",
        "archive_excludes_self_referential_gate_check": (
            go_no_go.get("baseline_rehearsal_ready") is True
            and "noc_pilot_evidence_archive_smoke"
            in go_no_go.get("self_referential_gate_checks_excluded", [])
            and "noc_pilot_evidence_archive_smoke"
            not in go_no_go.get("failed_gate_items", [])
            and isinstance(
                go_no_go.get("blocking_failed_gate_errors_without_self_reference"),
                list,
            )
        ),
        "keeps_production_false_without_operator_evidence": (
            archive.get("production_applicable") is False
            and archive.get("external_submission_allowed") is False
            and go_no_go.get("operator_external_evidence_ready") is False
        ),
        "indexes_core_artifacts": required_artifacts.issubset(artifact_names),
        "indexes_presentation_artifacts_smoke": (
            _artifact_by_name(archive, "presentation_artifacts_smoke").get("exists") is True
            and _artifact_by_name(archive, "presentation_artifacts_smoke").get("artifact_type") == "gate"
            and _artifact_by_name(archive, "presentation_artifacts_smoke")
            .get("details", {})
            .get("status")
            == "ok"
            and any(
                item.get("name") == "presentation_artifacts_smoke"
                and "run_presentation_artifacts_smoke.py" in str(item.get("command", ""))
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
        ),
        "indexes_handoff_outbox_and_receipts": (
            archive.get("handoff_outbox", {}).get("exists") is True
            and archive.get("handoff_outbox", {}).get("incident_count", 0) >= 1
            and _artifact_by_name(archive, "local_replay_receipts").get("exists") is True
        ),
        "exposes_scorecard_business_metrics": (
            int(metrics.get("scenario_count") or 0) >= 10
            and int(metrics.get("mcp_servers") or 0) >= 8
            and int(metrics.get("available_tool_count") or 0) >= 40
            and int(metrics.get("affected_users_total") or 0) > 0
            and int(metrics.get("mttr_saved_minutes_total") or 0) > 0
        ),
        "exposes_operator_gap_counts": (
            int(gaps.get("category_gap_count") or 0) >= 1
            and int(gaps.get("dataset_gap_count") or 0) >= 1
        ),
        "exposes_operator_contract_diagnostics": (
            contract.get("status") in {"ok", "failed", "missing"}
            and isinstance(contract.get("failure_category_counts"), dict)
            and isinstance(contract.get("warning_category_counts"), dict)
            and bool(contract.get("next_best_action"))
            and _artifact_by_name(archive, "operator_data_contract_check").get("exists") is True
        ),
        "exposes_operator_sample_quality_matrix": (
            _artifact_by_name(archive, "operator_sample_quality_matrix").get("exists") is True
            and isinstance(contract.get("operator_sample_quality_matrix"), dict)
            and contract.get("operator_sample_quality_matrix", {}).get("status")
            in {"waiting_for_operator_samples", "blocked", "ready", "missing"}
            and isinstance(contract.get("operator_sample_quality_matrix", {}).get("go_no_go"), dict)
        ),
        "indexes_operator_mapping_profile_template_smoke": (
            _artifact_by_name(archive, "operator_mapping_profile_template_smoke").get("exists") is True
            and _artifact_by_name(archive, "operator_mapping_profile_template_smoke").get("artifact_type")
            == "gate"
            and _artifact_by_name(archive, "operator_mapping_profile_template_smoke")
            .get("details", {})
            .get("status")
            in {"ok", "failed"}
        ),
        "contract_diagnostics_declares_evidence_boundary": (
            contract.get("readiness_scope")
            in {"local_canonical_rehearsal", "operator_external_samples", "operator_sample_check_pending"}
            and isinstance(contract.get("production_evidence"), bool)
            and isinstance(contract.get("external_sample_ready"), bool)
            and bool(contract.get("evidence_boundary_note"))
        ),
        "canonical_contract_not_production_evidence_without_operator_samples": (
            contract.get("sample_mode") == "canonical"
            and contract.get("status") == "ok"
            and contract.get("readiness_scope") == "local_canonical_rehearsal"
            and contract.get("production_evidence") is False
            and contract.get("external_sample_ready") is False
        ),
        "contract_diagnostics_cross_references_sample_gap": (
            contract.get("external_sample_gap", {}).get("source")
            == "operator_evidence_gaps.category_gaps.sample_payloads"
            and contract.get("external_sample_gap", {}).get("open_items")
            == sample_payload_gap.get("open_items")
        ),
        "contract_diagnostics_exposes_sample_quality_summary": (
            isinstance(contract.get("external_sample_gap", {}).get("quality_summary"), dict)
            and isinstance(contract.get("external_sample_gap", {}).get("quality_open_items"), list)
            and isinstance(contract.get("sample_quality_summary"), dict)
            and isinstance(contract.get("sample_quality_open_items"), list)
        ),
        "operator_gap_preserves_contract_missing_file": (
            "contract_missing_file" in sample_payload_gap.get("open_items", [])
        ),
        "operator_gap_preserves_owner_action_queue": (
            "run_operator_data_contract_check.py"
            in str(action_queue.get("sample_payloads", {}).get("recommended_validation", ""))
            and "run_noc_receipt_contract_check.py"
            in str(action_queue.get("noc_receipts", {}).get("recommended_validation", ""))
            and "run_noc_expert_feedback_audit.py"
            in str(action_queue.get("noc_expert_feedback", {}).get("recommended_validation", ""))
            and "run_production_readiness_gate.py"
            in str(
                action_queue.get("production_readiness_gate", {}).get(
                    "recommended_validation", ""
                )
            )
            and "--require-expert-feedback"
            in str(
                action_queue.get("production_readiness_gate", {}).get(
                    "recommended_validation", ""
                )
            )
        ),
        "operator_gap_owner_queue_has_machine_owner": (
            bool(gaps.get("owner_action_queue"))
            and all(
                bool(str(item.get("owner") or "").strip())
                for item in gaps.get("owner_action_queue", [])
                if isinstance(item, dict)
            )
            and all(
                item.get("owner") == item.get("owner_hint")
                for item in gaps.get("owner_action_queue", [])
                if isinstance(item, dict)
            )
        ),
        "archives_pilot_authorization_scope_diagnostics": (
            isinstance(authorization_scope, dict)
            and authorization_scope.get("scope_ready") is False
            and authorization_scope.get("external_submission_go_no_go") is False
            and authorization_scope.get("requested_scenario_id") == "CASE-5G-SPEED-DROP-001"
            and "operator_ticket_system"
            in authorization_scope.get("requested_scope", {}).get("required_external_targets", [])
            and "manual_only_high_risk"
            in authorization_scope.get("requested_scope", {}).get("required_action_modes", [])
        ),
        "authorization_scope_preserves_open_items": (
            bool(authorization_scope.get("open_items"))
            and isinstance(authorization_scope.get("missing_action_modes"), list)
            and isinstance(authorization_scope.get("missing_external_targets"), list)
        ),
        "marks_local_rehearsal_not_production_evidence": local_artifacts_not_production,
        "references_runbook_hard_stops": len(archive.get("hard_stop_conditions", [])) >= 6,
        "links_acceptance_gate_and_evidence_pack": (
            _artifact_by_name(archive, "production_readiness_gate").get("exists") is True
            and _artifact_by_name(archive, "controlled_pilot_acceptance").get("exists") is True
            and _artifact_by_name(archive, "noc_pilot_evidence_pack").get("exists") is True
        ),
        "indexes_incident_evidence_graph_smoke": (
            _artifact_by_name(archive, "incident_evidence_graph_smoke").get("exists") is True
            and _artifact_by_name(archive, "incident_evidence_graph_smoke").get("artifact_type")
            == "trace"
            and _artifact_by_name(archive, "incident_evidence_graph_smoke")
            .get("details", {})
            .get("status")
            == "ok"
        ),
        "incident_evidence_graph_proves_traceability": (
            incident_evidence_graph.get("status") == "ok"
            and incident_evidence_graph.get("ready") is True
            and int(incident_evidence_graph.get("node_count") or 0) >= 20
            and int(incident_evidence_graph.get("edge_count") or 0) >= 40
            and int(incident_evidence_graph.get("domain_count") or 0) >= 8
            and int(incident_evidence_graph.get("counter_evidence_edge_count") or 0) >= 1
            and incident_evidence_graph.get("closed_loop_ready") is True
            and incident_evidence_graph.get("rca_explainability_ready") is True
            and incident_evidence_graph.get("receipt_reconciliation_ready") is True
        ),
        "incident_evidence_graph_not_production_evidence": (
            incident_evidence_graph.get("production_evidence") is False
            and incident_evidence_graph.get("evidence_scope") == "local_rehearsal_incident_evidence_graph"
            and incident_evidence_graph.get("operator_evidence_required_for_production") is True
            and "operator profile"
            in str(incident_evidence_graph.get("evidence_boundary_note", "")).lower()
        ),
        "archive_lists_incident_evidence_graph_command": any(
            item.get("name") == "incident_evidence_graph_smoke"
            and "run_incident_evidence_graph_smoke.py" in item.get("command", "")
            for item in archive.get("validation_commands", [])
            if isinstance(item, dict)
        ),
        "indexes_platform_actor_real_api_runtime": (
            _artifact_by_name(archive, "platform_actor_real_api_runtime").get("exists") is True
            and _artifact_by_name(archive, "platform_actor_real_api_runtime").get("artifact_type")
            == "rehearsal_integration"
            and _artifact_by_name(archive, "platform_actor_real_api_profile").get("exists") is True
            and _artifact_by_name(archive, "platform_actor_real_api_profile").get("artifact_type")
            == "rehearsal_integration_profile"
        ),
        "platform_actor_runtime_proves_real_api_wiring": (
            platform_actor_runtime.get("status") == "ok"
            and platform_actor_runtime.get("ready") is True
            and platform_actor_runtime.get("actor_env_overrides_used") is True
            and platform_actor_runtime.get("data_mode_real_api") is True
            and platform_actor_runtime.get("handoff_real_api") is True
            and platform_actor_runtime.get("receipt_real_api") is True
            and platform_actor_runtime.get("source_fallback_disabled") is True
            and platform_actor_runtime.get("ticket_closure_ready") is True
        ),
        "platform_actor_runtime_not_production_evidence": (
            platform_actor_runtime.get("production_evidence") is False
            and platform_actor_runtime.get("evidence_scope") == "mock_real_api_platform_actor_rehearsal"
            and "operator profile" in str(platform_actor_runtime.get("evidence_boundary_note", "")).lower()
        ),
        "archive_lists_platform_actor_smoke_command": any(
            item.get("name") == "platform_actor_smoke"
            and "run_platform_actor_smoke.py" in item.get("command", "")
            for item in archive.get("validation_commands", [])
            if isinstance(item, dict)
        ),
        "indexes_operator_request_packet": (
            _artifact_by_name(archive, "operator_evidence_request_packet").get("exists") is True
            and _artifact_by_name(archive, "operator_evidence_request_packet").get("artifact_type")
            == "handoff"
        ),
        "indexes_operator_delivery_status": (
            _artifact_by_name(archive, "operator_delivery_status").get("exists") is True
            and _artifact_by_name(archive, "operator_delivery_status").get("artifact_type")
            == "handoff"
            and _artifact_by_name(archive, "operator_delivery_status")
            .get("details", {})
            .get("production_applicable")
            is False
        ),
        "indexes_controlled_pilot_preflight": (
            _artifact_by_name(archive, "controlled_pilot_preflight").get("exists") is True
            and _artifact_by_name(archive, "controlled_pilot_preflight").get("artifact_type")
            == "gate"
            and _artifact_by_name(archive, "controlled_pilot_preflight")
            .get("details", {})
            .get("production_applicable")
            is False
        ),
        "archive_lists_operator_delivery_status_commands": (
            any(
                item.get("name") == "operator_delivery_status"
                and "create_operator_delivery_status.py" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "operator_delivery_status_smoke"
                and "run_operator_delivery_status_smoke.py" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
        ),
        "archive_lists_operator_mapping_profile_commands": (
            any(
                item.get("name") == "operator_mapping_profile_template"
                and "create_operator_mapping_profile_template.py" in item.get("command", "")
                and "--output-profile" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "operator_mapping_profile_template_smoke"
                and "run_operator_mapping_profile_template_smoke.py" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
        ),
        "archive_separates_profile_check_from_strict_gate": (
            not ambiguous_gate_commands
            and any(
                item.get("name") == "production_readiness_gate_profile_receipt_check"
                and "run_production_readiness_gate.py" in item.get("command", "")
                and "--production-profile" in item.get("command", "")
                and "--require-expert-feedback" not in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "strict_production_gate"
                and "run_production_readiness_gate.py" in item.get("command", "")
                and "--production-profile" in item.get("command", "")
                and "--expert-feedback-path" in item.get("command", "")
                and "--require-expert-feedback" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
        ),
        "archive_lists_controlled_pilot_preflight_commands": (
            any(
                item.get("name") == "controlled_pilot_preflight"
                and "run_controlled_pilot_preflight.py" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "controlled_pilot_preflight_smoke"
                and "run_controlled_pilot_preflight_smoke.py" in item.get("command", "")
                for item in archive.get("validation_commands", [])
                if isinstance(item, dict)
            )
        ),
        "preserves_operator_next_action": bool(archive.get("next_best_action")),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "archive_status": archive.get("status"),
        "production_applicable": archive.get("production_applicable"),
        "external_submission_allowed": archive.get("external_submission_allowed"),
        "artifact_count": len(archive.get("artifact_index", [])),
        "hard_stop_count": len(archive.get("hard_stop_conditions", [])),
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
