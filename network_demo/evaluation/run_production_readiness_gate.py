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

from network_demo.evaluation.run_integration_profile_check import run_check as run_profile_check
from network_demo.evaluation.run_integration_reachability_check import run_check as run_reachability_check
from network_demo.evaluation.operator_onboarding_validation import scan_sample_redaction
from network_demo.evaluation.run_real_api_profile_check import (
    DEFAULT_PROFILE as DEFAULT_SAMPLE_PROFILE,
    run_profile_check as run_sample_profile_check,
)
from network_demo.evaluation.run_operator_data_contract_check import (
    run_contract_check as run_operator_data_contract_check,
)
from network_demo.evaluation.run_operator_sample_quality_matrix import (
    run_matrix as run_operator_sample_quality_matrix,
)
from network_demo.evaluation.run_noc_receipt_contract_check import (
    run_contract_check as run_receipt_contract_check,
)
from network_demo.evaluation.run_noc_expert_feedback_audit import (
    run_audit as run_noc_expert_feedback_audit,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "production_readiness_gate.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "production_readiness_gate.md"
DEFAULT_OPERATOR_PROFILE = REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_noc_profile.example.json"

SCORECARD_JSON = REPO_ROOT / "network_demo" / "docs" / "scorecard.json"
TCEGR_BENCHMARK_JSON = REPO_ROOT / "network_demo" / "docs" / "tcegr_algorithm_benchmark.json"
TCEGR_BENCHMARK_MD = REPO_ROOT / "network_demo" / "docs" / "tcegr_algorithm_benchmark.md"
MANIFEST_JSON = REPO_ROOT / "network_demo" / "docs" / "competition_demo_manifest.json"
COMPETITION_REPORT_JSON = REPO_ROOT / "network_demo" / "docs" / "competition_demo_report.json"
SCENARIO_CATALOG_JSON = REPO_ROOT / "network_demo" / "data" / "scenario_catalog.json"
PLATFORM_ACTOR_SMOKE_JSON = (
    REPO_ROOT
    / "network_demo"
    / "docs"
    / "platform_actor_smoke"
    / "network_diagnosis"
    / "network_actor_smoke"
    / "platform_actor_smoke_summary.json"
)
PLATFORM_DEMO_ENTRY_TRACE_JSON = REPO_ROOT / "network_demo" / "docs" / "platform_demo_entry_trace.json"
LLM_PLATFORM_TRACE_SMOKE_JSON = REPO_ROOT / "network_demo" / "docs" / "llm_platform_trace_smoke.json"
WORK_SUBMISSION_README_MD = REPO_ROOT / "network_demo" / "docs" / "work_submission_readme.md"
SUBMISSION_INDEX_MD = REPO_ROOT / "network_demo" / "docs" / "submission_index.md"
INTEGRATION_PROFILE_SMOKE_JSON = REPO_ROOT / "network_demo" / "docs" / "integration_profile_smoke.json"
INCIDENT_INPUT_REAL_API_FULL_LOOP_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "incident_input_real_api_full_loop_smoke.json"
)
REAL_API_ADAPTER_SMOKE_JSON = REPO_ROOT / "network_demo" / "docs" / "real_api_adapter_smoke.json"
REAL_API_SAMPLE_ONBOARDING_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "real_api_sample_onboarding_smoke.json"
)
REAL_API_SAMPLE_EDGE_CASE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "real_api_sample_edge_case_smoke.json"
)
OPERATOR_ONBOARDING_BUNDLE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_smoke.json"
)
OPERATOR_ONBOARDING_BUNDLE_EDGE_CASE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_edge_case_smoke.json"
)
OPERATOR_ONBOARDING_TEMPLATE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_template_smoke.json"
)
OPERATOR_EVIDENCE_INTAKE_AUDIT_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit_smoke.json"
)
OPERATOR_EVIDENCE_REQUEST_PACKET_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_evidence_request_packet_smoke.json"
)
OPERATOR_DELIVERY_STATUS_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_delivery_status_smoke.json"
)
OPERATOR_SAMPLE_QUALITY_MATRIX_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_sample_quality_matrix_smoke.json"
)
OPERATOR_MAPPING_PROFILE_TEMPLATE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operator_mapping_profile_template_smoke.json"
)
NOC_EXPERT_FEEDBACK_AUDIT_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit_smoke.json"
)
NOC_RECEIPT_REAL_API_SMOKE_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_real_api_smoke.json"
NOC_RECEIPT_EDGE_CASE_REAL_API_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_receipt_edge_case_real_api_smoke.json"
)
NOC_RECEIPT_CONTRACT_CHECK_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check_smoke.json"
)
NOC_RECEIPT_MULTI_SCENARIO_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_receipt_multi_scenario_smoke.json"
)
PRODUCTION_READINESS_RECEIPT_EDGE_CASE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "production_readiness_receipt_edge_case_smoke.json"
)
NOC_PILOT_HANDOFF_CHECKLIST_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_pilot_handoff_checklist_smoke.json"
)
NOC_PILOT_EVIDENCE_PACK_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_pack_smoke.json"
)
PILOT_AUTHORIZATION_CHECK_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "pilot_authorization_check_smoke.json"
)
NOC_PILOT_REHEARSAL_BUNDLE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_pilot_rehearsal_bundle_smoke.json"
)
CONTROLLED_PILOT_ACCEPTANCE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_acceptance_smoke.json"
)
CONTROLLED_PILOT_PREFLIGHT_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_preflight_smoke.json"
)
NOC_PILOT_RUNBOOK_SMOKE_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_runbook_smoke.json"
NOC_PILOT_EVIDENCE_ARCHIVE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_archive_smoke.json"
)
OPERATIONAL_GUARDRAILS_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "operational_guardrails_smoke.json"
)
INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "incident_evidence_graph_smoke.json"
)

REQUIRED_PRESENTATION_ARTIFACTS = (
    REPO_ROOT / "network_demo" / "docs" / "competition_demo_report.md",
    REPO_ROOT / "network_demo" / "docs" / "competition_dashboard.html",
    REPO_ROOT / "network_demo" / "docs" / "business_value_scorecard.md",
    REPO_ROOT / "network_demo" / "docs" / "judge_walkthrough.md",
    REPO_ROOT / "network_demo" / "docs" / "competition_storyboard.md",
    REPO_ROOT / "network_demo" / "docs" / "judging_rubric_mapping.md",
    REPO_ROOT / "network_demo" / "docs" / "safety_and_governance.md",
    REPO_ROOT / "network_demo" / "docs" / "demo_script_3min.md",
    REPO_ROOT / "network_demo" / "docs" / "algorithm_whitepaper.md",
    REPO_ROOT / "network_demo" / "docs" / "tcegr_algorithm_benchmark.md",
    WORK_SUBMISSION_README_MD,
    SUBMISSION_INDEX_MD,
    REPO_ROOT / "network_demo" / "docs" / "platform_demo_entry_trace.md",
    REPO_ROOT / "network_demo" / "docs" / "llm_platform_trace_smoke.md",
)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_json_or_error(path: Path, errors: list[str]) -> dict[str, Any]:
    if not path.exists():
        errors.append(f"missing JSON artifact: {path}")
        return {}
    try:
        payload = _load_json(path)
    except Exception as exc:
        errors.append(f"could not parse {path}: {exc}")
        return {}
    if not isinstance(payload, dict):
        errors.append(f"{path} must contain a JSON object")
        return {}
    return payload


def _load_json_optional(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"status": "missing", "path": str(path)}
    try:
        payload = _load_json(path)
    except Exception as exc:
        return {"status": "failed", "path": str(path), "error": str(exc)}
    if not isinstance(payload, dict):
        return {"status": "failed", "path": str(path), "error": "json_root_must_be_object"}
    return payload


def _ratio_at_least(value: Any, threshold: float) -> bool:
    try:
        return float(value) >= threshold
    except (TypeError, ValueError):
        return False


def _check(name: str, ok: bool, severity: str, evidence: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "name": name,
        "ok": bool(ok),
        "severity": severity,
        "evidence": evidence,
        "details": details or {},
    }


def _scenario_count(catalog: dict[str, Any]) -> int:
    scenarios = catalog.get("scenarios", catalog if isinstance(catalog, list) else [])
    return len(scenarios) if isinstance(scenarios, list) else 0


def _business_value_checks(scorecard: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    business = scorecard.get("business_value", {})
    details = {
        "p1_scenario_count": business.get("p1_scenario_count"),
        "affected_users_total": business.get("affected_users_total"),
        "mttr_saved_minutes_total": business.get("mttr_saved_minutes_total"),
        "business_value_complete_rate": business.get("business_value_complete_rate"),
    }
    ok = (
        int(business.get("p1_scenario_count") or 0) >= 1
        and int(business.get("affected_users_total") or 0) > 0
        and int(business.get("mttr_saved_minutes_total") or 0) > 0
        and _ratio_at_least(business.get("business_value_complete_rate"), 1.0)
    )
    return ok, details


def _presentation_artifact_check() -> tuple[bool, dict[str, Any]]:
    artifacts = {str(path.relative_to(REPO_ROOT)): path.exists() for path in REQUIRED_PRESENTATION_ARTIFACTS}
    text_by_path: dict[str, str] = {}
    for path in REQUIRED_PRESENTATION_ARTIFACTS:
        if path.exists() and path.suffix.lower() in {".md", ".html"}:
            try:
                text_by_path[str(path.relative_to(REPO_ROOT))] = path.read_text(encoding="utf-8")
            except Exception:
                text_by_path[str(path.relative_to(REPO_ROOT))] = ""
    presentation_text = "\n".join(text_by_path.values())
    required_boundary_terms = {
        "production_applicable=false",
        "real_operator_profile",
        "operator_sample_mapping",
        "noc_receipt_contract_check",
        "noc_expert_feedback_production",
    }
    required_algorithm_terms = {
        "tcegr": ("T-CEGR",),
        "temporal_causal_evidence_graph_reasoner": (
            "Temporal Causal Evidence Graph Reasoner",
            "时序因果证据图推理器",
        ),
        "counterfactual_ablation": ("counterfactual ablation", "反事实消融"),
        "next_probes": ("next probes", "后续取证", "下一步取证"),
        "cosight_actor_mcp": ("Co-Sight Actor + MCP", "Co-Sight Actor + MCP 协同"),
    }
    docs_with_incident_graph = {
        name: (
            "Incident Evidence Graph" in text
            or "incident evidence graph" in text.lower()
            or "事件证据图" in text
        )
        for name, text in text_by_path.items()
        if name.endswith(("judge_walkthrough.md", "competition_storyboard.md", "judging_rubric_mapping.md", "safety_and_governance.md"))
    }
    docs_with_production_boundary = {
        name: (
            "production_applicable=false" in text
            or "production evidence" in text
            or "Production applicability" in text
            or "生产证据" in text
        )
        for name, text in text_by_path.items()
        if name.endswith(("judge_walkthrough.md", "competition_storyboard.md", "judging_rubric_mapping.md", "safety_and_governance.md"))
    }
    details = {
        "artifacts": artifacts,
        "docs_with_incident_graph": docs_with_incident_graph,
        "docs_with_production_boundary": docs_with_production_boundary,
        "required_boundary_terms_present": {
            term: term in presentation_text for term in sorted(required_boundary_terms)
        },
        "required_algorithm_terms_present": {
            term: any(option in presentation_text for option in options)
            for term, options in sorted(required_algorithm_terms.items())
        },
    }
    ok = (
        all(artifacts.values())
        and bool(docs_with_incident_graph)
        and all(docs_with_incident_graph.values())
        and bool(docs_with_production_boundary)
        and all(docs_with_production_boundary.values())
        and all(details["required_boundary_terms_present"].values())
        and all(details["required_algorithm_terms_present"].values())
    )
    return ok, details


def _run_example_profile_safety_check() -> dict[str, Any]:
    report = run_profile_check(
        profile_path=DEFAULT_OPERATOR_PROFILE,
        output_json=None,
        output_md=None,
        production=True,
        check_env=False,
        fail_on_warnings=True,
    )
    placeholder_warnings = [
        item for item in report.get("warnings", []) if "placeholder or local URL" in str(item)
    ]
    return {
        "status": report.get("status"),
        "production_ready": report.get("production_ready"),
        "warnings": report.get("summary", {}).get("warnings"),
        "placeholder_warning_count": len(placeholder_warnings),
        "operational_controls_ok": report.get("checks", {}).get("operational_controls", {}).get("ok"),
    }


def _run_candidate_profile_check(profile_path: Path | None, check_env: bool) -> dict[str, Any] | None:
    if not profile_path:
        return None
    report = run_profile_check(
        profile_path=profile_path,
        output_json=None,
        output_md=None,
        production=True,
        check_env=check_env,
        fail_on_warnings=True,
    )
    return {
        "status": report.get("status"),
        "production_ready": report.get("production_ready"),
        "warnings": report.get("summary", {}).get("warnings"),
        "errors": report.get("summary", {}).get("errors"),
        "profile_path": report.get("profile_path"),
        "requires_env_refs": report.get("checks", {})
        .get("production_demo_command", {})
        .get("requires_env_refs", []),
    }


def _run_candidate_reachability_check(profile_path: Path) -> dict[str, Any]:
    try:
        report = run_reachability_check(
            profile_path=profile_path,
            output_json=None,
            output_md=None,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "error": str(exc),
            "failed_sections": ["data_sources", "handoff", "receipt"],
        }
    return {
        "status": report.get("status"),
        "failed_sections": report.get("failed_sections", []),
        "checks": [
            {
                "section": item.get("section"),
                "ok": item.get("ok"),
                "status_code": item.get("status_code"),
                "url": item.get("url"),
                "error": item.get("error"),
                "auth_header_names": item.get("auth_header_names", []),
            }
            for item in report.get("checks", [])
        ],
    }


def _run_operator_sample_check(
    sample_dir: Path,
    sample_profile: str,
    sample_mapping_path: Path | None,
) -> dict[str, Any]:
    try:
        report = run_sample_profile_check(
            sample_dir=sample_dir,
            profile=sample_profile,
            mapping_path=sample_mapping_path,
            json_output=None,
            markdown_output=None,
            require_external_samples=True,
            fail_on_warnings=True,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "production_sample_ready": False,
            "error": str(exc),
            "sample_dir": str(sample_dir),
            "profile": sample_profile,
        }

    try:
        contract_report = run_operator_data_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
            mapping_profile=sample_profile,
            mapping_path=sample_mapping_path,
        )
    except Exception as exc:
        contract_report = {
            "status": "failed",
            "summary": {},
            "failure_category_counts": {"contract_check_exception": 1},
            "warning_category_counts": {},
            "failed_datasets": [],
            "next_best_action": f"Fix operator data contract check exception: {exc}",
            "error": str(exc),
        }

    coverage = report.get("sample_coverage", {})
    datasets = report.get("datasets", [])
    contract_failed_datasets = [
        item.get("file")
        for item in contract_report.get("datasets", [])
        if isinstance(item, dict) and item.get("status") != "ok"
    ]
    profile_ready = report.get("production_sample_ready") is True
    contract_ready = contract_report.get("status") == "ok"
    return {
        "status": "ok" if report.get("status") == "ok" and contract_ready else "failed",
        "production_sample_ready": profile_ready and contract_ready,
        "profile": report.get("profile"),
        "mapping_path": report.get("mapping_path"),
        "sample_mode": report.get("sample_mode"),
        "sample_dir": report.get("sample_dir"),
        "dataset_count": report.get("dataset_count"),
        "summary": report.get("summary", {}),
        "quality_summary": report.get("quality_summary", {}),
        "contract_check": {
            "status": contract_report.get("status"),
            "summary": contract_report.get("summary", {}),
            "failure_category_counts": contract_report.get("failure_category_counts", {}),
            "warning_category_counts": contract_report.get("warning_category_counts", {}),
            "failed_datasets": contract_failed_datasets,
            "next_best_action": contract_report.get("next_best_action"),
        },
        "expected_sample_count": len(coverage.get("expected_files", [])),
        "found_sample_count": len(coverage.get("found_files", [])),
        "missing_files": coverage.get("missing_files", []),
        "failed_datasets": [
            item.get("dataset")
            for item in datasets
            if isinstance(item, dict) and item.get("status") != "ok"
        ],
    }


