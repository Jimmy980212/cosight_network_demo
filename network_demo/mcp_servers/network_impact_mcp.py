from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, data_source, load_json
except ModuleNotFoundError:
    from common import compact_json, data_source, load_json


mcp = FastMCP(
    "network_impact_mcp",
    instructions="Business-impact, SLA-risk, priority, and MTTR-value tools for the Co-Sight communication-network demo.",
)


def _payload() -> dict[str, Any]:
    return load_json("business_impact.json")


def _data_source() -> dict[str, Any]:
    return data_source("business_impact.json")


def _cell_profile(cell_id: str | None) -> dict[str, Any]:
    for profile in _payload().get("cell_profiles", []):
        if profile.get("cell_id") == cell_id:
            return profile
    return {
        "cell_id": cell_id or "unknown_cell",
        "city": "",
        "district": "",
        "area_type": "unknown",
        "baseline_active_users": 250,
        "busy_hour_multiplier": 1.0,
        "vip_user_ratio": 0.02,
        "enterprise_services": [],
        "sla_profile": "bronze",
        "customer_segment": "general users",
    }


def _root_profile(root_cause_category: str | None) -> dict[str, Any]:
    profiles = _payload().get("root_cause_profiles", {})
    return profiles.get(root_cause_category or "", profiles["general_network_fault"])


def _sla_boost(sla_profile: str | None) -> float:
    return {"platinum": 0.18, "gold": 0.12, "silver": 0.06, "bronze": 0.02}.get(
        str(sla_profile or "").lower(),
        0.02,
    )


def _priority_for(affected_users: int, sla_risk: float) -> dict[str, Any]:
    for rule in _payload().get("priority_policy", []):
        if affected_users >= int(rule.get("min_affected_users", 0)) and sla_risk >= float(rule.get("min_sla_risk", 0.0)):
            return rule
    return _payload().get("priority_policy", [])[-1]


@mcp.tool()
def estimate_affected_users(
    cell_id: str,
    root_cause_category: str | None = None,
    degradation_ratio: float = 0.5,
    impacted_service_count: int = 1,
    complaint_count: int = 0,
) -> str:
    """Estimate affected users from cell profile, degradation ratio, service-chain fanout, and complaint pressure."""
    cell = _cell_profile(cell_id)
    root = _root_profile(root_cause_category)
    base_users = int(cell.get("baseline_active_users", 0))
    busy_multiplier = float(cell.get("busy_hour_multiplier", 1.0))
    impact_multiplier = float(root.get("impact_multiplier", 1.0))
    service_multiplier = 1.0 + max(0, impacted_service_count - 1) * 0.12
    complaint_multiplier = 1.0 + min(max(complaint_count, 0), 10) * 0.02
    severity = min(max(float(degradation_ratio), 0.1), 1.0)
    affected_users = round(base_users * busy_multiplier * impact_multiplier * service_multiplier * complaint_multiplier * severity)
    vip_users = round(affected_users * float(cell.get("vip_user_ratio", 0.0)))
    return compact_json(
        {
            "cell_id": cell_id,
            "root_cause_category": root_cause_category,
            "affected_users": affected_users,
            "vip_users": vip_users,
            "enterprise_services": cell.get("enterprise_services", []),
            "customer_segment": cell.get("customer_segment"),
            "assumptions": {
                "baseline_active_users": base_users,
                "busy_hour_multiplier": busy_multiplier,
                "degradation_ratio": severity,
                "impact_multiplier": impact_multiplier,
                "impacted_service_count": impacted_service_count,
                "complaint_count": complaint_count,
            },
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def estimate_sla_risk(
    cell_id: str,
    root_cause_category: str | None = None,
    affected_users: int = 0,
    complaint_count: int = 0,
) -> str:
    """Estimate SLA risk score and risk drivers for the incident."""
    cell = _cell_profile(cell_id)
    root = _root_profile(root_cause_category)
    risk = float(root.get("sla_risk_base", 0.5))
    drivers = [root.get("business_note", "Root-cause category requires monitoring.")]
    risk += _sla_boost(cell.get("sla_profile"))
    drivers.append(f"SLA profile is {cell.get('sla_profile')}.")
    if affected_users >= 400:
        risk += 0.08
        drivers.append("Affected users exceed 400.")
    elif affected_users >= 200:
        risk += 0.04
        drivers.append("Affected users exceed 200.")
    if complaint_count > 0:
        risk += min(complaint_count * 0.03, 0.12)
        drivers.append("客户投诉已经可见。")
    risk = round(min(risk, 1.0), 2)
    return compact_json(
        {
            "cell_id": cell_id,
            "root_cause_category": root_cause_category,
            "sla_risk": risk,
            "sla_profile": cell.get("sla_profile"),
            "risk_drivers": drivers,
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def rank_business_priority(
    cell_id: str,
    root_cause_category: str | None = None,
    affected_users: int = 0,
    sla_risk: float = 0.0,
    complaint_count: int = 0,
) -> str:
    """Rank incident priority by affected users, SLA risk, and complaint pressure."""
    if affected_users <= 0:
        affected = estimate_affected_users(cell_id, root_cause_category, complaint_count=complaint_count)
        affected_users = int(json.loads(affected)["affected_users"])
    if sla_risk <= 0:
        risk_payload = estimate_sla_risk(cell_id, root_cause_category, affected_users, complaint_count)
        sla_risk = float(json.loads(risk_payload)["sla_risk"])
    rule = _priority_for(affected_users, sla_risk)
    return compact_json(
        {
            "cell_id": cell_id,
            "root_cause_category": root_cause_category,
            "priority": rule.get("priority"),
            "affected_users": affected_users,
            "sla_risk": round(float(sla_risk), 2),
            "complaint_count": complaint_count,
            "priority_reason": rule.get("description"),
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def estimate_mttr_saving(root_cause_category: str | None = None, evidence_domain_count: int = 6, tool_call_count: int = 0) -> str:
    """Estimate manual-vs-assisted MTTR saving for the RCA and closed-loop process."""
    root = _root_profile(root_cause_category)
    manual = int(root.get("manual_mttr_minutes", 60))
    assisted = int(root.get("assisted_mttr_minutes", 30))
    if evidence_domain_count >= 6:
        assisted = max(assisted - 2, 10)
    if tool_call_count >= 20:
        assisted = max(assisted - 1, 10)
    saved = max(manual - assisted, 0)
    return compact_json(
        {
            "root_cause_category": root_cause_category,
            "manual_mttr_minutes": manual,
            "assisted_mttr_minutes": assisted,
            "saved_minutes": saved,
            "saving_ratio": round(saved / manual, 2) if manual else 0.0,
            "basis": "Estimate compares manual cross-domain triage with automated MCP evidence collection, RCA ranking, playbook retrieval, and closed-loop report generation.",
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def generate_customer_statement(
    cell_id: str,
    incident_time: str,
    root_cause_category: str | None = None,
    priority: str = "P2",
) -> str:
    """Generate a customer-care statement for complaint grouping and external communication."""
    cell = _cell_profile(cell_id)
    root = _root_profile(root_cause_category)
    statement = (
        f"{cell.get('city', '')}{cell.get('district', '')}{cell_id} 周边在 {incident_time} "
        f"出现业务质量波动，当前已按 {priority} 事件由 NOC 协同相关专业处理。"
        f"初步方向为 {root_cause_category or 'network fault'}，正在执行证据复核、处置和恢复验证。"
    )
    return compact_json(
        {
            "cell_id": cell_id,
            "priority": priority,
            "customer_statement": statement,
            "internal_note": root.get("business_note"),
            "data_source": _data_source(),
        }
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
