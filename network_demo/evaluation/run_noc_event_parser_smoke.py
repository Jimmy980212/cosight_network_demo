from __future__ import annotations

import json
import sys
from pathlib import Path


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

from network_demo.diagnosis.noc_event_parser import parse_noc_event_input, validate_noc_event_for_pilot
from network_demo.diagnosis.scenario_loader import load_scenario_catalog


OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_event_parser_smoke.json"
OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_event_parser_smoke.md"


def _run_case(name: str, question: str) -> dict[str, object]:
    parsed = parse_noc_event_input(question, load_scenario_catalog())
    pilot_readiness = validate_noc_event_for_pilot(parsed)
    return {
        "name": name,
        "question": question,
        "scenario_id": parsed.scenario.get("scenario_id"),
        "context_overrides": parsed.context_overrides,
        "metadata": parsed.metadata,
        "pilot_readiness": pilot_readiness,
    }


def _write_markdown(payload: dict[str, object]) -> None:
    lines = [
        "# NOC Event Parser Smoke",
        "",
        f"- status: `{payload['status']}`",
        "",
        "## Checks",
        "",
    ]
    checks = payload.get("checks", {})
    if isinstance(checks, dict):
        for name, ok in checks.items():
            lines.append(f"- {name}: `{ok}`")
    lines.extend(["", "## Cases", ""])
    for case in payload.get("cases", []):
        if not isinstance(case, dict):
            continue
        lines.append(f"### {case.get('name')}")
        lines.append("")
        lines.append(f"- scenario_id: `{case.get('scenario_id')}`")
        lines.append(f"- overrides: `{json.dumps(case.get('context_overrides', {}), ensure_ascii=False)}`")
        lines.append(f"- metadata: `{json.dumps(case.get('metadata', {}), ensure_ascii=False)}`")
        lines.append(f"- pilot_readiness: `{json.dumps(case.get('pilot_readiness', {}), ensure_ascii=False)}`")
        lines.append("")
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def main() -> int:
    json_question = json.dumps(
        {
            "incident_id": "INC-NOC-20260623-001",
            "city": "南京",
            "district": "建邺区",
            "cell_id": "NJ-JY-010-5G-01",
            "site_id": "NJ-JY-010",
            "ne_id": "UPF-NJ-MEC-03",
            "service": "5G enterprise private network",
            "incident_time": "2026-06-17T21:00:00",
            "symptom": "政企切片 SLA 抖动，N6/GTP-U 时延升高",
        },
        ensure_ascii=False,
    )
    kv_question = (
        "故障单号: NOC-20260623-002; 城市: 南京; 区县: 鼓楼区; "
        "小区: NJ-GL-001-5G-01; 网元: PTN-NJ-GL-AGG-01; "
        "故障时间: 2026-06-17 10:00:00; 业务: 5G eMBB; 下行速率突降并伴随丢包"
    )
    free_text_question = "南京浦口区 NJ-PK-008-5G-01 在 2026-06-17 19:30 出现退服，疑似告警抑制导致漏告警"
    fallback_question = "请帮我看一下网络体验不好，先给一个排障建议。"
    cases = [
        _run_case("json_payload", json_question),
        _run_case("key_value_text", kv_question),
        _run_case("free_text", free_text_question),
        _run_case("fallback_text", fallback_question),
    ]
    checks = {
        "json_incident_id_extracted": cases[0]["context_overrides"].get("incident_id") == "INC-NOC-20260623-001",
        "json_time_window_derived": cases[0]["context_overrides"].get("start_time") == "2026-06-17 20:30:00"
        and cases[0]["context_overrides"].get("end_time") == "2026-06-17 21:30:00",
        "json_matches_enterprise_sla_case": cases[0]["scenario_id"] == "CASE-ENTERPRISE-SLA-010",
        "kv_cell_and_ne_extracted": cases[1]["context_overrides"].get("cell_id") == "NJ-GL-001-5G-01"
        and cases[1]["context_overrides"].get("ne_id") == "PTN-NJ-GL-AGG-01",
        "kv_incident_id_normalized_for_input": cases[1]["context_overrides"].get("incident_id") == "NOC-20260623-002",
        "free_text_keyword_match": cases[2]["scenario_id"] == "CASE-ALARM-SUPPRESSED-008",
        "free_text_site_id_derived": cases[2]["context_overrides"].get("site_id") == "NJ-PK-008",
        "json_pilot_readiness_passes": cases[0]["pilot_readiness"].get("ready") is True,
        "kv_pilot_readiness_passes": cases[1]["pilot_readiness"].get("ready") is True,
        "free_text_without_incident_id_not_pilot_ready": cases[2]["pilot_readiness"].get("ready") is False
        and "incident_id_missing" in cases[2]["pilot_readiness"].get("errors", []),
        "fallback_text_not_pilot_ready": cases[3]["pilot_readiness"].get("ready") is False
        and any(str(error).startswith("unsafe_scenario_match:") for error in cases[3]["pilot_readiness"].get("errors", [])),
    }
    payload = {
        "status": "ok" if all(checks.values()) else "failed",
        "cases": cases,
        "checks": checks,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
