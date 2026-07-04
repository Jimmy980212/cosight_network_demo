from __future__ import annotations

import json
import re
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, data_source, load_json, source_fields
except ModuleNotFoundError:
    from common import compact_json, data_source, load_json, source_fields


mcp = FastMCP(
    "network_knowledge_mcp",
    instructions="Historical fault-case retrieval, playbook, and diagnostic-rule tools for the Co-Sight communication-network demo.",
)


CATEGORY_KEYWORDS = {
    "transport_congestion": {
        "transport",
        "ptn",
        "aggregation",
        "congestion",
        "traffic",
        "migration",
        "vlan",
        "backhaul",
        "latency",
        "packet",
        "loss",
        "传输",
        "汇聚",
        "拥塞",
        "丢包",
        "时延",
        "割接",
        "迁移",
    },
    "core_upf_latency": {
        "core",
        "upf",
        "n6",
        "n3",
        "gtp",
        "gtp-u",
        "user-plane",
        "user_plane",
        "session",
        "pdu",
        "核心网",
        "用户面",
        "时延",
        "会话",
        "拥塞",
    },
    "radio_interference": {
        "radio",
        "ran",
        "interference",
        "sinr",
        "cqi",
        "prb",
        "quality",
        "neighbor",
        "无线",
        "干扰",
        "质量",
        "覆盖",
        "邻区",
    },
    "mobility_parameter": {
        "mobility",
        "handover",
        "drop",
        "time-to-trigger",
        "handover_margin",
        "a3",
        "rlf",
        "切换",
        "移动性",
        "掉线",
        "参数",
        "邻区",
    },
    "false_alarm_low_impact": {
        "false",
        "alarm",
        "noise",
        "low-impact",
        "low_impact",
        "minor",
        "warning",
        "observe",
        "误告警",
        "告警噪声",
        "低业务",
        "低影响",
        "观察",
        "不升级",
    },
    "alarm_suppressed_outage": {
        "alarm",
        "suppression",
        "suppressed",
        "suppressed_maintenance",
        "heartbeat",
        "cell",
        "unavailable",
        "outage",
        "masked",
        "告警",
        "抑制",
        "退服",
        "漏告警",
        "心跳",
    },
}


DIAGNOSIS_RULES = {
    "transport_congestion": {
        "rule_name": "Transport aggregation congestion rule",
        "positive_evidence": [
            "Backhaul latency and packet loss rise in the same time window.",
            "Transport-domain alarms or degraded topology links match the impacted service chain.",
            "A maintenance, migration, or VLAN-path change is close to the incident time.",
        ],
        "counter_evidence": [
            "Normal transport latency and packet loss weaken this root cause.",
            "Pure SINR/CQI degradation without transport alarms should be routed to radio-quality checks.",
        ],
        "recommended_probe_order": [
            "detect_kpi_anomaly",
            "correlate_alarms",
            "find_degraded_paths",
            "correlate_changes_with_incident",
            "retrieve_similar_fault_cases",
        ],
    },
    "core_upf_latency": {
        "rule_name": "Core UPF user-plane latency rule",
        "positive_evidence": [
            "Core latency, UPF CPU, or PDU session success-rate KPIs degrade in the same window.",
            "UPF, N6, GTP-U, or Core-domain alarms match the impacted service chain.",
            "Topology shows a degraded N6/GTP-U user-plane path and transport backhaul is normal or weaker.",
        ],
        "counter_evidence": [
            "Normal UPF CPU, PDU session success rate, and N6/GTP-U path weaken this root cause.",
            "Strong transport packet-loss and backhaul-latency evidence should be handled before core remediation.",
        ],
        "recommended_probe_order": [
            "detect_kpi_anomaly",
            "correlate_alarms",
            "find_degraded_paths",
            "correlate_changes_with_incident",
            "retrieve_similar_fault_cases",
        ],
    },
    "radio_interference": {
        "rule_name": "Radio interference or quality degradation rule",
        "positive_evidence": [
            "SINR and CQI drop while transport KPIs remain near baseline.",
            "RAN alarms or interference-related counters match the affected cell.",
            "Customer complaints align with the cell and time window.",
        ],
        "counter_evidence": [
            "Transport packet loss, latency, and degraded topology path should be cleared before radio optimization.",
            "A recent mobility parameter change can explain symptoms that look like radio quality degradation.",
        ],
        "recommended_probe_order": [
            "detect_kpi_anomaly",
            "correlate_alarms",
            "query_service_chain",
            "query_complaints",
            "query_fault_playbook",
        ],
    },
    "mobility_parameter": {
        "rule_name": "Mobility parameter regression rule",
        "positive_evidence": [
            "Handover success rate drops and drop rate rises after a parameter change.",
            "Handover, RLF, or mobility alarms match the affected gNB/cell.",
            "Transport packet loss and latency are normal or weak.",
        ],
        "counter_evidence": [
            "Strong transport degradation should be handled before mobility-parameter rollback.",
            "No parameter or neighbor-relation change weakens this RCA.",
        ],
        "recommended_probe_order": [
            "detect_kpi_anomaly",
            "query_change_records",
            "correlate_changes_with_incident",
            "query_complaints",
            "summarize_case_lessons",
        ],
    },
    "false_alarm_low_impact": {
        "rule_name": "False alarm or low-impact observation rule",
        "positive_evidence": [
            "Only minor/warning alarms are present and no critical or major alarm appears.",
            "KPIs remain near baseline and topology paths are normal.",
            "No correlated change, ticket, or customer complaint confirms user-visible impact.",
        ],
        "counter_evidence": [
            "Any material KPI anomaly, degraded path, major/critical alarm, or complaint should trigger normal RCA escalation.",
            "Repeated minor alarms across cells should be reclassified as a wider RAN or transport symptom.",
        ],
        "recommended_probe_order": [
            "detect_kpi_anomaly",
            "correlate_alarms",
            "find_degraded_paths",
            "correlate_tickets_with_incident",
            "recommend_next_probe",
        ],
    },
    "alarm_suppressed_outage": {
        "rule_name": "Suppressed alarm hidden-outage rule",
        "positive_evidence": [
            "Throughput, RRC access, or drop KPIs show hard service degradation.",
            "Alarm suppression, heartbeat-disablement, or maintenance-suppression configuration is active.",
            "Only low-level suppression events are visible while customer complaints or topology outage evidence exists.",
        ],
        "counter_evidence": [
            "No alarm-suppression configuration weakens this root cause.",
            "Normal access KPIs and no user-visible complaint should be handled as a low-impact observation case.",
        ],
        "recommended_probe_order": [
            "detect_kpi_anomaly",
            "correlate_alarms",
            "find_degraded_paths",
            "correlate_changes_with_incident",
            "correlate_tickets_with_incident",
        ],
    },
}


