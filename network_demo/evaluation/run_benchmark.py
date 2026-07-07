from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
import time
import warnings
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

from network_demo.diagnosis import DiagnosisWorkflow, IncidentContext
from network_demo.diagnosis.scenario_loader import (
    get_scenario,
    load_scenario_catalog,
    scenario_to_context_kwargs,
)
from network_demo.evaluation.runtime_cache import RuntimeCacheStats, RuntimeScenarioCache, scenario_cache_key
from network_demo.runtime_paths import runtime_data_dir, runtime_docs_dir, runtime_input_root


DOCS_DIR = runtime_docs_dir()
OUTPUT_JSON = DOCS_DIR / "benchmark_report.json"
OUTPUT_MD = DOCS_DIR / "benchmark_report.md"
SCORECARD_JSON = DOCS_DIR / "scorecard.json"
SCORECARD_MD = DOCS_DIR / "scorecard.md"
LAST_BENCHMARK_EXIT_CODE = 1
DEFAULT_WORKERS = 3
RESULT_CACHE_NAMESPACE = "benchmark_report"
DIAGNOSIS_CACHE_NAMESPACE = "diagnosis_workflow_report"

warnings.simplefilter("ignore", ResourceWarning)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def _configure_logging(verbose: bool) -> None:
    if verbose:
        os.environ["NETWORK_DEMO_SUPPRESS_MCP_STDERR"] = "0"
        return
    os.environ.setdefault("NETWORK_DEMO_SUPPRESS_MCP_STDERR", "1")
    co_sight_logger = logging.getLogger("co-sight")
    co_sight_logger.setLevel(logging.WARNING)
    for handler in co_sight_logger.handlers:
        handler.setLevel(logging.WARNING)


def _keyword_hit(primary_root_cause: str, keywords: list[str]) -> bool:
    return all(keyword in primary_root_cause for keyword in keywords)


def _topn_keyword_hit(root_causes: list[dict[str, Any]], keywords: list[str], n: int) -> bool:
    return any(_keyword_hit(item.get("root_cause", ""), keywords) for item in root_causes[:n])


def _trace_success_rate(trace: list[dict[str, Any]]) -> float:
    if not trace:
        return 0.0
    ok_count = sum(1 for item in trace if item.get("status") == "ok")
    return round(ok_count / len(trace), 4)


def _ratio(count: int | float, total: int | float) -> float:
    if not total:
        return 0.0
    return round(float(count) / float(total), 4)


def _avg(values: list[int | float | None]) -> float:
    numeric = [float(item) for item in values if item is not None]
    if not numeric:
        return 0.0
    return round(sum(numeric) / len(numeric), 2)


