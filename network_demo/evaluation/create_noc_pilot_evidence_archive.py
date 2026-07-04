from __future__ import annotations

import argparse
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


DOCS_DIR = REPO_ROOT / "network_demo" / "docs"
DATA_DIR = REPO_ROOT / "network_demo" / "data"

DEFAULT_SCORECARD_JSON = DOCS_DIR / "scorecard.json"
DEFAULT_MANIFEST_JSON = DOCS_DIR / "competition_demo_manifest.json"
DEFAULT_REPORT_JSON = DOCS_DIR / "competition_demo_report.json"
DEFAULT_DASHBOARD_HTML = DOCS_DIR / "competition_dashboard.html"
DEFAULT_JUDGE_WALKTHROUGH_MD = DOCS_DIR / "judge_walkthrough.md"
DEFAULT_COMPETITION_STORYBOARD_MD = DOCS_DIR / "competition_storyboard.md"
DEFAULT_JUDGING_RUBRIC_MAPPING_MD = DOCS_DIR / "judging_rubric_mapping.md"
DEFAULT_SAFETY_AND_GOVERNANCE_MD = DOCS_DIR / "safety_and_governance.md"
DEFAULT_DEMO_SCRIPT_MD = DOCS_DIR / "demo_script_3min.md"
DEFAULT_PRESENTATION_ARTIFACTS_SMOKE_JSON = DOCS_DIR / "presentation_artifacts_smoke.json"
DEFAULT_REPLAY_TRACE_JSON = DOCS_DIR / "replay_trace.json"
DEFAULT_GATE_JSON = DOCS_DIR / "production_readiness_gate.json"
DEFAULT_PREFLIGHT_JSON = DOCS_DIR / "controlled_pilot_preflight.json"
DEFAULT_ACCEPTANCE_JSON = DOCS_DIR / "controlled_pilot_acceptance.json"
DEFAULT_OPERATOR_AUDIT_JSON = DOCS_DIR / "operator_evidence_intake_audit.json"
DEFAULT_OPERATOR_REQUEST_PACKET_JSON = DOCS_DIR / "operator_evidence_request_packet.json"
DEFAULT_OPERATOR_DELIVERY_STATUS_JSON = DOCS_DIR / "operator_delivery_status.json"
DEFAULT_OPERATOR_DATA_CONTRACT_CHECK_JSON = DOCS_DIR / "operator_data_contract_check.json"
DEFAULT_OPERATOR_SAMPLE_QUALITY_MATRIX_JSON = DOCS_DIR / "operator_sample_quality_matrix.json"
DEFAULT_OPERATOR_MAPPING_PROFILE_TEMPLATE_SMOKE_JSON = DOCS_DIR / "operator_mapping_profile_template_smoke.json"
DEFAULT_INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON = DOCS_DIR / "incident_evidence_graph_smoke.json"
DEFAULT_HANDOFF_CHECKLIST_JSON = DOCS_DIR / "noc_pilot_handoff_checklist.json"
DEFAULT_EVIDENCE_PACK_JSON = DOCS_DIR / "noc_pilot_evidence_pack.json"
DEFAULT_RUNBOOK_JSON = DOCS_DIR / "noc_pilot_runbook.json"
DEFAULT_PLATFORM_ACTOR_SMOKE_JSON = (
    DOCS_DIR
    / "platform_actor_smoke"
    / "network_diagnosis"
    / "network_actor_smoke"
    / "platform_actor_smoke_summary.json"
)
DEFAULT_PLATFORM_ACTOR_RUNTIME_PROFILE_JSON = (
    DOCS_DIR
    / "platform_actor_smoke"
    / "network_diagnosis"
    / "network_actor_smoke"
    / "actor_runtime_real_api"
    / "mock_noc_actor_runtime_full_loop.json"
)
DEFAULT_HANDOFF_OUTBOX = DOCS_DIR / "noc_handoff_outbox"
DEFAULT_LOCAL_RECEIPTS_JSON = DATA_DIR / "noc_receipts.json"
DEFAULT_OUTPUT_JSON = DOCS_DIR / "noc_pilot_evidence_archive.json"
DEFAULT_OUTPUT_MD = DOCS_DIR / "noc_pilot_evidence_archive.md"

SELF_REFERENTIAL_GATE_CHECKS = {"noc_pilot_evidence_archive_smoke"}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"status": "missing", "path": str(path)}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"status": "failed", "path": str(path), "error": str(exc)}
    if not isinstance(payload, dict):
        return {"status": "failed", "path": str(path), "error": "json_root_must_be_object"}
    return payload


def _json_details(payload: dict[str, Any]) -> dict[str, Any]:
    details = {
        "status": payload.get("status"),
        "ready": payload.get("ready"),
        "production_applicable": payload.get("production_applicable"),
        "rehearsal_ready": payload.get("rehearsal_ready"),
        "controlled_pilot_ready": payload.get("controlled_pilot_ready"),
        "pilot_preflight_ready": payload.get("pilot_preflight_ready"),
        "summary": payload.get("summary", {}),
    }
    blocking = payload.get("blocking_items") or payload.get("open_items") or []
    if blocking:
        details["blocking_items"] = blocking
    return {key: value for key, value in details.items() if value not in (None, {}, [])}


def _artifact(
    name: str,
    path: Path,
    purpose: str,
    artifact_type: str,
    production_evidence: bool = False,
) -> dict[str, Any]:
    exists = path.exists()
    item: dict[str, Any] = {
        "name": name,
        "path": str(path),
        "exists": exists,
        "artifact_type": artifact_type,
        "purpose": purpose,
        "production_evidence": production_evidence and exists,
    }
    if path.is_dir():
        files = [child for child in path.rglob("*") if child.is_file()]
        item["details"] = {
            "status": "ok" if exists else "missing",
            "file_count": len(files),
            "json_file_count": len([child for child in files if child.suffix.lower() == ".json"]),
        }
        return item
    if path.suffix.lower() == ".json":
        payload = _load_json(path)
        item["details"] = _json_details(payload)
        item["details"].setdefault("status", "ok" if exists else "missing")
    else:
        item["details"] = {"status": "ok" if exists else "missing"}
    return item


