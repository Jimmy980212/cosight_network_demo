from __future__ import annotations

import argparse
import asyncio
import copy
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
from network_demo.diagnosis.active_evidence_probe import recommend_active_evidence_probes
from network_demo.diagnosis.decision_frontier import recommend_action_frontier
from network_demo.diagnosis.scenario_loader import get_scenario, load_scenario_catalog, scenario_to_context_kwargs
from network_demo.diagnosis.temporal_causal_evidence import rank_root_causes_tcegr
from network_demo.evaluation.runtime_cache import RuntimeCacheStats, RuntimeScenarioCache, scenario_cache_key
from network_demo.runtime_paths import runtime_data_dir, runtime_docs_dir, runtime_input_root


DOCS_DIR = runtime_docs_dir()
OUTPUT_JSON = DOCS_DIR / "tcegr_algorithm_benchmark.json"
OUTPUT_MD = DOCS_DIR / "tcegr_algorithm_benchmark.md"
LAST_TCEGR_BENCHMARK_EXIT_CODE = 1
DEFAULT_WORKERS = 3
RESULT_CACHE_NAMESPACE = "tcegr_algorithm_benchmark"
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
    logger = logging.getLogger("co-sight")
    logger.setLevel(logging.WARNING)
    for handler in logger.handlers:
        handler.setLevel(logging.WARNING)


def _keyword_hit(primary_root_cause: str, keywords: list[str]) -> bool:
    return all(keyword in primary_root_cause for keyword in keywords)


def _topn_keyword_hit(root_causes: list[dict[str, Any]], keywords: list[str], n: int) -> bool:
    return any(_keyword_hit(item.get("root_cause", ""), keywords) for item in root_causes[:n])


def _ratio(count: int | float, total: int | float) -> float:
    if not total:
        return 0.0
    return round(float(count) / float(total), 4)


def _avg(values: list[int | float | None]) -> float:
    numeric = [float(item) for item in values if item is not None]
    if not numeric:
        return 0.0
    return round(sum(numeric) / len(numeric), 4)


def _rank_key(item: dict[str, Any] | None) -> str:
    item = item or {}
    return str(item.get("root_cause_category") or item.get("root_cause") or "")


def _action_risk_order(action: dict[str, Any]) -> float:
    risk_level = str(action.get("risk_level") or "").lower()
    action_type = str(action.get("action_type") or "").lower()
    risk_by_level = {
        "none": 0.0,
        "info": 0.05,
        "low": 0.15,
        "minor": 0.22,
        "medium": 0.45,
        "moderate": 0.45,
        "major": 0.7,
        "high": 0.78,
        "critical": 0.92,
    }
    risk_by_type = {
        "observe": 0.08,
        "recommend": 0.18,
        "approval_required": 0.48,
        "manual_only": 0.82,
        "rollback": 0.76,
        "reroute": 0.78,
        "config_change": 0.74,
        "field_dispatch": 0.62,
    }
    return max(risk_by_level.get(risk_level, 0.45), risk_by_type.get(action_type, 0.35))


def _select_baseline_action(actions: list[dict[str, Any]]) -> dict[str, Any]:
    return actions[0] if actions else {}


def _select_tcegr_action(actions: list[dict[str, Any]]) -> dict[str, Any]:
    if not actions:
        return {}
    return sorted(
        actions,
        key=lambda action: (
            bool(action.get("blocked_by_policy")),
            str(action.get("action_type") or "").lower() == "manual_only",
            _action_risk_order(action),
            int(action.get("step") or action.get("action_index") or 99),
        ),
    )[0]


def _approval_hit(action: dict[str, Any], action_risk: float) -> float:
    if action_risk < 0.45:
        return 1.0
    return 1.0 if action.get("approval_required") or action.get("blocked_by_policy") else 0.0