def _payload() -> dict[str, Any]:
    return load_json("fault_cases.json")


def _data_source() -> dict[str, Any]:
    return data_source("fault_cases.json")


def _records() -> list[dict[str, Any]]:
    return _payload().get("records", [])


def _normalize(value: str | None) -> str:
    return (value or "").lower()


def _text_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _tokens(value: str | None) -> set[str]:
    return {token for token in re.split(r"[^0-9a-zA-Z\u4e00-\u9fff_-]+", _normalize(value)) if token}


def _category_from_hint(*parts: str | None) -> str | None:
    text = " ".join(_normalize(part) for part in parts if part)
    if not text:
        return None
    scores = {
        category: sum(1 for keyword in keywords if keyword in text)
        for category, keywords in CATEGORY_KEYWORDS.items()
    }
    best_category, best_score = max(scores.items(), key=lambda item: item[1])
    return best_category if best_score > 0 else None


def _case_text(record: dict[str, Any]) -> str:
    parts = [
        record.get("title", ""),
        record.get("root_cause", ""),
        record.get("resolution", ""),
        " ".join(record.get("symptoms", [])),
        " ".join(record.get("tags", [])),
    ]
    return " ".join(parts)


def _case_score(
    record: dict[str, Any],
    symptom_text: str | None,
    root_cause_hint: str | None,
    kpi_metrics: str | None,
    alarm_names: str | None,
) -> tuple[float, list[str]]:
    query = " ".join(part for part in [symptom_text, root_cause_hint, kpi_metrics, alarm_names] if part)
    query_tokens = _tokens(query)
    case_tokens = _tokens(_case_text(record))
    matched_tokens = sorted(query_tokens & case_tokens)

    score = 0.1 + min(len(matched_tokens) * 0.04, 0.32)
    hinted_category = _category_from_hint(root_cause_hint, symptom_text, kpi_metrics, alarm_names)
    if hinted_category and hinted_category == record.get("root_cause_category"):
        score += 0.42

    metric_tokens = _tokens(kpi_metrics)
    tag_tokens = _tokens(" ".join(record.get("tags", [])))
    matched_metric_tokens = sorted(metric_tokens & tag_tokens)
    if matched_metric_tokens:
        score += min(len(matched_metric_tokens) * 0.06, 0.18)

    alarm_category = _category_from_hint(alarm_names)
    if alarm_category and alarm_category == record.get("root_cause_category"):
        score += 0.12

    matched_signals = matched_tokens[:8]
    for token in matched_metric_tokens:
        if token not in matched_signals:
            matched_signals.append(token)
    if hinted_category == record.get("root_cause_category"):
        matched_signals.append(f"category:{hinted_category}")
    return round(min(score, 1.0), 2), matched_signals


def _case_summary(record: dict[str, Any], score: float | None = None, matched_signals: list[str] | None = None) -> dict[str, Any]:
    summary = {
        "case_id": record["case_id"],
        "title": record["title"],
        "root_cause_category": record.get("root_cause_category"),
        "owner": record.get("owner"),
        "root_cause": record.get("root_cause"),
        "resolution": record.get("resolution"),
        "verification": record.get("verification", []),
    }
    if score is not None:
        summary["similarity_score"] = score
    if matched_signals is not None:
        summary["matched_signals"] = matched_signals
    summary.update(source_fields(record))
    return summary


