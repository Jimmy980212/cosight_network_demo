from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any


def _as_dict(value: Any) -> dict[str, Any]:
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, dict):
        return dict(value)
    return {}


def _compact_id(value: str | None) -> str:
    text = str(value or "UNKNOWN").strip()
    return "".join(ch if ch.isalnum() else "-" for ch in text).strip("-").upper() or "UNKNOWN"


def _incident_id(ctx: dict[str, Any], scenario_key: str) -> str:
    incident_id = str(ctx.get("incident_id") or "").strip()
    if incident_id:
        return incident_id if incident_id.upper().startswith("INC-") else f"INC-{_compact_id(incident_id)}"
    return f"INC-{scenario_key}"


def _priority_from_business(business_impact: dict[str, Any]) -> str:
    return str(business_impact.get("business_priority", {}).get("priority") or "P2")


def _sla_risk_from_business(business_impact: dict[str, Any]) -> float | None:
    value = business_impact.get("business_priority", {}).get("sla_risk")
    if value is None:
        value = business_impact.get("sla_risk", {}).get("sla_risk")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _affected_users_from_business(business_impact: dict[str, Any]) -> int | None:
    value = business_impact.get("affected_users", {}).get("affected_users")
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _handoff_status(action: dict[str, Any]) -> str:
    if action.get("blocked_by_policy"):
        return "blocked_for_manual_review"
    if action.get("action_type") == "manual_only":
        return "manual_dispatch_required"
    if action.get("approval_required"):
        return "pending_noc_bridge_approval"
    if action.get("automation_allowed"):
        return "queued_observation"
    return "queued_owner_review"


def _work_order_type(action: dict[str, Any]) -> str:
    if action.get("blocked_by_policy"):
        return "policy_review"
    if action.get("approval_required"):
        return "approval_request"
    if action.get("action_type") == "manual_only":
        return "manual_dispatch"
    if action.get("automation_allowed"):
        return "observation"
    return "owner_review"


def _approval_route(action: dict[str, Any]) -> list[str]:
    route = ["NOC bridge"]
    owner = action.get("owner")
    if owner and owner not in route:
        route.append(str(owner))
    if action.get("risk_level") in {"high", "critical"}:
        route.append("值班长")
    if action.get("blocked_by_policy"):
        route.append("网络变更委员会")
    return route


def _customer_update(context: dict[str, Any], root_cause: dict[str, Any], business_impact: dict[str, Any]) -> dict[str, Any]:
    statement = business_impact.get("customer_statement", {}).get("customer_statement")
    priority = _priority_from_business(business_impact)
    affected_users = _affected_users_from_business(business_impact)
    text = statement or (
        f"{context.get('city', '')}{context.get('district', '')}{context.get('cell_id', '')} "
        f"在 {context.get('incident_time', '')} 附近出现业务质量波动，NOC 已定位并推进处置。"
    )
    internal_note = (
        f"根因：{root_cause.get('root_cause')}；优先级：{priority}；"
        f"影响用户估算：{affected_users if affected_users is not None else 'unknown'}。"
    )
    return {
        "status": "ready",
        "audience": "customer_care",
        "priority": priority,
        "customer_statement": text,
        "internal_bridge_note": internal_note,
        "do_not_disclose": ["内部网元编号", "变更单细节", "未审批处置动作"],
    }


def _verification_plan(actions: list[dict[str, Any]], context: dict[str, Any]) -> list[dict[str, Any]]:
    checkpoints: list[dict[str, Any]] = []
    seen: set[tuple[int, str]] = set()
    for action in actions:
        step = int(action.get("step", len(checkpoints) + 1) or len(checkpoints) + 1)
        for metric in action.get("verification", []) or []:
            key = (step, str(metric))
            if key in seen:
                continue
            seen.add(key)
            checkpoints.append(
                {
                    "checkpoint_id": f"VERIFY-{_compact_id(context.get('scenario_id'))}-{len(checkpoints) + 1:02d}",
                    "source_action_step": step,
                    "metric": str(metric),
                    "owner": "监控值班",
                    "status": "pending_after_action",
                    "observation_window_minutes": int(action.get("observation_window_minutes", 5) or 5),
                    "evidence_to_collect": ["KPI snapshot", "active alarm query", "ticket/complaint delta"],
                }
            )
    return checkpoints


