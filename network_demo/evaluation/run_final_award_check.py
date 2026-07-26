from __future__ import annotations

import json
import os
import subprocess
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

from network_demo.evaluation.run_dataset_realism_audit import run_audit as run_dataset_audit
from network_demo.evaluation.run_presentation_artifacts_smoke import run_smoke as run_presentation_smoke
from network_demo.evaluation.run_production_readiness_gate import run_gate as run_production_gate
from network_demo.runtime_paths import runtime_docs_dir, runtime_or_repo_docs_path, runtime_workflows_dir


DOCS_DIR = runtime_docs_dir()
WORKFLOW_JSON = runtime_workflows_dir() / "network_diagnosis_workflow.json"
COCKPIT_DIR = DOCS_DIR / "competition_cockpit"

OUTPUT_JSON = DOCS_DIR / "final_award_check.json"
OUTPUT_MD = DOCS_DIR / "final_award_check.md"

SCORECARD_JSON = runtime_or_repo_docs_path("scorecard.json")
BENCHMARK_JSON = runtime_or_repo_docs_path("tcegr_algorithm_benchmark.json")
DATASET_AUDIT_JSON = runtime_or_repo_docs_path("dataset_realism_audit.json")
PRODUCTION_GATE_JSON = runtime_or_repo_docs_path("production_readiness_gate.json")
PLATFORM_TRACE_JSON = runtime_or_repo_docs_path("platform_demo_entry_trace.json")

REQUIRED_BLOCKERS = {
    "real_operator_profile",
    "operator_sample_mapping",
    "noc_receipt_contract_check",
    "noc_expert_feedback_production",
}

