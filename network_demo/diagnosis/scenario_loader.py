from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
SCENARIO_CATALOG_PATH = REPO_ROOT / "network_demo" / "data" / "scenario_catalog.json"


def load_scenario_catalog() -> list[dict[str, Any]]:
    payload = json.loads(SCENARIO_CATALOG_PATH.read_text(encoding="utf-8"))
    return payload.get("scenarios", [])


def list_scenarios() -> list[dict[str, Any]]:
    return [
        {
            "scenario_id": item["scenario_id"],
            "name": item.get("name", ""),
            "status": item.get("status", ""),
            "affected_object": item.get("affected_object", ""),
            "expected_root_cause": item.get("expected_root_cause", ""),
        }
        for item in load_scenario_catalog()
    ]


def get_scenario(scenario_id: str) -> dict[str, Any]:
    for scenario in load_scenario_catalog():
        if scenario.get("scenario_id") == scenario_id:
            return scenario
    known = ", ".join(item["scenario_id"] for item in load_scenario_catalog())
    raise ValueError(f"Unknown scenario_id: {scenario_id}. Known scenarios: {known}")


def scenario_to_context_kwargs(scenario: dict[str, Any]) -> dict[str, Any]:
    return {
        "scenario_id": scenario["scenario_id"],
        "question": (
            f"{scenario.get('city', '')}{scenario.get('district', '')} "
            f"{scenario['affected_object']} {scenario.get('service', '5G')} 业务异常，"
            "请定位根因并给出处置建议。"
        ).strip(),
        "city": scenario.get("city", "南京"),
        "district": scenario.get("district", ""),
        "cell_id": scenario["affected_object"],
        "site_id": scenario["site_id"],
        "ne_id": scenario["ne_id"],
        "service": scenario.get("service", "5G eMBB"),
        "incident_time": scenario["incident_time"],
        "start_time": scenario["start_time"],
        "end_time": scenario["end_time"],
    }

