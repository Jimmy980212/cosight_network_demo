from __future__ import annotations

import asyncio
import json
import os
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

from network_demo.diagnosis import DiagnosisWorkflow, IncidentContext
from network_demo.diagnosis.scenario_loader import get_scenario, scenario_to_context_kwargs


OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "incident_evidence_graph_smoke.json"
OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "incident_evidence_graph_smoke.md"

REQUIRED_DOMAINS = {
    "context",
    "kpi",
    "alarm",
    "topology",
    "config",
    "ticket",
    "knowledge",
    "business_impact",
    "rca",
    "counter_evidence",
    "action_governance",
    "handoff",
    "verification_closeout",
    "receipt",
    "guardrail",
}


def _write_outputs(result: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = result.get("graph_summary", {})
    go_no_go = result.get("go_no_go", {})
    lines = [
        "# Incident Evidence Graph Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- scenario_id: `{result.get('scenario_id')}`",
        f"- graph_status: `{result.get('graph_status')}`",
        f"- failed_checks: `{', '.join(result.get('failed_checks', []))}`",
        f"- node_count: `{summary.get('node_count')}`",
        f"- edge_count: `{summary.get('edge_count')}`",
        f"- domain_count: `{summary.get('domain_count')}`",
        f"- counter_evidence_edge_count: `{summary.get('counter_evidence_edge_count')}`",
        f"- closed_loop_ready: `{go_no_go.get('closed_loop_chain_ready')}`",
        f"- rca_explainability_ready: `{go_no_go.get('rca_explainability_ready')}`",
        f"- receipt_reconciliation_ready: `{go_no_go.get('receipt_reconciliation_ready')}`",
        f"- operator_evidence_required_for_production: `{go_no_go.get('operator_evidence_required_for_production')}`",
        f"- domains: `{', '.join(result.get('domains', []))}`",
        f"- edge_types: `{', '.join(result.get('edge_types', []))}`",
    ]
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


async def run_smoke() -> dict[str, Any]:
    scenario = get_scenario("CASE-5G-SPEED-DROP-001")
    previous_receipt_mode = os.environ.get("NETWORK_DEMO_RECEIPT_MODE")
    os.environ["NETWORK_DEMO_RECEIPT_MODE"] = "replay_json"
    try:
        report = await DiagnosisWorkflow(IncidentContext(**scenario_to_context_kwargs(scenario))).run()
    finally:
        if previous_receipt_mode is None:
            os.environ.pop("NETWORK_DEMO_RECEIPT_MODE", None)
        else:
            os.environ["NETWORK_DEMO_RECEIPT_MODE"] = previous_receipt_mode

    graph = report.get("incident_evidence_graph", {})
    summary = graph.get("summary", {})
    go_no_go = graph.get("go_no_go", {})
    domains = set(graph.get("domains", []))
    edge_types = set(graph.get("edge_types", []))
    acceptance = report.get("acceptance_metrics", {})

    checks = {
        "graph_present": graph.get("schema_version") == "incident_evidence_graph.v1",
        "graph_ready": graph.get("status") == "ready",
        "node_count_sufficient": int(summary.get("node_count", 0) or 0) >= 20,
        "edge_count_sufficient": int(summary.get("edge_count", 0) or 0) >= 30,
        "domain_count_sufficient": int(summary.get("domain_count", 0) or 0) >= 10,
        "required_domains_present": REQUIRED_DOMAINS.issubset(domains),
        "support_edges_present": "supports" in edge_types,
        "challenge_edges_present": "challenges" in edge_types,
        "mitigation_edges_present": "mitigated_by" in edge_types,
        "verification_edges_present": "verified_by" in edge_types,
        "guardrail_edges_present": "governs" in edge_types,
        "closeout_edges_present": "closed_by" in edge_types and "gates_closeout" in edge_types,
        "receipt_edges_present": "reconciled_by" in edge_types and "updates" in edge_types,
        "closed_loop_ready": go_no_go.get("closed_loop_chain_ready") is True,
        "rca_explainability_ready": go_no_go.get("rca_explainability_ready") is True,
        "receipt_reconciliation_ready": go_no_go.get("receipt_reconciliation_ready") is True,
        "operator_evidence_boundary_declared": go_no_go.get("operator_evidence_required_for_production") is True,
        "acceptance_metrics_expose_graph": acceptance.get("has_incident_evidence_graph") is True,
    }
    failed_checks = [name for name, ok in checks.items() if not ok]
    result = {
        "status": "ok" if not failed_checks else "failed",
        "scenario_id": scenario["scenario_id"],
        "graph_status": graph.get("status"),
        "checks": checks,
        "failed_checks": failed_checks,
        "graph_summary": summary,
        "go_no_go": go_no_go,
        "domains": sorted(domains),
        "edge_types": sorted(edge_types),
        "json_report": str(OUTPUT_JSON),
        "markdown_report": str(OUTPUT_MD),
    }
    _write_outputs(result)
    return result


def main() -> int:
    result = asyncio.run(run_smoke())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
