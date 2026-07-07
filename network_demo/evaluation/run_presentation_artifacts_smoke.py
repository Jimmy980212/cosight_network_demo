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

from network_demo.runtime_paths import runtime_docs_dir, runtime_or_repo_docs_path


DOCS_DIR = runtime_docs_dir()

DEFAULT_OUTPUT_JSON = DOCS_DIR / "presentation_artifacts_smoke.json"
DEFAULT_OUTPUT_MD = DOCS_DIR / "presentation_artifacts_smoke.md"

PRESENTATION_DOCS = {
    "judge_walkthrough": runtime_or_repo_docs_path("judge_walkthrough.md"),
    "judging_rubric_mapping": runtime_or_repo_docs_path("judging_rubric_mapping.md"),
    "competition_storyboard": runtime_or_repo_docs_path("competition_storyboard.md"),
    "safety_and_governance": runtime_or_repo_docs_path("safety_and_governance.md"),
    "demo_script_3min": runtime_or_repo_docs_path("demo_script_3min.md"),
    "algorithm_whitepaper": runtime_or_repo_docs_path("algorithm_whitepaper.md"),
    "work_submission_readme": runtime_or_repo_docs_path("work_submission_readme.md"),
    "submission_index": runtime_or_repo_docs_path("submission_index.md"),
    "product_manual_zh": runtime_or_repo_docs_path("product_manual_zh.md"),
    "final_competition_acceptance_v2": runtime_or_repo_docs_path("final_competition_acceptance_v2.md"),
    "workflow_config_explainer": runtime_or_repo_docs_path("workflow_config_explainer.md"),
    "final_award_readiness_matrix": runtime_or_repo_docs_path("final_award_readiness_matrix.md"),
    "cosight_development_base_proof": runtime_or_repo_docs_path("cosight_development_base_proof.md"),
    "benchmark_executive_summary": runtime_or_repo_docs_path("benchmark_executive_summary.md"),
    "business_value_scorecard": runtime_or_repo_docs_path("business_value_scorecard.md"),
    "final_submission_package": runtime_or_repo_docs_path("final_submission_package.md"),
}

SCORECARD_JSON = runtime_or_repo_docs_path("scorecard.json")
PRODUCTION_GATE_JSON = runtime_or_repo_docs_path("production_readiness_gate.json")
INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON = runtime_or_repo_docs_path("incident_evidence_graph_smoke.json")
TCEGR_BENCHMARK_JSON = runtime_or_repo_docs_path("tcegr_algorithm_benchmark.json")
TCEGR_BENCHMARK_MD = runtime_or_repo_docs_path("tcegr_algorithm_benchmark.md")
PLATFORM_DEMO_ENTRY_TRACE_JSON = runtime_or_repo_docs_path("platform_demo_entry_trace.json")
LLM_PLATFORM_TRACE_SMOKE_JSON = runtime_or_repo_docs_path("llm_platform_trace_smoke.json")
DATASET_REALISM_AUDIT_JSON = runtime_or_repo_docs_path("dataset_realism_audit.json")
DATASET_REALISM_AUDIT_MD = runtime_or_repo_docs_path("dataset_realism_audit.md")
COCKPIT_INDEX_HTML = runtime_or_repo_docs_path("competition_cockpit/index.html")
COCKPIT_SMOKE_SPEC = runtime_or_repo_docs_path("competition_cockpit/tests/cockpit.smoke.spec.js")
COCKPIT_PACKAGE_JSON = runtime_or_repo_docs_path("competition_cockpit/package.json")

REQUIRED_BLOCKERS = {
    "real_operator_profile",
    "operator_sample_mapping",
    "noc_receipt_contract_check",
    "noc_expert_feedback_production",
}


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


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def _contains_all(text: str, terms: dict[str, tuple[str, ...]]) -> bool:
    return all(any(option in text for option in options) for options in terms.values())