def _external_artifact(name: str, path_text: str | None, purpose: str) -> dict[str, Any]:
    path = Path(path_text) if path_text else None
    exists = bool(path and path.exists())
    return {
        "name": name,
        "path": str(path) if path else None,
        "exists": exists,
        "artifact_type": "external_required",
        "purpose": purpose,
        "production_evidence": exists,
        "details": {"status": "provided" if exists else "missing"},
    }


def _normalize_validation_command(item: dict[str, Any]) -> dict[str, str]:
    name = str(item.get("name"))
    purpose = str(item.get("purpose") or "")
    command = str(item.get("command") or "")
    is_profile_gate_without_expert_feedback = (
        name == "production_readiness_gate"
        and "run_production_readiness_gate.py" in command
        and "--production-profile" in command
        and "--require-expert-feedback" not in command
    )
    if is_profile_gate_without_expert_feedback:
        name = "production_readiness_gate_profile_receipt_check"
        purpose = (
            (purpose + " " if purpose else "")
            + "Non-strict profile/sample/receipt check; strict production gate also requires "
            "operator-approved NOC expert feedback."
        )
    return {
        "name": name,
        "purpose": purpose,
        "command": command,
    }


def _collect_commands(*sources: dict[str, Any]) -> list[dict[str, str]]:
    commands: dict[str, dict[str, str]] = {}
    for source in sources:
        for item in source.get("validation_commands", []) + source.get("preflight_commands", []):
            if not isinstance(item, dict) or not item.get("name"):
                continue
            normalized = _normalize_validation_command(item)
            commands[normalized["name"]] = normalized
    for phase in sources[-1].get("phases", []) if sources else []:
        if not isinstance(phase, dict):
            continue
        for item in phase.get("commands", []):
            if not isinstance(item, dict) or not item.get("name"):
                continue
            normalized = _normalize_validation_command(item)
            commands[normalized["name"]] = normalized
    return list(commands.values())


def _failed_gate_items(
    gate: dict[str, Any],
    *,
    exclude_self_referential: bool = False,
) -> list[str]:
    return [
        str(item.get("name"))
        for item in gate.get("checks", [])
        if isinstance(item, dict) and item.get("ok") is not True
        and (
            not exclude_self_referential
            or str(item.get("name")) not in SELF_REFERENTIAL_GATE_CHECKS
        )
    ]


def _gate_rehearsal_view(gate: dict[str, Any]) -> dict[str, Any]:
    checks = [item for item in gate.get("checks", []) if isinstance(item, dict)]
    excluded = [
        str(item.get("name"))
        for item in checks
        if str(item.get("name")) in SELF_REFERENTIAL_GATE_CHECKS
    ]
    blocking_errors = [
        str(item.get("name"))
        for item in checks
        if item.get("ok") is not True
        and item.get("severity") == "error"
        and str(item.get("name")) not in SELF_REFERENTIAL_GATE_CHECKS
    ]
    if checks:
        rehearsal_ready = not blocking_errors
    else:
        rehearsal_ready = gate.get("rehearsal_ready") is True
    return {
        "rehearsal_ready": rehearsal_ready,
        "source_rehearsal_ready": gate.get("rehearsal_ready") is True,
        "self_referential_checks_excluded": excluded,
        "blocking_failed_errors": blocking_errors,
        "failed_items_without_self_reference": _failed_gate_items(
            gate,
            exclude_self_referential=True,
        ),
    }


