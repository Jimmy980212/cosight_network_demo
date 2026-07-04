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

from network_demo.adapters.mock_real_api_server import DATASET_FILES


DOCS_DIR = REPO_ROOT / "network_demo" / "docs"

DEFAULT_GATE_JSON = DOCS_DIR / "production_readiness_gate.json"
DEFAULT_PREFLIGHT_JSON = DOCS_DIR / "controlled_pilot_preflight.json"
DEFAULT_ACCEPTANCE_JSON = DOCS_DIR / "controlled_pilot_acceptance.json"
DEFAULT_OPERATOR_AUDIT_JSON = DOCS_DIR / "operator_evidence_intake_audit.json"
DEFAULT_REQUEST_PACKET_JSON = DOCS_DIR / "operator_evidence_request_packet.json"
DEFAULT_SAMPLE_QUALITY_MATRIX_JSON = DOCS_DIR / "operator_sample_quality_matrix.json"
DEFAULT_BUNDLE_CHECK_JSON = DOCS_DIR / "operator_onboarding_bundle_check.json"
DEFAULT_EVIDENCE_PACK_JSON = DOCS_DIR / "noc_pilot_evidence_pack.json"
DEFAULT_ARCHIVE_JSON = DOCS_DIR / "noc_pilot_evidence_archive.json"
DEFAULT_JUDGE_WALKTHROUGH_MD = DOCS_DIR / "judge_walkthrough.md"
DEFAULT_COMPETITION_STORYBOARD_MD = DOCS_DIR / "competition_storyboard.md"
DEFAULT_JUDGING_RUBRIC_MAPPING_MD = DOCS_DIR / "judging_rubric_mapping.md"
DEFAULT_SAFETY_AND_GOVERNANCE_MD = DOCS_DIR / "safety_and_governance.md"
DEFAULT_DEMO_SCRIPT_MD = DOCS_DIR / "demo_script_3min.md"
DEFAULT_PRESENTATION_ARTIFACTS_SMOKE_JSON = DOCS_DIR / "presentation_artifacts_smoke.json"
DEFAULT_PLATFORM_ACTOR_SMOKE_JSON = (
    DOCS_DIR
    / "platform_actor_smoke"
    / "network_diagnosis"
    / "network_actor_smoke"
    / "platform_actor_smoke_summary.json"
)
DEFAULT_OUTPUT_JSON = DOCS_DIR / "operator_delivery_status.json"
DEFAULT_OUTPUT_MD = DOCS_DIR / "operator_delivery_status.md"
OPERATOR_MAPPING_BASE_PROFILE = "operator_variant_aliases"
OPERATOR_MAPPING_DRAFT_PROFILE = "operator_mapping_profile_draft"
OPERATOR_MAPPING_DRAFT_PATH = "D:\\secure\\operator_onboarding_bundle\\operator_mapping_profile.draft.json"