def _root_analysis_for(candidate: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    ranked = fallback.get("ranked_root_causes") or []
    if candidate:
        ranked = [candidate] + [item for item in ranked if _rank_key(item) != _rank_key(candidate)]
    return {**fallback, "ranked_root_causes": ranked}


def _baseline_next_probes(report: dict[str, Any]) -> list[dict[str, Any]]:
    probes = (
        report.get("evidence", {})
        .get("knowledge_evidence", {})
        .get("next_probe", {})
        .get("recommended_probes", [])
    )
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(probes[:6], start=1):
        if isinstance(item, dict):
            rows.append(
                {
                    "priority": index,
                    "mcp_tool": item.get("tool"),
                    "probe": item.get("probe") or item.get("description") or item.get("name"),
                    "reason": item.get("reason") or "baseline knowledge/playbook next-probe recommendation",
                }
            )
        else:
            rows.append(
                {
                    "priority": index,
                    "mcp_tool": None,
                    "probe": str(item),
                    "reason": "baseline knowledge/playbook next-probe recommendation",
                }
            )
    return rows


def _evaluate_selected_action(
    policy_name: str,
    action: dict[str, Any],
    root_cause_analysis: dict[str, Any],
    business_impact: dict[str, Any],
    tcegr_analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not action:
        return {
            "policy": policy_name,
            "action_step": None,
            "false_dispatch_risk": None,
            "action_risk": None,
            "expected_mttr_saving_minutes": None,
            "approval_hit": None,
        }
    result = recommend_action_frontier(
        root_cause_analysis=root_cause_analysis,
        closed_loop_actions=[action],
        business_impact=business_impact,
        action_governance={"governed_actions": [action]},
        tcegr_analysis=tcegr_analysis or {},
    )
    ranked = result.get("ranked_actions", [])
    top = ranked[0] if ranked else {}
    objectives = top.get("objectives", {})
    action_risk = objectives.get("action_risk_score")
    return {
        "policy": policy_name,
        "action_step": top.get("step") or action.get("step"),
        "action_type": top.get("action_type") or action.get("action_type"),
        "owner": top.get("owner") or action.get("owner"),
        "false_dispatch_risk": objectives.get("false_dispatch_risk"),
        "action_risk": action_risk,
        "expected_mttr_saving_minutes": objectives.get("expected_mttr_saving_minutes"),
        "approval_hit": _approval_hit(top or action, float(action_risk or 0.0)),
        "multi_objective_score": top.get("multi_objective_score"),
        "human_approval_required": top.get("human_approval_required"),
    }


def _summarize_action_policies(report: dict[str, Any]) -> dict[str, Any]:
    actions = report.get("evidence", {}).get("action_governance", {}).get("governed_actions") or report.get(
        "closed_loop_actions", []
    )
    baseline_root = (report.get("baseline_root_cause_analysis", {}).get("ranked_root_causes") or [{}])[0]
    tcegr = report.get("tcegr_analysis", {})
    tcegr_root = (tcegr.get("root_cause_ranking") or [{}])[0]
    business_impact = report.get("evidence", {}).get("business_impact") or {}
    baseline_analysis = _root_analysis_for(baseline_root, report.get("baseline_root_cause_analysis", {}))
    tcegr_analysis = _root_analysis_for(tcegr_root, tcegr.get("root_cause_analysis", {}))

    baseline_policy = _evaluate_selected_action(
        "baseline_action_policy",
        _select_baseline_action(actions),
        baseline_analysis,
        business_impact,
    )
    tcegr_policy = _evaluate_selected_action(
        "tcegr_action_policy",
        _select_tcegr_action(actions),
        tcegr_analysis,
        business_impact,
        tcegr,
    )

    frontier = report.get("decision_frontier", {})
    frontier_top = (frontier.get("ranked_actions") or [{}])[0]
    frontier_objectives = frontier_top.get("objectives", {})
    frontier_action_risk = frontier_objectives.get("action_risk_score")
    frontier_policy = {
        "policy": "tcegr_decision_frontier_policy",
        "action_step": frontier_top.get("step"),
        "action_type": frontier_top.get("action_type"),
        "owner": frontier_top.get("owner"),
        "false_dispatch_risk": frontier_objectives.get("false_dispatch_risk"),
        "action_risk": frontier_action_risk,
        "expected_mttr_saving_minutes": frontier_objectives.get("expected_mttr_saving_minutes"),
        "approval_hit": _approval_hit(frontier_top, float(frontier_action_risk or 0.0)),
        "multi_objective_score": frontier_top.get("multi_objective_score"),
        "human_approval_required": frontier_top.get("human_approval_required"),
    }
    return {
        "baseline_action_policy": baseline_policy,
        "tcegr_action_policy": tcegr_policy,
        "tcegr_decision_frontier_policy": frontier_policy,
        "decision_frontier_ready": frontier.get("go_no_go", {}).get("frontier_ready", False),
        "decision_frontier_pareto_action_count": frontier.get("summary", {}).get("pareto_frontier_count", 0),
        "decision_frontier_production_applicable": frontier.get("production_applicable", False),
    }


def _make_missing_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
    modified = copy.deepcopy(evidence)
    for key in (
        "knowledge_evidence",
        "ticket_evidence",
        "tickets",
        "complaints",
        "incident_ticket_correlation",
    ):
        modified.pop(key, None)
    return modified


def _make_noisy_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
    modified = copy.deepcopy(evidence)
    modified["synthetic_noise_payload"] = {
        "noise_type": "irrelevant_low_confidence_observation",
        "message": "Injected by T-CEGR benchmark to test unrelated evidence robustness.",
        "severity": "minor",
        "expected_effect": "ranking_should_remain_stable",
    }
    knowledge = modified.setdefault("knowledge_evidence", {})
    similar_fault_cases = knowledge.setdefault("similar_fault_cases", {})
    cases = similar_fault_cases.setdefault("similar_cases", [])
    if isinstance(cases, list):
        cases.append(
            {
                "case_id": "NOISE-LOW-SIGNAL-001",
                "title": "Unrelated minor alarm observation",
                "root_cause_category": "false_alarm_low_impact",
                "root_cause": "Low-impact alarm noise unrelated to current incident",
                "similarity_score": 0.02,
            }
        )
    return modified


def _summarize_tcegr(scenario: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    tcegr = report.get("tcegr_analysis", {})
    baseline = report.get("baseline_root_cause_analysis", {})
    rankings = tcegr.get("root_cause_ranking", [])
    primary = rankings[0] if rankings else {}
    keywords = scenario.get("expected_root_cause_keywords", [])
    graph_summary = tcegr.get("graph", {}).get("summary", {})
    ablation = tcegr.get("counterfactual_ablation", {})
    baseline_comparison = tcegr.get("baseline_comparison", {})
    go_no_go = tcegr.get("go_no_go", {})
    candidates = baseline.get("ranked_root_causes", rankings)

    missing_result = rank_root_causes_tcegr(_make_missing_evidence(report.get("evidence", {})), candidates, baseline)
    noisy_result = rank_root_causes_tcegr(_make_noisy_evidence(report.get("evidence", {})), candidates, baseline)
    missing_rankings = missing_result.get("root_cause_ranking", [])
    noisy_rankings = noisy_result.get("root_cause_ranking", [])

    counter_evidence_total = len(rankings)
    counter_evidence_covered = sum(1 for item in rankings if item.get("counter_evidence"))
    top1_stable_missing = _rank_key(primary) == _rank_key(missing_rankings[0] if missing_rankings else None)
    top1_stable_noise = _rank_key(primary) == _rank_key(noisy_rankings[0] if noisy_rankings else None)
    action_policies = _summarize_action_policies(report)
    baseline_policy = action_policies["baseline_action_policy"]
    tcegr_policy = action_policies["tcegr_action_policy"]
    frontier_policy = action_policies["tcegr_decision_frontier_policy"]
    evidence = report.get("evidence", {})
    active_probe = evidence.get("active_evidence_probe") or evidence.get("active_evidence_probe_initial") or {}
    if not active_probe:
        active_probe = recommend_active_evidence_probes(
            evidence=evidence,
            tcegr_rankings=rankings,
            business_impact=evidence.get("business_impact") or {},
            max_items=6,
        )
    active_probe_summary = active_probe.get("summary", {})
    active_probe_go_no_go = active_probe.get("go_no_go", {})
    active_probes = active_probe.get("active_probes", [])[:6]

    return {
        "scenario_id": scenario["scenario_id"],
        "name": scenario.get("name", ""),
        "expected_root_cause": scenario.get("expected_root_cause", ""),
        "expected_keywords": keywords,
        "top1_root_cause": primary.get("root_cause"),
        "top1_category": primary.get("root_cause_category"),
        "top1_confidence": primary.get("confidence"),
        "top1_uncertainty": primary.get("uncertainty"),
        "top1_support_score": primary.get("support_score"),
        "top1_counter_score": primary.get("counter_score"),
        "top1_keyword_pass": _keyword_hit(primary.get("root_cause", ""), keywords),
        "top3_keyword_pass": _topn_keyword_hit(rankings, keywords, 3),
        "counter_evidence_coverage_rate": _ratio(counter_evidence_covered, counter_evidence_total),
        "ablation_top1_stability_rate": ablation.get("top1_stability_rate"),
        "ablation_avg_top3_overlap_rate": ablation.get("avg_top3_overlap_rate"),
        "ablation_domain_count": len(ablation.get("domain_results", [])),
        "missing_evidence_top1_stable": top1_stable_missing,
        "missing_evidence_top3_keyword_pass": _topn_keyword_hit(missing_rankings, keywords, 3),
        "noise_top1_stable": top1_stable_noise,
        "noise_top3_keyword_pass": _topn_keyword_hit(noisy_rankings, keywords, 3),
        "baseline_top1_changed": baseline_comparison.get("top1_changed", False),
        "baseline_top3_overlap_rate": baseline_comparison.get("top3_overlap_rate"),
        "graph_node_count": graph_summary.get("node_count", 0),
        "graph_edge_count": graph_summary.get("edge_count", 0),
        "support_edge_count": graph_summary.get("support_edge_count", 0),
        "counter_evidence_edge_count": graph_summary.get("counter_evidence_edge_count", 0),
        "evidence_gap_edge_count": graph_summary.get("evidence_gap_edge_count", 0),
        "top_evidence_paths": primary.get("top_evidence_paths", [])[:5],
        "domain_contribution": primary.get("domain_contribution", {}),
        "next_probes": tcegr.get("next_probes", [])[:6],
        "baseline_next_probes": _baseline_next_probes(report),
        "tcegr_next_probes": tcegr.get("next_probes", [])[:6],
        "eig_active_probes": active_probes,
        "active_probe_summary": {
            "algorithm": active_probe.get("algorithm_name", "Active Evidence Probe / Expected Information Gain"),
            "probe_count": active_probe_summary.get("probe_count", len(active_probes)),
            "top_probe_id": active_probe_summary.get("top_probe_id"),
            "top_mcp_tool": active_probe_summary.get("top_mcp_tool"),
            "top_information_gain": active_probe_summary.get("top_information_gain"),
            "top_expected_uncertainty_reduction": active_probe_summary.get(
                "top_expected_uncertainty_reduction"
            ),
            "avg_information_gain": active_probe_summary.get("avg_information_gain"),
            "avg_expected_uncertainty_reduction": active_probe_summary.get(
                "avg_expected_uncertainty_reduction"
            ),
            "ranking_entropy": active_probe_summary.get("ranking_entropy"),
            "production_applicable": active_probe_go_no_go.get("production_applicable", False),
            "algorithm_ready": active_probe_go_no_go.get("algorithm_ready", False),
            "expected_information_gain_ready": active_probe_go_no_go.get(
                "expected_information_gain_ready",
                False,
            ),
        },
        "action_policy_comparison": action_policies,
        "baseline_misdispatch_risk": baseline_policy.get("false_dispatch_risk"),
        "tcegr_misdispatch_risk": tcegr_policy.get("false_dispatch_risk"),
        "frontier_misdispatch_risk": frontier_policy.get("false_dispatch_risk"),
        "baseline_action_risk": baseline_policy.get("action_risk"),
        "tcegr_action_risk": tcegr_policy.get("action_risk"),
        "frontier_action_risk": frontier_policy.get("action_risk"),
        "baseline_expected_mttr_saving_minutes": baseline_policy.get("expected_mttr_saving_minutes"),
        "tcegr_expected_mttr_saving_minutes": tcegr_policy.get("expected_mttr_saving_minutes"),
        "frontier_expected_mttr_saving_minutes": frontier_policy.get("expected_mttr_saving_minutes"),
        "baseline_approval_hit": baseline_policy.get("approval_hit"),
        "tcegr_approval_hit": tcegr_policy.get("approval_hit"),
        "frontier_approval_hit": frontier_policy.get("approval_hit"),
        "decision_frontier_ready": action_policies.get("decision_frontier_ready"),
        "decision_frontier_pareto_action_count": action_policies.get("decision_frontier_pareto_action_count"),
        "decision_frontier_production_applicable": action_policies.get("decision_frontier_production_applicable"),
        "go_no_go": {
            "algorithm_ready": go_no_go.get("algorithm_ready", False),
            "causal_graph_ready": go_no_go.get("causal_graph_ready", False),
            "counterfactual_ablation_ready": go_no_go.get("counterfactual_ablation_ready", False),
            "explainability_ready": go_no_go.get("explainability_ready", False),
            "production_applicable": go_no_go.get("production_applicable", False),
        },
    }


async def _run_one(scenario: dict[str, Any]) -> dict[str, Any]:
    context = IncidentContext(**scenario_to_context_kwargs(scenario))
    report = await DiagnosisWorkflow(context).run()
    return _summarize_tcegr(scenario, report)


def _code_fingerprint_paths() -> list[Path]:
    return [
        Path(__file__),
        *_diagnosis_code_fingerprint_paths(),
    ]


def _diagnosis_code_fingerprint_paths() -> list[Path]:
    return [
        REPO_ROOT / "network_demo" / "adapters",
        REPO_ROOT / "network_demo" / "diagnosis",
        REPO_ROOT / "network_demo" / "mcp_servers",
        REPO_ROOT / "network_demo" / "runtime_paths.py",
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
    result = _summarize_tcegr(scenario, report)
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
                f"[run_tcegr_algorithm_benchmark] {index + 1}/{len(scenarios)} {scenario['scenario_id']}",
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
    workers: int = 1,
    cache_stats: RuntimeCacheStats | None = None,
    total_elapsed_seconds: float | None = None,
    selected_scenario_ids: list[str] | None = None,
    full_catalog_mode: bool = True,
) -> dict[str, Any]:
    scenario_count = len(results)
    top1_pass_count = sum(1 for item in results if item["top1_keyword_pass"])
    top3_pass_count = sum(1 for item in results if item["top3_keyword_pass"])
    missing_stable_count = sum(1 for item in results if item["missing_evidence_top1_stable"])
    noise_stable_count = sum(1 for item in results if item["noise_top1_stable"])
    frontier_ready_count = sum(1 for item in results if item.get("decision_frontier_ready") is True)
    active_probe_ready_count = sum(
        1
        for item in results
        if item.get("active_probe_summary", {}).get("algorithm_ready") is True
        and item.get("active_probe_summary", {}).get("expected_information_gain_ready") is True
        and item.get("active_probe_summary", {}).get("production_applicable") is False
    )
    go_no_go_pass_count = sum(
        1
        for item in results
        if item["go_no_go"]["algorithm_ready"]
        and item["go_no_go"]["causal_graph_ready"]
        and item["go_no_go"]["counterfactual_ablation_ready"]
        and item["go_no_go"]["explainability_ready"]
        and item["go_no_go"]["production_applicable"] is False
    )
    summary = {
        "schema_version": "tcegr_algorithm_benchmark.v1",
        "algorithm": "T-CEGR",
        "algorithm_name": "Temporal Causal Evidence Graph Reasoner",
        "decision_frontier_algorithm": "T-CEGR+Decision Frontier",
        "production_applicable": False,
        "workers": workers,
        "cache_hit_count": (cache_stats.cache_hit_count if cache_stats else 0),
        "cache_miss_count": (cache_stats.cache_miss_count if cache_stats else 0),
        "diagnosis_cache_hit_count": (cache_stats.diagnosis_cache_hit_count if cache_stats else 0),
        "diagnosis_cache_miss_count": (cache_stats.diagnosis_cache_miss_count if cache_stats else 0),
        "total_elapsed_seconds": round(float(total_elapsed_seconds or 0.0), 3),
        "selected_scenario_ids": selected_scenario_ids or [str(item["scenario_id"]) for item in results],
        "full_catalog_mode": full_catalog_mode,
        "scenario_count": scenario_count,
        "top1_pass_count": top1_pass_count,
        "top1_accuracy": _ratio(top1_pass_count, scenario_count),
        "top3_pass_count": top3_pass_count,
        "top3_accuracy": _ratio(top3_pass_count, scenario_count),
        "counter_evidence_coverage_rate": _avg([item["counter_evidence_coverage_rate"] for item in results]),
        "ablation_top1_stability_rate": _avg([item["ablation_top1_stability_rate"] for item in results]),
        "ablation_top3_overlap_rate": _avg([item["ablation_avg_top3_overlap_rate"] for item in results]),
        "missing_evidence_top1_stability_rate": _ratio(missing_stable_count, scenario_count),
        "noise_top1_stability_rate": _ratio(noise_stable_count, scenario_count),
        "baseline_top1_changed_count": sum(1 for item in results if item["baseline_top1_changed"]),
        "baseline_top3_overlap_rate": _avg([item["baseline_top3_overlap_rate"] for item in results]),
        "go_no_go_pass_count": go_no_go_pass_count,
        "avg_graph_node_count": _avg([item["graph_node_count"] for item in results]),
        "avg_graph_edge_count": _avg([item["graph_edge_count"] for item in results]),
        "avg_support_edge_count": _avg([item["support_edge_count"] for item in results]),
        "avg_counter_evidence_edge_count": _avg([item["counter_evidence_edge_count"] for item in results]),
        "avg_next_probe_count": _avg([len(item["next_probes"]) for item in results]),
        "active_probe_algorithm": "Active Evidence Probe / Expected Information Gain",
        "active_probe_ready_count": active_probe_ready_count,
        "active_probe_ready_rate": _ratio(active_probe_ready_count, scenario_count),
        "mean_eig_information_gain": _avg(
            [item.get("active_probe_summary", {}).get("avg_information_gain") for item in results]
        ),
        "mean_eig_expected_uncertainty_reduction": _avg(
            [
                item.get("active_probe_summary", {}).get("avg_expected_uncertainty_reduction")
                for item in results
            ]
        ),
        "mean_top_eig_information_gain": _avg(
            [item.get("active_probe_summary", {}).get("top_information_gain") for item in results]
        ),
        "mean_top_eig_expected_uncertainty_reduction": _avg(
            [
                item.get("active_probe_summary", {}).get("top_expected_uncertainty_reduction")
                for item in results
            ]
        ),
        "decision_frontier_ready_count": frontier_ready_count,
        "decision_frontier_ready_rate": _ratio(frontier_ready_count, scenario_count),
        "avg_decision_frontier_pareto_action_count": _avg(
            [item["decision_frontier_pareto_action_count"] for item in results]
        ),
        "action_policy_comparison_summary": {
            "baseline_action_policy": {
                "avg_misdispatch_risk": _avg([item["baseline_misdispatch_risk"] for item in results]),
                "avg_action_risk": _avg([item["baseline_action_risk"] for item in results]),
                "avg_expected_mttr_saving_minutes": _avg(
                    [item["baseline_expected_mttr_saving_minutes"] for item in results]
                ),
                "human_approval_hit_rate": _avg([item["baseline_approval_hit"] for item in results]),
            },
            "tcegr_action_policy": {
                "avg_misdispatch_risk": _avg([item["tcegr_misdispatch_risk"] for item in results]),
                "avg_action_risk": _avg([item["tcegr_action_risk"] for item in results]),
                "avg_expected_mttr_saving_minutes": _avg(
                    [item["tcegr_expected_mttr_saving_minutes"] for item in results]
                ),
                "human_approval_hit_rate": _avg([item["tcegr_approval_hit"] for item in results]),
            },
            "tcegr_decision_frontier_policy": {
                "avg_misdispatch_risk": _avg([item["frontier_misdispatch_risk"] for item in results]),
                "avg_action_risk": _avg([item["frontier_action_risk"] for item in results]),
                "avg_expected_mttr_saving_minutes": _avg(
                    [item["frontier_expected_mttr_saving_minutes"] for item in results]
                ),
                "human_approval_hit_rate": _avg([item["frontier_approval_hit"] for item in results]),
            },
        },
        "results": results,
    }
    summary["baseline_misdispatch_risk_avg"] = summary["action_policy_comparison_summary"][
        "baseline_action_policy"
    ]["avg_misdispatch_risk"]
    summary["tcegr_misdispatch_risk_avg"] = summary["action_policy_comparison_summary"][
        "tcegr_action_policy"
    ]["avg_misdispatch_risk"]
    summary["frontier_misdispatch_risk_avg"] = summary["action_policy_comparison_summary"][
        "tcegr_decision_frontier_policy"
    ]["avg_misdispatch_risk"]
    summary["baseline_action_risk_avg"] = summary["action_policy_comparison_summary"][
        "baseline_action_policy"
    ]["avg_action_risk"]
    summary["tcegr_action_risk_avg"] = summary["action_policy_comparison_summary"][
        "tcegr_action_policy"
    ]["avg_action_risk"]
    summary["frontier_action_risk_avg"] = summary["action_policy_comparison_summary"][
        "tcegr_decision_frontier_policy"
    ]["avg_action_risk"]
    summary["baseline_expected_mttr_saving_minutes_avg"] = summary["action_policy_comparison_summary"][
        "baseline_action_policy"
    ]["avg_expected_mttr_saving_minutes"]
    summary["tcegr_expected_mttr_saving_minutes_avg"] = summary["action_policy_comparison_summary"][
        "tcegr_action_policy"
    ]["avg_expected_mttr_saving_minutes"]
    summary["frontier_expected_mttr_saving_minutes_avg"] = summary["action_policy_comparison_summary"][
        "tcegr_decision_frontier_policy"
    ]["avg_expected_mttr_saving_minutes"]
    summary["baseline_approval_hit_rate"] = summary["action_policy_comparison_summary"][
        "baseline_action_policy"
    ]["human_approval_hit_rate"]
    summary["tcegr_approval_hit_rate"] = summary["action_policy_comparison_summary"][
        "tcegr_action_policy"
    ]["human_approval_hit_rate"]
    summary["frontier_approval_hit_rate"] = summary["action_policy_comparison_summary"][
        "tcegr_decision_frontier_policy"
    ]["human_approval_hit_rate"]
    required_scenario_count = 10 if full_catalog_mode else scenario_count
    summary["required_scenario_count"] = required_scenario_count
    summary["status"] = (
        "ok"
        if scenario_count >= required_scenario_count
        and summary["top1_accuracy"] >= 0.9
        and summary["top3_accuracy"] >= 1.0
        and summary["counter_evidence_coverage_rate"] >= 1.0
        and summary["ablation_top1_stability_rate"] >= 0.8
        and summary["ablation_top3_overlap_rate"] >= 0.8
        and summary["missing_evidence_top1_stability_rate"] >= 0.8
        and summary["noise_top1_stability_rate"] >= 0.9
        and go_no_go_pass_count == scenario_count
        and active_probe_ready_count == scenario_count
        and frontier_ready_count == scenario_count
        and summary["active_probe_ready_rate"] >= 1.0
        and summary["decision_frontier_ready_rate"] >= 1.0
        else "failed"
    )
    return summary


def _write_markdown(summary: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# T-CEGR Algorithm Benchmark",
        "",
        "T-CEGR (Temporal Causal Evidence Graph Reasoner) builds a typed temporal causal evidence graph from KPI, alarm, topology, config, ticket, knowledge, business-impact, governance, receipt, verification, and guardrail evidence.",
        "",
        "Formula: `score = 0.36*baseline + 0.34*domain_support + 0.09*temporal_alignment + 0.08*topology_prior + 0.06*business_impact - 0.06*counter_evidence - 0.04*evidence_gap - 0.025*action_risk`.",
        "",
        "T-CEGR+Decision Frontier adds a reproducible multi-objective action policy layer. It is not a prompt trick: the code ranks governed actions by Pareto/frontier objectives over root-cause confidence, SLA risk, action risk, reversibility, approval cost, evidence gaps, false-dispatch risk, and expected MTTR saving.",
        "",
        "Active Evidence Probe / Expected Information Gain ranks the next MCP evidence calls by current RCA uncertainty, evidence gaps, business risk, and MCP collection cost. It recommends evidence gathering only and keeps production_applicable=false.",
        "",
        f"- status: `{summary['status']}`",
        f"- production_applicable: `{summary['production_applicable']}`",
        f"- workers: `{summary['workers']}`",
        f"- cache hits/misses: `{summary['cache_hit_count']}` / `{summary['cache_miss_count']}`",
        f"- diagnosis cache hits/misses: `{summary['diagnosis_cache_hit_count']}` / `{summary['diagnosis_cache_miss_count']}`",
        f"- total_elapsed_seconds: `{summary['total_elapsed_seconds']}`",
        f"- scenario_count: `{summary['scenario_count']}`",
        f"- Top1 accuracy: `{summary['top1_accuracy']}` ({summary['top1_pass_count']}/{summary['scenario_count']})",
        f"- Top3 accuracy: `{summary['top3_accuracy']}` ({summary['top3_pass_count']}/{summary['scenario_count']})",
        f"- counter-evidence coverage: `{summary['counter_evidence_coverage_rate']}`",
        f"- ablation stability: top1 `{summary['ablation_top1_stability_rate']}`, top3_overlap `{summary['ablation_top3_overlap_rate']}`",
        f"- robustness: missing-evidence top1 `{summary['missing_evidence_top1_stability_rate']}`, noise top1 `{summary['noise_top1_stability_rate']}`",
        f"- baseline 与 T-CEGR 对比：top1_changed `{summary['baseline_top1_changed_count']}`, top3_overlap `{summary['baseline_top3_overlap_rate']}`",
        f"- avg graph: nodes `{summary['avg_graph_node_count']}`, edges `{summary['avg_graph_edge_count']}`, support_edges `{summary['avg_support_edge_count']}`, counter_edges `{summary['avg_counter_evidence_edge_count']}`",
        f"- Active Evidence Probe ready: `{summary['active_probe_ready_rate']}` ({summary['active_probe_ready_count']}/{summary['scenario_count']}), mean_eig_information_gain `{summary['mean_eig_information_gain']}`, mean_expected_uncertainty_reduction `{summary['mean_eig_expected_uncertainty_reduction']}`",
        f"- Decision Frontier ready: `{summary['decision_frontier_ready_rate']}` ({summary['decision_frontier_ready_count']}/{summary['scenario_count']}), avg_pareto_actions `{summary['avg_decision_frontier_pareto_action_count']}`",
        "",
        "## Action Policy Comparison",
        "",
        "| Policy | Avg misdispatch risk | Avg action risk | Avg expected MTTR saving | Human approval hit rate |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| baseline action policy | `{summary['baseline_misdispatch_risk_avg']}` | `{summary['baseline_action_risk_avg']}` | `{summary['baseline_expected_mttr_saving_minutes_avg']}` | `{summary['baseline_approval_hit_rate']}` |",
        f"| T-CEGR action policy | `{summary['tcegr_misdispatch_risk_avg']}` | `{summary['tcegr_action_risk_avg']}` | `{summary['tcegr_expected_mttr_saving_minutes_avg']}` | `{summary['tcegr_approval_hit_rate']}` |",
        f"| T-CEGR+Decision Frontier | `{summary['frontier_misdispatch_risk_avg']}` | `{summary['frontier_action_risk_avg']}` | `{summary['frontier_expected_mttr_saving_minutes_avg']}` | `{summary['frontier_approval_hit_rate']}` |",
        "",
        "## Scenario Results",
        "",
    ]
    for item in summary["results"]:
        top_paths = "; ".join(
            f"{path.get('domain')}:{path.get('contribution')}" for path in item.get("top_evidence_paths", [])[:3]
        )
        next_probes = "; ".join(probe.get("probe", "") for probe in item.get("next_probes", [])[:3])
        eig_probes = "; ".join(
            f"`{probe.get('mcp_tool')}` 增益={probe.get('information_gain')} 成本={probe.get('cost')}"
            for probe in item.get("eig_active_probes", [])[:3]
        )
        lines.extend(
            [
                f"### {item['scenario_id']} {item['name']}",
                "",
                f"- Top1: `{item['top1_root_cause']}`",
                f"- Expected: `{item['expected_root_cause']}`",
                f"- pass: top1 `{item['top1_keyword_pass']}`, top3 `{item['top3_keyword_pass']}`",
                f"- confidence/uncertainty: `{item['top1_confidence']}` / `{item['top1_uncertainty']}`",
                f"- support/counter: `{item['top1_support_score']}` / `{item['top1_counter_score']}`",
                f"- ablation: top1 `{item['ablation_top1_stability_rate']}`, top3_overlap `{item['ablation_avg_top3_overlap_rate']}`",
                f"- robustness: missing_top1 `{item['missing_evidence_top1_stable']}`, noise_top1 `{item['noise_top1_stable']}`",
                f"- baseline_top1_changed: `{item['baseline_top1_changed']}`, baseline_top3_overlap `{item['baseline_top3_overlap_rate']}`",
                f"- graph: nodes `{item['graph_node_count']}`, edges `{item['graph_edge_count']}`, support_edges `{item['support_edge_count']}`, counter_edges `{item['counter_evidence_edge_count']}`",
                f"- action policy risks: baseline `{item['baseline_misdispatch_risk']}` / T-CEGR `{item['tcegr_misdispatch_risk']}` / frontier `{item['frontier_misdispatch_risk']}`",
                f"- action risk: baseline `{item['baseline_action_risk']}` / T-CEGR `{item['tcegr_action_risk']}` / frontier `{item['frontier_action_risk']}`",
                f"- expected MTTR saving: baseline `{item['baseline_expected_mttr_saving_minutes']}` / T-CEGR `{item['tcegr_expected_mttr_saving_minutes']}` / frontier `{item['frontier_expected_mttr_saving_minutes']}` minutes",
                f"- approval hit: baseline `{item['baseline_approval_hit']}` / T-CEGR `{item['tcegr_approval_hit']}` / frontier `{item['frontier_approval_hit']}`; frontier_pareto_actions `{item['decision_frontier_pareto_action_count']}`",
                f"- top evidence paths: {top_paths or 'none'}",
                f"- 下一步取证项：{next_probes or 'none'}",
                f"- EIG 主动取证项：{eig_probes or 'none'}",
                "",
            ]
        )
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


async def main() -> int:
    global LAST_TCEGR_BENCHMARK_EXIT_CODE

    parser = argparse.ArgumentParser(description="Run T-CEGR algorithm benchmark across network_demo scenarios.")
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
        full_catalog_mode=not bool(args.scenario_id),
    )
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(summary, OUTPUT_MD)
    LAST_TCEGR_BENCHMARK_EXIT_CODE = 0 if summary["status"] == "ok" else 1
    console_summary_keys = (
        "schema_version",
        "algorithm",
        "algorithm_name",
        "decision_frontier_algorithm",
        "active_probe_algorithm",
        "status",
        "production_applicable",
        "workers",
        "cache_hit_count",
        "cache_miss_count",
        "diagnosis_cache_hit_count",
        "diagnosis_cache_miss_count",
        "total_elapsed_seconds",
        "scenario_count",
        "top1_accuracy",
        "top3_accuracy",
        "counter_evidence_coverage_rate",
        "ablation_top1_stability_rate",
        "ablation_top3_overlap_rate",
        "missing_evidence_top1_stability_rate",
        "noise_top1_stability_rate",
        "active_probe_ready_rate",
        "mean_eig_information_gain",
        "mean_eig_expected_uncertainty_reduction",
        "decision_frontier_ready_rate",
        "baseline_misdispatch_risk_avg",
        "tcegr_misdispatch_risk_avg",
        "frontier_misdispatch_risk_avg",
        "baseline_action_risk_avg",
        "tcegr_action_risk_avg",
        "frontier_action_risk_avg",
        "baseline_approval_hit_rate",
        "tcegr_approval_hit_rate",
        "frontier_approval_hit_rate",
    )
    console_summary = {key: summary.get(key) for key in console_summary_keys}
    console_summary["json_report"] = str(OUTPUT_JSON)
    console_summary["markdown_report"] = str(OUTPUT_MD)
    print(
        json.dumps(
            console_summary,
            ensure_ascii=False,
            indent=2,
        )
    )
    return LAST_TCEGR_BENCHMARK_EXIT_CODE


if __name__ == "__main__":
    exit_code = 1
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        exit_code = loop.run_until_complete(main())
    finally:
        exit_code = LAST_TCEGR_BENCHMARK_EXIT_CODE
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(exit_code)