REQUIRED_DOCS = {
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


def _check(name: str, ok: bool, evidence: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "name": name,
        "ok": bool(ok),
        "evidence": evidence,
        "details": details or {},
    }


def _failed_gate_items(gate: dict[str, Any]) -> set[str]:
    return {
        str(item.get("name"))
        for item in gate.get("checks", [])
        if isinstance(item, dict) and item.get("ok") is not True
    }


def _run_cockpit_smoke(timeout_seconds: int = 120) -> dict[str, Any]:
    npm = "npm.cmd" if os.name == "nt" else "npm"
    command = [npm, "--prefix", str(COCKPIT_DIR), "test"]
    try:
        completed = subprocess.run(
            command,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "timeout",
            "command": " ".join(command),
            "timeout_seconds": timeout_seconds,
            "stdout_tail": (exc.stdout or "")[-2000:],
            "stderr_tail": (exc.stderr or "")[-2000:],
        }
    except Exception as exc:
        return {
            "status": "failed",
            "command": " ".join(command),
            "error": str(exc),
        }
    return {
        "status": "ok" if completed.returncode == 0 else "failed",
        "command": " ".join(command),
        "returncode": completed.returncode,
        "stdout_tail": completed.stdout[-3000:],
        "stderr_tail": completed.stderr[-3000:],
    }


def _workflow_check(workflow: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    dag = workflow.get("dag", {})
    nodes = dag.get("nodes", []) if isinstance(dag, dict) else []
    node_ids = {str(item.get("id")) for item in nodes if isinstance(item, dict)}
    required_nodes = {
        "identify",
        "kpi",
        "alarm",
        "topology",
        "config",
        "ticket",
        "knowledge",
        "tcegr",
        "active_probe",
        "decision_frontier",
        "handoff",
        "receipt",
        "report",
    }
    mcp_tools = [
        tool
        for item in nodes
        if isinstance(item, dict)
        for tool in item.get("mcp_tools", [])
    ]
    blockers = set(
        workflow.get("production_gate", {}).get(
            "required_blockers_until_real_operator_evidence",
            [],
        )
    )
    parallel_groups = dag.get("parallel_groups", []) if isinstance(dag, dict) else []
    active_probe = next((item for item in nodes if isinstance(item, dict) and item.get("id") == "active_probe"), {})
    details = {
        "schema_version": workflow.get("schema_version"),
        "production_applicable": workflow.get("production_applicable"),
        "node_count": len(nodes),
        "required_nodes_present": sorted(required_nodes.intersection(node_ids)),
        "missing_required_nodes": sorted(required_nodes - node_ids),
        "mcp_tool_count": len(mcp_tools),
        "parallel_group_count": len(parallel_groups),
        "active_probe_loop_back_to": active_probe.get("loop_back_to", []),
        "blockers": sorted(blockers),
    }
    ok = (
        workflow.get("schema_version") == "netsight.workflow.v1"
        and workflow.get("production_applicable") is False
        and required_nodes.issubset(node_ids)
        and len(mcp_tools) >= 20
        and bool(parallel_groups)
        and bool(active_probe.get("loop_back_to"))
        and REQUIRED_BLOCKERS.issubset(blockers)
    )
    return ok, details


def _benchmark_check(benchmark: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    details = {
        "status": benchmark.get("status"),
        "scenario_count": benchmark.get("scenario_count"),
        "top1_accuracy": benchmark.get("top1_accuracy"),
        "top3_accuracy": benchmark.get("top3_accuracy"),
        "counter_evidence_coverage_rate": benchmark.get("counter_evidence_coverage_rate"),
        "ablation_top1_stability_rate": benchmark.get("ablation_top1_stability_rate"),
        "missing_evidence_top1_stability_rate": benchmark.get("missing_evidence_top1_stability_rate"),
        "noise_top1_stability_rate": benchmark.get("noise_top1_stability_rate"),
        "active_probe_ready_rate": benchmark.get("active_probe_ready_rate"),
        "mean_eig_information_gain": benchmark.get("mean_eig_information_gain"),
        "decision_frontier_ready_rate": benchmark.get("decision_frontier_ready_rate"),
        "baseline_misdispatch_risk_avg": benchmark.get("baseline_misdispatch_risk_avg"),
        "tcegr_misdispatch_risk_avg": benchmark.get("tcegr_misdispatch_risk_avg"),
        "frontier_misdispatch_risk_avg": benchmark.get("frontier_misdispatch_risk_avg"),
        "frontier_approval_hit_rate": benchmark.get("frontier_approval_hit_rate"),
        "production_applicable": benchmark.get("production_applicable"),
    }
    ok = (
        benchmark.get("status") == "ok"
        and int(benchmark.get("scenario_count") or 0) >= 10
        and float(benchmark.get("top1_accuracy") or 0.0) >= 0.9
        and float(benchmark.get("top3_accuracy") or 0.0) >= 1.0
        and float(benchmark.get("counter_evidence_coverage_rate") or 0.0) >= 1.0
        and float(benchmark.get("ablation_top1_stability_rate") or 0.0) >= 1.0
        and float(benchmark.get("missing_evidence_top1_stability_rate") or 0.0) >= 1.0
        and float(benchmark.get("noise_top1_stability_rate") or 0.0) >= 1.0
        and float(benchmark.get("active_probe_ready_rate") or 0.0) >= 1.0
        and float(benchmark.get("decision_frontier_ready_rate") or 0.0) >= 1.0
        and float(benchmark.get("frontier_approval_hit_rate") or 0.0) >= 1.0
        and benchmark.get("production_applicable") is False
    )
    return ok, details


def _scorecard_check(scorecard: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    execution = scorecard.get("execution_efficiency", {})
    business = scorecard.get("business_value", {})
    algorithm = scorecard.get("algorithm_innovation", {})
    details = {
        "status": scorecard.get("status"),
        "scenario_count": scorecard.get("scenario_count"),
        "mcp_servers": execution.get("mcp_servers"),
        "available_tool_count": execution.get("available_tool_count"),
        "top1_accuracy": scorecard.get("accuracy", {}).get("top1_accuracy"),
        "top3_accuracy": scorecard.get("accuracy", {}).get("top3_accuracy"),
        "affected_users_total": business.get("affected_users_total"),
        "mttr_saved_minutes_total": business.get("mttr_saved_minutes_total"),
        "p1_scenario_count": business.get("p1_scenario_count"),
        "algorithm": algorithm.get("algorithm"),
        "production_applicable_false_count": algorithm.get("production_applicable_false_count"),
    }
    ok = (
        scorecard.get("status") == "ok"
        and int(scorecard.get("scenario_count") or 0) >= 10
        and int(execution.get("mcp_servers") or 0) >= 9
        and int(execution.get("available_tool_count") or 0) >= 47
        and float(scorecard.get("accuracy", {}).get("top1_accuracy") or 0.0) >= 0.9
        and float(scorecard.get("accuracy", {}).get("top3_accuracy") or 0.0) >= 1.0
        and int(business.get("affected_users_total") or 0) > 0
        and int(business.get("mttr_saved_minutes_total") or 0) > 0
        and algorithm.get("algorithm") == "T-CEGR"
        and int(algorithm.get("production_applicable_false_count") or 0) >= 10
    )
    return ok, details


def _docs_check() -> tuple[bool, dict[str, Any]]:
    existence = {name: path.is_file() for name, path in REQUIRED_DOCS.items()}
    combined = "\n".join(_read_text(path) for path in REQUIRED_DOCS.values())
    required_terms = {
        "final_award_readiness_matrix": ("final_award_readiness_matrix",),
        "network_diagnosis_workflow_json": ("network_diagnosis_workflow.json",),
        "incident_evidence_graph": ("Incident Evidence Graph", "事件证据图"),
        "production_applicable_false": ("production_applicable=false",),
        "real_operator_profile": ("real_operator_profile",),
        "operator_sample_mapping": ("operator_sample_mapping",),
        "noc_receipt_contract_check": ("noc_receipt_contract_check",),
        "noc_expert_feedback_production": ("noc_expert_feedback_production",),
        "tcegr": ("T-CEGR",),
        "expected_information_gain": ("Expected Information Gain", "期望信息增益"),
        "decision_frontier": ("Decision Frontier", "决策前沿"),
        "cosight_development_base_proof": ("cosight_development_base_proof",),
        "final_submission_package": ("final_submission_package",),
    }
    details = {
        "docs_exist": existence,
        "required_terms_present": {
            term: any(option in combined for option in options)
            for term, options in sorted(required_terms.items())
        },
    }
    ok = all(existence.values()) and all(details["required_terms_present"].values())
    return ok, details


def _platform_trace_check(platform_trace: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    dag_nodes = platform_trace.get("dag", {}).get("nodes", [])
    mcp_tool_calls = platform_trace.get("mcp_tool_calls", [])
    actor_role_trace = platform_trace.get("actor_role_trace", [])
    dag_node_count = platform_trace.get("dag_node_count")
    if dag_node_count is None:
        dag_node_count = len(dag_nodes) if isinstance(dag_nodes, list) else 0
    mcp_tool_call_count = platform_trace.get("mcp_tool_call_count")
    if mcp_tool_call_count is None:
        mcp_tool_call_count = len(mcp_tool_calls) if isinstance(mcp_tool_calls, list) else 0
    actor_role_trace_count = platform_trace.get("actor_role_trace_count")
    if actor_role_trace_count is None:
        actor_role_trace_count = len(actor_role_trace) if isinstance(actor_role_trace, list) else 0
    details = {
        "status": platform_trace.get("status"),
        "dag_node_count": dag_node_count,
        "mcp_tool_call_count": mcp_tool_call_count,
        "actor_role_trace_count": actor_role_trace_count,
        "production_applicable": platform_trace.get("production_applicable"),
        "network_actor": platform_trace.get("actor_selection", {}).get("network_question_agent"),
    }
    ok = (
        platform_trace.get("status") == "ok"
        and int(dag_node_count or 0) >= 16
        and int(mcp_tool_call_count or 0) >= 33
        and int(actor_role_trace_count or 0) >= 8
        and platform_trace.get("production_applicable") is False
        and platform_trace.get("actor_selection", {}).get("network_question_agent") == "network_diagnosis"
    )
    return ok, details


def _write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# Final Award Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{len(report.get('failed_checks', []))}`",
        f"- competition_ready: `{report.get('competition_ready')}`",
        f"- controlled_pilot_ready: `{report.get('controlled_pilot_ready')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- scenario_count: `{report.get('scenario_count')}`",
        f"- mcp_servers/tools: `{report.get('mcp_servers')}` / `{report.get('available_tool_count')}`",
        f"- affected_users_total: `{report.get('affected_users_total')}`",
        f"- mttr_saved_minutes_total: `{report.get('mttr_saved_minutes_total')}`",
        "",
        "## Checks",
        "",
        "| Check | OK | Evidence |",
        "| --- | --- | --- |",
    ]
    for item in report.get("checks", []):
        lines.append(f"| `{item.get('name')}` | `{item.get('ok')}` | `{item.get('evidence')}` |")
    if report.get("failed_checks"):
        lines.extend(["", "## Failed Checks", ""])
        for name in report["failed_checks"]:
            lines.append(f"- `{name}`")
    lines.extend(["", "## Production Blockers", ""])
    for blocker in report.get("production_blockers", []):
        lines.append(f"- `{blocker}`")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "最终获奖检查用于验证全国赛交付包，同时继续保持 `production_applicable=false`。在真实运营商 profile 配置、已脱敏运营商样例、外部 NOC 回执证据和运营商专家反馈补齐前，仓库只能声明竞赛就绪和受控试点就绪，不能声明生产上线。",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_final_award_check(
    output_json: Path | None = OUTPUT_JSON,
    output_md: Path | None = OUTPUT_MD,
    *,
    run_cockpit: bool = True,
    cockpit_timeout_seconds: int = 120,
) -> dict[str, Any]:
    presentation = run_presentation_smoke(
        output_json=DOCS_DIR / "presentation_artifacts_smoke.json",
        output_md=DOCS_DIR / "presentation_artifacts_smoke.md",
    )
    dataset_audit = run_dataset_audit()
    gate = run_production_gate(
        output_json=DOCS_DIR / "production_readiness_gate.json",
        output_md=DOCS_DIR / "production_readiness_gate.md",
    )
    cockpit = _run_cockpit_smoke(cockpit_timeout_seconds) if run_cockpit else {
        "status": "skipped",
        "command": "npm --prefix network_demo\\docs\\competition_cockpit test",
    }

    scorecard = _load_json(SCORECARD_JSON)
    benchmark = _load_json(BENCHMARK_JSON)
    workflow = _load_json(WORKFLOW_JSON)
    platform_trace = _load_json(PLATFORM_TRACE_JSON)

    workflow_ok, workflow_details = _workflow_check(workflow)
    benchmark_ok, benchmark_details = _benchmark_check(benchmark)
    scorecard_ok, scorecard_details = _scorecard_check(scorecard)
    docs_ok, docs_details = _docs_check()
    platform_ok, platform_details = _platform_trace_check(platform_trace)
    failed_gate_items = _failed_gate_items(gate)

    checks = [
        _check(
            "presentation_artifacts_smoke",
            presentation.get("status") == "ok",
            "network_demo/docs/presentation_artifacts_smoke.json",
            {
                "status": presentation.get("status"),
                "failed_checks": presentation.get("failed_checks", []),
            },
        ),
        _check(
            "cockpit_playwright_smoke",
            cockpit.get("status") == "ok" if run_cockpit else cockpit.get("status") == "skipped",
            "npm --prefix network_demo\\docs\\competition_cockpit test",
            cockpit,
        ),
        _check(
            "dataset_realism_audit",
            dataset_audit.get("status") == "ok"
            and dataset_audit.get("production_applicable") is False
            and int(dataset_audit.get("scenario_count") or 0) >= 10
            and float(dataset_audit.get("average_field_coverage_rate") or 0.0) >= 1.0,
            str(DATASET_AUDIT_JSON),
            {
                "status": dataset_audit.get("status"),
                "scenario_count": dataset_audit.get("scenario_count"),
                "average_field_coverage_rate": dataset_audit.get("average_field_coverage_rate"),
                "boundary_conditions": dataset_audit.get("boundary_conditions", []),
                "production_applicable": dataset_audit.get("production_applicable"),
            },
        ),
        _check(
            "production_readiness_gate_boundary",
            gate.get("status") == "warning"
            and gate.get("competition_ready") is True
            and gate.get("controlled_pilot_ready") is True
            and gate.get("production_applicable") is False
            and REQUIRED_BLOCKERS.issubset(failed_gate_items),
            str(PRODUCTION_GATE_JSON),
            {
                "status": gate.get("status"),
                "summary": gate.get("summary", {}),
                "failed_gate_items": sorted(failed_gate_items),
                "production_applicable": gate.get("production_applicable"),
            },
        ),
        _check("benchmark_json_consistency", benchmark_ok, str(BENCHMARK_JSON), benchmark_details),
        _check("workflow_config_structure", workflow_ok, str(WORKFLOW_JSON), workflow_details),
        _check("product_and_submission_docs", docs_ok, "network_demo/docs", docs_details),
        _check("scorecard_consistency", scorecard_ok, str(SCORECARD_JSON), scorecard_details),
        _check("platform_demo_trace", platform_ok, str(PLATFORM_TRACE_JSON), platform_details),
        _check(
            "blocker_boundary_check",
            gate.get("production_applicable") is False
            and workflow.get("production_applicable") is False
            and benchmark.get("production_applicable") is False
            and REQUIRED_BLOCKERS.issubset(failed_gate_items),
            "production gate + workflow + benchmark",
            {
                "gate_production_applicable": gate.get("production_applicable"),
                "workflow_production_applicable": workflow.get("production_applicable"),
                "benchmark_production_applicable": benchmark.get("production_applicable"),
                "required_blockers": sorted(REQUIRED_BLOCKERS),
                "failed_gate_items": sorted(failed_gate_items),
            },
        ),
    ]

    failed_checks = [item["name"] for item in checks if not item["ok"]]
    execution = scorecard.get("execution_efficiency", {})
    business = scorecard.get("business_value", {})
    report = {
        "schema_version": "final_award_check.v1",
        "status": "ok" if not failed_checks else "failed",
        "failed_checks": failed_checks,
        "checks": checks,
        "competition_ready": gate.get("competition_ready") is True and not failed_checks,
        "controlled_pilot_ready": gate.get("controlled_pilot_ready") is True and not failed_checks,
        "production_applicable": False,
        "scenario_count": scorecard.get("scenario_count"),
        "mcp_servers": execution.get("mcp_servers"),
        "available_tool_count": execution.get("available_tool_count"),
        "top1_accuracy": scorecard.get("accuracy", {}).get("top1_accuracy"),
        "top3_accuracy": scorecard.get("accuracy", {}).get("top3_accuracy"),
        "affected_users_total": business.get("affected_users_total"),
        "mttr_saved_minutes_total": business.get("mttr_saved_minutes_total"),
        "production_blockers": sorted(REQUIRED_BLOCKERS),
        "cockpit_status": cockpit.get("status"),
        "presentation_status": presentation.get("status"),
        "dataset_realism_status": dataset_audit.get("status"),
        "production_gate_status": gate.get("status"),
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Run final award readiness checks.")
    parser.add_argument("--output-json", type=Path, default=OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=OUTPUT_MD)
    parser.add_argument("--skip-cockpit", action="store_true", help="Skip nested cockpit Playwright smoke.")
    parser.add_argument("--cockpit-timeout-seconds", type=int, default=120)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_final_award_check(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        run_cockpit=not args.skip_cockpit,
        cockpit_timeout_seconds=args.cockpit_timeout_seconds,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