def _run_operator_sample_quality_matrix(
    sample_dir: Path,
    sample_profile: str,
    sample_mapping_path: Path | None,
) -> dict[str, Any]:
    try:
        report = run_operator_sample_quality_matrix(
            sample_dir=sample_dir,
            mapping_profile=sample_profile,
            mapping_path=sample_mapping_path,
            require_redaction=True,
            output_json=None,
            output_md=None,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "production_sample_ready": False,
            "error": str(exc),
            "sample_dir": str(sample_dir),
            "mapping_profile": sample_profile,
        }
    return {
        "status": report.get("status"),
        "production_sample_ready": report.get("production_sample_ready"),
        "go_no_go": report.get("go_no_go", {}),
        "summary": report.get("summary", {}),
        "next_best_action": report.get("next_best_action"),
        "blocked_datasets": [
            {
                "dataset": item.get("dataset"),
                "file": item.get("file"),
                "quality_open_items": item.get("quality_open_items", []),
                "failure_categories": item.get("failure_categories", []),
                "warning_categories": item.get("warning_categories", []),
            }
            for item in report.get("dataset_matrix", [])
            if isinstance(item, dict) and item.get("ready") is not True
        ],
        "evidence_boundary_note": report.get("evidence_boundary_note"),
    }


def _run_operator_receipt_check(
    receipt_sample_path: Path,
    require_redaction: bool,
    require_closeout_ready: bool,
) -> dict[str, Any]:
    try:
        report = run_receipt_contract_check(
            sample_path=receipt_sample_path,
            require_redaction=require_redaction,
            require_closeout_ready=require_closeout_ready,
            output_json=None,
            output_md=None,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "contract_ready": False,
            "closeout_ready": False,
            "error": str(exc),
            "sample_path": str(receipt_sample_path),
        }

    return {
        "status": report.get("status"),
        "contract_ready": report.get("contract_ready"),
        "closeout_ready": report.get("closeout_ready"),
        "sample_path": report.get("sample_path"),
        "require_redaction": report.get("require_redaction"),
        "require_closeout_ready": report.get("require_closeout_ready"),
        "summary": report.get("summary", {}),
        "redaction": {
            "status": report.get("redaction", {}).get("status"),
            "ready": report.get("redaction", {}).get("ready"),
            "finding_count": report.get("redaction", {}).get("finding_count"),
        },
        "top_level_errors": report.get("top_level_errors", []),
        "blocked_incidents": [
            {
                "incident_id": item.get("incident_id"),
                "closeout_blockers": item.get("closeout_blockers", []),
            }
            for item in report.get("incidents", [])
            if item.get("closeout_ready") is not True
        ],
    }


def _run_operator_expert_feedback_check(expert_feedback_path: Path) -> dict[str, Any]:
    try:
        report = run_noc_expert_feedback_audit(
            feedback_path=expert_feedback_path,
            output_json=None,
            output_md=None,
            require_production_feedback=True,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "production_feedback_evidence": False,
            "error": str(exc),
            "feedback_path": str(expert_feedback_path),
        }

    return {
        "status": report.get("status"),
        "production_feedback_evidence": report.get("production_feedback_evidence"),
        "require_production_feedback": report.get("require_production_feedback"),
        "feedback_path": report.get("feedback_path"),
        "feedback_scope": report.get("feedback_scope"),
        "scenario_count": report.get("scenario_count"),
        "feedback_record_count": report.get("feedback_record_count"),
        "missing_scenarios": report.get("missing_scenarios", []),
        "orphan_feedback_scenarios": report.get("orphan_feedback_scenarios", []),
        "duplicate_scenarios": report.get("duplicate_scenarios", []),
        "agreement_summary": report.get("agreement_summary", {}),
        "checks": report.get("checks", {}),
        "next_best_action": report.get("next_best_action"),
        "evidence_boundary_note": report.get("evidence_boundary_note"),
    }


