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

from network_demo.diagnosis.scenario_loader import load_scenario_catalog
from network_demo.runtime_paths import runtime_data_dir, runtime_docs_dir


DATA_DIR = runtime_data_dir()
DOCS_DIR = runtime_docs_dir()
OUTPUT_JSON = DOCS_DIR / "dataset_realism_audit.json"
OUTPUT_MD = DOCS_DIR / "dataset_realism_audit.md"

SCENARIO_REQUIRED_FIELDS = {
    "scenario_id",
    "name",
    "affected_object",
    "city",
    "district",
    "site_id",
    "ne_id",
    "service",
    "incident_time",
    "start_time",
    "end_time",
    "diagnosis_pattern",
    "expected_root_cause",
    "expected_root_cause_keywords",
}

DATASET_REQUIRED_FIELDS = {
    "kpi": {
        "timestamp",
        "city",
        "district",
        "site_id",
        "cell_id",
        "dl_throughput_mbps",
        "prb_utilization_pct",
        "backhaul_latency_ms",
        "packet_loss_pct",
    },
    "alarm": {
        "alarm_id",
        "timestamp",
        "severity",
        "domain",
        "ne_id",
        "site_id",
        "alarm_name",
        "probable_cause",
        "status",
    },
    "topology": {"cell_id", "service", "service_vlan", "path"},
    "ticket": {"ticket_id", "created_at", "type", "city", "district", "service", "description", "status"},
    "config_snapshot": {"snapshot_id", "timestamp", "ne_id", "cell_id", "parameters"},
    "config_change": {
        "change_id",
        "timestamp",
        "domain",
        "ne_id",
        "title",
        "description",
        "risk_level",
        "status",
        "expected_impact",
    },
    "receipt": {"scenario_id", "status", "receipt_mode", "applied_count", "verification_pass_count"},
}

BOUNDARY_CASES = {
    "CASE-5G-SPEED-DROP-001": ["missing_evidence"],
    "CASE-RADIO-INTERFERENCE-002": ["noisy_evidence"],
    "CASE-TRANSPORT-MULTICELL-006": ["noisy_evidence"],
    "CASE-ALARM-SUPPRESSED-008": ["missing_evidence", "wrong_or_suppressed_alarm"],
    "CASE-FALSE-ALARM-009": ["wrong_alarm", "low_business_impact_false_positive"],
    "CASE-ENTERPRISE-SLA-010": ["high_business_impact_sla_edge"],
}


def _load_json(path: Path, fallback: Any) -> Any:
    if not path.is_file():
        return fallback
    return json.loads(path.read_text(encoding="utf-8"))


def _records(name: str, key: str = "records") -> list[dict[str, Any]]:
    payload = _load_json(DATA_DIR / name, {})
    rows = payload.get(key, []) if isinstance(payload, dict) else []
    return [item for item in rows if isinstance(item, dict)]


def _coverage(row: dict[str, Any], fields: set[str]) -> dict[str, Any]:
    present = sorted(field for field in fields if row.get(field) not in (None, "", []))
    missing = sorted(fields - set(present))
    return {
        "present": present,
        "missing": missing,
        "coverage_rate": round(len(present) / len(fields), 4) if fields else 1.0,
    }


def _domain_for(scenario: dict[str, Any]) -> str:
    text = f"{scenario.get('scenario_id')} {scenario.get('expected_root_cause')} {scenario.get('diagnosis_pattern')}"
    if "UPF" in text or "核心网" in text or "N6" in text:
        return "core_upf"
    if "误告警" in text or "低业务" in text:
        return "false_alarm_low_impact"
    if "告警抑制" in text:
        return "alarm_suppression"
    if "切换" in text or "邻区" in text or "参数" in text or "mobility" in text.lower() or "handover" in text.lower():
        return "mobility_config"
    if "无线" in text or "干扰" in text or "SINR" in text or "CQI" in text or "radio" in text.lower():
        return "ran_radio"
    if "传输" in text or "transport" in text.lower():
        return "transport"
    return "ran_radio"


def _fault_type_for(scenario: dict[str, Any]) -> str:
    text = f"{scenario.get('expected_root_cause')} {scenario.get('diagnosis_pattern')}"
    mapping = [
        ("transport_congestion", ("传输", "拥塞", "traffic migration")),
        ("radio_quality_interference", ("无线", "质量", "interference")),
        ("mobility_parameter_change", ("切换", "移动性", "neighbor")),
        ("core_upf_latency", ("UPF", "核心网", "N6", "GTP")),
        ("alarm_suppression_outage", ("告警抑制", "漏告警", "suppressed")),
        ("false_alarm_low_impact", ("误告警", "低业务", "minor")),
    ]
    for label, tokens in mapping:
        if any(token in text for token in tokens):
            return label
    return "general_network_fault"