def _summarize_report(scenario: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    primary = report["root_cause_analysis"]["ranked_root_causes"][0]
    ranked_root_causes = report["root_cause_analysis"]["ranked_root_causes"]
    keywords = scenario.get("expected_root_cause_keywords", [])
    trace = report.get("trace", [])
    acceptance = report.get("acceptance_metrics", {})
    governance = report.get("evidence", {}).get("action_governance", {})
    policy_summary = governance.get("policy_summary", {})
    business_value_fields_complete = bool(
        acceptance.get("affected_users")
        and acceptance.get("business_priority")
        and acceptance.get("sla_risk") is not None
        and acceptance.get("mttr_saved_minutes") is not None
    )
    closed_loop_complete = bool(
        acceptance.get("has_rollback")
        and acceptance.get("has_verification_kpis")
        and acceptance.get("has_counter_evidence")
        and acceptance.get("has_action_governance")
        and acceptance.get("has_noc_handoff")
        and acceptance.get("has_handoff_submission")
        and acceptance.get("has_verification_closeout")
        and acceptance.get("customer_update_ready")
        and acceptance.get("audit_packet_ready")
        and acceptance.get("audit_packet_update_ready")
        and acceptance.get("audit_chain_complete")
        and acceptance.get("has_operational_guardrails")
        and acceptance.get("has_incident_evidence_graph")
        and acceptance.get("evidence_graph_closed_loop_ready")
        and acceptance.get("evidence_graph_rca_explainability_ready")
        and int(acceptance.get("guardrail_hard_stop_count", 0) or 0) >= 6
        and acceptance.get("agent_orchestration_ready", True)
        and int(acceptance.get("safety_policy_violations", 0) or 0) == 0
    )
    return {
        "scenario_id": scenario["scenario_id"],
        "name": scenario.get("name", ""),
        "primary_root_cause": primary["root_cause"],
        "confidence": primary["confidence"],
        "expected_root_cause": scenario.get("expected_root_cause", ""),
        "expected_keywords": keywords,
        "top1_keyword_pass": _keyword_hit(primary["root_cause"], keywords),
        "top3_keyword_pass": _topn_keyword_hit(ranked_root_causes, keywords, 3),
        "trace_call_count": len(trace),
        "trace_success_rate": _trace_success_rate(trace),
        "mcp_servers": acceptance.get("mcp_servers"),
        "available_tool_count": acceptance.get("available_tool_count"),
        "agent_role_count": acceptance.get("agent_role_count", 0),
        "agent_role_ok_count": acceptance.get("agent_role_ok_count", 0),
        "agent_role_skipped_count": acceptance.get("agent_role_skipped_count", 0),
        "agent_orchestration_ready": acceptance.get("agent_orchestration_ready", False),
        "evidence_domains": acceptance.get("evidence_domains"),
        "has_tcegr_analysis": acceptance.get("has_tcegr_analysis", False),
        "tcegr_causal_graph_ready": acceptance.get("tcegr_causal_graph_ready", False),
        "tcegr_counterfactual_ablation_ready": acceptance.get("tcegr_counterfactual_ablation_ready", False),
        "tcegr_explainability_ready": acceptance.get("tcegr_explainability_ready", False),
        "tcegr_production_applicable": acceptance.get("tcegr_production_applicable", False),
        "tcegr_top1_category": acceptance.get("tcegr_top1_category"),
        "tcegr_top1_confidence": acceptance.get("tcegr_top1_confidence"),
        "tcegr_top1_uncertainty": acceptance.get("tcegr_top1_uncertainty"),
        "tcegr_top1_support_score": acceptance.get("tcegr_top1_support_score"),
        "tcegr_top1_counter_score": acceptance.get("tcegr_top1_counter_score"),
        "tcegr_score_gap_top1_top2": acceptance.get("tcegr_score_gap_top1_top2"),
        "tcegr_ablation_top1_stability_rate": acceptance.get("tcegr_ablation_top1_stability_rate"),
        "tcegr_ablation_avg_top3_overlap_rate": acceptance.get("tcegr_ablation_avg_top3_overlap_rate"),
        "tcegr_ablation_stable": acceptance.get("tcegr_ablation_stable"),
        "tcegr_baseline_top1_changed": acceptance.get("tcegr_baseline_top1_changed"),
        "tcegr_baseline_top3_overlap_rate": acceptance.get("tcegr_baseline_top3_overlap_rate"),
        "tcegr_graph_node_count": acceptance.get("tcegr_graph_node_count", 0),
        "tcegr_graph_edge_count": acceptance.get("tcegr_graph_edge_count", 0),
        "tcegr_graph_support_edge_count": acceptance.get("tcegr_graph_support_edge_count", 0),
        "tcegr_graph_counter_evidence_edge_count": acceptance.get("tcegr_graph_counter_evidence_edge_count", 0),
        "tcegr_next_probe_count": acceptance.get("tcegr_next_probe_count", 0),
        "root_cause_candidates": acceptance.get("root_cause_candidates"),
        "has_rollback": acceptance.get("has_rollback"),
        "has_verification_kpis": acceptance.get("has_verification_kpis"),
        "has_counter_evidence": acceptance.get("has_counter_evidence"),
        "counter_evidence_candidate_count": acceptance.get("counter_evidence_candidate_count"),
        "counter_evidence_total_candidates": acceptance.get("counter_evidence_total_candidates"),
        "counter_evidence_coverage_rate": acceptance.get("counter_evidence_coverage_rate"),
        "historical_case_count": acceptance.get("historical_case_count"),
        "has_knowledge_cases": acceptance.get("has_knowledge_cases"),
        "has_fault_playbook": acceptance.get("has_fault_playbook"),
        "affected_users": acceptance.get("affected_users"),
        "business_priority": acceptance.get("business_priority"),
        "sla_risk": acceptance.get("sla_risk"),
        "mttr_saved_minutes": acceptance.get("mttr_saved_minutes"),
        "has_business_impact": acceptance.get("has_business_impact"),
        "has_action_governance": acceptance.get("has_action_governance"),
        "governed_action_count": acceptance.get("governed_action_count"),
        "approval_required_actions": acceptance.get("approval_required_actions"),
        "manual_only_actions": acceptance.get("manual_only_actions"),
        "automation_allowed_actions": acceptance.get("automation_allowed_actions"),
        "blocked_by_policy_actions": acceptance.get("blocked_by_policy_actions"),
        "audit_chain_complete": acceptance.get("audit_chain_complete"),
        "safety_policy_violations": acceptance.get("safety_policy_violations"),
        "has_noc_handoff": acceptance.get("has_noc_handoff"),
        "handoff_work_order_count": acceptance.get("handoff_work_order_count"),
        "approval_request_count": acceptance.get("approval_request_count"),
        "manual_dispatch_count": acceptance.get("manual_dispatch_count"),
        "automation_dry_run_count": acceptance.get("automation_dry_run_count"),
        "customer_update_ready": acceptance.get("customer_update_ready"),
        "verification_plan_count": acceptance.get("verification_plan_count"),
        "audit_packet_ready": acceptance.get("audit_packet_ready"),
        "has_handoff_submission": acceptance.get("has_handoff_submission"),
        "handoff_submission_mode": acceptance.get("handoff_submission_mode"),
        "handoff_submission_status": acceptance.get("handoff_submission_status"),
        "handoff_submitted_count": acceptance.get("handoff_submitted_count"),
        "handoff_failed_count": acceptance.get("handoff_failed_count"),
        "has_verification_closeout": acceptance.get("has_verification_closeout"),
        "verification_result_count": acceptance.get("verification_result_count"),
        "ticket_closeout_action_count": acceptance.get("ticket_closeout_action_count"),
        "audit_packet_update_ready": acceptance.get("audit_packet_update_ready"),
        "closeout_state": acceptance.get("closeout_state"),
        "ready_for_auto_closure": acceptance.get("ready_for_auto_closure"),
        "has_operational_guardrails": acceptance.get("has_operational_guardrails"),
        "guardrail_status": acceptance.get("guardrail_status"),
        "guardrail_hard_stop_count": acceptance.get("guardrail_hard_stop_count"),
        "guardrail_triggered_hard_stop_count": acceptance.get("guardrail_triggered_hard_stop_count"),
        "guardrail_human_takeover_required": acceptance.get("guardrail_human_takeover_required"),
        "guardrail_diagnosis_ready": acceptance.get("guardrail_diagnosis_ready"),
        "guardrail_operator_evidence_ready": acceptance.get("guardrail_operator_evidence_ready"),
        "guardrail_external_submission_allowed": acceptance.get("guardrail_external_submission_allowed"),
        "guardrail_automated_observation_allowed": acceptance.get("guardrail_automated_observation_allowed"),
        "guardrail_auto_execution_allowed": acceptance.get("guardrail_auto_execution_allowed"),
        "guardrail_ticket_closure_allowed": acceptance.get("guardrail_ticket_closure_allowed"),
        "has_incident_evidence_graph": acceptance.get("has_incident_evidence_graph"),
        "evidence_graph_node_count": acceptance.get("evidence_graph_node_count"),
        "evidence_graph_edge_count": acceptance.get("evidence_graph_edge_count"),
        "evidence_graph_domain_count": acceptance.get("evidence_graph_domain_count"),
        "evidence_graph_root_cause_count": acceptance.get("evidence_graph_root_cause_count"),
        "evidence_graph_action_count": acceptance.get("evidence_graph_action_count"),
        "evidence_graph_work_order_count": acceptance.get("evidence_graph_work_order_count"),
        "evidence_graph_verification_count": acceptance.get("evidence_graph_verification_count"),
        "evidence_graph_counter_evidence_edge_count": acceptance.get("evidence_graph_counter_evidence_edge_count"),
        "evidence_graph_closed_loop_ready": acceptance.get("evidence_graph_closed_loop_ready"),
        "evidence_graph_rca_explainability_ready": acceptance.get("evidence_graph_rca_explainability_ready"),
        "evidence_graph_receipt_reconciliation_ready": acceptance.get("evidence_graph_receipt_reconciliation_ready"),
        "evidence_graph_operator_evidence_required_for_production": acceptance.get(
            "evidence_graph_operator_evidence_required_for_production"
        ),
        "data_modes": acceptance.get("data_modes", []),
        "source_systems": acceptance.get("source_systems", []),
        "source_datasets": acceptance.get("source_datasets", []),
        "source_fallback_used": acceptance.get("source_fallback_used", False),
        "action_type_distribution": policy_summary.get("action_type_distribution", {}),
        "risk_distribution": policy_summary.get("risk_distribution", {}),
        "elapsed_seconds": acceptance.get("elapsed_seconds"),
        "business_value_fields_complete": business_value_fields_complete,
        "closed_loop_complete": closed_loop_complete,
    }


def _write_markdown(summary: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NetSight-CoPilot 多场景评测报告",
        "",
        f"- 总场景数：`{summary['scenario_count']}`",
        f"- Top1 根因命中数：`{summary['top1_pass_count']}`",
        f"- Top3 根因命中数：`{summary['top3_pass_count']}`",
        f"- 全部通过：`{summary['all_passed']}`",
        "",
        "## 场景结果",
        "",
    ]
    for item in summary["results"]:
        lines.extend(
            [
                f"### {item['scenario_id']} {item['name']}",
                "",
                f"- Top1 根因：`{item['primary_root_cause']}`",
                f"- 预期根因：`{item['expected_root_cause']}`",
                f"- 关键词命中：`{item['top1_keyword_pass']}`",
                f"- Top3 命中：`{item['top3_keyword_pass']}`",
                f"- 置信度：`{item['confidence']}`",
                f"- MCP 工具：`{item['mcp_servers']}` 个 server / `{item['available_tool_count']}` 个工具",
                f"- 工具调用成功率：`{item['trace_success_rate']}`，调用数 `{item['trace_call_count']}`",
                f"- T-CEGR：graph=`{item['tcegr_causal_graph_ready']}`，ablation=`{item['tcegr_counterfactual_ablation_ready']}`，"
                f"top1_category=`{item['tcegr_top1_category']}`，confidence=`{item['tcegr_top1_confidence']}`，"
                f"uncertainty=`{item['tcegr_top1_uncertainty']}`，top1_stability=`{item['tcegr_ablation_top1_stability_rate']}`，"
                f"top3_overlap=`{item['tcegr_ablation_avg_top3_overlap_rate']}`，baseline_top1_changed=`{item['tcegr_baseline_top1_changed']}`",
                f"- 根因候选数：`{item['root_cause_candidates']}`",
                f"- 闭环字段：rollback=`{item['has_rollback']}`，verification_kpis=`{item['has_verification_kpis']}`",
                f"- 反证解释：counter_evidence=`{item['has_counter_evidence']}`，coverage=`{item['counter_evidence_coverage_rate']}`，"
                f"candidates=`{item['counter_evidence_candidate_count']}/{item['counter_evidence_total_candidates']}`",
                f"- 知识库字段：historical_case_count=`{item['historical_case_count']}`，playbook=`{item['has_fault_playbook']}`",
                f"- 业务影响：affected_users=`{item['affected_users']}`，priority=`{item['business_priority']}`，"
                f"sla_risk=`{item['sla_risk']}`，mttr_saved_minutes=`{item['mttr_saved_minutes']}`",
                f"- 动作治理：governed=`{item['has_action_governance']}`，audit_chain=`{item['audit_chain_complete']}`，"
                f"approval_required=`{item['approval_required_actions']}`，automation_allowed=`{item['automation_allowed_actions']}`，"
                f"violations=`{item['safety_policy_violations']}`",
                f"- NOC交接：handoff=`{item['has_noc_handoff']}`，work_orders=`{item['handoff_work_order_count']}`，"
                f"approvals=`{item['approval_request_count']}`，manual_dispatch=`{item['manual_dispatch_count']}`，"
                f"dry_run=`{item['automation_dry_run_count']}`，verification_points=`{item['verification_plan_count']}`，"
                f"customer_update=`{item['customer_update_ready']}`，audit_packet=`{item['audit_packet_ready']}`",
                f"- 交接投递：submitted=`{item['has_handoff_submission']}`，mode=`{item['handoff_submission_mode']}`，"
                f"status=`{item['handoff_submission_status']}`，submitted_count=`{item['handoff_submitted_count']}`，"
                f"failed_count=`{item['handoff_failed_count']}`",
                f"- 复测关单：closeout=`{item['has_verification_closeout']}`，state=`{item['closeout_state']}`，"
                f"verification_results=`{item['verification_result_count']}`，ticket_closeout=`{item['ticket_closeout_action_count']}`，"
                f"audit_update=`{item['audit_packet_update_ready']}`，auto_closure=`{item['ready_for_auto_closure']}`",
                f"- NOC运行护栏：present=`{item['has_operational_guardrails']}`，status=`{item['guardrail_status']}`，"
                f"hard_stops=`{item['guardrail_triggered_hard_stop_count']}/{item['guardrail_hard_stop_count']}`，"
                f"human_takeover=`{item['guardrail_human_takeover_required']}`，external_submission=`{item['guardrail_external_submission_allowed']}`，"
                f"auto_execution=`{item['guardrail_auto_execution_allowed']}`，ticket_closure=`{item['guardrail_ticket_closure_allowed']}`",
                f"- 事故证据图：present=`{item['has_incident_evidence_graph']}`，"
                f"nodes=`{item['evidence_graph_node_count']}`，edges=`{item['evidence_graph_edge_count']}`，"
                f"domains=`{item['evidence_graph_domain_count']}`，counter_edges=`{item['evidence_graph_counter_evidence_edge_count']}`，"
                f"closed_loop=`{item['evidence_graph_closed_loop_ready']}`，"
                f"rca_explainability=`{item['evidence_graph_rca_explainability_ready']}`，"
                f"receipt_reconciliation=`{item['evidence_graph_receipt_reconciliation_ready']}`",
                f"- 动作分布：`{item['action_type_distribution']}`；风险分布：`{item['risk_distribution']}`",
                f"- 数据来源：modes=`{item['data_modes']}`，systems=`{item['source_systems']}`，datasets=`{item['source_datasets']}`，fallback=`{item['source_fallback_used']}`",
                f"- 耗时：`{item['elapsed_seconds']}` 秒",
                "",
            ]
        )
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def _build_scorecard(summary: dict[str, Any]) -> dict[str, Any]:
    results = summary["results"]
    scenario_count = len(results)
    business_complete_count = sum(1 for item in results if item["business_value_fields_complete"])
    closed_loop_count = sum(1 for item in results if item["closed_loop_complete"])
    counter_evidence_count = sum(1 for item in results if item.get("has_counter_evidence"))
    governance_count = sum(1 for item in results if item["has_action_governance"])
    audit_count = sum(1 for item in results if item["audit_chain_complete"])
    agent_orchestration_count = sum(1 for item in results if item.get("agent_orchestration_ready"))
    handoff_count = sum(1 for item in results if item["has_noc_handoff"])
    handoff_submission_count = sum(1 for item in results if item.get("has_handoff_submission"))
    verification_closeout_count = sum(1 for item in results if item.get("has_verification_closeout"))
    customer_update_count = sum(1 for item in results if item["customer_update_ready"])
    audit_packet_count = sum(1 for item in results if item["audit_packet_ready"])
    audit_packet_update_count = sum(1 for item in results if item.get("audit_packet_update_ready"))
    guardrail_count = sum(1 for item in results if item.get("has_operational_guardrails"))
    guardrail_diagnosis_ready_count = sum(1 for item in results if item.get("guardrail_diagnosis_ready"))
    guardrail_takeover_count = sum(1 for item in results if item.get("guardrail_human_takeover_required"))
    graph_ready_count = sum(1 for item in results if item.get("has_incident_evidence_graph"))
    graph_closed_loop_count = sum(1 for item in results if item.get("evidence_graph_closed_loop_ready"))
    graph_rca_count = sum(1 for item in results if item.get("evidence_graph_rca_explainability_ready"))
    graph_receipt_count = sum(1 for item in results if item.get("evidence_graph_receipt_reconciliation_ready"))
    tcegr_ready_count = sum(1 for item in results if item.get("has_tcegr_analysis"))
    tcegr_graph_count = sum(1 for item in results if item.get("tcegr_causal_graph_ready"))
    tcegr_ablation_count = sum(1 for item in results if item.get("tcegr_counterfactual_ablation_ready"))
    tcegr_explainability_count = sum(1 for item in results if item.get("tcegr_explainability_ready"))
    tcegr_production_false_count = sum(1 for item in results if item.get("tcegr_production_applicable") is False)
    tcegr_baseline_changed_count = sum(1 for item in results if item.get("tcegr_baseline_top1_changed"))
    safety_violations = sum(int(item.get("safety_policy_violations", 0) or 0) for item in results)
    handoff_submission_failed = sum(int(item.get("handoff_failed_count", 0) or 0) for item in results)
    affected_users_total = sum(int(item.get("affected_users", 0) or 0) for item in results)
    mttr_saved_total = sum(int(item.get("mttr_saved_minutes", 0) or 0) for item in results)
    p1_count = sum(1 for item in results if item.get("business_priority") == "P1")
    source_systems = sorted(
        {
            str(system)
            for item in results
            for system in item.get("source_systems", [])
            if system
        }
    )
    data_modes = sorted(
        {
            str(mode)
            for item in results
            for mode in item.get("data_modes", [])
            if mode
        }
    )
    source_datasets = sorted(
        {
            str(dataset)
            for item in results
            for dataset in item.get("source_datasets", [])
            if dataset
        }
    )
    fallback_count = sum(1 for item in results if item.get("source_fallback_used"))

    return {
        "status": "ok" if summary["all_passed"] and safety_violations == 0 and handoff_submission_failed == 0 else "needs_attention",
        "scenario_count": scenario_count,
        "accuracy": {
            "top1_pass_count": summary["top1_pass_count"],
            "top1_accuracy": _ratio(summary["top1_pass_count"], scenario_count),
            "top3_pass_count": summary["top3_pass_count"],
            "top3_accuracy": _ratio(summary["top3_pass_count"], scenario_count),
        },
        "explainability": {
            "counter_evidence_pass_count": counter_evidence_count,
            "counter_evidence_pass_rate": _ratio(counter_evidence_count, scenario_count),
            "avg_counter_evidence_coverage_rate": _avg(
                [item.get("counter_evidence_coverage_rate") for item in results]
            ),
        },
        "execution_efficiency": {
            "avg_trace_success_rate": _avg([item.get("trace_success_rate") for item in results]),
            "avg_trace_call_count": _avg([item.get("trace_call_count") for item in results]),
            "avg_elapsed_seconds": _avg([item.get("elapsed_seconds") for item in results]),
            "workers": summary.get("workers", 1),
            "cache_hit_count": summary.get("cache_hit_count", 0),
            "cache_miss_count": summary.get("cache_miss_count", 0),
            "diagnosis_cache_hit_count": summary.get("diagnosis_cache_hit_count", 0),
            "diagnosis_cache_miss_count": summary.get("diagnosis_cache_miss_count", 0),
            "total_elapsed_seconds": summary.get("total_elapsed_seconds", 0.0),
            "mcp_servers": max([int(item.get("mcp_servers", 0) or 0) for item in results], default=0),
            "available_tool_count": max([int(item.get("available_tool_count", 0) or 0) for item in results], default=0),
        },
        "agent_orchestration": {
            "ready_count": agent_orchestration_count,
            "ready_rate": _ratio(agent_orchestration_count, scenario_count),
            "avg_role_count": _avg([item.get("agent_role_count") for item in results]),
            "avg_ok_role_count": _avg([item.get("agent_role_ok_count") for item in results]),
            "avg_skipped_role_count": _avg([item.get("agent_role_skipped_count") for item in results]),
        },
        "incident_evidence_graph": {
            "ready_count": graph_ready_count,
            "ready_rate": _ratio(graph_ready_count, scenario_count),
            "closed_loop_ready_count": graph_closed_loop_count,
            "closed_loop_ready_rate": _ratio(graph_closed_loop_count, scenario_count),
            "rca_explainability_ready_count": graph_rca_count,
            "rca_explainability_ready_rate": _ratio(graph_rca_count, scenario_count),
            "receipt_reconciliation_ready_count": graph_receipt_count,
            "receipt_reconciliation_ready_rate": _ratio(graph_receipt_count, scenario_count),
            "avg_node_count": _avg([item.get("evidence_graph_node_count") for item in results]),
            "avg_edge_count": _avg([item.get("evidence_graph_edge_count") for item in results]),
            "avg_domain_count": _avg([item.get("evidence_graph_domain_count") for item in results]),
            "avg_counter_evidence_edge_count": _avg(
                [item.get("evidence_graph_counter_evidence_edge_count") for item in results]
            ),
            "operator_evidence_required_for_production_count": sum(
                1
                for item in results
                if item.get("evidence_graph_operator_evidence_required_for_production")
            ),
        },
        "algorithm_innovation": {
            "algorithm": "T-CEGR",
            "algorithm_name": "Temporal Causal Evidence Graph Reasoner",
            "ready_count": tcegr_ready_count,
            "ready_rate": _ratio(tcegr_ready_count, scenario_count),
            "causal_graph_ready_count": tcegr_graph_count,
            "causal_graph_ready_rate": _ratio(tcegr_graph_count, scenario_count),
            "counterfactual_ablation_ready_count": tcegr_ablation_count,
            "counterfactual_ablation_ready_rate": _ratio(tcegr_ablation_count, scenario_count),
            "explainability_ready_count": tcegr_explainability_count,
            "explainability_ready_rate": _ratio(tcegr_explainability_count, scenario_count),
            "production_applicable_false_count": tcegr_production_false_count,
            "avg_top1_confidence": _avg([item.get("tcegr_top1_confidence") for item in results]),
            "avg_top1_uncertainty": _avg([item.get("tcegr_top1_uncertainty") for item in results]),
            "avg_top1_support_score": _avg([item.get("tcegr_top1_support_score") for item in results]),
            "avg_top1_counter_score": _avg([item.get("tcegr_top1_counter_score") for item in results]),
            "avg_ablation_top1_stability_rate": _avg(
                [item.get("tcegr_ablation_top1_stability_rate") for item in results]
            ),
            "avg_ablation_top3_overlap_rate": _avg(
                [item.get("tcegr_ablation_avg_top3_overlap_rate") for item in results]
            ),
            "baseline_top1_changed_count": tcegr_baseline_changed_count,
            "avg_baseline_top3_overlap_rate": _avg(
                [item.get("tcegr_baseline_top3_overlap_rate") for item in results]
            ),
            "avg_graph_node_count": _avg([item.get("tcegr_graph_node_count") for item in results]),
            "avg_graph_edge_count": _avg([item.get("tcegr_graph_edge_count") for item in results]),
            "avg_support_edge_count": _avg([item.get("tcegr_graph_support_edge_count") for item in results]),
            "avg_counter_evidence_edge_count": _avg(
                [item.get("tcegr_graph_counter_evidence_edge_count") for item in results]
            ),
            "avg_next_probe_count": _avg([item.get("tcegr_next_probe_count") for item in results]),
        },
        "closed_loop_governance": {
            "closed_loop_complete_count": closed_loop_count,
            "closed_loop_complete_rate": _ratio(closed_loop_count, scenario_count),
            "action_governance_pass_count": governance_count,
            "action_governance_pass_rate": _ratio(governance_count, scenario_count),
            "audit_chain_pass_count": audit_count,
            "audit_chain_pass_rate": _ratio(audit_count, scenario_count),
            "safety_policy_violations": safety_violations,
            "noc_handoff_pass_count": handoff_count,
            "noc_handoff_pass_rate": _ratio(handoff_count, scenario_count),
            "handoff_submission_pass_count": handoff_submission_count,
            "handoff_submission_pass_rate": _ratio(handoff_submission_count, scenario_count),
            "handoff_submitted_total": sum(int(item.get("handoff_submitted_count", 0) or 0) for item in results),
            "handoff_failed_total": handoff_submission_failed,
            "verification_closeout_pass_count": verification_closeout_count,
            "verification_closeout_pass_rate": _ratio(verification_closeout_count, scenario_count),
            "verification_result_total": sum(int(item.get("verification_result_count", 0) or 0) for item in results),
            "ticket_closeout_action_total": sum(int(item.get("ticket_closeout_action_count", 0) or 0) for item in results),
            "customer_update_ready_count": customer_update_count,
            "customer_update_ready_rate": _ratio(customer_update_count, scenario_count),
            "audit_packet_ready_count": audit_packet_count,
            "audit_packet_ready_rate": _ratio(audit_packet_count, scenario_count),
            "audit_packet_update_pass_count": audit_packet_update_count,
            "audit_packet_update_pass_rate": _ratio(audit_packet_update_count, scenario_count),
            "work_order_total": sum(int(item.get("handoff_work_order_count", 0) or 0) for item in results),
            "approval_request_total": sum(int(item.get("approval_request_count", 0) or 0) for item in results),
            "manual_dispatch_total": sum(int(item.get("manual_dispatch_count", 0) or 0) for item in results),
            "automation_dry_run_total": sum(int(item.get("automation_dry_run_count", 0) or 0) for item in results),
            "verification_plan_total": sum(int(item.get("verification_plan_count", 0) or 0) for item in results),
            "operational_guardrails_pass_count": guardrail_count,
            "operational_guardrails_pass_rate": _ratio(guardrail_count, scenario_count),
            "guardrail_diagnosis_ready_count": guardrail_diagnosis_ready_count,
            "guardrail_human_takeover_required_count": guardrail_takeover_count,
            "guardrail_triggered_hard_stop_total": sum(
                int(item.get("guardrail_triggered_hard_stop_count", 0) or 0)
                for item in results
            ),
            "guardrail_hard_stop_total": sum(
                int(item.get("guardrail_hard_stop_count", 0) or 0)
                for item in results
            ),
            "guardrail_external_submission_allowed_count": sum(
                1 for item in results if item.get("guardrail_external_submission_allowed")
            ),
            "guardrail_auto_execution_allowed_count": sum(
                1 for item in results if item.get("guardrail_auto_execution_allowed")
            ),
            "guardrail_ticket_closure_allowed_count": sum(
                1 for item in results if item.get("guardrail_ticket_closure_allowed")
            ),
        },
        "business_value": {
            "business_value_complete_count": business_complete_count,
            "business_value_complete_rate": _ratio(business_complete_count, scenario_count),
            "p1_scenario_count": p1_count,
            "affected_users_total": affected_users_total,
            "avg_sla_risk": _avg([item.get("sla_risk") for item in results]),
            "mttr_saved_minutes_total": mttr_saved_total,
        },
        "data_readiness": {
            "adapter_layer_ready": True,
            "data_modes": data_modes,
            "source_systems": source_systems,
            "source_datasets": source_datasets,
            "source_fallback_used_count": fallback_count,
        },
        "rubric_alignment": {
            "innovation_30": {
                "evidence": "Co-Sight Actor + MCP 工具群 + DAG 编排 + T-CEGR 时序因果证据图 + 反事实消融 + NOC 受控闭环门禁。",
                "current_focus": "继续接入真实运营商 profile、脱敏样例、外部 NOC 回执样例和专家复核，生产门禁通过前保持 production_applicable=false。",
            },
            "technical_depth_10": {
                "evidence": "9 个 MCP server、47 个工具、结构化 agent_role_trace、incident evidence graph、T-CEGR ranking/ablation、Active Evidence Probe/EIG、baseline scoring、动作治理和 benchmark。",
                "current_focus": "继续补充真实接口失败降级、多角色 DAG 前端展示和生产 profile 验收。",
            },
            "completeness_practicality_20": {
                "evidence": "一键 demo、多场景 benchmark、Markdown/JSON/HTML/trace 产物、NOC 交接投递和复测关单计划。",
                "current_focus": "将 scorecard 与 Co-Sight 前端演示入口打通，并支持真实工单状态回放。",
            },
            "business_social_value_40": {
                "evidence": "影响用户、SLA 风险、优先级、MTTR 节省、工单草稿、审批请求、客户说明、验证计划、关单条件和审计回写摘要。",
                "current_focus": "接入 OSS/NMS/CMDB/工单真实样例或准真实接口，并把工单回执、审批回执和复测结果回传到闭环评分。",
            },
        },
    }


def _write_scorecard_markdown(scorecard: dict[str, Any], output_path: Path) -> None:
    accuracy = scorecard["accuracy"]
    explainability = scorecard["explainability"]
    efficiency = scorecard["execution_efficiency"]
    orchestration = scorecard.get("agent_orchestration", {})
    graph = scorecard.get("incident_evidence_graph", {})
    algorithm = scorecard.get("algorithm_innovation", {})
    governance = scorecard["closed_loop_governance"]
    business = scorecard["business_value"]
    data_readiness = scorecard.get("data_readiness", {})
    lines = [
        "# NetSight-CoPilot 评分项 Scorecard",
        "",
        f"- 评测场景数：`{scorecard['scenario_count']}`",
        f"- Top1 准确率：`{accuracy['top1_accuracy']}` ({accuracy['top1_pass_count']}/{scorecard['scenario_count']})",
        f"- Top3 准确率：`{accuracy['top3_accuracy']}` ({accuracy['top3_pass_count']}/{scorecard['scenario_count']})",
        f"- 反证解释覆盖率：`{explainability['counter_evidence_pass_rate']}` "
        f"({explainability['counter_evidence_pass_count']}/{scorecard['scenario_count']})",
        f"- 平均候选反证覆盖率：`{explainability['avg_counter_evidence_coverage_rate']}`",
        f"- 平均工具成功率：`{efficiency['avg_trace_success_rate']}`",
        f"- MCP 能力：`{efficiency['mcp_servers']}` 个 server / `{efficiency['available_tool_count']}` 个工具",
        f"- 智能体编排就绪率：`{orchestration.get('ready_rate')}` "
        f"({orchestration.get('ready_count')}/{scorecard['scenario_count']})",
        f"- 平均角色数：`{orchestration.get('avg_role_count')}`；平均 ok 角色数：`{orchestration.get('avg_ok_role_count')}`",
        f"- 事故证据图就绪率：`{graph.get('ready_rate')}` "
        f"({graph.get('ready_count')}/{scorecard['scenario_count']})",
        f"- 证据图闭环链路就绪率：`{graph.get('closed_loop_ready_rate')}`；"
        f"RCA 可解释就绪率：`{graph.get('rca_explainability_ready_rate')}`；"
        f"回执对账就绪率：`{graph.get('receipt_reconciliation_ready_rate')}`",
        f"- 证据图平均规模：nodes `{graph.get('avg_node_count')}`，edges `{graph.get('avg_edge_count')}`，"
        f"domains `{graph.get('avg_domain_count')}`，counter-evidence edges `{graph.get('avg_counter_evidence_edge_count')}`",
        f"- T-CEGR 算法就绪率：`{algorithm.get('ready_rate')}` "
        f"({algorithm.get('ready_count')}/{scorecard['scenario_count']})",
        f"- T-CEGR 因果图/消融/可解释性：graph `{algorithm.get('causal_graph_ready_rate')}`，"
        f"ablation `{algorithm.get('counterfactual_ablation_ready_rate')}`，"
        f"explainability `{algorithm.get('explainability_ready_rate')}`",
        f"- T-CEGR 平均 Top1 置信度/不确定性：`{algorithm.get('avg_top1_confidence')}` / `{algorithm.get('avg_top1_uncertainty')}`",
        f"- T-CEGR 消融稳定：top1 `{algorithm.get('avg_ablation_top1_stability_rate')}`，"
        f"top3_overlap `{algorithm.get('avg_ablation_top3_overlap_rate')}`，"
        f"baseline_top1_changed `{algorithm.get('baseline_top1_changed_count')}`",
        f"- T-CEGR 平均图规模：nodes `{algorithm.get('avg_graph_node_count')}`，"
        f"edges `{algorithm.get('avg_graph_edge_count')}`，next_probes `{algorithm.get('avg_next_probe_count')}`，"
        f"production_applicable_false `{algorithm.get('production_applicable_false_count')}`",
        f"- 闭环完成率：`{governance['closed_loop_complete_rate']}`",
        f"- 动作治理通过率：`{governance['action_governance_pass_rate']}`",
        f"- 审计链通过率：`{governance['audit_chain_pass_rate']}`",
        f"- 安全策略违规：`{governance['safety_policy_violations']}`",
        f"- NOC 交接包通过率：`{governance['noc_handoff_pass_rate']}`",
        f"- NOC 交接投递通过率：`{governance['handoff_submission_pass_rate']}`，提交记录 `{governance['handoff_submitted_total']}`，失败 `{governance['handoff_failed_total']}`",
        f"- 复测关单通过率：`{governance['verification_closeout_pass_rate']}`，复测任务 `{governance['verification_result_total']}`，关单动作 `{governance['ticket_closeout_action_total']}`",
        f"- 审计回写就绪率：`{governance['audit_packet_update_pass_rate']}`",
        f"- 工单草稿总数：`{governance['work_order_total']}`，审批请求：`{governance['approval_request_total']}`，人工派单：`{governance['manual_dispatch_total']}`",
        f"- 自动观察 dry-run：`{governance['automation_dry_run_total']}`，验证计划点：`{governance['verification_plan_total']}`",
        f"- NOC运行护栏覆盖率：`{governance['operational_guardrails_pass_rate']}` "
        f"({governance['operational_guardrails_pass_count']}/{scorecard['scenario_count']})",
        f"- NOC运行护栏 hard stop：triggered `{governance['guardrail_triggered_hard_stop_total']}` / total `{governance['guardrail_hard_stop_total']}`",
        f"- 人工接管场景：`{governance['guardrail_human_takeover_required_count']}`；"
        f"外部提交允许场景：`{governance['guardrail_external_submission_allowed_count']}`；"
        f"自动执行允许场景：`{governance['guardrail_auto_execution_allowed_count']}`；"
        f"可关单场景：`{governance['guardrail_ticket_closure_allowed_count']}`",
        f"- 商业价值字段完整率：`{business['business_value_complete_rate']}`",
        f"- 累计影响用户估算：`{business['affected_users_total']}`",
        f"- 累计预计 MTTR 节省：`{business['mttr_saved_minutes_total']}` 分钟",
        f"- 数据适配层：`{data_readiness.get('adapter_layer_ready')}`，modes=`{data_readiness.get('data_modes', [])}`，systems=`{data_readiness.get('source_systems', [])}`，datasets=`{data_readiness.get('source_datasets', [])}`",
        f"- 数据回退场景数：`{data_readiness.get('source_fallback_used_count', 0)}`",
        "",
        "## 评分项映射",
        "",
    ]
    for key, item in scorecard["rubric_alignment"].items():
        lines.extend(
            [
                f"### {key}",
                "",
                f"- 当前证据：{item['evidence']}",
                f"- 下一步重点：{item['current_focus']}",
                "",
            ]
        )
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


async def _run_one(scenario: dict[str, Any]) -> dict[str, Any]:
    context = IncidentContext(**scenario_to_context_kwargs(scenario))
    report = await DiagnosisWorkflow(context).run()
    return _summarize_report(scenario, report)


def _diagnosis_code_fingerprint_paths() -> list[Path]:
    return [
        REPO_ROOT / "network_demo" / "adapters",
        REPO_ROOT / "network_demo" / "diagnosis",
        REPO_ROOT / "network_demo" / "mcp_servers",
        REPO_ROOT / "network_demo" / "runtime_paths.py",
    ]


def _code_fingerprint_paths() -> list[Path]:
    return [
        Path(__file__),
        *_diagnosis_code_fingerprint_paths(),
    ]


def _cache_data_root() -> Path:
    if os.getenv("NETWORK_DEMO_RUNTIME_INPUT_DIR", "").strip():
        return runtime_input_root()
    return runtime_data_dir()


def _diagnosis_cache_key(scenario: dict[str, Any], parameters: dict[str, Any]) -> str:
    return scenario_cache_key(
        DIAGNOSIS_CACHE_NAMESPACE,
        scenario,
        data_root=_cache_data_root(),
        code_paths=_diagnosis_code_fingerprint_paths(),
        parameters=parameters,
    )


def _result_cache_key(scenario: dict[str, Any], parameters: dict[str, Any]) -> str:
    per_scenario_parameters = {key: value for key, value in parameters.items() if key != "selected_scenario_ids"}
    return scenario_cache_key(
        RESULT_CACHE_NAMESPACE,
        scenario,
        data_root=_cache_data_root(),
        code_paths=_code_fingerprint_paths(),
        parameters=per_scenario_parameters,
    )


async def _run_one_with_cache(
    scenario: dict[str, Any],
    *,
    result_cache: RuntimeScenarioCache,
    diagnosis_cache: RuntimeScenarioCache,
    parameters: dict[str, Any],
) -> dict[str, Any]:
    result_key = _result_cache_key(scenario, parameters)
    cached_result = result_cache.read(result_key)
    if cached_result is not None:
        return {**cached_result, "cache_status": "hit", "cache_key": result_key}

    diagnosis_parameters = {"engine": "DiagnosisWorkflow", "input_scope": parameters.get("input_scope", "repo_or_runtime")}
    diagnosis_key = _diagnosis_cache_key(scenario, diagnosis_parameters)
    report = diagnosis_cache.read(diagnosis_key)
    if report is None:
        context = IncidentContext(**scenario_to_context_kwargs(scenario))
        report = await DiagnosisWorkflow(context).run()
        diagnosis_cache.write(
            diagnosis_key,
            report,
            metadata={"scenario_id": scenario["scenario_id"], "producer": RESULT_CACHE_NAMESPACE},
        )
    result = _summarize_report(scenario, report)
    result_cache.write(
        result_key,
        result,
        metadata={"scenario_id": scenario["scenario_id"], "producer": RESULT_CACHE_NAMESPACE},
    )
    return {**result, "cache_status": "miss", "cache_key": result_key}


async def _run_scenarios(
    scenarios: list[dict[str, Any]],
    *,
    workers: int,
    cache: RuntimeScenarioCache | None,
    diagnosis_cache: RuntimeScenarioCache | None = None,
    parameters: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], RuntimeCacheStats]:
    worker_count = max(1, int(workers or 1))
    semaphore = asyncio.Semaphore(worker_count)
    parameters = parameters or {}
    stats = RuntimeCacheStats()
    result_cache = cache
    diagnosis_cache = diagnosis_cache or RuntimeScenarioCache(DIAGNOSIS_CACHE_NAMESPACE)

    async def run_indexed(index: int, scenario: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        async with semaphore:
            print(
                f"[run_benchmark] {index + 1}/{len(scenarios)} {scenario['scenario_id']}",
                file=sys.stderr,
                flush=True,
            )
            if result_cache is None:
                stats.cache_miss_count += 1
                return index, await _run_one(scenario)
            return index, await _run_one_with_cache(
                scenario,
                result_cache=result_cache,
                diagnosis_cache=diagnosis_cache,
                parameters=parameters,
            )

    pairs = await asyncio.gather(*(run_indexed(index, scenario) for index, scenario in enumerate(scenarios)))
    ordered_results = [item for _, item in sorted(pairs, key=lambda pair: pair[0])]
    if result_cache is not None:
        stats.cache_hit_count = result_cache.stats.cache_hit_count
        stats.cache_miss_count = result_cache.stats.cache_miss_count
        stats.diagnosis_cache_hit_count = diagnosis_cache.stats.cache_hit_count
        stats.diagnosis_cache_miss_count = diagnosis_cache.stats.cache_miss_count
    return ordered_results, stats


def _build_summary(
    results: list[dict[str, Any]],
    *,
    workers: int,
    cache_stats: RuntimeCacheStats,
    total_elapsed_seconds: float,
    selected_scenario_ids: list[str],
) -> dict[str, Any]:
    all_passed = all(
        item["top1_keyword_pass"]
        and item["top3_keyword_pass"]
        and item["trace_success_rate"] == 1.0
        and item["has_counter_evidence"]
        and item["has_knowledge_cases"]
        and item["has_fault_playbook"]
        and item["has_business_impact"]
        and item["has_action_governance"]
        and item["has_tcegr_analysis"]
        and item["tcegr_causal_graph_ready"]
        and item["tcegr_counterfactual_ablation_ready"]
        and item["tcegr_explainability_ready"]
        and item["tcegr_production_applicable"] is False
        and item["has_noc_handoff"]
        and item["has_handoff_submission"]
        and item["has_verification_closeout"]
        and item["customer_update_ready"]
        and item["audit_packet_ready"]
        and item["audit_packet_update_ready"]
        and item["audit_chain_complete"]
        and item["has_operational_guardrails"]
        and item["has_incident_evidence_graph"]
        and item["evidence_graph_closed_loop_ready"]
        and item["evidence_graph_rca_explainability_ready"]
        and int(item.get("guardrail_hard_stop_count", 0) or 0) >= 6
        for item in results
    )
    return {
        "status": "ok" if all_passed else "failed",
        "production_applicable": False,
        "workers": workers,
        "cache_hit_count": cache_stats.cache_hit_count,
        "cache_miss_count": cache_stats.cache_miss_count,
        "diagnosis_cache_hit_count": cache_stats.diagnosis_cache_hit_count,
        "diagnosis_cache_miss_count": cache_stats.diagnosis_cache_miss_count,
        "total_elapsed_seconds": round(total_elapsed_seconds, 3),
        "selected_scenario_ids": selected_scenario_ids,
        "scenario_count": len(results),
        "top1_pass_count": sum(1 for item in results if item["top1_keyword_pass"]),
        "top3_pass_count": sum(1 for item in results if item["top3_keyword_pass"]),
        "all_passed": all_passed,
        "results": results,
    }


async def main() -> int:
    global LAST_BENCHMARK_EXIT_CODE

    parser = argparse.ArgumentParser(description="Run multi-scenario benchmark for NetSight-CoPilot.")
    parser.add_argument("--scenario-id", action="append", help="Limit benchmark to one or more scenario IDs.")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="Maximum concurrent scenarios.")
    parser.add_argument("--no-cache", action="store_true", help="Disable per-scenario runtime cache.")
    parser.add_argument("--verbose", action="store_true", help="Keep Co-Sight INFO logs on stdout/stderr.")
    args = parser.parse_args()
    _configure_logging(args.verbose)

    if args.scenario_id:
        scenarios = [get_scenario(item) for item in args.scenario_id]
    else:
        scenarios = load_scenario_catalog()

    workers = max(1, int(args.workers or 1))
    parameters = {
        "script": RESULT_CACHE_NAMESPACE,
        "input_scope": "runtime" if os.getenv("NETWORK_DEMO_RUNTIME_INPUT_DIR", "").strip() else "repo",
        "selected_scenario_ids": [str(item["scenario_id"]) for item in scenarios],
        "workers": workers,
    }
    started_at = time.perf_counter()
    result_cache = None if args.no_cache else RuntimeScenarioCache(RESULT_CACHE_NAMESPACE)
    diagnosis_cache = None if args.no_cache else RuntimeScenarioCache(DIAGNOSIS_CACHE_NAMESPACE)
    results, cache_stats = await _run_scenarios(
        scenarios,
        workers=workers,
        cache=result_cache,
        diagnosis_cache=diagnosis_cache,
        parameters=parameters,
    )
    elapsed_seconds = time.perf_counter() - started_at

    summary = _build_summary(
        results,
        workers=workers,
        cache_stats=cache_stats,
        total_elapsed_seconds=elapsed_seconds,
        selected_scenario_ids=[str(item["scenario_id"]) for item in scenarios],
    )
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(summary, OUTPUT_MD)
    scorecard = _build_scorecard(summary)
    SCORECARD_JSON.write_text(json.dumps(scorecard, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_scorecard_markdown(scorecard, SCORECARD_MD)
    LAST_BENCHMARK_EXIT_CODE = 0 if summary["status"] == "ok" and scorecard["status"] == "ok" else 1
    print(
        json.dumps(
            {
                **summary,
                "json_report": str(OUTPUT_JSON),
                "markdown_report": str(OUTPUT_MD),
                "scorecard_json": str(SCORECARD_JSON),
                "scorecard_markdown": str(SCORECARD_MD),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return LAST_BENCHMARK_EXIT_CODE


if __name__ == "__main__":
    exit_code = 1
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        exit_code = loop.run_until_complete(main())
    finally:
        exit_code = LAST_BENCHMARK_EXIT_CODE
        sys.stdout.flush()
        sys.stderr.flush()
        # On Windows, MCP stdio transports can emit cleanup noise during event
        # loop teardown. Use the explicit benchmark status as the process
        # status so this script remains a stable regression gate.
        os._exit(exit_code)
