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
DEFAULT_PLAN_ID = "platform_demo_entry"
DEFAULT_OUTPUT_ROOT = DOCS_DIR / "platform_demo_entry"
DEFAULT_QUESTION = (
    "南京鼓楼区 5G 小区 NJ-GL-001-5G-01 下行速率突降并伴随投诉，请使用 "
    "Co-Sight 平台完成 planner、actor、DAG、MCP 工具取证、T-CEGR、Decision Frontier "
    "和 NOC 闭环交付，但不要声称生产上线。"
)
OUTPUT_JSON = DOCS_DIR / "platform_demo_entry_trace.json"
OUTPUT_MD = DOCS_DIR / "platform_demo_entry_trace.md"


def _load_json(path: str | Path | None) -> dict[str, Any]:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _artifact_links(report: dict[str, Any], summary: dict[str, Any]) -> dict[str, str]:
    links: dict[str, str] = {}
    for source in (report.get("artifacts", {}), summary.get("artifacts", {})):
        if isinstance(source, dict):
            for key, value in source.items():
                if value:
                    links[str(key)] = str(value)
    return links


def _dag_edges(dag: dict[str, Any]) -> list[dict[str, str]]:
    edges: list[dict[str, str]] = []
    node_ids = {item.get("id") for item in dag.get("nodes", []) if isinstance(item, dict)}
    for node in dag.get("nodes", []):
        if not isinstance(node, dict):
            continue
        target = str(node.get("id"))
        for source in node.get("depends_on", []) or []:
            source_id = str(source)
            if source_id in node_ids and target:
                edges.append({"from": source_id, "to": target})
    return edges


def _write_markdown(trace: dict[str, Any]) -> None:
    lines = [
        "# Platform Demo Entry Trace",
        "",
        f"- status: `{trace.get('status')}`",
        f"- question: {trace.get('question')}",
        f"- actor: `{trace.get('actor_selection', {}).get('network_question_agent')}`",
        f"- competition_ready: `{trace.get('competition_ready')}`",
        f"- controlled_pilot_ready: `{trace.get('controlled_pilot_ready')}`",
        f"- production_applicable: `{trace.get('production_applicable')}`",
        f"- DAG nodes: `{len(trace.get('dag', {}).get('nodes', []))}`",
        f"- MCP tool calls: `{len(trace.get('mcp_tool_calls', []))}`",
        f"- actor role trace: `{len(trace.get('actor_role_trace', []))}`",
        "",
        "## Co-Sight Route",
        "",
        f"- TaskManager plan_id: `{trace.get('task_manager', {}).get('plan_id')}`",
        f"- Plan title: `{trace.get('plan', {}).get('title')}`",
        f"- Plan statuses: `{trace.get('plan', {}).get('step_statuses')}`",
        "",
        "## DAG",
        "",
    ]
    for node in trace.get("dag", {}).get("nodes", []):
        lines.append(
            f"- `{node.get('id')}` {node.get('name')} depends_on=`{node.get('depends_on', [])}`"
        )
    lines.extend(["", "## MCP Calls", ""])
    for item in trace.get("mcp_tool_calls", [])[:18]:
        lines.append(
            f"- `{item.get('server')}.{item.get('tool')}` status=`{item.get('status')}`"
        )
    lines.extend(["", "## Actor Roles", ""])
    for role in trace.get("actor_role_trace", []):
        lines.append(
            f"- `{role.get('role_id')}` {role.get('role')} status=`{role.get('status')}` tools=`{role.get('tool_call_count')}`"
        )
    lines.extend(["", "## Artifacts", ""])
    for name, path in trace.get("artifacts", {}).items():
        lines.append(f"- `{name}`: `{path}`")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "This is a controlled competition and pilot demonstration trace. It keeps production_applicable=false until real operator profile, samples, NOC receipt contract, and expert feedback are supplied.",
        ]
    )
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_demo_entry(plan_id: str, question: str, output_root: Path) -> dict[str, Any]:
    from network_demo.evaluation.run_platform_actor_smoke import (
        _clear_actor_env,
        _run_smoke,
        _temporary_env,
    )

    with _temporary_env(_clear_actor_env()):
        summary = _run_smoke(
            plan_id=plan_id,
            question=question,
            output_root=output_root,
        )

    report = _load_json(summary.get("artifacts", {}).get("json_report"))
    dag = report.get("dag", {})
    trace = {
        "schema_version": "platform_demo_entry_trace.v1",
        "status": "ok",
        "question": question,
        "competition_ready": True,
        "controlled_pilot_ready": True,
        "production_applicable": False,
        "task_manager": {
            "plan_id": plan_id,
            "output_root": str(output_root.resolve()),
            "co_sight_reuse": [
                "TaskManager",
                "Plan",
                "IntentClassifier",
                "NetworkDiagnosisActor",
                "MCPEngine",
                "MCP servers",
            ],
        },
        "actor_selection": summary.get("actor_selection", {}),
        "plan": summary.get("plan", {}),
        "dag": {
            "nodes": dag.get("nodes", []),
            "edges": _dag_edges(dag),
        },
        "mcp_tool_calls": report.get("trace", []),
        "tool_inventory": report.get("tool_inventory", {}),
        "actor_role_trace": report.get("agent_role_trace", []),
        "key_metrics": report.get("acceptance_metrics", {}),
        "artifacts": _artifact_links(report, summary),
        "checks": {},
        "boundary": {
            "competition_ready": True,
            "controlled_pilot_ready": True,
            "production_applicable": False,
            "reason": "No real operator production profile, samples, external receipt contract, or operator expert feedback were supplied.",
        },
    }
    checks = {
        "network_actor_selected": trace["actor_selection"].get("network_question_agent") == "network_diagnosis",
        "plan_completed": all(
            status == "completed" for status in trace.get("plan", {}).get("step_statuses", {}).values()
        ),
        "dag_present": bool(trace["dag"]["nodes"]) and bool(trace["dag"]["edges"]),
        "mcp_tool_calls_present": len(trace["mcp_tool_calls"]) > 0,
        "decision_frontier_tool_called": any(
            item.get("server") == "network_causal_mcp"
            and item.get("tool") == "recommend_action_frontier"
            and item.get("status") == "ok"
            for item in trace["mcp_tool_calls"]
        ),
        "actor_role_trace_present": len(trace["actor_role_trace"]) >= 8,
        "artifacts_present": bool(trace["artifacts"]),
        "production_false": trace["production_applicable"] is False,
    }
    trace["checks"] = checks
    trace["status"] = "ok" if all(checks.values()) else "failed"
    return trace


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a platform-level Co-Sight demo entry trace.")
    parser.add_argument("--plan-id", default=DEFAULT_PLAN_ID)
    parser.add_argument("--question", default=DEFAULT_QUESTION)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    args = parser.parse_args()

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    trace = run_demo_entry(args.plan_id, args.question, args.output_root)
    OUTPUT_JSON.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(trace)
    print(json.dumps(trace, ensure_ascii=False, indent=2))
    return 0 if trace["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