BASELINE_BOOTSTRAP_GATE_CHECKS = {
    "operator_evidence_intake_audit_smoke",
    "operator_evidence_request_packet_smoke",
    "operator_delivery_status_smoke",
    "noc_pilot_handoff_checklist_smoke",
    "controlled_pilot_acceptance_smoke",
    "controlled_pilot_preflight_smoke",
    "noc_pilot_runbook_smoke",
    "noc_pilot_evidence_archive_smoke",
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"status": "missing", "path": str(path)}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"status": "failed", "path": str(path), "error": str(exc)}
    return payload if isinstance(payload, dict) else {"status": "failed", "path": str(path)}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _unique(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in (None, ""):
            continue
        text = str(value)
        if text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _failed_gate_items(gate: dict[str, Any]) -> list[str]:
    return [
        str(item.get("name"))
        for item in gate.get("checks", [])
        if isinstance(item, dict) and item.get("ok") is not True
    ]


def _baseline_failed_gate_items(gate: dict[str, Any]) -> list[str]:
    return [
        str(item.get("name"))
        for item in gate.get("checks", [])
        if (
            isinstance(item, dict)
            and item.get("ok") is not True
            and item.get("severity") == "error"
            and str(item.get("name")) not in BASELINE_BOOTSTRAP_GATE_CHECKS
        )
    ]


def _baseline_rehearsal_ready(gate: dict[str, Any]) -> bool:
    return gate.get("rehearsal_ready") is True or not _baseline_failed_gate_items(gate)


def _artifact_status(name: str, path: Path, purpose: str) -> dict[str, Any]:
    exists = path.exists()
    payload = _load_json(path) if path.suffix.lower() == ".json" else {}
    return {
        "name": name,
        "path": str(path),
        "exists": exists,
        "status": payload.get("status", "ok" if exists else "missing"),
        "ready": payload.get("ready"),
        "production_applicable": payload.get("production_applicable"),
        "purpose": purpose,
    }


def _owner_progress(audit: dict[str, Any], packet: dict[str, Any]) -> list[dict[str, Any]]:
    owner_requests = [
        item for item in _as_list(packet.get("owner_requests")) if isinstance(item, dict)
    ]
    if owner_requests:
        return [
            {
                "owner": item.get("owner") or item.get("owner_hint"),
                "owner_hint": item.get("owner_hint"),
                "top_priority": item.get("top_priority"),
                "categories": item.get("categories", []),
                "action_count": item.get("action_count"),
                "deliverables": item.get("deliverables", []),
                "required_files": item.get("required_files", []),
                "open_items": item.get("open_items", []),
                "validation_commands": item.get("validation_commands", []),
                "owner_request_files": [
                    file_item.get("path")
                    for file_item in _as_list(packet.get("owner_request_files"))
                    if isinstance(file_item, dict)
                    and file_item.get("owner_hint") == item.get("owner_hint")
                ],
                "state": "blocked" if item.get("open_items") else "ready",
            }
            for item in owner_requests
        ]

    queue = [item for item in _as_list(audit.get("owner_action_queue")) if isinstance(item, dict)]
    return [
        {
            "owner": item.get("owner") or item.get("owner_hint"),
            "owner_hint": item.get("owner_hint"),
            "top_priority": item.get("priority"),
            "categories": [item.get("category")],
            "action_count": 1,
            "deliverables": [item.get("deliverable")],
            "required_files": [item.get("evidence")] if item.get("evidence") else [],
            "open_items": item.get("open_items", []),
            "validation_commands": [item.get("recommended_validation")],
            "owner_request_files": [],
            "state": "blocked",
        }
        for item in queue
    ]


def _with_machine_owner(item: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(item)
    normalized["owner"] = normalized.get("owner") or normalized.get("owner_hint")
    return normalized


def _dataset_checklist(audit: dict[str, Any]) -> list[dict[str, Any]]:
    samples = [
        item for item in _as_list(audit.get("dataset_samples")) if isinstance(item, dict)
    ]
    by_file = {str(item.get("file")): item for item in samples}
    checklist: list[dict[str, Any]] = []
    for filename in DATASET_FILES:
        item = by_file.get(filename, {})
        checklist.append(
            {
                "file": filename,
                "dataset": Path(filename).stem,
                "status": item.get("status", "missing"),
                "source_hint": item.get("source_hint"),
                "found_path": item.get("found_path"),
                "open_items": item.get("open_items", ["sample_file_missing"]),
                "expected_candidates": item.get("expected_candidates", []),
            }
        )
    return checklist


def _evidence_category_checklist(audit: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        _with_machine_owner({
            "name": item.get("name"),
            "ready": item.get("ready"),
            "state": item.get("state"),
            "status": item.get("status"),
            "owner": item.get("owner") or item.get("owner_hint"),
            "owner_hint": item.get("owner_hint"),
            "evidence": item.get("evidence"),
            "open_items": item.get("open_items", []),
            "remediation": item.get("remediation"),
        })
        for item in _as_list(audit.get("evidence_categories"))
        if isinstance(item, dict)
    ]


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


def _validation_commands(
    audit: dict[str, Any],
    packet: dict[str, Any],
    archive: dict[str, Any],
) -> list[dict[str, str]]:
    commands: dict[str, dict[str, str]] = {}
    for source in (audit, packet, archive):
        for item in _as_list(source.get("validation_commands")):
            if not isinstance(item, dict) or not item.get("name"):
                continue
            normalized = _normalize_validation_command(item)
            commands[normalized["name"]] = normalized

    commands["operator_delivery_status"] = {
        "name": "operator_delivery_status",
        "purpose": "Refresh the operator-facing delivery status without external submission.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\create_operator_delivery_status.py",
    }
    commands["operator_delivery_status_smoke"] = {
        "name": "operator_delivery_status_smoke",
        "purpose": "Validate the delivery status preserves go/no-go and evidence boundaries.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_delivery_status_smoke.py",
    }
    commands["presentation_artifacts_smoke"] = {
        "name": "presentation_artifacts_smoke",
        "purpose": "Validate judge and NOC handoff materials explain the incident evidence graph and production evidence boundary.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_presentation_artifacts_smoke.py",
    }
    commands["operator_sample_quality_matrix"] = {
        "name": "operator_sample_quality_matrix",
        "purpose": "Refresh the dataset-level go/no-go matrix for sanitized operator samples.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_sample_quality_matrix.py --sample-dir D:\\secure\\samples\\operator_payloads",
    }
    commands["operator_sample_quality_matrix_smoke"] = {
        "name": "operator_sample_quality_matrix_smoke",
        "purpose": "Validate sample matrix ready, missing-file, redaction, and quality-warning paths.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_sample_quality_matrix_smoke.py",
    }
    commands["operator_mapping_profile_template"] = {
        "name": "operator_mapping_profile_template",
        "purpose": "Generate a draft operator field-mapping profile from sanitized samples before contract validation.",
        "command": (
            ".venv\\Scripts\\python.exe -X utf8 "
            "network_demo\\evaluation\\create_operator_mapping_profile_template.py "
            "--sample-dir D:\\secure\\samples\\operator_payloads "
            f"--base-profile {OPERATOR_MAPPING_BASE_PROFILE} "
            f"--draft-profile-name {OPERATOR_MAPPING_DRAFT_PROFILE} "
            f"--output-profile {OPERATOR_MAPPING_DRAFT_PATH}"
        ),
    }
    commands["operator_mapping_profile_template_smoke"] = {
        "name": "operator_mapping_profile_template_smoke",
        "purpose": "Validate draft profile generation for canonical, vendor-envelope, alias, and missing-sample paths.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_mapping_profile_template_smoke.py",
    }
    commands["controlled_pilot_preflight"] = {
        "name": "controlled_pilot_preflight",
        "purpose": "Refresh the read-only controlled pilot preflight without external submission.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_controlled_pilot_preflight.py",
    }
    commands["controlled_pilot_preflight_smoke"] = {
        "name": "controlled_pilot_preflight_smoke",
        "purpose": "Validate preflight safety boundaries and operator evidence hard stops.",
        "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_controlled_pilot_preflight_smoke.py",
    }
    return list(commands.values())


def _what_can_run_now() -> list[dict[str, str]]:
    return [
        {
            "name": "competition_demo_rehearsal",
            "scope": "local_rehearsal",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\run_competition_demo.py --closed-loop-replay",
        },
        {
            "name": "benchmark_scorecard",
            "scope": "local_rehearsal",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_benchmark.py",
        },
        {
            "name": "production_readiness_gate_baseline",
            "scope": "non_submitting_gate",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_production_readiness_gate.py",
        },
        {
            "name": "operator_evidence_intake_audit",
            "scope": "non_submitting_gap_audit",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_evidence_intake_audit.py",
        },
        {
            "name": "operator_evidence_request_packet",
            "scope": "operator_request_material",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\create_operator_evidence_request_packet.py",
        },
        {
            "name": "controlled_pilot_preflight",
            "scope": "read_only_controlled_pilot_preflight",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_controlled_pilot_preflight.py",
        },
        {
            "name": "platform_actor_smoke",
            "scope": "mock_real_api_actor_rehearsal",
            "command": ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_platform_actor_smoke.py",
        },
    ]


def _blocked_until_operator_evidence() -> list[dict[str, Any]]:
    return [
        {
            "name": "strict_production_gate",
            "requires": [
                "real_operator_profile",
                "operator_payload_samples",
                "operator_mapping_profile_draft",
                "external_noc_receipt_samples",
                "operator_approved_noc_expert_feedback",
            ],
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_production_readiness_gate.py "
                "--production-profile D:\\secure\\profiles\\operator_noc_profile.json "
                "--require-production-profile --check-env --require-endpoint-reachability "
                "--sample-dir D:\\secure\\samples\\operator_payloads --require-sample-dir "
                f"--sample-profile {OPERATOR_MAPPING_DRAFT_PROFILE} "
                f"--sample-mapping-path {OPERATOR_MAPPING_DRAFT_PATH} "
                "--receipt-sample-path D:\\secure\\samples\\noc_receipts.json --require-receipt-sample "
                "--expert-feedback-path D:\\secure\\samples\\noc_expert_feedback.json --require-expert-feedback"
            ),
        },
        {
            "name": "noc_expert_feedback_audit",
            "requires": [
                "operator_approved_noc_expert_feedback",
            ],
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_noc_expert_feedback_audit.py "
                "--feedback-path D:\\secure\\samples\\noc_expert_feedback.json "
                "--require-production-feedback"
            ),
        },
        {
            "name": "controlled_pilot_acceptance",
            "requires": [
                "strict_production_gate",
                "pilot_authorization",
                "external_submission_scope",
            ],
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_controlled_pilot_acceptance.py "
                "--bundle-dir D:\\secure\\operator_onboarding_bundle "
                "--profile D:\\secure\\profiles\\operator_noc_profile.json "
                "--sample-dir D:\\secure\\samples\\operator_payloads "
                "--receipt-sample-path D:\\secure\\samples\\noc_receipts.json "
                "--expert-feedback-path D:\\secure\\samples\\noc_expert_feedback.json "
                "--pilot-authorization-path D:\\secure\\operator_onboarding_bundle\\pilot_authorization.json "
                "--check-env"
            ),
        },
        {
            "name": "external_submission_demo",
            "requires": [
                "production_applicability_blockers_cleared",
                "controlled_pilot_ready_true",
                "operator_approved_authorization",
            ],
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_pilot_evidence_pack.py "
                "--bundle-dir D:\\secure\\operator_onboarding_bundle "
                "--profile D:\\secure\\profiles\\operator_noc_profile.json "
                "--sample-dir D:\\secure\\samples\\operator_payloads "
                "--receipt-sample-path D:\\secure\\samples\\noc_receipts.json "
                "--check-env --run-demo "
                "--pilot-authorization-path D:\\secure\\operator_onboarding_bundle\\pilot_authorization.json "
                "--allow-external-submission"
            ),
        },
    ]