def build_noc_handoff(
    context: Any,
    root_cause_analysis: dict[str, Any],
    business_impact: dict[str, Any],
    action_governance: dict[str, Any],
    closed_loop_actions: list[dict[str, Any]],
    source_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a NOC handoff package without executing network-changing actions."""

    ctx = _as_dict(context)
    source_summary = source_summary or {}
    root_causes = root_cause_analysis.get("ranked_root_causes", [])
    primary = root_causes[0] if root_causes else {}
    scenario_key = _compact_id(ctx.get("scenario_id"))
    incident_id = _incident_id(ctx, scenario_key)
    priority = _priority_from_business(business_impact)
    affected_users = _affected_users_from_business(business_impact)
    sla_risk = _sla_risk_from_business(business_impact)

    work_orders: list[dict[str, Any]] = []
    approval_requests: list[dict[str, Any]] = []
    manual_dispatches: list[dict[str, Any]] = []
    automation_dry_run: list[dict[str, Any]] = []

    for action in closed_loop_actions:
        step = int(action.get("step", len(work_orders) + 1) or len(work_orders) + 1)
        status = _handoff_status(action)
        work_order = {
            "work_order_id": f"WO-{scenario_key}-{step:02d}",
            "source_action_step": step,
            "work_order_type": _work_order_type(action),
            "status": status,
            "title": f"{ctx.get('cell_id')} {action.get('owner', 'NOC')} {action.get('action_type', 'action')} 处置交接",
            "description": action.get("action"),
            "owner": action.get("owner"),
            "target": action.get("target") or ctx.get("cell_id") or ctx.get("ne_id"),
            "priority": action.get("priority") or priority,
            "risk_level": action.get("risk_level", "unknown"),
            "action_type": action.get("action_type", "unknown"),
            "approval_required": bool(action.get("approval_required")),
            "automation_allowed": bool(action.get("automation_allowed")),
            "blocked_by_policy": bool(action.get("blocked_by_policy")),
            "rollback_prerequisites": action.get("rollback_prerequisites", []),
            "verification_kpis": action.get("verification", []),
            "policy_reasons": action.get("policy_reasons", []),
            "audit_tags": [
                f"scenario:{ctx.get('scenario_id')}",
                f"cell:{ctx.get('cell_id')}",
                f"root_cause:{primary.get('root_cause')}",
            ],
        }
        work_orders.append(work_order)

        if work_order["approval_required"] or work_order["blocked_by_policy"] or work_order["risk_level"] in {"high", "critical"}:
            approval_requests.append(
                {
                    "approval_id": f"APR-{scenario_key}-{step:02d}",
                    "work_order_id": work_order["work_order_id"],
                    "status": "pending_noc_bridge_approval"
                    if not work_order["blocked_by_policy"]
                    else "blocked_for_manual_review",
                    "approval_route": _approval_route(action),
                    "risk_level": work_order["risk_level"],
                    "reason": "; ".join(action.get("policy_reasons", [])[:3]),
                    "rollback_prerequisites": action.get("rollback_prerequisites", []),
                }
            )

        if status in {"manual_dispatch_required", "blocked_for_manual_review"}:
            manual_dispatches.append(
                {
                    "dispatch_id": f"DISP-{scenario_key}-{step:02d}",
                    "work_order_id": work_order["work_order_id"],
                    "owner": work_order["owner"],
                    "target": work_order["target"],
                    "status": status,
                    "bridge_instruction": "仅生成派单与审批材料，智能体不得自动执行该动作。",
                }
            )

        if work_order["automation_allowed"]:
            automation_dry_run.append(
                {
                    "dry_run_id": f"DRY-{scenario_key}-{step:02d}",
                    "work_order_id": work_order["work_order_id"],
                    "status": "queued_observation",
                    "mode": "dry_run_only",
                    "simulated_action": work_order["description"],
                    "guardrail": "仅允许观察、查询、采样类动作进入自动化队列。",
                }
            )

    verification_plan = _verification_plan(closed_loop_actions, ctx)
    audit_requirements = list(action_governance.get("audit_requirements", []))
    audit_packet = {
        "audit_packet_id": f"AUD-{scenario_key}",
        "status": "ready",
        "incident_id": incident_id,
        "required_records": sorted(
            set(
                audit_requirements
                + [
                    "root_cause_evidence",
                    "business_impact_assessment",
                    "action_governance_result",
                    "noc_handoff_package",
                    "verification_result",
                ]
            )
        ),
        "evidence_summary": primary.get("evidence", []),
        "data_modes": source_summary.get("data_modes", []),
        "source_systems": source_summary.get("source_systems", []),
        "source_datasets": source_summary.get("datasets", source_summary.get("source_datasets", [])),
        "safety_summary": action_governance.get("safety_summary"),
        "safety_policy_violations": action_governance.get("safety_policy_violations", 0),
    }

    handoff_summary = {
        "work_order_count": len(work_orders),
        "approval_request_count": len(approval_requests),
        "manual_dispatch_count": len(manual_dispatches),
        "automation_dry_run_count": len(automation_dry_run),
        "verification_checkpoint_count": len(verification_plan),
        "customer_update_ready": True,
        "audit_packet_ready": True,
    }

    return {
        "incident_summary": {
            "incident_id": incident_id,
            "input_metadata": ctx.get("input_metadata", {}),
            "scenario_id": ctx.get("scenario_id"),
            "city": ctx.get("city"),
            "district": ctx.get("district"),
            "affected_object": ctx.get("cell_id"),
            "site_id": ctx.get("site_id"),
            "ne_id": ctx.get("ne_id"),
            "service": ctx.get("service"),
            "incident_time": ctx.get("incident_time"),
            "priority": priority,
            "root_cause": primary.get("root_cause"),
            "confidence": primary.get("confidence"),
            "affected_users": affected_users,
            "sla_risk": sla_risk,
        },
        "handoff_summary": handoff_summary,
        "work_order_drafts": work_orders,
        "approval_requests": approval_requests,
        "manual_dispatches": manual_dispatches,
        "automation_dry_run": automation_dry_run,
        "customer_update": _customer_update(ctx, primary, business_impact),
        "verification_plan": verification_plan,
        "audit_packet": audit_packet,
    }