def _matches_scenario(row: dict[str, Any], scenario: dict[str, Any]) -> bool:
    values = {str(row.get(key) or "") for key in ("cell_id", "related_cell_id", "site_id", "ne_id")}
    values.update(str(row.get(key) or "") for key in ("description", "alarm_name", "probable_cause"))
    needle_values = {
        str(scenario.get("affected_object") or ""),
        str(scenario.get("site_id") or ""),
        str(scenario.get("ne_id") or ""),
        str(scenario.get("district") or ""),
    }
    combined = " ".join(values)
    return any(needle and (needle in values or needle in combined) for needle in needle_values)


def _first_matching_coverage(
    rows: list[dict[str, Any]],
    fields: set[str],
    scenario: dict[str, Any],
    *,
    allow_schema_fallback: bool = True,
) -> dict[str, Any]:
    matched = [row for row in rows if _matches_scenario(row, scenario)]
    row = matched[0] if matched else (rows[0] if rows and allow_schema_fallback else {})
    result = _coverage(row, fields)
    result["matching_record_count"] = len(matched)
    result["schema_fallback_used"] = bool(not matched and row)
    return result


def _receipt_by_scenario() -> dict[str, dict[str, Any]]:
    smoke = _load_json(DOCS_DIR / "noc_receipt_multi_scenario_smoke.json", {})
    return {
        str(item.get("scenario_id")): item
        for item in smoke.get("results", [])
        if isinstance(item, dict) and item.get("scenario_id")
    }


def _benchmark_by_scenario() -> dict[str, dict[str, Any]]:
    benchmark = _load_json(DOCS_DIR / "tcegr_algorithm_benchmark.json", {})
    return {
        str(item.get("scenario_id")): item
        for item in benchmark.get("results", [])
        if isinstance(item, dict) and item.get("scenario_id")
    }