def _current_phase(go_no_go: dict[str, Any]) -> str:
    if go_no_go.get("external_submission_allowed") is True:
        return "external_submission_authorized"
    if go_no_go.get("controlled_pilot_ready") is True:
        return "controlled_pilot_ready"
    if go_no_go.get("production_gate_ready") is True:
        return "waiting_for_controlled_pilot_acceptance"
    if go_no_go.get("operator_evidence_ready") is True:
        return "waiting_for_strict_production_gate"
    if go_no_go.get("rehearsal_ready") is True:
        return "waiting_for_operator_evidence"
    return "stabilize_rehearsal"


def build_status(
    gate_json: Path = DEFAULT_GATE_JSON,
    preflight_json: Path = DEFAULT_PREFLIGHT_JSON,
    acceptance_json: Path = DEFAULT_ACCEPTANCE_JSON,
    operator_audit_json: Path = DEFAULT_OPERATOR_AUDIT_JSON,
    request_packet_json: Path = DEFAULT_REQUEST_PACKET_JSON,
    sample_quality_matrix_json: Path = DEFAULT_SAMPLE_QUALITY_MATRIX_JSON,
    bundle_check_json: Path = DEFAULT_BUNDLE_CHECK_JSON,
    evidence_pack_json: Path = DEFAULT_EVIDENCE_PACK_JSON,
    archive_json: Path = DEFAULT_ARCHIVE_JSON,
    presentation_artifacts_smoke_json: Path = DEFAULT_PRESENTATION_ARTIFACTS_SMOKE_JSON,
    platform_actor_smoke_json: Path = DEFAULT_PLATFORM_ACTOR_SMOKE_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    gate = _load_json(gate_json)
    preflight = _load_json(preflight_json)
    acceptance = _load_json(acceptance_json)
    audit = _load_json(operator_audit_json)
    packet = _load_json(request_packet_json)
    sample_quality_matrix = _load_json(sample_quality_matrix_json)
    archive = _load_json(archive_json)
    presentation_artifacts_smoke = _load_json(presentation_artifacts_smoke_json)
    platform_actor_smoke = _load_json(platform_actor_smoke_json)
    gate_failed_items = _failed_gate_items(gate)
    baseline_failed_gate_items = _baseline_failed_gate_items(gate)
    owner_progress = _owner_progress(audit, packet)
    dataset_checklist = _dataset_checklist(audit)
    evidence_categories = _evidence_category_checklist(audit)
    blocked_categories = [
        item.get("name") for item in evidence_categories if item.get("ready") is not True
    ]
    go_no_go = {
        "rehearsal_ready": _baseline_rehearsal_ready(gate),
        "operator_evidence_ready": audit.get("ready") is True,
        "production_gate_ready": gate.get("production_applicable") is True,
        "controlled_pilot_ready": acceptance.get("controlled_pilot_ready") is True,
        "controlled_pilot_preflight_ready": (
            preflight.get("ready_for_controlled_pilot_execution") is True
        ),
        "archive_ready": archive.get("status")
        in {"ready_for_operator_handoff_archive", "controlled_pilot_archive_ready"},
        "production_applicable": gate.get("production_applicable") is True
        and acceptance.get("production_applicable") is True
        and archive.get("production_applicable") is True,
        "external_submission_allowed": archive.get("external_submission_allowed") is True,
        "failed_gate_items": gate_failed_items,
        "baseline_failed_gate_items": baseline_failed_gate_items,
    }
    go_no_go["current_phase"] = _current_phase(go_no_go)
    external_blockers = _unique(
        gate_failed_items
        + _as_list(audit.get("blocking_items"))
        + _as_list(preflight.get("blocking_items"))
        + _as_list(acceptance.get("blocking_items"))
        + blocked_categories
    )
    status = (
        "external_submission_authorized"
        if go_no_go["external_submission_allowed"]
        else (
            "controlled_pilot_ready"
            if go_no_go["controlled_pilot_ready"]
            else (
                "waiting_for_operator_evidence"
                if go_no_go["rehearsal_ready"]
                else "needs_rehearsal_stabilization"
            )
        )
    )
    platform_runtime = platform_actor_smoke.get("actor_runtime_real_api", {})
    report = {
        "schema_version": "operator_delivery_status.v1",
        "status": status,
        "production_applicable": go_no_go["production_applicable"],
        "external_submission_allowed": go_no_go["external_submission_allowed"],
        "next_best_action": (
            audit.get("next_best_action")
            or archive.get("next_best_action")
            or "Run the operator evidence intake audit and resolve production gate blockers."
        ),
        "go_no_go": go_no_go,
        "owner_progress": owner_progress,
        "owner_count": len(owner_progress),
        "required_file_checklist": {
            "evidence_categories": evidence_categories,
            "dataset_samples": dataset_checklist,
            "operator_sample_quality_matrix": {
                "status": sample_quality_matrix.get("status"),
                "production_sample_ready": sample_quality_matrix.get("production_sample_ready"),
                "go_no_go": sample_quality_matrix.get("go_no_go", {}),
                "summary": sample_quality_matrix.get("summary", {}),
                "next_best_action": sample_quality_matrix.get("next_best_action"),
            },
            "external_required_artifacts": [
                item
                for item in _as_list(archive.get("artifact_index"))
                if isinstance(item, dict) and item.get("artifact_type") == "external_required"
            ],
        },
        "blockers": {
            "count": len(external_blockers),
            "items": external_blockers,
            "production_gate_failed_items": gate_failed_items,
            "operator_evidence_blocked_categories": blocked_categories,
        },
        "run_now": _what_can_run_now(),
        "blocked_until_operator_evidence": _blocked_until_operator_evidence(),
        "validation_commands": _validation_commands(audit, packet, archive),
        "artifact_inventory": [
            _artifact_status("production_readiness_gate", gate_json, "Aggregated production readiness gate."),
            _artifact_status("controlled_pilot_preflight", preflight_json, "Read-only controlled pilot preflight."),
            _artifact_status("controlled_pilot_acceptance", acceptance_json, "Controlled pilot go/no-go."),
            _artifact_status("operator_evidence_intake_audit", operator_audit_json, "Operator evidence gap audit."),
            _artifact_status("operator_evidence_request_packet", request_packet_json, "Owner-routed evidence request packet."),
            _artifact_status("operator_sample_quality_matrix", sample_quality_matrix_json, "Dataset-level operator sample quality go/no-go matrix."),
            _artifact_status("operator_onboarding_bundle_check", bundle_check_json, "Private operator bundle validator."),
            _artifact_status("noc_pilot_evidence_pack", evidence_pack_json, "Pilot evidence pack."),
            _artifact_status("noc_pilot_evidence_archive", archive_json, "NOC pilot archive."),
            _artifact_status("judge_walkthrough", DEFAULT_JUDGE_WALKTHROUGH_MD, "Judge and operator walkthrough."),
            _artifact_status("competition_storyboard", DEFAULT_COMPETITION_STORYBOARD_MD, "5-7 minute NOC demo storyboard."),
            _artifact_status("judging_rubric_mapping", DEFAULT_JUDGING_RUBRIC_MAPPING_MD, "Competition rubric to evidence mapping."),
            _artifact_status("safety_and_governance", DEFAULT_SAFETY_AND_GOVERNANCE_MD, "NOC pilot safety and governance boundary."),
            _artifact_status("demo_script_3min", DEFAULT_DEMO_SCRIPT_MD, "Short competition demo script."),
            _artifact_status("presentation_artifacts_smoke", presentation_artifacts_smoke_json, "Presentation material smoke for evidence graph, rubric, and production boundary."),
            _artifact_status("platform_actor_smoke", platform_actor_smoke_json, "Co-Sight actor routing and mock real_api runtime smoke."),
        ],
        "presentation_artifacts": {
            "status": presentation_artifacts_smoke.get("status"),
            "production_applicable": presentation_artifacts_smoke.get("production_applicable"),
            "evidence_graph_ready_rate": presentation_artifacts_smoke.get("evidence_graph_ready_rate"),
            "failed_checks": presentation_artifacts_smoke.get("failed_checks", []),
            "checks": presentation_artifacts_smoke.get("checks", {}),
            "evidence_boundary_note": (
                "This validates presentation and handoff materials only; it is not operator production evidence."
            ),
        },
        "platform_actor_runtime": {
            "status": platform_runtime.get("status"),
            "production_evidence": False,
            "profile_path": platform_runtime.get("profile_path"),
            "checks": platform_runtime.get("checks", {}),
            "evidence_boundary_note": (
                "This proves Co-Sight actor real_api wiring against mock services only; "
                "it is not operator production evidence."
            ),
        },
        "evidence_boundary": {
            "local_rehearsal_is_not_production_evidence": True,
            "external_submission_requires_production_gate": True,
            "external_submission_requires_controlled_pilot_acceptance": True,
            "external_submission_requires_operator_authorization": True,
            "high_risk_actions_remain_manual_or_dry_run": True,
        },
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    go_no_go = report.get("go_no_go", {})
    blockers = report.get("blockers", {})
    lines = [
        "# Operator Delivery Status",
        "",
        f"- status: `{report.get('status')}`",
        f"- current_phase: `{go_no_go.get('current_phase')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- external_submission_allowed: `{report.get('external_submission_allowed')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Go/No-Go",
        "",
    ]
    for key, value in go_no_go.items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(
        [
            "",
            "## Current Blockers",
            "",
            f"- count: `{blockers.get('count')}`",
        ]
    )
    for item in blockers.get("items", []):
        lines.append(f"- `{item}`")

    lines.extend(
        [
            "",
            "## Owner Progress",
            "",
            "| Priority | Owner | Categories | State | Open Items | Validation |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for item in report.get("owner_progress", []):
        lines.append(
            f"| `{item.get('top_priority')}` | {item.get('owner_hint')} | "
            f"`{item.get('categories')}` | `{item.get('state')}` | "
            f"`{item.get('open_items')}` | `{item.get('validation_commands')}` |"
        )

    lines.extend(
        [
            "",
            "## Required Dataset Samples",
            "",
            "| File | Status | Found | Open Items |",
            "| --- | --- | --- | --- |",
        ]
    )
    for item in report.get("required_file_checklist", {}).get("dataset_samples", []):
        lines.append(
            f"| `{item.get('file')}` | `{item.get('status')}` | "
            f"`{item.get('found_path')}` | `{item.get('open_items')}` |"
        )

    sample_matrix = report.get("required_file_checklist", {}).get("operator_sample_quality_matrix", {})
    lines.extend(
        [
            "",
            "## Operator Sample Quality Matrix",
            "",
            f"- status: `{sample_matrix.get('status')}`",
            f"- production_sample_ready: `{sample_matrix.get('production_sample_ready')}`",
            f"- go_no_go: `{sample_matrix.get('go_no_go')}`",
            f"- summary: `{sample_matrix.get('summary')}`",
            f"- next_best_action: {sample_matrix.get('next_best_action')}",
        ]
    )

    lines.extend(["", "## Can Run Now", ""])
    for item in report.get("run_now", []):
        lines.extend([f"### {item.get('name')}", "", "```powershell", item.get("command", ""), "```", ""])

    lines.extend(["", "## Blocked Until Operator Evidence", ""])
    for item in report.get("blocked_until_operator_evidence", []):
        lines.extend(
            [
                f"### {item.get('name')}",
                "",
                f"- requires: `{item.get('requires')}`",
                "",
                "```powershell",
                item.get("command", ""),
                "```",
                "",
            ]
        )

    lines.extend(
        [
            "## Evidence Boundary",
            "",
        ]
    )
    for key, value in report.get("evidence_boundary", {}).items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(
        [
            "",
            "## Artifact Inventory",
            "",
            "| Artifact | Exists | Status | Production Applicable | Purpose |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for item in report.get("artifact_inventory", []):
        lines.append(
            f"| `{item.get('name')}` | `{item.get('exists')}` | `{item.get('status')}` | "
            f"`{item.get('production_applicable')}` | {item.get('purpose')} |"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create an operator-facing delivery status from current NOC pilot evidence."
    )
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()
    report = build_status(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] != "needs_rehearsal_stabilization" else 1


if __name__ == "__main__":
    raise SystemExit(main())