def _with_machine_owner(item: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(item)
    normalized["owner"] = normalized.get("owner") or normalized.get("owner_hint")
    return normalized


def _with_machine_owner_list(items: list[Any]) -> list[Any]:
    return [_with_machine_owner(item) if isinstance(item, dict) else item for item in items]


def _operator_gap_summary(acceptance: dict[str, Any], operator_audit: dict[str, Any]) -> dict[str, Any]:
    embedded_audit = acceptance.get("operator_evidence_audit")
    if not isinstance(embedded_audit, dict):
        embedded_audit = {}
    if operator_audit.get("owner_action_queue") or operator_audit.get("evidence_categories"):
        audit = operator_audit
        fallback_audit = embedded_audit
    else:
        audit = embedded_audit or operator_audit
        fallback_audit = operator_audit

    owner_action_queue = _with_machine_owner_list(
        audit.get("owner_action_queue") or fallback_audit.get("owner_action_queue", [])
    )
    category_gaps = audit.get("category_gaps") or [
        item
        for item in audit.get("evidence_categories", [])
        if isinstance(item, dict) and item.get("ready") is not True
    ]
    if not category_gaps:
        category_gaps = fallback_audit.get("category_gaps") or [
            item
            for item in fallback_audit.get("evidence_categories", [])
            if isinstance(item, dict) and item.get("ready") is not True
        ]
    category_gaps = _with_machine_owner_list(category_gaps)
    dataset_open_items = audit.get("dataset_open_items") or [
        item
        for item in audit.get("dataset_samples", [])
        if isinstance(item, dict) and item.get("open_items")
    ]
    if not dataset_open_items:
        dataset_open_items = fallback_audit.get("dataset_open_items") or [
            item
            for item in fallback_audit.get("dataset_samples", [])
            if isinstance(item, dict) and item.get("open_items")
        ]
    return {
        "status": audit.get("status"),
        "ready": audit.get("ready"),
        "production_applicable": audit.get("production_applicable"),
        "category_gap_count": audit.get("category_gap_count", len(category_gaps)),
        "dataset_gap_count": audit.get("dataset_gap_count", len(dataset_open_items)),
        "category_gaps": category_gaps,
        "dataset_open_items": dataset_open_items,
        "owner_action_queue": owner_action_queue,
        "operator_sample_profile_check": audit.get("operator_sample_profile_check", {})
        or fallback_audit.get("operator_sample_profile_check", {}),
        "blocking_items": audit.get("blocking_items", fallback_audit.get("blocking_items", [])),
        "next_best_action": audit.get("next_best_action") or fallback_audit.get("next_best_action"),
    }


def _category_gap(gaps: dict[str, Any], name: str) -> dict[str, Any]:
    for item in gaps.get("category_gaps", []):
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return {}


def _gap_ready(gap: dict[str, Any]) -> bool:
    if gap.get("ready") is True:
        return True
    if gap.get("open_items"):
        return False
    return gap.get("state") in {"ready", "ok", "provided"} or gap.get("status") in {
        "ready",
        "ok",
        "provided",
    }


def _positive_count(value: Any) -> bool:
    try:
        return int(value or 0) > 0
    except (TypeError, ValueError):
        return False


def _sample_quality_open_items(quality_summary: dict[str, Any]) -> list[str]:
    if not isinstance(quality_summary, dict):
        return []
    items: list[str] = []
    if _positive_count(quality_summary.get("page_conflicts")):
        items.append("sample_quality_page_conflicts")
    if _positive_count(quality_summary.get("duplicate_records")):
        items.append("sample_quality_duplicate_records")
    if _positive_count(quality_summary.get("out_of_order_timestamps")):
        items.append("sample_quality_out_of_order_timestamps")
    if _positive_count(quality_summary.get("invalid_timestamps")):
        items.append("sample_quality_invalid_timestamps")
    if _positive_count(quality_summary.get("non_object_records")):
        items.append("sample_quality_non_object_records")
    if quality_summary.get("mapping_profile_unmatched"):
        items.append("sample_quality_mapping_profile_unmatched")
    return list(dict.fromkeys(items))


def _contract_diagnostics_summary(
    contract_check: dict[str, Any],
    operator_gaps: dict[str, Any],
    sample_quality_matrix: dict[str, Any] | None = None,
) -> dict[str, Any]:
    sample_quality_matrix = sample_quality_matrix or {}
    sample_gap = _category_gap(operator_gaps, "sample_payloads")
    sample_gap_details = sample_gap.get("details", {})
    if not isinstance(sample_gap_details, dict):
        sample_gap_details = {}
    sample_profile_check = operator_gaps.get("operator_sample_profile_check", {})
    if not isinstance(sample_profile_check, dict):
        sample_profile_check = {}
    sample_quality_summary = (
        sample_gap_details.get("quality_summary")
        or sample_profile_check.get("quality_summary")
        or {}
    )
    if not isinstance(sample_quality_summary, dict):
        sample_quality_summary = {}
    sample_quality_open_items = (
        sample_gap_details.get("quality_open_items")
        or sample_profile_check.get("quality_open_items")
        or _sample_quality_open_items(sample_quality_summary)
    )
    external_sample_ready = _gap_ready(sample_gap)
    sample_mode = contract_check.get("sample_mode")
    contract_check_ready = contract_check.get("status") == "ok"
    if external_sample_ready:
        readiness_scope = "operator_external_samples"
        boundary_note = (
            "Operator sample payloads are present in the evidence audit; this contract check can support "
            "production readiness only if strict gate and receipt evidence also pass."
        )
    elif sample_mode == "canonical":
        readiness_scope = "local_canonical_rehearsal"
        boundary_note = (
            "Canonical local contract checks prove the rehearsal data shape only. External operator sample "
            "readiness is tracked by operator_evidence_gaps.category_gaps.sample_payloads."
        )
    else:
        readiness_scope = "operator_sample_check_pending"
        boundary_note = (
            "Contract diagnostics are not production evidence until sanitized operator samples pass the "
            "evidence intake audit and strict production readiness gate."
        )

    failed_datasets = [
        {
            "file": item.get("file"),
            "failure_categories": item.get("failure_categories", []),
            "warning_categories": item.get("warning_categories", []),
            "errors": item.get("errors", []),
        }
        for item in contract_check.get("datasets", [])
        if isinstance(item, dict)
        and (item.get("status") != "ok" or item.get("failure_categories") or item.get("warning_categories"))
    ]
    return {
        "status": contract_check.get("status"),
        "ready": contract_check_ready,
        "contract_check_ready": contract_check_ready,
        "production_evidence": bool(contract_check_ready and external_sample_ready),
        "readiness_scope": readiness_scope,
        "external_sample_ready": external_sample_ready,
        "external_sample_gap": {
            "source": "operator_evidence_gaps.category_gaps.sample_payloads",
            "status": sample_gap.get("status"),
            "state": sample_gap.get("state"),
            "evidence": sample_gap.get("evidence"),
            "open_items": sample_gap.get("open_items", []),
            "quality_summary": sample_quality_summary,
            "quality_open_items": sample_quality_open_items,
            "remediation": sample_gap.get("remediation"),
            "dataset_gap_count": operator_gaps.get("dataset_gap_count"),
        },
        "evidence_boundary_note": boundary_note,
        "sample_dir": contract_check.get("sample_dir"),
        "sample_mode": sample_mode,
        "mapping_profile": contract_check.get("mapping_profile"),
        "sample_quality_summary": sample_quality_summary,
        "sample_quality_open_items": sample_quality_open_items,
        "operator_sample_quality_matrix": {
            "status": sample_quality_matrix.get("status"),
            "production_sample_ready": sample_quality_matrix.get("production_sample_ready"),
            "go_no_go": sample_quality_matrix.get("go_no_go", {}),
            "summary": sample_quality_matrix.get("summary", {}),
            "next_best_action": sample_quality_matrix.get("next_best_action"),
            "evidence_boundary_note": sample_quality_matrix.get("evidence_boundary_note"),
        },
        "summary": contract_check.get("summary", {}),
        "failure_category_counts": contract_check.get("failure_category_counts", {}),
        "warning_category_counts": contract_check.get("warning_category_counts", {}),
        "missing_files": contract_check.get("missing_files", []),
        "failed_datasets": failed_datasets,
        "next_best_action": contract_check.get("next_best_action"),
    }


def _pilot_authorization_scope_summary(
    acceptance: dict[str, Any],
    evidence: dict[str, Any],
) -> dict[str, Any]:
    scope = (
        acceptance.get("pilot_authorization_check", {}).get("scope_diagnostics")
        or evidence.get("pilot_authorization_scope")
        or {}
    )
    return {
        "source": scope.get("source"),
        "requested_scenario_id": scope.get("requested_scenario_id"),
        "authorization_ready": scope.get("authorization_ready"),
        "authorization_reason": scope.get("authorization_reason"),
        "authorization_file_status": scope.get("authorization_file_status"),
        "authorization_file_path": scope.get("authorization_file_path"),
        "scope_ready": scope.get("scope_ready"),
        "external_submission_go_no_go": scope.get("external_submission_go_no_go"),
        "requested_scope": scope.get("requested_scope", {}),
        "approved_scope": scope.get("approved_scope", {}),
        "scope_checks": scope.get("scope_checks", {}),
        "safety_control_checks": scope.get("safety_control_checks", {}),
        "missing_external_targets": scope.get("missing_external_targets", []),
        "missing_action_modes": scope.get("missing_action_modes", []),
        "open_items": scope.get("open_items", []),
    }


def _scorecard_metrics(scorecard: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": scorecard.get("status"),
        "scenario_count": scorecard.get("scenario_count"),
        "top1_accuracy": scorecard.get("accuracy", {}).get("top1_accuracy"),
        "top3_accuracy": scorecard.get("accuracy", {}).get("top3_accuracy"),
        "mcp_servers": scorecard.get("execution_efficiency", {}).get("mcp_servers"),
        "available_tool_count": scorecard.get("execution_efficiency", {}).get("available_tool_count"),
        "closed_loop_complete_rate": scorecard.get("closed_loop_governance", {}).get(
            "closed_loop_complete_rate"
        ),
        "handoff_submitted_total": scorecard.get("closed_loop_governance", {}).get(
            "handoff_submitted_total"
        ),
        "handoff_failed_total": scorecard.get("closed_loop_governance", {}).get("handoff_failed_total"),
        "affected_users_total": scorecard.get("business_value", {}).get("affected_users_total"),
        "mttr_saved_minutes_total": scorecard.get("business_value", {}).get("mttr_saved_minutes_total"),
        "p1_scenario_count": scorecard.get("business_value", {}).get("p1_scenario_count"),
    }


def _demo_summary(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": manifest.get("status"),
        "scenario_id": manifest.get("scenario_id"),
        "incident": manifest.get("incident", {}),
        "primary_root_cause": manifest.get("primary_root_cause", {}),
        "business_impact": manifest.get("business_impact", {}),
        "noc_handoff": manifest.get("noc_handoff", {}),
        "verification_closeout": manifest.get("verification_closeout", {}),
        "noc_receipt": manifest.get("noc_receipt", {}),
    }


def _handoff_outbox_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "path": str(path),
            "exists": False,
            "incident_count": 0,
            "json_file_count": 0,
            "production_evidence": False,
        }
    incident_dirs = sorted(child.name for child in path.iterdir() if child.is_dir())
    json_files = [child for child in path.rglob("*.json") if child.is_file()]
    return {
        "path": str(path),
        "exists": True,
        "incident_count": len(incident_dirs),
        "incident_ids": incident_dirs,
        "json_file_count": len(json_files),
        "production_evidence": False,
        "note": "local_json outbox proves rehearsal handoff shape, not external NOC acceptance.",
    }