@mcp.tool()
def retrieve_similar_fault_cases(
    symptom_text: Any = None,
    root_cause_hint: Any = None,
    kpi_metrics: Any = None,
    alarm_names: Any = None,
    limit: int = 3,
) -> str:
    """Retrieve historical fault cases similar to the current symptoms, RCA hint, KPI metrics, and alarm names."""
    symptom_text_value = _text_value(symptom_text)
    root_cause_hint_value = _text_value(root_cause_hint)
    kpi_metrics_value = _text_value(kpi_metrics)
    alarm_names_value = _text_value(alarm_names)
    scored_cases = []
    for record in _records():
        score, matched_signals = _case_score(
            record,
            symptom_text_value,
            root_cause_hint_value,
            kpi_metrics_value,
            alarm_names_value,
        )
        scored_cases.append(_case_summary(record, score=score, matched_signals=matched_signals))
    scored_cases.sort(key=lambda item: item["similarity_score"], reverse=True)
    return compact_json(
        {
            "query": {
                "symptom_text": symptom_text_value,
                "root_cause_hint": root_cause_hint_value,
                "kpi_metrics": kpi_metrics_value,
                "alarm_names": alarm_names_value,
            },
            "count": min(len(scored_cases), limit),
            "similar_cases": scored_cases[:limit],
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def query_fault_playbook(root_cause_category: Any = None, root_cause_hint: Any = None) -> str:
    """Return playbook, rollback, risk notes, and verification checks for a root-cause category or hint."""
    root_cause_category_value = _text_value(root_cause_category)
    root_cause_hint_value = _text_value(root_cause_hint)
    category = root_cause_category_value or _category_from_hint(root_cause_hint_value)
    matches = [record for record in _records() if not category or record.get("root_cause_category") == category]
    playbooks = [
        {
            "case_id": record["case_id"],
            "root_cause_category": record.get("root_cause_category"),
            "owner": record.get("owner"),
            "playbook": record.get("playbook", []),
            "rollback": record.get("rollback"),
            "risk_notes": record.get("risk_notes", []),
            "verification": record.get("verification", []),
            **source_fields(record),
        }
        for record in matches
    ]
    return compact_json({"root_cause_category": category, "count": len(playbooks), "playbooks": playbooks, "data_source": _data_source()})


@mcp.tool()
def explain_diagnosis_rule(root_cause_category: Any = None, root_cause_hint: Any = None) -> str:
    """Explain the diagnostic rule, positive evidence, counter-evidence, and recommended probe order."""
    root_cause_category_value = _text_value(root_cause_category)
    root_cause_hint_value = _text_value(root_cause_hint)
    category = root_cause_category_value or _category_from_hint(root_cause_hint_value)
    if category:
        return compact_json({"root_cause_category": category, "rule": DIAGNOSIS_RULES.get(category, {})})
    return compact_json({"rules": DIAGNOSIS_RULES})


@mcp.tool()
def recommend_next_probe(root_cause_hint: Any = None, evidence_gaps: Any = None) -> str:
    """Recommend the next data probes when the current evidence is weak or contradictory."""
    root_cause_hint_value = _text_value(root_cause_hint)
    evidence_gaps_value = _text_value(evidence_gaps)
    category = _category_from_hint(root_cause_hint_value)
    if not category:
        category = _category_from_hint(evidence_gaps_value) or "transport_congestion"
    rule = DIAGNOSIS_RULES.get(category, {})
    probes = [
        {
            "tool": tool_name,
            "purpose": "Fill evidence gaps before confirming or rejecting the current RCA.",
            "expected_output": "Structured evidence that can be attached to the RCA trace.",
        }
        for tool_name in rule.get("recommended_probe_order", [])
    ]
    return compact_json({"root_cause_category": category, "evidence_gaps": evidence_gaps_value, "recommended_probes": probes})


@mcp.tool()
def summarize_case_lessons(root_cause_category: Any = None, root_cause_hint: Any = None) -> str:
    """Summarize historical lessons for the requested RCA category."""
    root_cause_category_value = _text_value(root_cause_category)
    root_cause_hint_value = _text_value(root_cause_hint)
    category = root_cause_category_value or _category_from_hint(root_cause_hint_value)
    matches = [record for record in _records() if not category or record.get("root_cause_category") == category]
    lessons = [
        {
                "case_id": record["case_id"],
                "root_cause_category": record.get("root_cause_category"),
                "lessons": record.get("lessons", []),
                **source_fields(record),
            }
        for record in matches
    ]
    return compact_json({"root_cause_category": category, "count": len(lessons), "lessons": lessons, "data_source": _data_source()})


if __name__ == "__main__":
    mcp.run(transport="stdio")
