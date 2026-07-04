from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.diagnosis.temporal_causal_evidence import (
        build_temporal_causal_graph as _build_temporal_causal_graph,
        compare_with_baseline_scoring as _compare_with_baseline_scoring,
        rank_root_causes_tcegr as _rank_root_causes_tcegr,
        recommend_next_probes as _recommend_next_probes,
        run_counterfactual_ablation as _run_counterfactual_ablation,
    )
    from network_demo.diagnosis.active_evidence_probe import (
        recommend_active_evidence_probes as _recommend_active_evidence_probes,
    )
    from network_demo.diagnosis.decision_frontier import (
        recommend_action_frontier as _recommend_action_frontier,
    )
    from network_demo.mcp_servers.common import compact_json
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from network_demo.diagnosis.temporal_causal_evidence import (
        build_temporal_causal_graph as _build_temporal_causal_graph,
        compare_with_baseline_scoring as _compare_with_baseline_scoring,
        rank_root_causes_tcegr as _rank_root_causes_tcegr,
        recommend_next_probes as _recommend_next_probes,
        run_counterfactual_ablation as _run_counterfactual_ablation,
    )
    from network_demo.diagnosis.active_evidence_probe import (
        recommend_active_evidence_probes as _recommend_active_evidence_probes,
    )
    from network_demo.diagnosis.decision_frontier import (
        recommend_action_frontier as _recommend_action_frontier,
    )
    from network_demo.mcp_servers.common import compact_json


mcp = FastMCP(
    "network_causal_mcp",
    instructions=(
        "T-CEGR temporal causal evidence graph tools for ranking root causes, "
        "counterfactual ablation, next-probe recommendation, baseline comparison, "
        "Active Evidence Probe/EIG tool selection, and Decision Frontier action ranking."
    ),
)


def _loads(payload: Any, fallback: Any) -> Any:
    if payload in (None, ""):
        return fallback
    if isinstance(payload, (dict, list)):
        return payload
    try:
        return json.loads(str(payload))
    except (json.JSONDecodeError, TypeError, ValueError):
        return fallback


def _disabled_domains(disabled_domains_json: Any = None) -> set[str]:
    value = _loads(disabled_domains_json, [])
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return {str(item) for item in value}
    return set()


@mcp.tool()
def build_temporal_causal_graph(
    evidence_json: Any,
    root_cause_candidates_json: Any,
    disabled_domains_json: Any = None,
) -> str:
    """Build a typed temporal causal evidence graph for RCA candidates."""
    evidence = _loads(evidence_json, {})
    candidates = _loads(root_cause_candidates_json, [])
    graph = _build_temporal_causal_graph(evidence, candidates, _disabled_domains(disabled_domains_json))
    return compact_json(
        {
            "schema_version": "tcegr.mcp.v1",
            "algorithm": "T-CEGR",
            "graph": graph,
        }
    )


@mcp.tool()
def rank_root_causes_tcegr(
    evidence_json: Any,
    root_cause_candidates_json: Any,
    baseline_root_cause_analysis_json: Any = None,
    disabled_domains_json: Any = None,
) -> str:
    """Rank root causes with T-CEGR and return explainable graph, scores, and go/no-go metadata."""
    evidence = _loads(evidence_json, {})
    candidates = _loads(root_cause_candidates_json, [])
    baseline = _loads(baseline_root_cause_analysis_json, {"ranked_root_causes": candidates})
    result = _rank_root_causes_tcegr(
        evidence,
        candidates,
        baseline_root_cause_analysis=baseline,
        disabled_domains=_disabled_domains(disabled_domains_json),
    )
    result["mcp_tool"] = "rank_root_causes_tcegr"
    return compact_json(result)


@mcp.tool()
def run_counterfactual_ablation(
    evidence_json: Any,
    root_cause_candidates_json: Any,
    domains_json: Any = None,
) -> str:
    """Remove evidence domains one at a time and report Top1/Top3 ranking stability."""
    evidence = _loads(evidence_json, {})
    candidates = _loads(root_cause_candidates_json, [])
    domains = _loads(domains_json, None)
    if isinstance(domains, str):
        domains = [domains]
    result = _run_counterfactual_ablation(evidence, candidates, domains=domains)
    return compact_json({"schema_version": "tcegr.mcp.v1", "algorithm": "T-CEGR", "counterfactual_ablation": result})


@mcp.tool()
def recommend_next_probes(tcegr_rankings_json: Any, max_items: int = 6) -> str:
    """Recommend next probes from T-CEGR evidence gaps and uncertainty."""
    rankings = _loads(tcegr_rankings_json, [])
    result = _recommend_next_probes(rankings, max_items=max_items)
    return compact_json({"schema_version": "tcegr.mcp.v1", "algorithm": "T-CEGR", "next_probes": result})


@mcp.tool()
def recommend_active_evidence_probes(
    evidence_json: Any,
    tcegr_rankings_json: Any,
    business_impact_json: Any = None,
    max_items: int = 6,
) -> str:
    """Rank next evidence MCP calls by Active Evidence Probe / Expected Information Gain."""
    evidence = _loads(evidence_json, {})
    rankings = _loads(tcegr_rankings_json, [])
    business_impact = _loads(business_impact_json, None)
    result = _recommend_active_evidence_probes(
        evidence=evidence,
        tcegr_rankings=rankings,
        business_impact=business_impact,
        max_items=max_items,
    )
    result["mcp_tool"] = "recommend_active_evidence_probes"
    return compact_json(result)


@mcp.tool()
def compare_with_baseline_scoring(
    baseline_root_cause_analysis_json: Any,
    tcegr_rankings_json: Any,
) -> str:
    """Compare baseline scoring order with T-CEGR ranking order."""
    baseline = _loads(baseline_root_cause_analysis_json, {})
    rankings = _loads(tcegr_rankings_json, [])
    result = _compare_with_baseline_scoring(baseline, rankings)
    return compact_json({"schema_version": "tcegr.mcp.v1", "algorithm": "T-CEGR", "baseline_comparison": result})


@mcp.tool()
def recommend_action_frontier(
    root_cause_analysis_json: Any,
    closed_loop_actions_json: Any,
    business_impact_json: Any = None,
    action_governance_json: Any = None,
    tcegr_analysis_json: Any = None,
) -> str:
    """Rank governed actions with T-CEGR+Decision Frontier Pareto objectives."""
    root_cause_analysis = _loads(root_cause_analysis_json, {})
    closed_loop_actions = _loads(closed_loop_actions_json, [])
    business_impact = _loads(business_impact_json, {})
    action_governance = _loads(action_governance_json, {})
    tcegr_analysis = _loads(tcegr_analysis_json, {})
    result = _recommend_action_frontier(
        root_cause_analysis=root_cause_analysis,
        closed_loop_actions=closed_loop_actions,
        business_impact=business_impact,
        action_governance=action_governance,
        tcegr_analysis=tcegr_analysis,
    )
    result["mcp_tool"] = "recommend_action_frontier"
    return compact_json(result)


if __name__ == "__main__":
    mcp.run(transport="stdio")