def _platform_actor_runtime_summary(platform_actor_smoke: dict[str, Any]) -> dict[str, Any]:
    runtime = platform_actor_smoke.get("actor_runtime_real_api", {})
    runtime_checks = runtime.get("checks", {}) if isinstance(runtime, dict) else {}
    metrics = platform_actor_smoke.get("acceptance_metrics", {})
    runtime_config = platform_actor_smoke.get("runtime_config", {})
    return {
        "status": runtime.get("status", "missing") if isinstance(runtime, dict) else "missing",
        "ready": runtime.get("status") == "ok" if isinstance(runtime, dict) else False,
        "production_evidence": False,
        "evidence_scope": "mock_real_api_platform_actor_rehearsal",
        "evidence_boundary_note": (
            "Platform actor real_api runtime smoke proves that Co-Sight actor routing can "
            "drive data, handoff, and receipt adapters through an integration profile. "
            "It remains mock rehearsal evidence until operator profile, redacted samples, "
            "external receipts, and pilot authorization are supplied."
        ),
        "profile_path": runtime.get("profile_path") if isinstance(runtime, dict) else None,
        "profile_path_persisted": runtime_checks.get("profile_path_persisted") is True,
        "actor_env_overrides_used": runtime_checks.get("actor_env_overrides_used") is True,
        "data_mode_real_api": runtime_checks.get("data_mode_real_api") is True,
        "handoff_real_api": runtime_checks.get("handoff_real_api") is True,
        "receipt_real_api": runtime_checks.get("receipt_real_api") is True,
        "source_fallback_disabled": runtime_checks.get("source_fallback_disabled") is True,
        "handoff_submission_ok": runtime_checks.get("handoff_submission_ok") is True,
        "ticket_closure_ready": runtime_checks.get("ticket_closure_ready") is True,
        "data_modes": metrics.get("data_modes", []),
        "source_systems": metrics.get("source_systems", []),
        "handoff_submission_mode": metrics.get("handoff_submission_mode"),
        "handoff_submitted_count": metrics.get("handoff_submitted_count"),
        "handoff_failed_count": metrics.get("handoff_failed_count"),
        "receipt_mode": metrics.get("noc_receipt_replay_mode"),
        "receipt_status": metrics.get("noc_receipt_replay_status"),
        "post_receipt_closeout_state": metrics.get("post_receipt_closeout_state"),
        "actor_runtime_override_count": runtime_config.get("actor_env_override_count"),
        "runtime_checks": runtime_checks,
    }


