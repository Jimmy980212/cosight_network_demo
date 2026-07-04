from __future__ import annotations

import json
import sys
from dataclasses import asdict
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

from app.agent_dispatcher.infrastructure.entity.AgentInstance import AgentInstance
from app.cosight.agent.actor.network_diagnosis import NetworkDiagnosisActor
from app.cosight.task.task_manager import TaskManager
from app.cosight.task.todolist import Plan


OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "network_actor_input_context_smoke.json"
OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "network_actor_input_context_smoke.md"


def _build_agent_instance() -> AgentInstance:
    return AgentInstance(
        instance_id="network_actor_input_context_smoke",
        instance_name=NetworkDiagnosisActor.AGENT_ID,
        template_name=NetworkDiagnosisActor.AGENT_ID,
        template_version="1.0",
        display_name_zh="NetSight-CoPilot NOC 智能体",
        display_name_en="NetSight-CoPilot NOC Agent",
        description_zh=NetworkDiagnosisActor.DESCRIPTION,
        description_en=NetworkDiagnosisActor.DESCRIPTION,
        service_name=NetworkDiagnosisActor.AGENT_ID,
        service_version="1.0",
        template=None,
    )


def _build_actor(plan_id: str) -> NetworkDiagnosisActor:
    TaskManager.set_plan(
        plan_id,
        Plan(
            title="NOC input context smoke",
            steps=["normalize incoming NOC incident"],
            work_space_path=str(REPO_ROOT / "network_demo" / "docs"),
        ),
    )
    return NetworkDiagnosisActor(
        agent_instance=_build_agent_instance(),
        plan_id=plan_id,
        work_space_path=str(REPO_ROOT / "network_demo" / "docs"),
    )


def _write_markdown(payload: dict[str, Any]) -> None:
    lines = [
        "# Network Actor Input Context Smoke",
        "",
        f"- status: `{payload['status']}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in payload.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    lines.extend(["", "## Context", ""])
    lines.append(f"```json\n{json.dumps(payload.get('context', {}), ensure_ascii=False, indent=2)}\n```")
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def main() -> int:
    plan_id = "network_actor_input_context_smoke"
    question = json.dumps(
        {
            "incident_id": "NOC-20260623-INPUT-001",
            "city": "南京",
            "district": "建邺区",
            "cell_id": "NJ-JY-010-5G-01",
            "site_id": "NJ-JY-010",
            "ne_id": "UPF-NJ-MEC-03",
            "service": "5G enterprise private network",
            "incident_time": "2026-06-17 21:00:00",
            "description": "政企切片 SLA 抖动，N6/GTP-U 时延升高，需要根因定位和受控闭环处置。",
        },
        ensure_ascii=False,
    )
    try:
        actor = _build_actor(plan_id)
        context = asdict(actor._build_context(question))
    finally:
        TaskManager.remove_plan(plan_id)

    metadata = context.get("input_metadata", {})
    checks = {
        "incident_id_preserved": context.get("incident_id") == "NOC-20260623-INPUT-001",
        "scenario_matched_from_cell": context.get("scenario_id") == "CASE-ENTERPRISE-SLA-010",
        "cell_id_preserved": context.get("cell_id") == "NJ-JY-010-5G-01",
        "ne_id_preserved": context.get("ne_id") == "UPF-NJ-MEC-03",
        "time_window_derived": context.get("start_time") == "2026-06-17 20:30:00"
        and context.get("end_time") == "2026-06-17 21:30:00",
        "input_metadata_recorded": metadata.get("schema") == "noc_event_input_v1",
        "json_input_mode_recorded": metadata.get("input_mode") == "json",
    }
    payload = {
        "status": "ok" if all(checks.values()) else "failed",
        "question": question,
        "context": context,
        "checks": checks,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