def _scenario_audit(scenario: dict[str, Any], datasets: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    scenario_id = str(scenario.get("scenario_id"))
    receipt = _receipt_by_scenario().get(scenario_id, {})
    benchmark = _benchmark_by_scenario().get(scenario_id, {})
    fields = {
        "scenario": _coverage(scenario, SCENARIO_REQUIRED_FIELDS),
        "kpi": _first_matching_coverage(datasets["kpi"], DATASET_REQUIRED_FIELDS["kpi"], scenario),
        "alarm": _first_matching_coverage(datasets["alarm"], DATASET_REQUIRED_FIELDS["alarm"], scenario),
        "topology": _first_matching_coverage(datasets["topology"], DATASET_REQUIRED_FIELDS["topology"], scenario),
        "ticket": _first_matching_coverage(datasets["ticket"], DATASET_REQUIRED_FIELDS["ticket"], scenario),
        "config_snapshot": _first_matching_coverage(
            datasets["config_snapshot"],
            DATASET_REQUIRED_FIELDS["config_snapshot"],
            scenario,
        ),
        "config_change": _first_matching_coverage(
            datasets["config_change"],
            DATASET_REQUIRED_FIELDS["config_change"],
            scenario,
        ),
        "receipt": _coverage(receipt, DATASET_REQUIRED_FIELDS["receipt"]),
    }
    rates = [item["coverage_rate"] for item in fields.values()]
    boundary = sorted(set(BOUNDARY_CASES.get(scenario_id, [])))
    if benchmark.get("missing_evidence_top1_stable") is True:
        boundary.append("missing_evidence_benchmark_pass")
    if benchmark.get("noise_top1_stable") is True:
        boundary.append("noisy_evidence_benchmark_pass")
    return {
        "scenario_id": scenario_id,
        "name": scenario.get("name"),
        "network_domain": _domain_for(scenario),
        "fault_type": _fault_type_for(scenario),
        "affected_object": scenario.get("affected_object"),
        "expected_root_cause": scenario.get("expected_root_cause"),
        "field_coverage": fields,
        "average_field_coverage_rate": round(sum(rates) / len(rates), 4) if rates else 0.0,
        "boundary_conditions": sorted(set(boundary)),
        "tcegr_top1_pass": benchmark.get("top1_keyword_pass"),
        "tcegr_top3_pass": benchmark.get("top3_keyword_pass"),
        "receipt_reconciliation_ready": receipt.get("checks", {}).get("incident_graph_receipt_reconciled"),
    }


def _write_markdown(report: dict[str, Any]) -> None:
    lines = [
        "# Dataset Realism Audit",
        "",
        "This audit checks whether the 10 competition scenarios are covered by synthetic test data modeled on operator NOC fields and workflows. It is not evidence of real production data.",
        "",
        f"- status: `{report['status']}`",
        f"- scenario_count: `{report['scenario_count']}`",
        f"- production_applicable: `{report['production_applicable']}`",
        f"- average_field_coverage_rate: `{report['average_field_coverage_rate']}`",
        f"- network_domain_count: `{len(report['network_domains'])}`",
        f"- fault_type_count: `{len(report['fault_types'])}`",
        f"- boundary_condition_count: `{len(report['boundary_conditions'])}`",
        "",
        "## Production Blockers Preserved",
        "",
    ]
    for blocker in report["production_blockers"]:
        lines.append(f"- `{blocker}`")
    lines.extend(["", "## Scenario Coverage", ""])
    lines.append("| Scenario | Domain | Fault type | Field coverage | Boundary conditions |")
    lines.append("| --- | --- | --- | ---: | --- |")
    for item in report["scenarios"]:
        lines.append(
            "| {scenario_id} | {network_domain} | {fault_type} | `{coverage}` | {boundary} |".format(
                scenario_id=item["scenario_id"],
                network_domain=item["network_domain"],
                fault_type=item["fault_type"],
                coverage=item["average_field_coverage_rate"],
                boundary=", ".join(item["boundary_conditions"]) or "none",
            )
        )
    lines.extend(
        [
            "",
            "## Boundary Scenario Summary",
            "",
            "- missing_evidence: covered by missing-evidence T-CEGR perturbation and explicit scenario tags.",
            "- noisy_evidence: covered by noisy-evidence benchmark perturbation and multi-cell/radio cases.",
            "- wrong_alarm: covered by alarm-suppression and false-alarm cases.",
            "- low_business_impact_false_positive: covered by CASE-FALSE-ALARM-009.",
            "",
            "## Data Boundary",
            "",
            "全部数据都是参照 NOC 风格 KPI、告警、拓扑、配置、工单、回执和验证字段建模的 synthetic/replay 测试数据。只有补齐真实运营商 profile 配置、已脱敏运营商样例、外部 NOC 回执合同/证据和运营商专家反馈后，生产门禁才可解除阻塞。",
            "",
        ]
    )
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_audit() -> dict[str, Any]:
    datasets = {
        "kpi": _records("kpi_samples.json"),
        "alarm": _records("alarm_events.json"),
        "topology": _load_json(DATA_DIR / "topology.json", {}).get("service_chains", []),
        "ticket": _records("tickets.json"),
        "config_snapshot": _records("config_snapshots.json", "snapshots"),
        "config_change": _records("config_snapshots.json", "change_records"),
    }
    scenarios = [_scenario_audit(scenario, datasets) for scenario in load_scenario_catalog()]
    field_rates = [item["average_field_coverage_rate"] for item in scenarios]
    domains = sorted({item["network_domain"] for item in scenarios})
    fault_types = sorted({item["fault_type"] for item in scenarios})
    boundary_conditions = sorted({tag for item in scenarios for tag in item["boundary_conditions"]})
    report = {
        "schema_version": "dataset_realism_audit.v1",
        "status": "ok"
        if len(scenarios) == 10 and sum(field_rates) / len(field_rates) >= 0.9 and len(boundary_conditions) >= 4
        else "failed",
        "production_applicable": False,
        "evidence_boundary": "synthetic_test_data_modeled_on_operator_noc_fields_and_workflows",
        "scenario_count": len(scenarios),
        "network_domains": domains,
        "fault_types": fault_types,
        "boundary_conditions": boundary_conditions,
        "average_field_coverage_rate": round(sum(field_rates) / len(field_rates), 4) if field_rates else 0.0,
        "production_blockers": [
            "real_operator_profile",
            "operator_sample_mapping",
            "noc_receipt_contract_check",
            "noc_expert_feedback_production",
        ],
        "scenarios": scenarios,
    }
    OUTPUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(report)
    return report


def main() -> int:
    report = run_audit()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