def _incident_evidence_graph_summary(graph_smoke: dict[str, Any]) -> dict[str, Any]:
    summary = graph_smoke.get("graph_summary", {})
    go_no_go = graph_smoke.get("go_no_go", {})
    checks = graph_smoke.get("checks", {})
    if not isinstance(summary, dict):
        summary = {}
    if not isinstance(go_no_go, dict):
        go_no_go = {}
    if not isinstance(checks, dict):
        checks = {}
    ready = (
        graph_smoke.get("status") == "ok"
        and graph_smoke.get("graph_status") == "ready"
        and go_no_go.get("closed_loop_chain_ready") is True
        and go_no_go.get("rca_explainability_ready") is True
    )
    return {
        "status": graph_smoke.get("status"),
        "graph_status": graph_smoke.get("graph_status"),
        "ready": ready,
        "production_evidence": False,
        "evidence_scope": "local_rehearsal_incident_evidence_graph",
        "scenario_id": graph_smoke.get("scenario_id"),
        "node_count": summary.get("node_count"),
        "edge_count": summary.get("edge_count"),
        "domain_count": summary.get("domain_count"),
        "root_cause_count": summary.get("root_cause_count"),
        "action_count": summary.get("action_count"),
        "work_order_count": summary.get("work_order_count"),
        "verification_count": summary.get("verification_count"),
        "counter_evidence_edge_count": summary.get("counter_evidence_edge_count"),
        "closed_loop_ready": summary.get("closed_loop_ready"),
        "receipt_applied": summary.get("receipt_applied"),
        "rca_explainability_ready": go_no_go.get("rca_explainability_ready"),
        "receipt_reconciliation_ready": go_no_go.get("receipt_reconciliation_ready"),
        "operator_evidence_required_for_production": go_no_go.get(
            "operator_evidence_required_for_production"
        ),
        "domain_count_from_list": len(graph_smoke.get("domains", [])),
        "edge_type_count": len(graph_smoke.get("edge_types", [])),
        "checks": checks,
        "evidence_boundary_note": (
            "The incident evidence graph proves local RCA, counter-evidence, mitigation, "
            "handoff, receipt, and closeout traceability. It is not production evidence "
            "until backed by operator profile, sanitized samples, external receipts, "
            "pilot authorization, and operator-approved expert feedback."
        ),
    }