def run_gate(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    production_profile: Path | None = None,
    require_production_profile: bool = False,
    check_env: bool = False,
    require_endpoint_reachability: bool = False,
    sample_dir: Path | None = None,
    require_sample_dir: bool = False,
    sample_profile: str = DEFAULT_SAMPLE_PROFILE,
    sample_mapping_path: Path | None = None,
    include_sample_smoke_artifacts: bool = True,
    receipt_sample_path: Path | None = None,
    require_receipt_sample: bool = False,
    require_receipt_redaction: bool = True,
    require_receipt_closeout_ready: bool = True,
    expert_feedback_path: Path | None = None,
    require_expert_feedback: bool = False,
) -> dict[str, Any]:
    artifact_errors: list[str] = []
    catalog = _load_json_or_error(SCENARIO_CATALOG_JSON, artifact_errors)
    scorecard = _load_json_or_error(SCORECARD_JSON, artifact_errors)
    tcegr_benchmark = _load_json_or_error(TCEGR_BENCHMARK_JSON, artifact_errors)
    manifest = _load_json_or_error(MANIFEST_JSON, artifact_errors)
    competition_report = _load_json_or_error(COMPETITION_REPORT_JSON, artifact_errors)
    platform_actor_smoke = _load_json_or_error(PLATFORM_ACTOR_SMOKE_JSON, artifact_errors)
    platform_demo_entry = _load_json_or_error(PLATFORM_DEMO_ENTRY_TRACE_JSON, artifact_errors)
    llm_platform_trace_smoke = _load_json_optional(LLM_PLATFORM_TRACE_SMOKE_JSON)
    integration_profile_smoke = _load_json_or_error(INTEGRATION_PROFILE_SMOKE_JSON, artifact_errors)
    incident_input_real_api_full_loop_smoke = _load_json_or_error(
        INCIDENT_INPUT_REAL_API_FULL_LOOP_SMOKE_JSON, artifact_errors
    )
    real_api_adapter_smoke = _load_json_or_error(REAL_API_ADAPTER_SMOKE_JSON, artifact_errors)
    real_api_sample_onboarding_smoke: dict[str, Any] = {}
    real_api_sample_edge_case_smoke: dict[str, Any] = {}
    operator_onboarding_bundle_smoke: dict[str, Any] = {}
    operator_onboarding_bundle_edge_case_smoke: dict[str, Any] = {}
    operator_onboarding_template_smoke: dict[str, Any] = {}
    operator_evidence_intake_audit_smoke: dict[str, Any] = {}
    operator_evidence_request_packet_smoke: dict[str, Any] = {}
    operator_delivery_status_smoke: dict[str, Any] = {}
    operator_sample_quality_matrix_smoke: dict[str, Any] = {}
    operator_mapping_profile_template_smoke: dict[str, Any] = {}
    noc_expert_feedback_audit_smoke: dict[str, Any] = {}
    noc_receipt_contract_check_smoke: dict[str, Any] = {}
    noc_receipt_multi_scenario_smoke: dict[str, Any] = {}
    production_readiness_receipt_edge_case_smoke: dict[str, Any] = {}
    noc_pilot_handoff_checklist_smoke: dict[str, Any] = {}
    noc_pilot_evidence_pack_smoke: dict[str, Any] = {}
    pilot_authorization_check_smoke: dict[str, Any] = {}
    noc_pilot_rehearsal_bundle_smoke: dict[str, Any] = {}
    controlled_pilot_acceptance_smoke: dict[str, Any] = {}
    controlled_pilot_preflight_smoke: dict[str, Any] = {}
    noc_pilot_runbook_smoke: dict[str, Any] = {}
    noc_pilot_evidence_archive_smoke: dict[str, Any] = {}
    operational_guardrails_smoke = _load_json_or_error(
        OPERATIONAL_GUARDRAILS_SMOKE_JSON, artifact_errors
    )
    incident_evidence_graph_smoke = _load_json_or_error(
        INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON, artifact_errors
    )
    if include_sample_smoke_artifacts:
        real_api_sample_onboarding_smoke = _load_json_or_error(
            REAL_API_SAMPLE_ONBOARDING_SMOKE_JSON, artifact_errors
        )
        real_api_sample_edge_case_smoke = _load_json_or_error(
            REAL_API_SAMPLE_EDGE_CASE_SMOKE_JSON, artifact_errors
        )
        operator_onboarding_bundle_smoke = _load_json_or_error(
            OPERATOR_ONBOARDING_BUNDLE_SMOKE_JSON, artifact_errors
        )
        operator_onboarding_bundle_edge_case_smoke = _load_json_or_error(
            OPERATOR_ONBOARDING_BUNDLE_EDGE_CASE_SMOKE_JSON, artifact_errors
        )
        operator_onboarding_template_smoke = _load_json_or_error(
            OPERATOR_ONBOARDING_TEMPLATE_SMOKE_JSON, artifact_errors
        )
        operator_evidence_intake_audit_smoke = _load_json_or_error(
            OPERATOR_EVIDENCE_INTAKE_AUDIT_SMOKE_JSON, artifact_errors
        )
        operator_evidence_request_packet_smoke = _load_json_or_error(
            OPERATOR_EVIDENCE_REQUEST_PACKET_SMOKE_JSON, artifact_errors
        )
        operator_delivery_status_smoke = _load_json_or_error(
            OPERATOR_DELIVERY_STATUS_SMOKE_JSON, artifact_errors
        )
        operator_sample_quality_matrix_smoke = _load_json_or_error(
            OPERATOR_SAMPLE_QUALITY_MATRIX_SMOKE_JSON, artifact_errors
        )
        operator_mapping_profile_template_smoke = _load_json_or_error(
            OPERATOR_MAPPING_PROFILE_TEMPLATE_SMOKE_JSON, artifact_errors
        )
        noc_expert_feedback_audit_smoke = _load_json_or_error(
            NOC_EXPERT_FEEDBACK_AUDIT_SMOKE_JSON, artifact_errors
        )
        noc_receipt_contract_check_smoke = _load_json_or_error(
            NOC_RECEIPT_CONTRACT_CHECK_SMOKE_JSON, artifact_errors
        )
        noc_receipt_multi_scenario_smoke = _load_json_or_error(
            NOC_RECEIPT_MULTI_SCENARIO_SMOKE_JSON, artifact_errors
        )
        production_readiness_receipt_edge_case_smoke = _load_json_or_error(
            PRODUCTION_READINESS_RECEIPT_EDGE_CASE_SMOKE_JSON, artifact_errors
        )
        noc_pilot_handoff_checklist_smoke = _load_json_or_error(
            NOC_PILOT_HANDOFF_CHECKLIST_SMOKE_JSON, artifact_errors
        )
        noc_pilot_evidence_pack_smoke = _load_json_or_error(
            NOC_PILOT_EVIDENCE_PACK_SMOKE_JSON, artifact_errors
        )
        pilot_authorization_check_smoke = _load_json_or_error(
            PILOT_AUTHORIZATION_CHECK_SMOKE_JSON, artifact_errors
        )
        noc_pilot_rehearsal_bundle_smoke = _load_json_or_error(
            NOC_PILOT_REHEARSAL_BUNDLE_SMOKE_JSON, artifact_errors
        )
        controlled_pilot_acceptance_smoke = _load_json_or_error(
            CONTROLLED_PILOT_ACCEPTANCE_SMOKE_JSON, artifact_errors
        )
        controlled_pilot_preflight_smoke = _load_json_or_error(
            CONTROLLED_PILOT_PREFLIGHT_SMOKE_JSON, artifact_errors
        )
        noc_pilot_runbook_smoke = _load_json_or_error(
            NOC_PILOT_RUNBOOK_SMOKE_JSON, artifact_errors
        )
        noc_pilot_evidence_archive_smoke = _load_json_or_error(
            NOC_PILOT_EVIDENCE_ARCHIVE_SMOKE_JSON, artifact_errors
        )
    noc_receipt_real_api_smoke = _load_json_or_error(NOC_RECEIPT_REAL_API_SMOKE_JSON, artifact_errors)
    noc_receipt_edge_case_real_api_smoke = _load_json_or_error(
        NOC_RECEIPT_EDGE_CASE_REAL_API_SMOKE_JSON, artifact_errors
    )

    scenario_count = _scenario_count(catalog)
    accuracy = scorecard.get("accuracy", {})
    execution = scorecard.get("execution_efficiency", {})
    algorithm = scorecard.get("algorithm_innovation", {})
    scorecard_orchestration = scorecard.get("agent_orchestration", {})
    governance = scorecard.get("closed_loop_governance", {})
    manifest_receipt = manifest.get("noc_receipt", {})
    manifest_closeout = manifest.get("verification_closeout", {})
    agent_role_trace = competition_report.get("agent_role_trace", [])
    agent_role_statuses = [item.get("status") for item in agent_role_trace if isinstance(item, dict)]

    checks = [
        _check(
            "scenario_catalog_coverage",
            scenario_count >= 10,
            "error",
            str(SCENARIO_CATALOG_JSON),
            {"scenario_count": scenario_count, "minimum": 10},
        ),
        _check(
            "scorecard_accuracy",
            scorecard.get("status") == "ok"
            and int(scorecard.get("scenario_count") or 0) == scenario_count
            and _ratio_at_least(accuracy.get("top1_accuracy"), 0.85)
            and _ratio_at_least(accuracy.get("top3_accuracy"), 0.95),
            "error",
            str(SCORECARD_JSON),
            {
                "status": scorecard.get("status"),
                "scorecard_scenario_count": scorecard.get("scenario_count"),
                "catalog_scenario_count": scenario_count,
                "top1_accuracy": accuracy.get("top1_accuracy"),
                "top3_accuracy": accuracy.get("top3_accuracy"),
            },
        ),
        _check(
            "tcegr_algorithm_innovation",
            tcegr_benchmark.get("status") == "ok"
            and TCEGR_BENCHMARK_MD.exists()
            and tcegr_benchmark.get("production_applicable") is False
            and int(tcegr_benchmark.get("scenario_count") or 0) >= 10
            and _ratio_at_least(tcegr_benchmark.get("top1_accuracy"), 0.9)
            and _ratio_at_least(tcegr_benchmark.get("top3_accuracy"), 1.0)
            and _ratio_at_least(tcegr_benchmark.get("counter_evidence_coverage_rate"), 1.0)
            and _ratio_at_least(tcegr_benchmark.get("ablation_top1_stability_rate"), 0.8)
            and _ratio_at_least(tcegr_benchmark.get("ablation_top3_overlap_rate"), 0.8)
            and _ratio_at_least(tcegr_benchmark.get("missing_evidence_top1_stability_rate"), 0.8)
            and _ratio_at_least(tcegr_benchmark.get("noise_top1_stability_rate"), 0.9)
            and tcegr_benchmark.get("decision_frontier_algorithm") == "T-CEGR+Decision Frontier"
            and _ratio_at_least(tcegr_benchmark.get("decision_frontier_ready_rate"), 1.0)
            and int(tcegr_benchmark.get("decision_frontier_ready_count") or 0) >= 10
            and tcegr_benchmark.get("frontier_misdispatch_risk_avg") is not None
            and tcegr_benchmark.get("frontier_action_risk_avg") is not None
            and tcegr_benchmark.get("frontier_expected_mttr_saving_minutes_avg") is not None
            and _ratio_at_least(tcegr_benchmark.get("frontier_approval_hit_rate"), 0.9)
            and _ratio_at_least(algorithm.get("ready_rate"), 1.0)
            and _ratio_at_least(algorithm.get("counterfactual_ablation_ready_rate"), 1.0)
            and _ratio_at_least(algorithm.get("explainability_ready_rate"), 1.0)
            and int(algorithm.get("production_applicable_false_count") or 0) == scenario_count,
            "error",
            str(TCEGR_BENCHMARK_JSON),
            {
                "benchmark_status": tcegr_benchmark.get("status"),
                "benchmark_md_exists": TCEGR_BENCHMARK_MD.exists(),
                "scenario_count": tcegr_benchmark.get("scenario_count"),
                "top1_accuracy": tcegr_benchmark.get("top1_accuracy"),
                "top3_accuracy": tcegr_benchmark.get("top3_accuracy"),
                "counter_evidence_coverage_rate": tcegr_benchmark.get("counter_evidence_coverage_rate"),
                "ablation_top1_stability_rate": tcegr_benchmark.get("ablation_top1_stability_rate"),
                "ablation_top3_overlap_rate": tcegr_benchmark.get("ablation_top3_overlap_rate"),
                "missing_evidence_top1_stability_rate": tcegr_benchmark.get("missing_evidence_top1_stability_rate"),
                "noise_top1_stability_rate": tcegr_benchmark.get("noise_top1_stability_rate"),
                "decision_frontier_algorithm": tcegr_benchmark.get("decision_frontier_algorithm"),
                "decision_frontier_ready_rate": tcegr_benchmark.get("decision_frontier_ready_rate"),
                "decision_frontier_ready_count": tcegr_benchmark.get("decision_frontier_ready_count"),
                "baseline_misdispatch_risk_avg": tcegr_benchmark.get("baseline_misdispatch_risk_avg"),
                "tcegr_misdispatch_risk_avg": tcegr_benchmark.get("tcegr_misdispatch_risk_avg"),
                "frontier_misdispatch_risk_avg": tcegr_benchmark.get("frontier_misdispatch_risk_avg"),
                "frontier_action_risk_avg": tcegr_benchmark.get("frontier_action_risk_avg"),
                "frontier_expected_mttr_saving_minutes_avg": tcegr_benchmark.get(
                    "frontier_expected_mttr_saving_minutes_avg"
                ),
                "frontier_approval_hit_rate": tcegr_benchmark.get("frontier_approval_hit_rate"),
                "scorecard_algorithm": algorithm,
                "production_applicable": tcegr_benchmark.get("production_applicable"),
            },
        ),
        _check(
            "mcp_tool_coverage",
            int(execution.get("mcp_servers") or 0) >= 9
            and int(execution.get("available_tool_count") or 0) >= 46,
            "error",
            str(SCORECARD_JSON),
            {
                "mcp_servers": execution.get("mcp_servers"),
                "available_tool_count": execution.get("available_tool_count"),
                "minimum_mcp_servers": 9,
                "minimum_available_tool_count": 46,
            },
        ),
        _check(
            "agent_orchestration_trace",
            len(agent_role_trace) >= 8
            and all(status in {"ok", "skipped"} for status in agent_role_statuses)
            and (
                scorecard_orchestration.get("ready_rate") is None
                or _ratio_at_least(scorecard_orchestration.get("ready_rate"), 1.0)
            ),
            "error",
            str(COMPETITION_REPORT_JSON),
            {
                "role_count": len(agent_role_trace),
                "statuses": agent_role_statuses,
                "scorecard_ready_rate": scorecard_orchestration.get("ready_rate"),
            },
        ),
        _check(
            "platform_actor_artifact_links",
            platform_actor_smoke.get("status") == "ok"
            and platform_actor_smoke.get("checks", {}).get("network_actor_selected") is True
            and platform_actor_smoke.get("checks", {}).get("generic_task_fallback") is True
            and platform_actor_smoke.get("checks", {}).get("plan_all_steps_completed") is True
            and platform_actor_smoke.get("checks", {}).get("all_artifacts_exist") is True
            and platform_actor_smoke.get("checks", {}).get("readiness_artifacts_exposed") is True
            and platform_actor_smoke.get("checks", {}).get("runtime_config_recorded") is True
            and platform_actor_smoke.get("checks", {}).get(
                "summary_note_links_operator_request_packet"
            )
            is True
            and platform_actor_smoke.get("checks", {}).get(
                "summary_note_links_preflight_and_delivery_status"
            )
            is True
            and platform_actor_smoke.get("checks", {}).get(
                "summary_note_links_judging_rubric_mapping"
            )
            is True
            and platform_actor_smoke.get("checks", {}).get(
                "summary_note_links_storyboard_and_safety"
            )
            is True
            and platform_actor_smoke.get("checks", {}).get(
                "summary_note_links_operator_mapping_profile_template"
            )
            is True
            and platform_actor_smoke.get("checks", {}).get("tcegr_analysis_present") is True
            and platform_actor_smoke.get("checks", {}).get("tcegr_graph_ready") is True
            and platform_actor_smoke.get("checks", {}).get("tcegr_ablation_ready") is True
            and platform_actor_smoke.get("checks", {}).get("tcegr_explainability_ready") is True
            and platform_actor_smoke.get("checks", {}).get("tcegr_keeps_production_false") is True
            and platform_actor_smoke.get("checks", {}).get("decision_frontier_present") is True
            and platform_actor_smoke.get("checks", {}).get("decision_frontier_ready") is True
            and platform_actor_smoke.get("checks", {}).get("decision_frontier_mcp_trace_present") is True
            and platform_actor_smoke.get("checks", {}).get("decision_frontier_keeps_production_false") is True
            and platform_actor_smoke.get("checks", {}).get("summary_note_links_tcegr_artifacts") is True
            and platform_actor_smoke.get("actor_runtime_real_api", {}).get("status") == "ok"
            and platform_actor_smoke.get("actor_runtime_real_api", {}).get("checks", {}).get(
                "actor_env_overrides_used"
            )
            is True
            and platform_actor_smoke.get("actor_runtime_real_api", {}).get("checks", {}).get(
                "data_mode_real_api"
            )
            is True
            and platform_actor_smoke.get("actor_runtime_real_api", {}).get("checks", {}).get(
                "handoff_real_api"
            )
            is True
            and platform_actor_smoke.get("actor_runtime_real_api", {}).get("checks", {}).get(
                "receipt_real_api"
            )
            is True,
            "error",
            str(PLATFORM_ACTOR_SMOKE_JSON),
            {
                "status": platform_actor_smoke.get("status"),
                "actor_selection": platform_actor_smoke.get("actor_selection", {}),
                "readiness_artifact_names": platform_actor_smoke.get(
                    "readiness_artifact_names", []
                ),
                "checks": {
                    key: platform_actor_smoke.get("checks", {}).get(key)
                    for key in (
                        "network_actor_selected",
                        "generic_task_fallback",
                        "plan_all_steps_completed",
                        "all_artifacts_exist",
                        "readiness_artifacts_exposed",
                        "runtime_config_recorded",
                        "summary_note_links_operator_request_packet",
                        "summary_note_links_preflight_and_delivery_status",
                        "summary_note_links_judging_rubric_mapping",
                        "summary_note_links_storyboard_and_safety",
                        "summary_note_links_operator_mapping_profile_template",
                        "summary_note_links_incident_evidence_graph",
                        "tcegr_analysis_present",
                        "tcegr_graph_ready",
                        "tcegr_ablation_ready",
                        "tcegr_explainability_ready",
                        "tcegr_keeps_production_false",
                        "decision_frontier_present",
                        "decision_frontier_ready",
                        "decision_frontier_mcp_trace_present",
                        "decision_frontier_keeps_production_false",
                        "summary_note_links_tcegr_artifacts",
                    )
                },
                "tcegr_summary": platform_actor_smoke.get("tcegr_summary", {}),
                "decision_frontier_summary": platform_actor_smoke.get("decision_frontier_summary", {}),
                "actor_runtime_real_api": platform_actor_smoke.get("actor_runtime_real_api", {}),
            },
        ),
        _check(
            "platform_demo_entry_trace",
            platform_demo_entry.get("status") == "ok"
            and platform_demo_entry.get("actor_selection", {}).get("network_question_agent") == "network_diagnosis"
            and platform_demo_entry.get("competition_ready") is True
            and platform_demo_entry.get("controlled_pilot_ready") is True
            and platform_demo_entry.get("production_applicable") is False
            and len(platform_demo_entry.get("dag", {}).get("nodes", [])) > 0
            and len(platform_demo_entry.get("mcp_tool_calls", [])) > 0
            and len(platform_demo_entry.get("actor_role_trace", [])) >= 8
            and platform_demo_entry.get("checks", {}).get("decision_frontier_tool_called") is True,
            "error",
            str(PLATFORM_DEMO_ENTRY_TRACE_JSON),
            {
                "status": platform_demo_entry.get("status"),
                "actor_selection": platform_demo_entry.get("actor_selection", {}),
                "dag_node_count": len(platform_demo_entry.get("dag", {}).get("nodes", [])),
                "mcp_tool_call_count": len(platform_demo_entry.get("mcp_tool_calls", [])),
                "actor_role_trace_count": len(platform_demo_entry.get("actor_role_trace", [])),
                "checks": platform_demo_entry.get("checks", {}),
                "production_applicable": platform_demo_entry.get("production_applicable"),
            },
        ),
        _check(
            "llm_platform_trace_smoke",
            llm_platform_trace_smoke.get("status") in {"ok", "skipped_no_key", "fallback_api_error"}
            and llm_platform_trace_smoke.get("secret_leak_check") is True
            and llm_platform_trace_smoke.get("production_applicable") is False
            and (
                llm_platform_trace_smoke.get("status") != "ok"
                or (
                    llm_platform_trace_smoke.get("real_api") is True
                    and llm_platform_trace_smoke.get("fallback") is False
                )
            ),
            "warning",
            str(LLM_PLATFORM_TRACE_SMOKE_JSON),
            {
                "status": llm_platform_trace_smoke.get("status"),
                "real_api": llm_platform_trace_smoke.get("real_api"),
                "fallback": llm_platform_trace_smoke.get("fallback"),
                "real_api_attempted": llm_platform_trace_smoke.get("real_api_attempted"),
                "actor_selection": llm_platform_trace_smoke.get("actor_selection", {}),
                "token_timing_summary": llm_platform_trace_smoke.get("token_timing_summary", {}),
                "skip_reason": llm_platform_trace_smoke.get("skip_reason"),
                "error": llm_platform_trace_smoke.get("error"),
                "production_applicable": llm_platform_trace_smoke.get("production_applicable"),
            },
        ),
        _check(
            "closed_loop_governance",
            _ratio_at_least(governance.get("closed_loop_complete_rate"), 1.0)
            and int(governance.get("safety_policy_violations") or 0) == 0
            and int(governance.get("handoff_failed_total") or 0) == 0
            and _ratio_at_least(governance.get("audit_chain_pass_rate"), 1.0),
            "error",
            str(SCORECARD_JSON),
            {
                "closed_loop_complete_rate": governance.get("closed_loop_complete_rate"),
                "safety_policy_violations": governance.get("safety_policy_violations"),
                "handoff_submitted_total": governance.get("handoff_submitted_total"),
                "handoff_failed_total": governance.get("handoff_failed_total"),
                "audit_chain_pass_rate": governance.get("audit_chain_pass_rate"),
            },
        ),
        _check(
            "operational_guardrails",
            competition_report.get("acceptance_metrics", {}).get("has_operational_guardrails") is True
            and competition_report.get("operational_guardrails", {}).get("schema_version")
            == "noc_operational_guardrails.v1"
            and int(
                competition_report.get("acceptance_metrics", {}).get("guardrail_hard_stop_count")
                or 0
            )
            >= 6
            and scorecard.get("closed_loop_governance", {}).get(
                "operational_guardrails_pass_rate"
            )
            == 1.0
            and operational_guardrails_smoke.get("status") == "ok"
            and operational_guardrails_smoke.get("checks", {}).get(
                "external_submission_blocked_by_default"
            )
            is True
            and operational_guardrails_smoke.get("checks", {}).get(
                "auto_execution_blocked_by_guardrails"
            )
            is True,
            "error",
            str(OPERATIONAL_GUARDRAILS_SMOKE_JSON),
            {
                "report_guardrail_status": competition_report.get("acceptance_metrics", {}).get(
                    "guardrail_status"
                ),
                "scorecard_pass_rate": scorecard.get("closed_loop_governance", {}).get(
                    "operational_guardrails_pass_rate"
                ),
                "smoke_status": operational_guardrails_smoke.get("status"),
                "smoke_checks": operational_guardrails_smoke.get("checks", {}),
            },
        ),
        _check(
            "incident_evidence_graph",
            competition_report.get("acceptance_metrics", {}).get("has_incident_evidence_graph") is True
            and competition_report.get("incident_evidence_graph", {}).get("schema_version")
            == "incident_evidence_graph.v1"
            and competition_report.get("acceptance_metrics", {}).get(
                "evidence_graph_closed_loop_ready"
            )
            is True
            and competition_report.get("acceptance_metrics", {}).get(
                "evidence_graph_rca_explainability_ready"
            )
            is True
            and scorecard.get("incident_evidence_graph", {}).get("ready_rate") == 1.0
            and incident_evidence_graph_smoke.get("status") == "ok"
            and incident_evidence_graph_smoke.get("checks", {}).get("graph_ready") is True
            and incident_evidence_graph_smoke.get("checks", {}).get(
                "operator_evidence_boundary_declared"
            )
            is True,
            "error",
            str(INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON),
            {
                "report_status": competition_report.get("incident_evidence_graph", {}).get(
                    "status"
                ),
                "report_graph_summary": competition_report.get("incident_evidence_graph", {}).get(
                    "summary", {}
                ),
                "scorecard_ready_rate": scorecard.get("incident_evidence_graph", {}).get(
                    "ready_rate"
                ),
                "smoke_status": incident_evidence_graph_smoke.get("status"),
                "smoke_checks": incident_evidence_graph_smoke.get("checks", {}),
            },
        ),
    ]

    business_ok, business_details = _business_value_checks(scorecard)
    checks.append(
        _check("business_value_quantified", business_ok, "error", str(SCORECARD_JSON), business_details)
    )

    checks.extend(
        [
            _check(
                "closed_loop_replay_manifest",
                manifest.get("status") == "ok"
                and manifest_receipt.get("status") == "applied"
                and manifest_receipt.get("post_receipt_closeout_state") == "close_ready"
                and manifest_receipt.get("ready_for_ticket_closure") is True,
                "error",
                str(MANIFEST_JSON),
                {
                    "status": manifest.get("status"),
                    "receipt_status": manifest_receipt.get("status"),
                    "post_receipt_closeout_state": manifest_receipt.get("post_receipt_closeout_state"),
                    "ready_for_ticket_closure": manifest_receipt.get("ready_for_ticket_closure"),
                    "default_closeout_state": manifest_closeout.get("closeout_state"),
                },
            ),
            _check(
                "full_loop_real_api_profile_smoke",
                integration_profile_smoke.get("status") == "ok"
                and integration_profile_smoke.get("source_fallback_used") is False
                and integration_profile_smoke.get("receipt_closeout_state") == "close_ready"
                and integration_profile_smoke.get("ready_for_ticket_closure") is True,
                "error",
                str(INTEGRATION_PROFILE_SMOKE_JSON),
                {
                    "status": integration_profile_smoke.get("status"),
                    "data_modes": integration_profile_smoke.get("data_modes"),
                    "source_fallback_used": integration_profile_smoke.get("source_fallback_used"),
                    "handoff_submitted_count": integration_profile_smoke.get("handoff_submitted_count"),
                    "receipt_closeout_state": integration_profile_smoke.get("receipt_closeout_state"),
                    "ready_for_ticket_closure": integration_profile_smoke.get("ready_for_ticket_closure"),
                },
            ),
            _check(
                "incident_input_real_api_full_loop_smoke",
                incident_input_real_api_full_loop_smoke.get("status") == "ok"
                and incident_input_real_api_full_loop_smoke.get("command_exit_code") == 0
                and incident_input_real_api_full_loop_smoke.get("scenario_id") == "CASE-5G-SPEED-DROP-001"
                and incident_input_real_api_full_loop_smoke.get("incident_id") == "INC-CASE-5G-SPEED-DROP-001"
                and incident_input_real_api_full_loop_smoke.get("data_modes") == ["real_api"]
                and incident_input_real_api_full_loop_smoke.get("source_fallback_used") is False
                and incident_input_real_api_full_loop_smoke.get("handoff_status") == "ok"
                and incident_input_real_api_full_loop_smoke.get("handoff_failed_count") == 0
                and incident_input_real_api_full_loop_smoke.get("handoff_received_total")
                == incident_input_real_api_full_loop_smoke.get("handoff_submitted_count")
                and incident_input_real_api_full_loop_smoke.get("receipt_status") == "applied"
                and incident_input_real_api_full_loop_smoke.get("receipt_closeout_state") == "close_ready"
                and incident_input_real_api_full_loop_smoke.get("ready_for_ticket_closure") is True
                and incident_input_real_api_full_loop_smoke.get("checks", {}).get("report_artifacts_exist") is True,
                "error",
                str(INCIDENT_INPUT_REAL_API_FULL_LOOP_SMOKE_JSON),
                {
                    "status": incident_input_real_api_full_loop_smoke.get("status"),
                    "command_exit_code": incident_input_real_api_full_loop_smoke.get("command_exit_code"),
                    "scenario_id": incident_input_real_api_full_loop_smoke.get("scenario_id"),
                    "incident_id": incident_input_real_api_full_loop_smoke.get("incident_id"),
                    "data_modes": incident_input_real_api_full_loop_smoke.get("data_modes"),
                    "source_fallback_used": incident_input_real_api_full_loop_smoke.get("source_fallback_used"),
                    "handoff_submitted_count": incident_input_real_api_full_loop_smoke.get("handoff_submitted_count"),
                    "handoff_received_total": incident_input_real_api_full_loop_smoke.get("handoff_received_total"),
                    "handoff_failed_count": incident_input_real_api_full_loop_smoke.get("handoff_failed_count"),
                    "receipt_status": incident_input_real_api_full_loop_smoke.get("receipt_status"),
                    "receipt_closeout_state": incident_input_real_api_full_loop_smoke.get("receipt_closeout_state"),
                    "ready_for_ticket_closure": incident_input_real_api_full_loop_smoke.get("ready_for_ticket_closure"),
                    "checks": {
                        key: incident_input_real_api_full_loop_smoke.get("checks", {}).get(key)
                        for key in (
                            "incident_id_preserved",
                            "data_mode_real_api",
                            "source_fallback_disabled",
                            "handoff_server_received_all",
                            "receipt_request_matched_incident",
                            "receipt_close_ready",
                            "ticket_closure_ready",
                            "report_artifacts_exist",
                        )
                    },
                },
            ),
            _check(
                "real_api_adapter_smoke",
                real_api_adapter_smoke.get("status") == "ok"
                and real_api_adapter_smoke.get("retry_diagnostics", {})
                .get("transient_failure_recovered", {})
                .get("status")
                == "ok"
                and real_api_adapter_smoke.get("retry_diagnostics", {})
                .get("persistent_failure_blocked", {})
                .get("status")
                == "ok"
                and real_api_adapter_smoke.get("retry_diagnostics", {})
                .get("max_pages_failure_blocked", {})
                .get("status")
                == "ok",
                "error",
                str(REAL_API_ADAPTER_SMOKE_JSON),
                {
                    "status": real_api_adapter_smoke.get("status"),
                    "retry_diagnostics": real_api_adapter_smoke.get("retry_diagnostics", {}),
                },
            ),
            _check(
                "noc_receipt_real_api_smoke",
                noc_receipt_real_api_smoke.get("status") == "ok",
                "error",
                str(NOC_RECEIPT_REAL_API_SMOKE_JSON),
                {"status": noc_receipt_real_api_smoke.get("status")},
            ),
            _check(
                "noc_receipt_edge_case_real_api_smoke",
                noc_receipt_edge_case_real_api_smoke.get("status") == "ok"
                and int(noc_receipt_edge_case_real_api_smoke.get("case_count") or 0) >= 8,
                "error",
                str(NOC_RECEIPT_EDGE_CASE_REAL_API_SMOKE_JSON),
                {
                    "status": noc_receipt_edge_case_real_api_smoke.get("status"),
                    "case_count": noc_receipt_edge_case_real_api_smoke.get("case_count"),
                    "failed_cases": noc_receipt_edge_case_real_api_smoke.get("failed_cases"),
                },
            ),
        ]
    )

    if include_sample_smoke_artifacts:
        checks.extend(
            [
                _check(
                    "real_api_sample_onboarding_smoke",
                    real_api_sample_onboarding_smoke.get("status") == "ok"
                    and real_api_sample_onboarding_smoke.get("production_sample_ready") is True
                    and real_api_sample_onboarding_smoke.get("readiness_gate_sample_check", {}).get(
                        "operator_sample_mapping_ok"
                    )
                    is True,
                    "error",
                    str(REAL_API_SAMPLE_ONBOARDING_SMOKE_JSON),
                    {
                        "status": real_api_sample_onboarding_smoke.get("status"),
                        "production_sample_ready": real_api_sample_onboarding_smoke.get(
                            "production_sample_ready"
                        ),
                        "dataset_count": real_api_sample_onboarding_smoke.get("dataset_count"),
                        "sample_mapping_ok": real_api_sample_onboarding_smoke.get(
                            "readiness_gate_sample_check", {}
                        ).get("operator_sample_mapping_ok"),
                    },
                ),
                _check(
                    "real_api_sample_edge_case_smoke",
                    real_api_sample_edge_case_smoke.get("status") == "ok"
                    and int(real_api_sample_edge_case_smoke.get("case_count") or 0) >= 8
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "missing_dataset_sample"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "bad_alarm_mapping"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "readiness_gate_blocks_bad_mapping"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "operator_alias_field_mapping"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "readiness_gate_accepts_operator_alias_mapping"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "duplicate_record_quality_warning"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "out_of_order_timestamp_quality_warning"
                    )
                    is True
                    and real_api_sample_edge_case_smoke.get("checks", {}).get(
                        "pagination_conflict_quality_warning"
                    )
                    is True,
                    "error",
                    str(REAL_API_SAMPLE_EDGE_CASE_SMOKE_JSON),
                    {
                        "status": real_api_sample_edge_case_smoke.get("status"),
                        "case_count": real_api_sample_edge_case_smoke.get("case_count"),
                        "failed_cases": real_api_sample_edge_case_smoke.get("failed_cases"),
                        "checks": {
                            key: real_api_sample_edge_case_smoke.get("checks", {}).get(key)
                            for key in (
                                "missing_dataset_sample",
                                "bad_alarm_mapping",
                                "readiness_gate_blocks_bad_mapping",
                                "operator_alias_field_mapping",
                                "readiness_gate_accepts_operator_alias_mapping",
                                "duplicate_record_quality_warning",
                                "out_of_order_timestamp_quality_warning",
                                "pagination_conflict_quality_warning",
                            )
                        },
                    },
                ),
                _check(
                    "operator_sample_quality_matrix_smoke",
                    operator_sample_quality_matrix_smoke.get("status") == "ok"
                    and int(operator_sample_quality_matrix_smoke.get("case_count") or 0) >= 4
                    and operator_sample_quality_matrix_smoke.get("checks", {}).get("ready_case_passes")
                    is True
                    and operator_sample_quality_matrix_smoke.get("checks", {}).get("missing_dataset_blocks")
                    is True
                    and operator_sample_quality_matrix_smoke.get("checks", {}).get("redaction_leak_blocks")
                    is True
                    and operator_sample_quality_matrix_smoke.get("checks", {}).get("quality_warning_blocks")
                    is True
                    and operator_sample_quality_matrix_smoke.get("checks", {}).get(
                        "evidence_boundary_declared"
                    )
                    is True,
                    "error",
                    str(OPERATOR_SAMPLE_QUALITY_MATRIX_SMOKE_JSON),
                    {
                        "status": operator_sample_quality_matrix_smoke.get("status"),
                        "case_count": operator_sample_quality_matrix_smoke.get("case_count"),
                        "checks": {
                            key: operator_sample_quality_matrix_smoke.get("checks", {}).get(key)
                            for key in (
                                "ready_case_passes",
                                "missing_dataset_blocks",
                                "redaction_leak_blocks",
                                "quality_warning_blocks",
                                "evidence_boundary_declared",
                            )
                        },
                    },
                ),
                _check(
                    "operator_mapping_profile_template_smoke",
                    operator_mapping_profile_template_smoke.get("status") == "ok"
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "canonical_template_ready"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "canonical_contract_passes_with_draft"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "vendor_template_ready"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "vendor_contract_passes_with_draft"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "alias_template_ready"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "alias_contract_passes_with_draft"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "alias_extends_operator_variant_profile"
                    )
                    is True
                    and operator_mapping_profile_template_smoke.get("checks", {}).get(
                        "missing_sample_reported"
                    )
                    is True,
                    "error",
                    str(OPERATOR_MAPPING_PROFILE_TEMPLATE_SMOKE_JSON),
                    {
                        "status": operator_mapping_profile_template_smoke.get("status"),
                        "failed_checks": operator_mapping_profile_template_smoke.get(
                            "failed_checks", []
                        ),
                        "case_count": len(
                            operator_mapping_profile_template_smoke.get("cases", [])
                        ),
                        "checks": {
                            key: operator_mapping_profile_template_smoke.get(
                                "checks", {}
                            ).get(key)
                            for key in (
                                "canonical_template_ready",
                                "canonical_contract_passes_with_draft",
                                "vendor_template_ready",
                                "vendor_contract_passes_with_draft",
                                "alias_template_ready",
                                "alias_contract_passes_with_draft",
                                "alias_extends_operator_variant_profile",
                                "missing_sample_reported",
                            )
                        },
                    },
                ),
                _check(
                    "noc_expert_feedback_audit_smoke",
                    noc_expert_feedback_audit_smoke.get("status") == "ok"
                    and noc_expert_feedback_audit_smoke.get("checks", {}).get(
                        "default_rehearsal_feedback_passes"
                    )
                    is True
                    and noc_expert_feedback_audit_smoke.get("checks", {}).get(
                        "missing_scenario_feedback_blocks"
                    )
                    is True
                    and noc_expert_feedback_audit_smoke.get("checks", {}).get(
                        "expert_disagreement_blocks"
                    )
                    is True
                    and noc_expert_feedback_audit_smoke.get("checks", {}).get(
                        "production_requirement_blocks_rehearsal_feedback"
                    )
                    is True,
                    "error",
                    str(NOC_EXPERT_FEEDBACK_AUDIT_SMOKE_JSON),
                    {
                        "status": noc_expert_feedback_audit_smoke.get("status"),
                        "case_count": noc_expert_feedback_audit_smoke.get("case_count"),
                        "checks": {
                            key: noc_expert_feedback_audit_smoke.get("checks", {}).get(key)
                            for key in (
                                "default_rehearsal_feedback_passes",
                                "missing_scenario_feedback_blocks",
                                "expert_disagreement_blocks",
                                "production_requirement_blocks_rehearsal_feedback",
                            )
                        },
                    },
                ),
                _check(
                    "operator_onboarding_bundle_smoke",
                    operator_onboarding_bundle_smoke.get("status") == "ok"
                    and operator_onboarding_bundle_smoke.get("manifest_ready") is True
                    and operator_onboarding_bundle_smoke.get("sample_redaction_ready") is True
                    and operator_onboarding_bundle_smoke.get("sample_ready") is True
                    and operator_onboarding_bundle_smoke.get("reachability_ok") is True
                    and operator_onboarding_bundle_smoke.get("production_applicable") is False
                    and operator_onboarding_bundle_smoke.get("checks", {}).get("local_profile_blocked")
                    is True,
                    "error",
                    str(OPERATOR_ONBOARDING_BUNDLE_SMOKE_JSON),
                    {
                        "status": operator_onboarding_bundle_smoke.get("status"),
                        "manifest_ready": operator_onboarding_bundle_smoke.get("manifest_ready"),
                        "sample_redaction_ready": operator_onboarding_bundle_smoke.get(
                            "sample_redaction_ready"
                        ),
                        "sample_ready": operator_onboarding_bundle_smoke.get("sample_ready"),
                        "reachability_ok": operator_onboarding_bundle_smoke.get("reachability_ok"),
                        "production_applicable": operator_onboarding_bundle_smoke.get(
                            "production_applicable"
                        ),
                        "blocking_items": operator_onboarding_bundle_smoke.get("blocking_items", []),
                    },
                ),
                _check(
                    "operator_onboarding_bundle_edge_case_smoke",
                    operator_onboarding_bundle_edge_case_smoke.get("status") == "ok"
                    and int(operator_onboarding_bundle_edge_case_smoke.get("case_count") or 0) >= 3,
                    "error",
                    str(OPERATOR_ONBOARDING_BUNDLE_EDGE_CASE_SMOKE_JSON),
                    {
                        "status": operator_onboarding_bundle_edge_case_smoke.get("status"),
                        "case_count": operator_onboarding_bundle_edge_case_smoke.get("case_count"),
                        "failed_cases": operator_onboarding_bundle_edge_case_smoke.get(
                            "failed_cases", []
                        ),
                    },
                ),
                _check(
                    "noc_receipt_contract_check_smoke",
                    noc_receipt_contract_check_smoke.get("status") == "ok"
                    and noc_receipt_contract_check_smoke.get("checks", {}).get(
                        "default_sample_closeout_ready"
                    )
                    is True
                    and noc_receipt_contract_check_smoke.get("checks", {}).get(
                        "grey_receipt_not_closeout_ready"
                    )
                    is True
                    and noc_receipt_contract_check_smoke.get("checks", {}).get(
                        "redaction_leak_blocked"
                    )
                    is True,
                    "error",
                    str(NOC_RECEIPT_CONTRACT_CHECK_SMOKE_JSON),
                    {
                        "status": noc_receipt_contract_check_smoke.get("status"),
                        "failed_checks": noc_receipt_contract_check_smoke.get(
                            "failed_checks", []
                        ),
                        "checks": noc_receipt_contract_check_smoke.get("checks", {}),
                    },
                ),
                _check(
                    "noc_receipt_multi_scenario_smoke",
                    noc_receipt_multi_scenario_smoke.get("status") == "ok"
                    and noc_receipt_multi_scenario_smoke.get("production_applicable") is False
                    and int(noc_receipt_multi_scenario_smoke.get("scenario_count") or 0) >= scenario_count
                    and noc_receipt_multi_scenario_smoke.get("checks", {}).get(
                        "receipt_reconciliation_ready_all_scenarios"
                    )
                    is True
                    and noc_receipt_multi_scenario_smoke.get("checks", {}).get(
                        "ticket_closure_ready_all_scenarios"
                    )
                    is True
                    and noc_receipt_multi_scenario_smoke.get("checks", {}).get(
                        "production_boundary_preserved"
                    )
                    is True,
                    "error",
                    str(NOC_RECEIPT_MULTI_SCENARIO_SMOKE_JSON),
                    {
                        "status": noc_receipt_multi_scenario_smoke.get("status"),
                        "scenario_count": noc_receipt_multi_scenario_smoke.get("scenario_count"),
                        "failed_scenarios": noc_receipt_multi_scenario_smoke.get("failed_scenarios", []),
                        "failed_checks": noc_receipt_multi_scenario_smoke.get("failed_checks", []),
                        "evidence_boundary": noc_receipt_multi_scenario_smoke.get("evidence_boundary"),
                        "production_applicable": noc_receipt_multi_scenario_smoke.get(
                            "production_applicable"
                        ),
                        "metrics": noc_receipt_multi_scenario_smoke.get("metrics", {}),
                        "checks": {
                            key: noc_receipt_multi_scenario_smoke.get("checks", {}).get(key)
                            for key in (
                                "all_scenarios_passed",
                                "receipt_reconciliation_ready_all_scenarios",
                                "ticket_closure_ready_all_scenarios",
                                "all_verification_results_passed",
                                "all_ticket_closeout_actions_ready",
                                "production_boundary_preserved",
                            )
                        },
                    },
                ),
                _check(
                    "production_readiness_receipt_edge_case_smoke",
                    production_readiness_receipt_edge_case_smoke.get("status") == "ok"
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "missing_required_receipt_sample_blocks_gate"
                    )
                    is True
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "valid_required_receipt_sample_passes_gate_receipt_check"
                    )
                    is True
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "bad_receipt_contract_blocks_gate"
                    )
                    is True
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "receipt_redaction_leak_blocks_gate"
                    )
                    is True
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "grey_receipt_not_closeout_ready_blocks_gate"
                    )
                    is True
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "receipt_redaction_skip_blocks_production_gate"
                    )
                    is True
                    and production_readiness_receipt_edge_case_smoke.get("checks", {}).get(
                        "receipt_closeout_skip_blocks_production_gate"
                    )
                    is True,
                    "error",
                    str(PRODUCTION_READINESS_RECEIPT_EDGE_CASE_SMOKE_JSON),
                    {
                        "status": production_readiness_receipt_edge_case_smoke.get("status"),
                        "failed_cases": production_readiness_receipt_edge_case_smoke.get(
                            "failed_cases", []
                        ),
                        "checks": production_readiness_receipt_edge_case_smoke.get("checks", {}),
                    },
                ),
                _check(
                    "operator_onboarding_template_smoke",
                    operator_onboarding_template_smoke.get("status") == "ok"
                    and operator_onboarding_template_smoke.get("checks", {}).get("template_created")
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "required_files_present"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "sample_readme_lists_all_datasets"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "receipt_readme_lists_required_receipts"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "expert_feedback_readme_lists_required_feedback"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "bundle_readme_lists_expert_feedback"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "bundle_readme_mentions_strict_evidence_audit"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "bundle_readme_mentions_controlled_acceptance"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "expert_feedback_readme_mentions_feedback_audit"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "template_report_includes_preflight_commands"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get("manifest_ready")
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "sample_redaction_ready"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "template_not_production_applicable"
                    )
                    is True
                    and operator_onboarding_template_smoke.get("checks", {}).get(
                        "samples_still_required"
                    )
                    is True,
                    "error",
                    str(OPERATOR_ONBOARDING_TEMPLATE_SMOKE_JSON),
                    {
                        "status": operator_onboarding_template_smoke.get("status"),
                        "template_status": operator_onboarding_template_smoke.get("template_status"),
                        "bundle_status": operator_onboarding_template_smoke.get("bundle_status"),
                        "failed_checks": operator_onboarding_template_smoke.get("failed_checks", []),
                        "blocking_items": operator_onboarding_template_smoke.get(
                            "blocking_items", []
                        ),
                    },
                ),
                _check(
                    "pilot_authorization_check_smoke",
                    pilot_authorization_check_smoke.get("status") == "ok"
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "default_template_authorization_blocked"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "default_scope_diagnostics_exposes_missing_authorization"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "approved_authorization_ready"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "approved_scope_diagnostics_go_no_go_ready"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "external_submission_confirmation_required"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "bom_unapproved_authorization_blocks_controls"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "scenario_scope_mismatch_blocks_authorization"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "missing_action_modes_blocks_authorization"
                    )
                    is True
                    and pilot_authorization_check_smoke.get("checks", {}).get(
                        "missing_action_modes_visible_in_scope_diagnostics"
                    )
                    is True,
                    "error",
                    str(PILOT_AUTHORIZATION_CHECK_SMOKE_JSON),
                    {
                        "status": pilot_authorization_check_smoke.get("status"),
                        "failed_checks": pilot_authorization_check_smoke.get(
                            "failed_checks", []
                        ),
                        "checks": {
                            key: pilot_authorization_check_smoke.get("checks", {}).get(key)
                            for key in (
                                "default_template_authorization_blocked",
                                "default_scope_diagnostics_exposes_missing_authorization",
                                "approved_authorization_ready",
                                "approved_scope_diagnostics_go_no_go_ready",
                                "external_submission_confirmation_required",
                                "bom_unapproved_authorization_blocks_controls",
                                "scenario_scope_mismatch_blocks_authorization",
                                "missing_action_modes_blocks_authorization",
                                "missing_action_modes_visible_in_scope_diagnostics",
                            )
                        },
                    },
                ),
                _check(
                    "noc_pilot_rehearsal_bundle_smoke",
                    noc_pilot_rehearsal_bundle_smoke.get("status") == "ok"
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "generator_status_ok"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "generator_marks_rehearsal_only"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "generator_keeps_production_false"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "all_required_files_present"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "pilot_authorization_ready"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "operator_data_contract_ready"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "noc_receipt_contract_ready"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "bundle_not_production_applicable"
                    )
                    is True
                    and noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(
                        "evidence_pack_keeps_production_false"
                    )
                    is True,
                    "error",
                    str(NOC_PILOT_REHEARSAL_BUNDLE_SMOKE_JSON),
                    {
                        "status": noc_pilot_rehearsal_bundle_smoke.get("status"),
                        "failed_checks": noc_pilot_rehearsal_bundle_smoke.get(
                            "failed_checks", []
                        ),
                        "bundle_status": noc_pilot_rehearsal_bundle_smoke.get(
                            "bundle_status"
                        ),
                        "bundle_production_applicable": noc_pilot_rehearsal_bundle_smoke.get(
                            "bundle_production_applicable"
                        ),
                        "bundle_blocking_items": noc_pilot_rehearsal_bundle_smoke.get(
                            "bundle_blocking_items", []
                        ),
                        "checks": {
                            key: noc_pilot_rehearsal_bundle_smoke.get("checks", {}).get(key)
                            for key in (
                                "generator_status_ok",
                                "generator_marks_rehearsal_only",
                                "generator_keeps_production_false",
                                "all_required_files_present",
                                "pilot_authorization_ready",
                                "operator_data_contract_ready",
                                "noc_receipt_contract_ready",
                                "bundle_not_production_applicable",
                                "evidence_pack_keeps_production_false",
                            )
                        },
                    },
                ),
                _check(
                    "operator_evidence_intake_audit_smoke",
                    operator_evidence_intake_audit_smoke.get("status") == "ok"
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_generates_gap_report"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_tracks_core_evidence_categories"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_tracks_required_dataset_files"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_reports_exact_sample_candidates"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_profile_category_reports_missing_item"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_endpoint_category_reports_missing_profile"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_sample_payloads_category_reports_missing_dir"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_includes_contract_check_summary"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_sample_payloads_reports_contract_missing_file"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_noc_expert_feedback_missing_visible"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_owner_action_queue_routes_noc_expert_feedback"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "rehearsal_expert_feedback_not_production_evidence"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "production_expert_feedback_category_ready"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "default_points_to_first_operator_action"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "bad_samples_not_operator_ready"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "bad_samples_contract_failure_visible"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "bad_samples_contract_failed_dataset_visible"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "bad_samples_sample_payloads_reports_contract_failure"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "rehearsal_bundle_not_production_evidence"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "approved_authorization_alone_not_enough"
                    )
                    is True
                    and operator_evidence_intake_audit_smoke.get("checks", {}).get(
                        "audit_does_not_run_controlled_demo"
                    )
                    is True,
                    "error",
                    str(OPERATOR_EVIDENCE_INTAKE_AUDIT_SMOKE_JSON),
                    {
                        "status": operator_evidence_intake_audit_smoke.get("status"),
                        "failed_checks": operator_evidence_intake_audit_smoke.get(
                            "failed_checks", []
                        ),
                        "default_status": operator_evidence_intake_audit_smoke.get(
                            "default_status"
                        ),
                        "rehearsal_status": operator_evidence_intake_audit_smoke.get(
                            "rehearsal_status"
                        ),
                        "authorization_only_status": operator_evidence_intake_audit_smoke.get(
                            "authorization_only_status"
                        ),
                        "checks": {
                            key: operator_evidence_intake_audit_smoke.get("checks", {}).get(key)
                            for key in (
                                "default_generates_gap_report",
                                "default_tracks_core_evidence_categories",
                                "default_tracks_required_dataset_files",
                                "default_reports_exact_sample_candidates",
                                "default_profile_category_reports_missing_item",
                                "default_endpoint_category_reports_missing_profile",
                                "default_sample_payloads_category_reports_missing_dir",
                                "default_includes_contract_check_summary",
                                "default_sample_payloads_reports_contract_missing_file",
                                "default_noc_expert_feedback_missing_visible",
                                "default_owner_action_queue_routes_noc_expert_feedback",
                                "rehearsal_expert_feedback_not_production_evidence",
                                "production_expert_feedback_category_ready",
                                "default_points_to_first_operator_action",
                                "bad_samples_not_operator_ready",
                                "bad_samples_contract_failure_visible",
                                "bad_samples_contract_failed_dataset_visible",
                                "bad_samples_sample_payloads_reports_contract_failure",
                                "rehearsal_bundle_not_production_evidence",
                                "rehearsal_authorization_is_visible_but_not_sufficient",
                                "approved_authorization_alone_not_enough",
                                "audit_does_not_run_controlled_demo",
                            )
                        },
                    },
                ),
                _check(
                    "operator_evidence_request_packet_smoke",
                    operator_evidence_request_packet_smoke.get("status") == "ok"
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "packet_generated"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "keeps_production_false_without_operator_evidence"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "groups_owner_requests"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "routes_core_categories"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "sample_payloads_request_lists_required_datasets"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "sample_payloads_validation_references_contract_check"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "sample_payloads_validation_references_mapping_profile_template"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "noc_receipts_validation_references_contract_check"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "noc_expert_feedback_validation_references_audit"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "production_gate_validation_references_strict_gate"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "writes_owner_request_files"
                    )
                    is True
                    and operator_evidence_request_packet_smoke.get("checks", {}).get(
                        "exposes_safety_boundary"
                    )
                    is True,
                    "error",
                    str(OPERATOR_EVIDENCE_REQUEST_PACKET_SMOKE_JSON),
                    {
                        "status": operator_evidence_request_packet_smoke.get("status"),
                        "failed_checks": operator_evidence_request_packet_smoke.get(
                            "failed_checks", []
                        ),
                        "packet_status": operator_evidence_request_packet_smoke.get(
                            "packet_status"
                        ),
                        "owner_count": operator_evidence_request_packet_smoke.get(
                            "owner_count"
                        ),
                        "action_count": operator_evidence_request_packet_smoke.get(
                            "action_count"
                        ),
                        "dataset_request_count": operator_evidence_request_packet_smoke.get(
                            "dataset_request_count"
                        ),
                        "checks": {
                            key: operator_evidence_request_packet_smoke.get(
                                "checks", {}
                            ).get(key)
                            for key in (
                                "packet_generated",
                                "keeps_production_false_without_operator_evidence",
                                "groups_owner_requests",
                                "routes_core_categories",
                                "sample_payloads_request_lists_required_datasets",
                                "sample_payloads_validation_references_contract_check",
                                "sample_payloads_validation_references_mapping_profile_template",
                                "noc_receipts_validation_references_contract_check",
                                "noc_expert_feedback_validation_references_audit",
                                "production_gate_validation_references_strict_gate",
                                "writes_owner_request_files",
                                "exposes_safety_boundary",
                            )
                        },
                    },
                ),
                _check(
                    "operator_delivery_status_smoke",
                    operator_delivery_status_smoke.get("status") == "ok"
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "keeps_production_false_without_operator_evidence"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "tracks_go_no_go_boundary"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "surfaces_expected_gate_warnings"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "surfaces_noc_expert_feedback_blocker"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "owner_progress_present"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "dataset_checklist_complete"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "blockers_include_operator_evidence"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "separates_runnable_from_blocked_work"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "blocked_commands_require_expert_feedback"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "artifact_inventory_complete"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "validation_commands_include_status"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "validation_commands_include_mapping_profile_template"
                    )
                    is True
                    and operator_delivery_status_smoke.get("checks", {}).get(
                        "evidence_boundary_is_explicit"
                    )
                    is True,
                    "error",
                    str(OPERATOR_DELIVERY_STATUS_SMOKE_JSON),
                    {
                        "status": operator_delivery_status_smoke.get("status"),
                        "failed_checks": operator_delivery_status_smoke.get(
                            "failed_checks", []
                        ),
                        "delivery_status": operator_delivery_status_smoke.get(
                            "delivery_status"
                        ),
                        "production_applicable": operator_delivery_status_smoke.get(
                            "production_applicable"
                        ),
                        "external_submission_allowed": operator_delivery_status_smoke.get(
                            "external_submission_allowed"
                        ),
                        "owner_count": operator_delivery_status_smoke.get("owner_count"),
                        "dataset_count": operator_delivery_status_smoke.get(
                            "dataset_count"
                        ),
                        "blocker_count": operator_delivery_status_smoke.get(
                            "blocker_count"
                        ),
                        "checks": {
                            key: operator_delivery_status_smoke.get("checks", {}).get(key)
                            for key in (
                                "keeps_production_false_without_operator_evidence",
                                "tracks_go_no_go_boundary",
                                "surfaces_expected_gate_warnings",
                                "surfaces_noc_expert_feedback_blocker",
                                "owner_progress_present",
                                "dataset_checklist_complete",
                                "blockers_include_operator_evidence",
                                "separates_runnable_from_blocked_work",
                                "blocked_commands_require_expert_feedback",
                                "artifact_inventory_complete",
                                "validation_commands_include_status",
                                "validation_commands_include_mapping_profile_template",
                                "evidence_boundary_is_explicit",
                            )
                        },
                    },
                ),
                _check(
                    "noc_pilot_handoff_checklist_smoke",
                    noc_pilot_handoff_checklist_smoke.get("status") == "ok"
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "checklist_generated"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "tracks_real_profile_open_item"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "tracks_sample_mapping_open_item"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "links_noc_receipt_contract"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "links_noc_expert_feedback_audit"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "links_operator_evidence_audit"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "template_lists_pilot_authorization"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "template_includes_pilot_authorization_file"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "lists_noc_expert_feedback_input"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "production_gate_requires_external_evidence"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "operator_mapping_profile_template_precedes_contract_check"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "pilot_authorization_check_requires_authorization_file"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "operator_evidence_audit_requires_core_inputs"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "operator_evidence_audit_strict_fails_on_gaps"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "noc_expert_feedback_audit_requires_production_feedback"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "includes_rehearsal_bundle_command"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "evidence_pack_requires_external_submission_confirmation"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "evidence_pack_requires_pilot_authorization_metadata"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "evidence_pack_accepts_pilot_authorization_file"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "controlled_pilot_acceptance_requires_full_external_evidence"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_production_applicability_blockers_cleared"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_operator_evidence_audit"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_operator_evidence_strict_gate"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_operator_evidence_gap_report"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_noc_expert_feedback"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_pilot_authorization"
                    )
                    is True
                    and noc_pilot_handoff_checklist_smoke.get("checks", {}).get(
                        "acceptance_requires_pilot_authorization_check"
                    )
                    is True,
                    "error",
                    str(NOC_PILOT_HANDOFF_CHECKLIST_SMOKE_JSON),
                    {
                        "status": noc_pilot_handoff_checklist_smoke.get("status"),
                        "failed_checks": noc_pilot_handoff_checklist_smoke.get(
                            "failed_checks", []
                        ),
                        "checklist_status": noc_pilot_handoff_checklist_smoke.get(
                            "checklist_status"
                        ),
                        "open_items": noc_pilot_handoff_checklist_smoke.get("open_items", []),
                        "checks": {
                            key: noc_pilot_handoff_checklist_smoke.get("checks", {}).get(key)
                            for key in (
                                "checklist_generated",
                                "tracks_real_profile_open_item",
                                "tracks_sample_mapping_open_item",
                                "links_operator_evidence_audit",
                                "links_noc_receipt_contract",
                                "links_noc_expert_feedback_audit",
                                "template_lists_pilot_authorization",
                                "template_includes_pilot_authorization_file",
                                "lists_noc_expert_feedback_input",
                                "production_gate_requires_external_evidence",
                                "operator_mapping_profile_template_precedes_contract_check",
                                "pilot_authorization_check_requires_authorization_file",
                                "operator_evidence_audit_requires_core_inputs",
                                "operator_evidence_audit_strict_fails_on_gaps",
                                "noc_expert_feedback_audit_requires_production_feedback",
                                "includes_rehearsal_bundle_command",
                                "evidence_pack_requires_external_submission_confirmation",
                                "evidence_pack_requires_pilot_authorization_metadata",
                                "evidence_pack_accepts_pilot_authorization_file",
                                "controlled_pilot_acceptance_requires_full_external_evidence",
                                "acceptance_requires_production_applicability_blockers_cleared",
                                "acceptance_requires_operator_evidence_audit",
                                "acceptance_requires_operator_evidence_strict_gate",
                                "acceptance_requires_operator_evidence_gap_report",
                                "acceptance_requires_noc_expert_feedback",
                                "acceptance_requires_pilot_authorization",
                                "acceptance_requires_pilot_authorization_check",
                                "acceptance_requires_controlled_pilot_go_no_go",
                                "acceptance_blocks_rehearsal_only_materials",
                            )
                        },
                    },
                ),
                _check(
                    "noc_pilot_evidence_pack_smoke",
                    noc_pilot_evidence_pack_smoke.get("status") == "ok"
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "evidence_pack_generated"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "keeps_production_false_without_operator_inputs"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_pilot_authorization_scope_diagnostics"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "tracks_bundle_blockers"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "tracks_contract_blocker"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "missing_operator_samples_expose_required_files"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "missing_operator_samples_expose_failed_dataset_details"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "missing_operator_samples_expose_failure_category_counts"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "contract_diagnostics_declares_evidence_boundary"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "contract_not_production_evidence_without_operator_samples"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "contract_external_sample_gap_blocks_readiness"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "tracks_receipt_contract_blocker"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_bundle_profile_summary"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_bundle_sample_summary"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_bundle_receipt_summary"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_bundle_readiness_failed_checks"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_evidence_pack_command"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_pilot_authorization_check_command"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "includes_production_demo_command"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "evidence_pack_command_confirms_external_submission"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "evidence_pack_command_includes_pilot_authorization_metadata"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "evidence_pack_command_accepts_pilot_authorization_file"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "demo_skipped_by_default"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "run_demo_requires_external_submission_confirmation"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "run_demo_requires_pilot_authorization_metadata"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "run_demo_reads_pilot_authorization_file_before_submission"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "run_demo_requires_operator_approved_authorization_file"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "run_demo_reads_bom_encoded_pilot_authorization_file"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "skip_redaction_blocks_evidence_pack"
                    )
                    is True
                    and noc_pilot_evidence_pack_smoke.get("checks", {}).get(
                        "skip_receipt_closeout_blocks_evidence_pack"
                    )
                    is True,
                    "error",
                    str(NOC_PILOT_EVIDENCE_PACK_SMOKE_JSON),
                    {
                        "status": noc_pilot_evidence_pack_smoke.get("status"),
                        "failed_checks": noc_pilot_evidence_pack_smoke.get("failed_checks", []),
                        "evidence_status": noc_pilot_evidence_pack_smoke.get("evidence_status"),
                        "blocking_items": noc_pilot_evidence_pack_smoke.get(
                            "blocking_items", []
                        ),
                        "checks": {
                            key: noc_pilot_evidence_pack_smoke.get("checks", {}).get(key)
                            for key in (
                                "evidence_pack_generated",
                                "keeps_production_false_without_operator_inputs",
                                "includes_pilot_authorization_scope_diagnostics",
                                "tracks_bundle_blockers",
                                "tracks_contract_blocker",
                                "missing_operator_samples_expose_required_files",
                                "missing_operator_samples_expose_failed_dataset_details",
                                "missing_operator_samples_expose_failure_category_counts",
                                "contract_diagnostics_declares_evidence_boundary",
                                "contract_not_production_evidence_without_operator_samples",
                                "contract_external_sample_gap_blocks_readiness",
                                "tracks_receipt_contract_blocker",
                                "includes_bundle_profile_summary",
                                "includes_bundle_sample_summary",
                                "includes_bundle_receipt_summary",
                                "includes_bundle_readiness_failed_checks",
                                "includes_evidence_pack_command",
                                "includes_pilot_authorization_check_command",
                                "includes_production_demo_command",
                                "evidence_pack_command_confirms_external_submission",
                                "evidence_pack_command_includes_pilot_authorization_metadata",
                                "evidence_pack_command_accepts_pilot_authorization_file",
                                "demo_skipped_by_default",
                                "run_demo_requires_external_submission_confirmation",
                                "run_demo_requires_pilot_authorization_metadata",
                                "run_demo_reads_pilot_authorization_file_before_submission",
                                "run_demo_requires_operator_approved_authorization_file",
                                "run_demo_reads_bom_encoded_pilot_authorization_file",
                                "skip_redaction_blocks_evidence_pack",
                                "skip_receipt_closeout_blocks_evidence_pack",
                            )
                        },
                    },
                ),
                _check(
                    "controlled_pilot_acceptance_smoke",
                    controlled_pilot_acceptance_smoke.get("status") == "ok"
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_waits_for_operator_evidence"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_tracks_required_operator_inputs"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_includes_operator_evidence_gap_report"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_gap_report_has_category_owner_remediation"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_gap_report_lists_sample_candidates"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_exposes_top_level_owner_action_queue"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_top_level_gap_summary_counts_missing_inputs"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_gap_report_requires_noc_expert_feedback"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "default_keeps_production_false"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "baseline_gate_still_rehearsal_ready"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "rehearsal_bundle_not_accepted_as_production"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "approved_authorization_alone_not_enough"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "run_demo_requires_external_submission_confirmation"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "acceptance_report_has_go_no_go_checks"
                    )
                    is True
                    and controlled_pilot_acceptance_smoke.get("checks", {}).get(
                        "acceptance_report_exposes_authorization_scope"
                    )
                    is True,
                    "error",
                    str(CONTROLLED_PILOT_ACCEPTANCE_SMOKE_JSON),
                    {
                        "status": controlled_pilot_acceptance_smoke.get("status"),
                        "failed_checks": controlled_pilot_acceptance_smoke.get(
                            "failed_checks", []
                        ),
                        "default_status": controlled_pilot_acceptance_smoke.get(
                            "default_status"
                        ),
                        "rehearsal_status": controlled_pilot_acceptance_smoke.get(
                            "rehearsal_status"
                        ),
                        "approved_authorization_status": controlled_pilot_acceptance_smoke.get(
                            "approved_authorization_status"
                        ),
                        "blocked_demo_status": controlled_pilot_acceptance_smoke.get(
                            "blocked_demo_status"
                        ),
                        "checks": {
                            key: controlled_pilot_acceptance_smoke.get("checks", {}).get(key)
                            for key in (
                                "default_waits_for_operator_evidence",
                                "default_tracks_required_operator_inputs",
                                "default_includes_operator_evidence_gap_report",
                                "default_gap_report_has_category_owner_remediation",
                                "default_gap_report_lists_sample_candidates",
                                "default_exposes_top_level_owner_action_queue",
                                "default_top_level_gap_summary_counts_missing_inputs",
                                "default_gap_report_requires_noc_expert_feedback",
                                "default_keeps_production_false",
                                "baseline_gate_still_rehearsal_ready",
                                "rehearsal_bundle_not_accepted_as_production",
                                "approved_authorization_alone_not_enough",
                                "run_demo_requires_external_submission_confirmation",
                                "acceptance_report_has_go_no_go_checks",
                                "acceptance_report_exposes_authorization_scope",
                            )
                        },
                    },
                ),
                _check(
                    "controlled_pilot_preflight_smoke",
                    controlled_pilot_preflight_smoke.get("status") == "ok"
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "default_preflight_generated"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "default_is_read_only_and_non_submitting"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "default_keeps_production_false"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "exposes_expected_hard_stops"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "commands_split_run_now_from_blocked"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "commands_carry_expert_feedback_path"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "rehearsal_bundle_not_production_evidence"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "approved_authorization_alone_not_enough"
                    )
                    is True
                    and controlled_pilot_preflight_smoke.get("checks", {}).get(
                        "safety_boundary_is_explicit"
                    )
                    is True,
                    "error",
                    str(CONTROLLED_PILOT_PREFLIGHT_SMOKE_JSON),
                    {
                        "status": controlled_pilot_preflight_smoke.get("status"),
                        "failed_checks": controlled_pilot_preflight_smoke.get(
                            "failed_checks", []
                        ),
                        "default_status": controlled_pilot_preflight_smoke.get(
                            "default_status"
                        ),
                        "default_production_applicable": controlled_pilot_preflight_smoke.get(
                            "default_production_applicable"
                        ),
                        "default_safe_to_run_external_submission": (
                            controlled_pilot_preflight_smoke.get(
                                "default_safe_to_run_external_submission"
                            )
                        ),
                        "hard_stop_count": controlled_pilot_preflight_smoke.get(
                            "hard_stop_count"
                        ),
                        "dataset_count": controlled_pilot_preflight_smoke.get(
                            "dataset_count"
                        ),
                        "checks": {
                            key: controlled_pilot_preflight_smoke.get("checks", {}).get(key)
                            for key in (
                                "default_preflight_generated",
                                "default_is_read_only_and_non_submitting",
                                "default_keeps_production_false",
                                "baseline_rehearsal_ready_but_strict_gate_blocked",
                                "exposes_expected_hard_stops",
                                "owner_action_queue_present",
                                "dataset_checklist_complete",
                                "commands_split_run_now_from_blocked",
                                "commands_carry_expert_feedback_path",
                                "rehearsal_bundle_not_production_evidence",
                                "approved_authorization_alone_not_enough",
                                "evidence_pack_skips_demo",
                                "safety_boundary_is_explicit",
                            )
                        },
                    },
                ),
                _check(
                    "noc_pilot_runbook_smoke",
                    noc_pilot_runbook_smoke.get("status") == "ok"
                    and noc_pilot_runbook_smoke.get("checks", {}).get("runbook_generated")
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "keeps_production_false_without_operator_evidence"
                    )
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "covers_required_pilot_phases"
                    )
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "hard_stops_include_core_safety_conditions"
                    )
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "preflight_includes_strict_evidence_audit"
                    )
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "preflight_includes_controlled_acceptance"
                    )
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "runbook_exposes_operator_gap_summary"
                    )
                    is True
                    and noc_pilot_runbook_smoke.get("checks", {}).get(
                        "blocks_external_submission_until_preflight"
                    )
                    is True,
                    "error",
                    str(NOC_PILOT_RUNBOOK_SMOKE_JSON),
                    {
                        "status": noc_pilot_runbook_smoke.get("status"),
                        "failed_checks": noc_pilot_runbook_smoke.get("failed_checks", []),
                        "runbook_status": noc_pilot_runbook_smoke.get("runbook_status"),
                        "controlled_pilot_status": noc_pilot_runbook_smoke.get(
                            "controlled_pilot_status"
                        ),
                        "phase_count": noc_pilot_runbook_smoke.get("phase_count"),
                        "hard_stop_count": noc_pilot_runbook_smoke.get("hard_stop_count"),
                        "checks": {
                            key: noc_pilot_runbook_smoke.get("checks", {}).get(key)
                            for key in (
                                "runbook_generated",
                                "keeps_production_false_without_operator_evidence",
                                "covers_required_pilot_phases",
                                "hard_stops_include_core_safety_conditions",
                                "preflight_includes_strict_evidence_audit",
                                "preflight_includes_controlled_acceptance",
                                "runbook_exposes_operator_gap_summary",
                                "blocks_external_submission_until_preflight",
                            )
                        },
                    },
                ),
                _check(
                    "noc_pilot_evidence_archive_smoke",
                    noc_pilot_evidence_archive_smoke.get("status") == "ok"
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "archive_generated"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "keeps_production_false_without_operator_evidence"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "indexes_core_artifacts"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "indexes_handoff_outbox_and_receipts"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "exposes_scorecard_business_metrics"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "exposes_operator_gap_counts"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "contract_diagnostics_declares_evidence_boundary"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "canonical_contract_not_production_evidence_without_operator_samples"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "contract_diagnostics_cross_references_sample_gap"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "operator_gap_preserves_owner_action_queue"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "archives_pilot_authorization_scope_diagnostics"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "authorization_scope_preserves_open_items"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "marks_local_rehearsal_not_production_evidence"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "references_runbook_hard_stops"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "links_acceptance_gate_and_evidence_pack"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "indexes_incident_evidence_graph_smoke"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "incident_evidence_graph_proves_traceability"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "incident_evidence_graph_not_production_evidence"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "archive_lists_incident_evidence_graph_command"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "indexes_operator_delivery_status"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "archive_lists_operator_delivery_status_commands"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "indexes_operator_mapping_profile_template_smoke"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "archive_lists_operator_mapping_profile_commands"
                    )
                    is True
                    and noc_pilot_evidence_archive_smoke.get("checks", {}).get(
                        "preserves_operator_next_action"
                    )
                    is True,
                    "error",
                    str(NOC_PILOT_EVIDENCE_ARCHIVE_SMOKE_JSON),
                    {
                        "status": noc_pilot_evidence_archive_smoke.get("status"),
                        "failed_checks": noc_pilot_evidence_archive_smoke.get(
                            "failed_checks", []
                        ),
                        "archive_status": noc_pilot_evidence_archive_smoke.get(
                            "archive_status"
                        ),
                        "production_applicable": noc_pilot_evidence_archive_smoke.get(
                            "production_applicable"
                        ),
                        "external_submission_allowed": noc_pilot_evidence_archive_smoke.get(
                            "external_submission_allowed"
                        ),
                        "artifact_count": noc_pilot_evidence_archive_smoke.get(
                            "artifact_count"
                        ),
                        "hard_stop_count": noc_pilot_evidence_archive_smoke.get(
                            "hard_stop_count"
                        ),
                        "checks": {
                            key: noc_pilot_evidence_archive_smoke.get("checks", {}).get(key)
                            for key in (
                                "archive_generated",
                                "keeps_production_false_without_operator_evidence",
                                "indexes_core_artifacts",
                                "indexes_handoff_outbox_and_receipts",
                                "exposes_scorecard_business_metrics",
                                "exposes_operator_gap_counts",
                                "contract_diagnostics_declares_evidence_boundary",
                                "canonical_contract_not_production_evidence_without_operator_samples",
                                "contract_diagnostics_cross_references_sample_gap",
                                "operator_gap_preserves_owner_action_queue",
                                "archives_pilot_authorization_scope_diagnostics",
                                "authorization_scope_preserves_open_items",
                                "marks_local_rehearsal_not_production_evidence",
                                "references_runbook_hard_stops",
                                "links_acceptance_gate_and_evidence_pack",
                                "indexes_incident_evidence_graph_smoke",
                                "incident_evidence_graph_proves_traceability",
                                "incident_evidence_graph_not_production_evidence",
                                "archive_lists_incident_evidence_graph_command",
                                "indexes_operator_delivery_status",
                                "archive_lists_operator_delivery_status_commands",
                                "indexes_operator_mapping_profile_template_smoke",
                                "archive_lists_operator_mapping_profile_commands",
                                "preserves_operator_next_action",
                            )
                        },
                    },
                ),
            ]
        )

    artifacts_ok, artifacts_details = _presentation_artifact_check()
    checks.append(
        _check("presentation_artifacts", artifacts_ok, "warning", "network_demo/docs", artifacts_details)
    )

    example_profile_safety = _run_example_profile_safety_check()
    checks.append(
        _check(
            "example_profile_blocks_placeholder_production",
            example_profile_safety.get("status") == "failed"
            and example_profile_safety.get("production_ready") is False
            and int(example_profile_safety.get("placeholder_warning_count") or 0) >= 1
            and example_profile_safety.get("operational_controls_ok") is True,
            "error",
            str(DEFAULT_OPERATOR_PROFILE),
            example_profile_safety,
        )
    )

    candidate_profile_check = _run_candidate_profile_check(production_profile, check_env)
    endpoint_reachability_ok = False
    operator_sample_ok = False
    operator_sample_redaction_ok = False
    operator_sample_matrix_ok = False
    operator_receipt_ok = False
    operator_expert_feedback_ok = False
    if candidate_profile_check is None:
        checks.append(
            _check(
                "real_operator_profile",
                False,
                "error" if require_production_profile else "warning",
                "not provided",
                {
                    "production_profile": None,
                    "message": "Pass --production-profile to verify a real operator integration profile.",
                },
            )
        )
    else:
        checks.append(
            _check(
                "real_operator_profile",
                candidate_profile_check.get("production_ready") is True,
                "error",
                str(production_profile),
                candidate_profile_check,
            )
        )
        if candidate_profile_check.get("production_ready") is True:
            if require_endpoint_reachability:
                reachability = _run_candidate_reachability_check(production_profile)
                endpoint_reachability_ok = reachability.get("status") == "ok"
                checks.append(
                    _check(
                        "endpoint_reachability",
                        endpoint_reachability_ok,
                        "error",
                        str(production_profile),
                        reachability,
                    )
                )
            else:
                checks.append(
                    _check(
                        "endpoint_reachability",
                        False,
                        "warning",
                        str(production_profile),
                        {
                            "message": (
                                "Pass --require-endpoint-reachability to prove the production profile "
                                "can reach NOC health endpoints."
                            ),
                            "profile_check_status": candidate_profile_check.get("status"),
                        },
                    )
                )

    if sample_dir is None:
        checks.append(
            _check(
                "operator_sample_mapping",
                False,
                "error" if require_sample_dir else "warning",
                "not provided",
                {
                    "sample_dir": None,
                    "message": (
                        "Pass --sample-dir with sanitized OSS/NMS/CMDB/ticket payload samples "
                        "to prove the real_api field mapping can ingest operator data."
                    ),
                },
            )
        )
    else:
        operator_sample = _run_operator_sample_check(sample_dir, sample_profile, sample_mapping_path)
        operator_sample_ok = operator_sample.get("production_sample_ready") is True
        checks.append(
            _check(
                "operator_sample_mapping",
                operator_sample_ok,
                "error",
                str(sample_dir),
                operator_sample,
            )
        )
        operator_sample_redaction = scan_sample_redaction(sample_dir, require_scan=True)
        operator_sample_redaction_ok = operator_sample_redaction.get("ready") is True
        checks.append(
            _check(
                "operator_sample_redaction",
                operator_sample_redaction_ok,
                "error",
                str(sample_dir),
                operator_sample_redaction,
            )
        )
        operator_sample_matrix = _run_operator_sample_quality_matrix(
            sample_dir,
            sample_profile,
            sample_mapping_path,
        )
        operator_sample_matrix_ok = operator_sample_matrix.get("production_sample_ready") is True
        checks.append(
            _check(
                "operator_sample_quality_matrix",
                operator_sample_matrix_ok,
                "error",
                str(sample_dir),
                operator_sample_matrix,
            )
        )

    if receipt_sample_path is None:
        checks.append(
            _check(
                "noc_receipt_contract_check",
                False,
                "error" if require_receipt_sample else "warning",
                "not provided",
                {
                    "receipt_sample_path": None,
                    "message": (
                        "Pass --receipt-sample-path with sanitized external NOC receipts "
                        "to prove ticket closeout is driven by operator approval, execution, "
                        "and verification evidence."
                    ),
                },
            )
        )
    else:
        operator_receipt = _run_operator_receipt_check(
            receipt_sample_path,
            require_receipt_redaction,
            require_receipt_closeout_ready,
        )
        operator_receipt_ok = (
            operator_receipt.get("status") == "ok"
            and operator_receipt.get("contract_ready") is True
            and (
                not require_receipt_closeout_ready
                or operator_receipt.get("closeout_ready") is True
            )
        )
        checks.append(
            _check(
                "noc_receipt_contract_check",
                operator_receipt_ok,
                "error",
                str(receipt_sample_path),
                operator_receipt,
            )
        )

    if expert_feedback_path is None:
        checks.append(
            _check(
                "noc_expert_feedback_production",
                False,
                "error" if require_expert_feedback else "warning",
                "not provided",
                {
                    "expert_feedback_path": None,
                    "message": (
                        "Pass --expert-feedback-path with operator-approved NOC expert feedback "
                        "and --require-expert-feedback to prove RCA, Top3 ranking, action "
                        "governance, closeout decision, and false-dispatch risk were reviewed "
                        "against real or pilot incidents."
                    ),
                },
            )
        )
    else:
        operator_expert_feedback = _run_operator_expert_feedback_check(expert_feedback_path)
        operator_expert_feedback_ok = (
            operator_expert_feedback.get("status") == "ok"
            and operator_expert_feedback.get("production_feedback_evidence") is True
        )
        checks.append(
            _check(
                "noc_expert_feedback_production",
                operator_expert_feedback_ok,
                "error",
                str(expert_feedback_path),
                operator_expert_feedback,
            )
        )

    if not require_receipt_redaction:
        checks.append(
            _check(
                "receipt_redaction_gate_enabled",
                False,
                "error",
                "cli option --skip-receipt-redaction",
                {
                    "message": (
                        "Receipt redaction scanning must remain enabled before claiming "
                        "production applicability."
                    ),
                    "require_receipt_redaction": require_receipt_redaction,
                },
            )
        )
    if not require_receipt_closeout_ready:
        checks.append(
            _check(
                "receipt_closeout_gate_enabled",
                False,
                "error",
                "cli option --skip-receipt-closeout-ready",
                {
                    "message": (
                        "External receipt samples must prove closeout readiness before "
                        "claiming production applicability."
                    ),
                    "require_receipt_closeout_ready": require_receipt_closeout_ready,
                },
            )
        )

    for error in artifact_errors:
        checks.append(_check("artifact_load", False, "error", error))

    failed_errors = [item for item in checks if not item["ok"] and item["severity"] == "error"]
    failed_warnings = [item for item in checks if not item["ok"] and item["severity"] == "warning"]
    status = "failed" if failed_errors else ("warning" if failed_warnings else "ok")
    report = {
        "status": status,
        "production_applicable": (
            status == "ok"
            and bool(candidate_profile_check)
            and candidate_profile_check.get("production_ready") is True
            and endpoint_reachability_ok
            and operator_sample_ok
            and operator_sample_redaction_ok
            and operator_sample_matrix_ok
            and operator_receipt_ok
            and operator_expert_feedback_ok
            and require_receipt_redaction
            and require_receipt_closeout_ready
            and require_expert_feedback
        ),
        "competition_ready": not failed_errors,
        "controlled_pilot_ready": not failed_errors,
        "rehearsal_ready": not failed_errors,
        "options": {
            "production_profile": str(production_profile) if production_profile else None,
            "require_production_profile": require_production_profile,
            "check_env": check_env,
            "require_endpoint_reachability": require_endpoint_reachability,
            "sample_dir": str(sample_dir) if sample_dir else None,
            "require_sample_dir": require_sample_dir,
            "sample_profile": sample_profile,
            "sample_mapping_path": str(sample_mapping_path) if sample_mapping_path else None,
            "include_sample_smoke_artifacts": include_sample_smoke_artifacts,
            "receipt_sample_path": str(receipt_sample_path) if receipt_sample_path else None,
            "require_receipt_sample": require_receipt_sample,
            "require_receipt_redaction": require_receipt_redaction,
            "require_receipt_closeout_ready": require_receipt_closeout_ready,
            "expert_feedback_path": str(expert_feedback_path) if expert_feedback_path else None,
            "require_expert_feedback": require_expert_feedback,
        },
        "summary": {
            "total_checks": len(checks),
            "passed": sum(1 for item in checks if item["ok"]),
            "failed_errors": len(failed_errors),
            "failed_warnings": len(failed_warnings),
        },
        "checks": checks,
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def _write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# Production Readiness Gate",
        "",
        f"- status: `{report.get('status')}`",
        f"- competition_ready: `{report.get('competition_ready')}`",
        f"- controlled_pilot_ready: `{report.get('controlled_pilot_ready')}`",
        f"- rehearsal_ready: `{report.get('rehearsal_ready')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- total_checks: `{report.get('summary', {}).get('total_checks')}`",
        f"- passed: `{report.get('summary', {}).get('passed')}`",
        f"- failed_errors: `{report.get('summary', {}).get('failed_errors')}`",
        f"- failed_warnings: `{report.get('summary', {}).get('failed_warnings')}`",
        "",
        "## Checks",
        "",
        "| Check | Severity | OK | Evidence |",
        "| --- | --- | --- | --- |",
    ]
    for item in report.get("checks", []):
        lines.append(
            f"| `{item.get('name')}` | `{item.get('severity')}` | `{item.get('ok')}` | `{item.get('evidence')}` |"
        )

    failed = [item for item in report.get("checks", []) if not item.get("ok")]
    if failed:
        lines.extend(["", "## Open Items", ""])
        for item in failed:
            details = json.dumps(item.get("details", {}), ensure_ascii=False, sort_keys=True)
            lines.append(f"- `{item.get('name')}`: {details}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Aggregate network_demo evidence into a NOC production-readiness gate."
    )
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--production-profile", type=Path)
    parser.add_argument("--require-production-profile", action="store_true")
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument(
        "--require-endpoint-reachability",
        action="store_true",
        help="Require health endpoint reachability for a production profile.",
    )
    parser.add_argument(
        "--sample-dir",
        type=Path,
        help="Directory with sanitized real_api sample payloads for operator field-mapping validation.",
    )
    parser.add_argument(
        "--require-sample-dir",
        action="store_true",
        help="Fail the gate when sanitized operator sample payloads are not provided.",
    )
    parser.add_argument(
        "--sample-profile",
        default=DEFAULT_SAMPLE_PROFILE,
        help="Field-mapping profile used to validate sanitized operator samples.",
    )
    parser.add_argument(
        "--sample-mapping-path",
        type=Path,
        help="Optional field-mapping JSON path for sanitized operator samples.",
    )
    parser.add_argument(
        "--receipt-sample-path",
        type=Path,
        help="Sanitized external NOC receipt sample path or directory for closeout contract validation.",
    )
    parser.add_argument(
        "--require-receipt-sample",
        action="store_true",
        help="Fail the gate when sanitized external NOC receipt samples are not provided.",
    )
    parser.add_argument(
        "--skip-receipt-redaction",
        action="store_true",
        help="Skip redaction scanning for receipt samples. Use only for local debugging.",
    )
    parser.add_argument(
        "--skip-receipt-closeout-ready",
        action="store_true",
        help="Validate receipt structure without requiring the sample to prove closeout readiness.",
    )
    parser.add_argument(
        "--expert-feedback-path",
        type=Path,
        help=(
            "Operator-approved NOC expert feedback JSON for RCA, Top3, action governance, "
            "closeout decision, and false-dispatch risk validation."
        ),
    )
    parser.add_argument(
        "--require-expert-feedback",
        action="store_true",
        help="Fail the gate when operator-approved NOC expert feedback is not provided.",
    )
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_gate(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        production_profile=args.production_profile,
        require_production_profile=args.require_production_profile,
        check_env=args.check_env,
        require_endpoint_reachability=args.require_endpoint_reachability,
        sample_dir=args.sample_dir,
        require_sample_dir=args.require_sample_dir,
        sample_profile=args.sample_profile,
        sample_mapping_path=args.sample_mapping_path,
        receipt_sample_path=args.receipt_sample_path,
        require_receipt_sample=args.require_receipt_sample,
        require_receipt_redaction=not args.skip_receipt_redaction,
        require_receipt_closeout_ready=not args.skip_receipt_closeout_ready,
        expert_feedback_path=args.expert_feedback_path,
        require_expert_feedback=args.require_expert_feedback,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