def _failed_gate_items(gate: dict[str, Any]) -> set[str]:
    return {
        str(item.get("name"))
        for item in gate.get("checks", [])
        if isinstance(item, dict) and item.get("ok") is not True
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Presentation Artifacts Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- evidence_graph_ready_rate: `{report.get('evidence_graph_ready_rate')}`",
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
    docs = {name: _read_text(path) for name, path in PRESENTATION_DOCS.items()}
    combined_docs = "\n".join(docs.values())
    scorecard = _load_json(SCORECARD_JSON)
    gate = _load_json(PRODUCTION_GATE_JSON)
    evidence_graph_smoke = _load_json(INCIDENT_EVIDENCE_GRAPH_SMOKE_JSON)
    tcegr_benchmark = _load_json(TCEGR_BENCHMARK_JSON)
    platform_demo_entry = _load_json(PLATFORM_DEMO_ENTRY_TRACE_JSON)
    llm_platform_trace_smoke = _load_json(LLM_PLATFORM_TRACE_SMOKE_JSON)
    dataset_realism_audit = _load_json(DATASET_REALISM_AUDIT_JSON)
    submission_index = docs.get("submission_index", "")

    scorecard_graph = scorecard.get("incident_evidence_graph", {})
    scorecard_algorithm = scorecard.get("algorithm_innovation", {})
    graph_summary = evidence_graph_smoke.get("graph_summary", {})
    graph_go_no_go = evidence_graph_smoke.get("go_no_go", {})
    failed_gate_items = _failed_gate_items(gate)
    expected_terms = {
        "incident_evidence_graph": ("Incident Evidence Graph", "事件证据图"),
        "incident_evidence_graph_smoke": ("incident_evidence_graph_smoke",),
        "traceability": ("traceability", "可追溯性"),
        "production_applicable_false": ("production_applicable=false",),
        "real_operator_profile": ("real_operator_profile",),
        "operator_sample_mapping": ("operator_sample_mapping",),
        "noc_receipt_contract_check": ("noc_receipt_contract_check",),
        "noc_expert_feedback_production": ("noc_expert_feedback_production",),
        "tcegr": ("T-CEGR",),
        "temporal_causal_evidence_graph_reasoner": (
            "Temporal Causal Evidence Graph Reasoner",
            "时序因果证据图推理器",
        ),
        "counterfactual_ablation": ("counterfactual ablation", "反事实消融"),
        "next_probes": ("next probes", "后续取证", "下一步取证"),
        "cosight_actor_mcp": ("Co-Sight Actor + MCP", "Co-Sight Actor + MCP 协同"),
        "decision_frontier": ("Decision Frontier", "决策前沿"),
        "recommend_action_frontier": ("recommend_action_frontier",),
        "active_evidence_probe": ("Active Evidence Probe", "主动取证"),
        "expected_information_gain": ("Expected Information Gain", "期望信息增益"),
        "competition_cockpit": ("competition_cockpit",),
        "dataset_realism_audit": ("dataset_realism_audit",),
        "product_manual_zh": ("product_manual_zh",),
        "final_competition_acceptance_v2": ("final_competition_acceptance_v2",),
        "competition_ready_true": ("competition_ready=true",),
        "controlled_pilot_ready_true": ("controlled_pilot_ready=true",),
        "network_diagnosis_workflow_json": ("network_diagnosis_workflow.json",),
        "final_award_readiness_matrix": ("final_award_readiness_matrix",),
        "cosight_development_base_proof": ("cosight_development_base_proof",),
        "benchmark_executive_summary": ("benchmark_executive_summary",),
        "final_submission_package": ("final_submission_package",),
        "workflow_config": ("workflow config", "工作流配置"),
    }
    docs_with_graph_section = {
        name: (
            "Incident Evidence Graph" in text
            or "事件证据图" in text
            or "incident evidence graph" in text.lower()
        )
        for name, text in docs.items()
    }
    docs_with_boundary = {
        name: (
            "production_applicable=false" in text
            or "production applicability" in text
            or "Production applicability" in text
            or "production evidence" in text
            or "生产证据" in text
        )
        for name, text in docs.items()
    }

    checks = {
        "presentation_docs_exist": all(path.is_file() for path in PRESENTATION_DOCS.values()),
        "interactive_cockpit_artifacts_exist": (
            COCKPIT_INDEX_HTML.is_file()
            and COCKPIT_SMOKE_SPEC.is_file()
            and COCKPIT_PACKAGE_JSON.is_file()
        ),
        "submission_index_links_new_entry_points": all(
            term in submission_index
            for term in (
                "competition_cockpit/index.html",
                "product_manual_zh.md",
                "final_competition_acceptance_v2.md",
                "dataset_realism_audit.md",
                "final_award_readiness_matrix.md",
                "benchmark_executive_summary.md",
                "final_submission_package.md",
                "cosight_development_base_proof.md",
            )
        ),
        "all_docs_reference_incident_evidence_graph": all(docs_with_graph_section.values()),
        "all_docs_state_production_boundary": all(docs_with_boundary.values()),
        "combined_docs_reference_required_blockers": REQUIRED_BLOCKERS.issubset(
            {term for term in REQUIRED_BLOCKERS if term in combined_docs}
        ),
        "combined_docs_include_expected_terms": _contains_all(combined_docs, expected_terms),
        "scorecard_exposes_incident_evidence_graph": (
            scorecard_graph.get("ready_rate") == 1.0
            and int(scorecard_graph.get("operator_evidence_required_for_production_count") or 0) >= 10
        ),
        "scorecard_exposes_tcegr_algorithm": (
            scorecard_algorithm.get("algorithm") == "T-CEGR"
            and scorecard_algorithm.get("ready_rate") == 1.0
            and scorecard_algorithm.get("counterfactual_ablation_ready_rate") == 1.0
            and scorecard_algorithm.get("explainability_ready_rate") == 1.0
            and int(scorecard_algorithm.get("production_applicable_false_count") or 0) >= 10
        ),
        "tcegr_algorithm_benchmark_ok": (
            tcegr_benchmark.get("status") == "ok"
            and TCEGR_BENCHMARK_MD.is_file()
            and tcegr_benchmark.get("production_applicable") is False
            and int(tcegr_benchmark.get("scenario_count") or 0) >= 10
            and float(tcegr_benchmark.get("top1_accuracy") or 0.0) >= 0.9
            and float(tcegr_benchmark.get("top3_accuracy") or 0.0) >= 1.0
        ),
        "tcegr_decision_frontier_benchmark_ok": (
            tcegr_benchmark.get("status") == "ok"
            and tcegr_benchmark.get("decision_frontier_algorithm") == "T-CEGR+Decision Frontier"
            and float(tcegr_benchmark.get("decision_frontier_ready_rate") or 0.0) >= 1.0
            and int(tcegr_benchmark.get("decision_frontier_ready_count") or 0) >= 10
            and tcegr_benchmark.get("frontier_misdispatch_risk_avg") is not None
            and tcegr_benchmark.get("frontier_action_risk_avg") is not None
            and tcegr_benchmark.get("frontier_expected_mttr_saving_minutes_avg") is not None
            and float(tcegr_benchmark.get("frontier_approval_hit_rate") or 0.0) >= 0.9
        ),
        "active_evidence_probe_benchmark_ok": (
            tcegr_benchmark.get("status") == "ok"
            and tcegr_benchmark.get("active_probe_algorithm") == "Active Evidence Probe / Expected Information Gain"
            and float(tcegr_benchmark.get("active_probe_ready_rate") or 0.0) >= 1.0
            and int(tcegr_benchmark.get("active_probe_ready_count") or 0) >= 10
            and tcegr_benchmark.get("mean_eig_information_gain") is not None
            and tcegr_benchmark.get("mean_eig_expected_uncertainty_reduction") is not None
        ),
        "dataset_realism_audit_ok": (
            dataset_realism_audit.get("status") == "ok"
            and dataset_realism_audit.get("production_applicable") is False
            and int(dataset_realism_audit.get("scenario_count") or 0) >= 10
            and float(dataset_realism_audit.get("average_field_coverage_rate") or 0.0) >= 1.0
            and DATASET_REALISM_AUDIT_MD.is_file()
            and {
                "missing_evidence",
                "noisy_evidence",
                "wrong_alarm",
                "low_business_impact_false_positive",
            }.issubset(set(dataset_realism_audit.get("boundary_conditions", [])))
        ),
        "platform_demo_entry_ok": (
            platform_demo_entry.get("status") == "ok"
            and platform_demo_entry.get("actor_selection", {}).get("network_question_agent") == "network_diagnosis"
            and platform_demo_entry.get("competition_ready") is True
            and platform_demo_entry.get("controlled_pilot_ready") is True
            and platform_demo_entry.get("production_applicable") is False
            and len(platform_demo_entry.get("dag", {}).get("nodes", [])) > 0
            and len(platform_demo_entry.get("mcp_tool_calls", [])) > 0
            and len(platform_demo_entry.get("actor_role_trace", [])) >= 8
        ),
        "llm_platform_trace_smoke_recorded": (
            llm_platform_trace_smoke.get("status") in {"ok", "skipped_no_key", "fallback_api_error"}
            and llm_platform_trace_smoke.get("secret_leak_check") is True
            and llm_platform_trace_smoke.get("production_applicable") is False
        ),
        "incident_evidence_graph_smoke_ok": (
            evidence_graph_smoke.get("status") == "ok"
            and evidence_graph_smoke.get("graph_status") == "ready"
            and graph_go_no_go.get("operator_evidence_required_for_production") is True
            and int(graph_summary.get("node_count") or 0) >= 20
            and int(graph_summary.get("edge_count") or 0) >= 30
        ),
        "production_gate_keeps_boundary": (
            gate.get("status") == "warning"
            and gate.get("competition_ready") is True
            and gate.get("controlled_pilot_ready") is True
            and gate.get("rehearsal_ready") is True
            and gate.get("production_applicable") is False
        ),
        "production_gate_tracks_required_blockers": REQUIRED_BLOCKERS.issubset(failed_gate_items),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "docs_with_graph_section": docs_with_graph_section,
        "docs_with_boundary": docs_with_boundary,
        "production_applicable": gate.get("production_applicable"),
        "failed_gate_items": sorted(failed_gate_items),
        "evidence_graph_ready_rate": scorecard_graph.get("ready_rate"),
        "evidence_graph_node_count": graph_summary.get("node_count"),
        "evidence_graph_edge_count": graph_summary.get("edge_count"),
        "tcegr_benchmark_status": tcegr_benchmark.get("status"),
        "tcegr_top1_accuracy": tcegr_benchmark.get("top1_accuracy"),
        "tcegr_top3_accuracy": tcegr_benchmark.get("top3_accuracy"),
        "tcegr_ablation_top1_stability_rate": tcegr_benchmark.get("ablation_top1_stability_rate"),
        "decision_frontier_ready_rate": tcegr_benchmark.get("decision_frontier_ready_rate"),
        "frontier_misdispatch_risk_avg": tcegr_benchmark.get("frontier_misdispatch_risk_avg"),
        "frontier_action_risk_avg": tcegr_benchmark.get("frontier_action_risk_avg"),
        "frontier_expected_mttr_saving_minutes_avg": tcegr_benchmark.get(
            "frontier_expected_mttr_saving_minutes_avg"
        ),
        "frontier_approval_hit_rate": tcegr_benchmark.get("frontier_approval_hit_rate"),
        "active_probe_ready_rate": tcegr_benchmark.get("active_probe_ready_rate"),
        "mean_eig_information_gain": tcegr_benchmark.get("mean_eig_information_gain"),
        "mean_eig_expected_uncertainty_reduction": tcegr_benchmark.get(
            "mean_eig_expected_uncertainty_reduction"
        ),
        "dataset_realism_audit_status": dataset_realism_audit.get("status"),
        "dataset_realism_average_field_coverage_rate": dataset_realism_audit.get(
            "average_field_coverage_rate"
        ),
        "platform_demo_entry_status": platform_demo_entry.get("status"),
        "llm_platform_trace_status": llm_platform_trace_smoke.get("status"),
        "llm_platform_trace_real_api": llm_platform_trace_smoke.get("real_api"),
        "operator_evidence_required_for_production_count": scorecard_graph.get(
            "operator_evidence_required_for_production_count"
        ),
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