def build_archive(
    scorecard_json: Path = DEFAULT_SCORECARD_JSON,
    manifest_json: Path = DEFAULT_MANIFEST_JSON,
    report_json: Path = DEFAULT_REPORT_JSON,
    dashboard_html: Path = DEFAULT_DASHBOARD_HTML,
    judge_walkthrough_md: Path = DEFAULT_JUDGE_WALKTHROUGH_MD,
    competition_storyboard_md: Path = DEFAULT_COMPETITION_STORYBOARD_MD,
    judging_rubric_mapping_md: Path = DEFAULT_JUDGING_RUBRIC_MAPPING_MD,
    safety_and_governance_md: Path = DEFAULT_SAFETY_AND_GOVERNANCE_MD,
    demo_script_md: Path = DEFAULT_DEMO_SCRIPT_MD,
    presentation_artifacts_smoke_json: Path = DEFAULT_PRESENTATION_ARTIFACTS_SMOKE_JSON,
    replay_trace_json: Path = DEFAULT_REPLAY_TRACE_JSON,
    gate_json: Path = DEFAULT_GATE_JSON,
    preflight_json: Path = DEFAULT_PREFLIGHT_JSON,
    acceptance_json: Path = DEFAULT_ACCEPTANCE_JSON,
    operator_audit_json: Path = DEFAULT_OPERATOR_AUDIT_JSON,
    operator_request_packet_json: Path = DEFAULT_OPERATOR_REQUEST_PACKET_JSON,
    operator_delivery_status_json: Path = DEFAULT_OPERATOR_DELIVERY_STATUS_JSON,
    operator_data_contract_check_json: Path = DEFAULT_OPERATOR_DATA_CONTRACT_CHECK_JSON,
    operator_sample_quality_matrix_json: Path = DEFAULT_OPERATOR_SAMPLE_QUALITY_MATRIX_JSON,
    operator_mapping_profile_template_smoke_json: Path = DEFAULT_OPERATOR_MAPPING_PROFILE_TEMPLATE_SMOKE_JSON,
    incident_evidence_graph_smoke_json: Path = DEFAULT_INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON,
    handoff_checklist_json: Path = DEFAULT_HANDOFF_CHECKLIST_JSON,
    evidence_pack_json: Path = DEFAULT_EVIDENCE_PACK_JSON,
    runbook_json: Path = DEFAULT_RUNBOOK_JSON,
    platform_actor_smoke_json: Path = DEFAULT_PLATFORM_ACTOR_SMOKE_JSON,
    platform_actor_runtime_profile_json: Path = DEFAULT_PLATFORM_ACTOR_RUNTIME_PROFILE_JSON,
    handoff_outbox: Path = DEFAULT_HANDOFF_OUTBOX,
    local_receipts_json: Path = DEFAULT_LOCAL_RECEIPTS_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    scorecard = _load_json(scorecard_json)
    manifest = _load_json(manifest_json)
    gate = _load_json(gate_json)
    preflight = _load_json(preflight_json)
    acceptance = _load_json(acceptance_json)
    operator_audit = _load_json(operator_audit_json)
    operator_data_contract_check = _load_json(operator_data_contract_check_json)
    operator_sample_quality_matrix = _load_json(operator_sample_quality_matrix_json)
    incident_evidence_graph_smoke = _load_json(incident_evidence_graph_smoke_json)
    handoff = _load_json(handoff_checklist_json)
    evidence = _load_json(evidence_pack_json)
    runbook = _load_json(runbook_json)
    platform_actor_smoke = _load_json(platform_actor_smoke_json)

    acceptance_inputs = acceptance.get("inputs", {})
    external_artifacts = [
        _external_artifact(
            "real_operator_profile",
            acceptance_inputs.get("profile"),
            "Production integration profile supplied by the operator.",
        ),
        _external_artifact(
            "operator_payload_samples",
            acceptance_inputs.get("sample_dir"),
            "Sanitized OSS/NMS/CMDB/ticket payload samples for field mapping.",
        ),
        _external_artifact(
            "external_noc_receipt_samples",
            acceptance_inputs.get("receipt_sample_path"),
            "Sanitized external NOC approval, execution, and verification receipts.",
        ),
        _external_artifact(
            "operator_approved_noc_expert_feedback",
            acceptance_inputs.get("expert_feedback_path"),
            "Operator-approved NOC expert review for RCA, Top3, action governance, closure, and false-dispatch risk.",
        ),
        _external_artifact(
            "pilot_authorization",
            acceptance_inputs.get("pilot_authorization_path"),
            "Operator-approved controlled-pilot authorization.",
        ),
    ]

    local_artifacts = [
        _artifact("scorecard", scorecard_json, "Benchmark and scoring metrics.", "rehearsal_metric"),
        _artifact("competition_manifest", manifest_json, "Main demo manifest.", "rehearsal_demo"),
        _artifact("competition_report", report_json, "Structured diagnosis report.", "rehearsal_demo"),
        _artifact("competition_dashboard", dashboard_html, "Judge and operator dashboard.", "presentation"),
        _artifact("judge_walkthrough", judge_walkthrough_md, "Judge and operator walkthrough.", "presentation"),
        _artifact(
            "competition_storyboard",
            competition_storyboard_md,
            "5-7 minute NOC demo storyboard for competition delivery.",
            "presentation",
        ),
        _artifact(
            "judging_rubric_mapping",
            judging_rubric_mapping_md,
            "Competition rubric to code, evidence, and go/no-go mapping.",
            "presentation",
        ),
        _artifact(
            "safety_and_governance",
            safety_and_governance_md,
            "NOC pilot safety boundary, hard stops, and production-evidence requirements.",
            "governance",
        ),
        _artifact("demo_script_3min", demo_script_md, "Short competition demo script.", "presentation"),
        _artifact(
            "presentation_artifacts_smoke",
            presentation_artifacts_smoke_json,
            "Presentation material smoke for evidence graph, rubric, and production boundary.",
            "gate",
        ),
        _artifact("replay_trace", replay_trace_json, "DAG and tool-call replay trace.", "trace"),
        _artifact("production_readiness_gate", gate_json, "Aggregated production readiness gate.", "gate"),
        _artifact("controlled_pilot_preflight", preflight_json, "Read-only controlled pilot preflight.", "gate"),
        _artifact("controlled_pilot_acceptance", acceptance_json, "Controlled pilot go/no-go result.", "gate"),
        _artifact("operator_evidence_intake_audit", operator_audit_json, "Operator evidence gap audit.", "gate"),
        _artifact(
            "operator_evidence_request_packet",
            operator_request_packet_json,
            "Operator-facing evidence request packet grouped by responsible owner.",
            "handoff",
        ),
        _artifact(
            "operator_delivery_status",
            operator_delivery_status_json,
            "Operator-facing delivery status, owner progress, runnable commands, and go/no-go boundary.",
            "handoff",
        ),
        _artifact(
            "operator_data_contract_check",
            operator_data_contract_check_json,
            "Dataset-level operator sample contract diagnostics.",
            "gate",
        ),
        _artifact(
            "operator_sample_quality_matrix",
            operator_sample_quality_matrix_json,
            "Dataset-level go/no-go matrix for sanitized operator sample quality.",
            "gate",
        ),
        _artifact(
            "operator_mapping_profile_template_smoke",
            operator_mapping_profile_template_smoke_json,
            "Draft mapping-profile template smoke for sanitized operator sample onboarding.",
            "gate",
        ),
        _artifact(
            "incident_evidence_graph_smoke",
            incident_evidence_graph_smoke_json,
            "Incident evidence graph smoke for RCA, counter-evidence, mitigation, handoff, receipt, and closeout traceability.",
            "trace",
        ),
        _artifact("noc_pilot_handoff_checklist", handoff_checklist_json, "NOC pilot handoff checklist.", "handoff"),
        _artifact("noc_pilot_evidence_pack", evidence_pack_json, "Pilot evidence pack.", "handoff"),
        _artifact("noc_pilot_runbook", runbook_json, "Controlled pilot runbook.", "runbook"),
        _artifact(
            "platform_actor_real_api_runtime",
            platform_actor_smoke_json,
            "Platform Actor real_api runtime smoke summary for data, handoff, and receipt profile wiring.",
            "rehearsal_integration",
        ),
        _artifact(
            "platform_actor_real_api_profile",
            platform_actor_runtime_profile_json,
            "Persisted mock integration profile used by the platform Actor real_api runtime smoke.",
            "rehearsal_integration_profile",
        ),
        _artifact("noc_handoff_outbox", handoff_outbox, "Local handoff outbox.", "rehearsal_handoff"),
        _artifact("local_replay_receipts", local_receipts_json, "Local replay receipt sample.", "rehearsal_receipt"),
    ]

    gate_rehearsal = _gate_rehearsal_view(gate)
    external_ready = all(item["production_evidence"] for item in external_artifacts)
    production_applicable = (
        gate.get("production_applicable") is True
        and acceptance.get("production_applicable") is True
        and evidence.get("production_applicable") is True
        and runbook.get("production_applicable") is True
        and external_ready
    )
    controlled_pilot_ready = acceptance.get("controlled_pilot_ready") is True
    controlled_pilot_preflight_ready = preflight.get("ready_for_controlled_pilot_execution") is True
    external_submission_allowed = production_applicable and controlled_pilot_ready

    if not gate_rehearsal["rehearsal_ready"]:
        status = "needs_demo_stabilization"
    elif production_applicable and controlled_pilot_ready:
        status = "controlled_pilot_archive_ready"
    else:
        status = "ready_for_operator_handoff_archive"

    operator_gaps = _operator_gap_summary(acceptance, operator_audit)
    contract_diagnostics = _contract_diagnostics_summary(
        operator_data_contract_check,
        operator_gaps,
        operator_sample_quality_matrix,
    )
    pilot_authorization_scope = _pilot_authorization_scope_summary(acceptance, evidence)
    platform_actor_runtime = _platform_actor_runtime_summary(platform_actor_smoke)
    incident_evidence_graph = _incident_evidence_graph_summary(incident_evidence_graph_smoke)
    report = {
        "schema_version": "noc_pilot_evidence_archive.v1",
        "status": status,
        "production_applicable": production_applicable,
        "rehearsal_ready": gate_rehearsal["rehearsal_ready"],
        "controlled_pilot_ready": controlled_pilot_ready,
        "external_submission_allowed": external_submission_allowed,
        "next_best_action": (
            "Run the approved controlled pilot and archive external receipts."
            if external_submission_allowed
            else (
                runbook.get("next_best_action")
                or acceptance.get("next_best_action")
                or evidence.get("next_best_action")
            )
        ),
        "go_no_go": {
            "baseline_rehearsal_ready": gate_rehearsal["rehearsal_ready"],
            "source_gate_rehearsal_ready": gate_rehearsal["source_rehearsal_ready"],
            "self_referential_gate_checks_excluded": gate_rehearsal[
                "self_referential_checks_excluded"
            ],
            "blocking_failed_gate_errors_without_self_reference": gate_rehearsal[
                "blocking_failed_errors"
            ],
            "operator_external_evidence_ready": external_ready,
            "strict_production_gate_ready": gate.get("production_applicable") is True,
            "controlled_pilot_preflight_ready": controlled_pilot_preflight_ready,
            "controlled_pilot_acceptance_ready": acceptance.get("ready") is True,
            "receipt_closeout_ready": evidence.get("receipt_contract_check", {}).get("closeout_ready") is True,
            "production_applicable": production_applicable,
            "external_submission_allowed": external_submission_allowed,
            "failed_gate_items": gate_rehearsal["failed_items_without_self_reference"],
        },
        "business_metrics": _scorecard_metrics(scorecard),
        "demo_summary": _demo_summary(manifest),
        "operator_evidence_gaps": operator_gaps,
        "operator_data_contract_diagnostics": contract_diagnostics,
        "pilot_authorization_scope": pilot_authorization_scope,
        "platform_actor_runtime": platform_actor_runtime,
        "incident_evidence_graph": incident_evidence_graph,
        "hard_stop_conditions": runbook.get("hard_stop_conditions", []),
        "handoff_outbox": _handoff_outbox_summary(handoff_outbox),
        "artifact_index": local_artifacts + external_artifacts,
        "validation_commands": _collect_commands(handoff, preflight, evidence, runbook)
        + [
            {
                "name": "platform_actor_smoke",
                "purpose": "Validate Co-Sight actor routing plus actor-scoped real_api data, handoff, and receipt runtime wiring.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_platform_actor_smoke.py",
            },
            {
                "name": "controlled_pilot_preflight",
                "purpose": "Refresh the read-only controlled pilot preflight without external submission.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_controlled_pilot_preflight.py",
            },
            {
                "name": "controlled_pilot_preflight_smoke",
                "purpose": "Validate preflight safety boundaries and operator evidence hard stops.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_controlled_pilot_preflight_smoke.py",
            },
            {
                "name": "operator_delivery_status",
                "purpose": "Refresh the operator-facing delivery status without external submission.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\create_operator_delivery_status.py",
            },
            {
                "name": "operator_delivery_status_smoke",
                "purpose": "Validate delivery status preserves go/no-go and evidence boundaries.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_delivery_status_smoke.py",
            },
            {
                "name": "operator_mapping_profile_template",
                "purpose": "Generate a reviewed draft mapping profile from sanitized operator samples before contract checks.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\create_operator_mapping_profile_template.py --sample-dir D:\\secure\\samples\\operator_payloads --base-profile operator_variant_aliases --draft-profile-name operator_mapping_profile_draft --output-profile D:\\secure\\operator_onboarding_bundle\\operator_mapping_profile.draft.json",
            },
            {
                "name": "operator_mapping_profile_template_smoke",
                "purpose": "Validate draft mapping-profile generation across canonical, vendor-envelope, alias, and missing-sample cases.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_mapping_profile_template_smoke.py",
            },
            {
                "name": "incident_evidence_graph_smoke",
                "purpose": "Validate the incident evidence graph links RCA, counter-evidence, mitigation, handoff, receipt, and closeout traceability.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_incident_evidence_graph_smoke.py",
            },
            {
                "name": "presentation_artifacts_smoke",
                "purpose": "Validate judge and NOC handoff materials explain the incident evidence graph and production evidence boundary.",
                "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_presentation_artifacts_smoke.py",
            }
        ],
        "archive_notes": [
            "Local rehearsal artifacts prove workflow shape and scoring, not production applicability.",
            "Production applicability requires real operator profile, sanitized payload samples, external NOC receipts, operator-approved expert feedback, and approved pilot authorization.",
            "External submission remains blocked until production applicability blockers are cleared and controlled pilot authorization is approved; the current repository baseline remains production_applicable=false.",
        ],
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    metrics = report.get("business_metrics", {})
    gaps = report.get("operator_evidence_gaps", {})
    contract = report.get("operator_data_contract_diagnostics", {})
    authorization_scope = report.get("pilot_authorization_scope", {})
    platform_actor_runtime = report.get("platform_actor_runtime", {})
    incident_evidence_graph = report.get("incident_evidence_graph", {})
    lines = [
        "# NOC Pilot Evidence Archive",
        "",
        f"- status: `{report.get('status')}`",
        f"- rehearsal_ready: `{report.get('rehearsal_ready')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- controlled_pilot_ready: `{report.get('controlled_pilot_ready')}`",
        f"- external_submission_allowed: `{report.get('external_submission_allowed')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Go/No-Go",
        "",
    ]
    for key, value in report.get("go_no_go", {}).items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(
        [
            "",
            "## Business Metrics",
            "",
            f"- scenario_count: `{metrics.get('scenario_count')}`",
            f"- top1_accuracy: `{metrics.get('top1_accuracy')}`",
            f"- top3_accuracy: `{metrics.get('top3_accuracy')}`",
            f"- mcp_servers: `{metrics.get('mcp_servers')}`",
            f"- available_tool_count: `{metrics.get('available_tool_count')}`",
            f"- closed_loop_complete_rate: `{metrics.get('closed_loop_complete_rate')}`",
            f"- affected_users_total: `{metrics.get('affected_users_total')}`",
            f"- mttr_saved_minutes_total: `{metrics.get('mttr_saved_minutes_total')}`",
            "",
            "## Operator Evidence Gaps",
            "",
            f"- status: `{gaps.get('status')}`",
            f"- ready: `{gaps.get('ready')}`",
            f"- category_gap_count: `{gaps.get('category_gap_count')}`",
            f"- dataset_gap_count: `{gaps.get('dataset_gap_count')}`",
            f"- next_best_action: {gaps.get('next_best_action')}",
            "",
            "### Owner Action Queue",
            "",
            "| Priority | Category | Owner | Deliverable | Open Items | Validation |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for item in gaps.get("owner_action_queue", []):
        lines.append(
            f"| `{item.get('priority')}` | `{item.get('category')}` | "
            f"{item.get('owner_hint')} | {item.get('deliverable')} | "
            f"`{item.get('open_items')}` | `{item.get('recommended_validation')}` |"
        )
    lines.extend(
        [
            "",
            "## Operator Data Contract Diagnostics",
            "",
            f"- status: `{contract.get('status')}`",
            f"- ready: `{contract.get('ready')}`",
            f"- contract_check_ready: `{contract.get('contract_check_ready')}`",
            f"- production_evidence: `{contract.get('production_evidence')}`",
            f"- readiness_scope: `{contract.get('readiness_scope')}`",
            f"- external_sample_ready: `{contract.get('external_sample_ready')}`",
            f"- external_sample_gap_open_items: `{contract.get('external_sample_gap', {}).get('open_items')}`",
            f"- external_sample_quality_summary: `{contract.get('external_sample_gap', {}).get('quality_summary')}`",
            f"- external_sample_quality_open_items: `{contract.get('external_sample_gap', {}).get('quality_open_items')}`",
            f"- operator_sample_quality_matrix: `{contract.get('operator_sample_quality_matrix')}`",
            f"- sample_mode: `{contract.get('sample_mode')}`",
            f"- mapping_profile: `{contract.get('mapping_profile')}`",
            f"- failure_categories: `{contract.get('failure_category_counts')}`",
            f"- warning_categories: `{contract.get('warning_category_counts')}`",
            f"- missing_files: `{contract.get('missing_files')}`",
            f"- next_best_action: {contract.get('next_best_action')}",
            f"- evidence_boundary_note: {contract.get('evidence_boundary_note')}",
            "",
            "## Pilot Authorization Scope",
            "",
            f"- scope_ready: `{authorization_scope.get('scope_ready')}`",
            f"- external_submission_go_no_go: `{authorization_scope.get('external_submission_go_no_go')}`",
            f"- requested_scenario_id: `{authorization_scope.get('requested_scenario_id')}`",
            f"- authorization_file_status: `{authorization_scope.get('authorization_file_status')}`",
            f"- allowed_scenarios: `{authorization_scope.get('approved_scope', {}).get('allowed_scenarios')}`",
            f"- required_external_targets: `{authorization_scope.get('requested_scope', {}).get('required_external_targets')}`",
            f"- allowed_external_targets: `{authorization_scope.get('approved_scope', {}).get('allowed_external_targets')}`",
            f"- required_action_modes: `{authorization_scope.get('requested_scope', {}).get('required_action_modes')}`",
            f"- allowed_action_modes: `{authorization_scope.get('approved_scope', {}).get('allowed_action_modes')}`",
            f"- missing_external_targets: `{authorization_scope.get('missing_external_targets')}`",
            f"- missing_action_modes: `{authorization_scope.get('missing_action_modes')}`",
            f"- open_items: `{authorization_scope.get('open_items')}`",
            "",
            "## Platform Actor Runtime",
            "",
            f"- status: `{platform_actor_runtime.get('status')}`",
            f"- ready: `{platform_actor_runtime.get('ready')}`",
            f"- production_evidence: `{platform_actor_runtime.get('production_evidence')}`",
            f"- evidence_scope: `{platform_actor_runtime.get('evidence_scope')}`",
            f"- profile_path: `{platform_actor_runtime.get('profile_path')}`",
            f"- actor_env_overrides_used: `{platform_actor_runtime.get('actor_env_overrides_used')}`",
            f"- data_mode_real_api: `{platform_actor_runtime.get('data_mode_real_api')}`",
            f"- handoff_real_api: `{platform_actor_runtime.get('handoff_real_api')}`",
            f"- receipt_real_api: `{platform_actor_runtime.get('receipt_real_api')}`",
            f"- source_fallback_disabled: `{platform_actor_runtime.get('source_fallback_disabled')}`",
            f"- post_receipt_closeout_state: `{platform_actor_runtime.get('post_receipt_closeout_state')}`",
            f"- evidence_boundary_note: {platform_actor_runtime.get('evidence_boundary_note')}",
            "",
            "## Incident Evidence Graph",
            "",
            f"- status: `{incident_evidence_graph.get('status')}`",
            f"- graph_status: `{incident_evidence_graph.get('graph_status')}`",
            f"- ready: `{incident_evidence_graph.get('ready')}`",
            f"- production_evidence: `{incident_evidence_graph.get('production_evidence')}`",
            f"- evidence_scope: `{incident_evidence_graph.get('evidence_scope')}`",
            f"- scenario_id: `{incident_evidence_graph.get('scenario_id')}`",
            f"- node_count: `{incident_evidence_graph.get('node_count')}`",
            f"- edge_count: `{incident_evidence_graph.get('edge_count')}`",
            f"- domain_count: `{incident_evidence_graph.get('domain_count')}`",
            f"- counter_evidence_edge_count: `{incident_evidence_graph.get('counter_evidence_edge_count')}`",
            f"- closed_loop_ready: `{incident_evidence_graph.get('closed_loop_ready')}`",
            f"- rca_explainability_ready: `{incident_evidence_graph.get('rca_explainability_ready')}`",
            f"- receipt_reconciliation_ready: `{incident_evidence_graph.get('receipt_reconciliation_ready')}`",
            f"- operator_evidence_required_for_production: `{incident_evidence_graph.get('operator_evidence_required_for_production')}`",
            f"- evidence_boundary_note: {incident_evidence_graph.get('evidence_boundary_note')}",
            "",
            "## Artifact Index",
            "",
            "| Artifact | Exists | Production Evidence | Type | Purpose |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for item in report.get("artifact_index", []):
        lines.append(
            f"| `{item.get('name')}` | `{item.get('exists')}` | "
            f"`{item.get('production_evidence')}` | `{item.get('artifact_type')}` | "
            f"{item.get('purpose')} |"
        )

    hard_stops = report.get("hard_stop_conditions", [])
    if hard_stops:
        lines.extend(["", "## Hard Stops", ""])
        for item in hard_stops:
            lines.append(f"- `{item.get('condition')}`: {item.get('action')}")

    lines.extend(["", "## Archive Notes", ""])
    lines.extend(f"- {item}" for item in report.get("archive_notes", []))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a NOC pilot evidence archive/index.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = build_archive(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] in {"ready_for_operator_handoff_archive", "controlled_pilot_archive_ready"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
