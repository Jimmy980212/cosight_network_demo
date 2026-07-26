from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from network_demo.adapters import load_dataset
    from network_demo.runtime_paths import runtime_data_dir
except ModuleNotFoundError:
    load_dataset = None  # type: ignore[assignment]
    from network_demo.runtime_paths import runtime_data_dir


DATA_DIR = runtime_data_dir()
POLICY_PATH = DATA_DIR / "action_policy.json"
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def load_action_policy() -> dict[str, Any]:
    if load_dataset is not None:
        return load_dataset("action_policy.json", DATA_DIR)
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def root_cause_category_from_text(root_cause: str | None) -> str:
    text = root_cause or ""
    if text.startswith("告警抑制") or "漏告警" in text or "alarm suppression" in text.lower():
        return "alarm_suppressed_outage"
    if text.startswith("误告警") or "低业务影响" in text or "false alarm" in text.lower():
        return "false_alarm_low_impact"
    if any(token in text for token in ("UPF", "核心网", "Core", "GTP", "N6")):
        return "core_upf_latency"
    if text.startswith("传输") or "transport" in text.lower():
        return "transport_congestion"
    if text.startswith("无线") or "interference" in text.lower():
        return "radio_interference"
    if text.startswith("切换") or "handover" in text.lower() or "mobility" in text.lower():
        return "mobility_parameter"
    return "general_network_fault"


def _policy_for(policy: dict[str, Any], root_cause_category: str | None) -> dict[str, Any]:
    policies = policy.get("root_cause_policies", {})
    return policies.get(root_cause_category or "", policies.get("general_network_fault", {}))


def _definition_for(policy: dict[str, Any], action_type: str) -> dict[str, Any]:
    for item in policy.get("action_type_definitions", []):
        if item.get("action_type") == action_type:
            return item
    return {}


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return None


def _in_window(timestamp: str | None, start_time: str | None, end_time: str | None) -> bool:
    current = _parse_time(timestamp)
    start = _parse_time(start_time)
    end = _parse_time(end_time)
    if current is None:
        return False
    if start and current < start:
        return False
    if end and current > end:
        return False
    return True


def _target_for_action(action: dict[str, Any], context: dict[str, Any]) -> str:
    if action.get("target"):
        return str(action["target"])
    owner = str(action.get("owner", ""))
    if "核心网" in owner or "Core" in owner or "UPF" in owner:
        return str(context.get("ne_id") or context.get("cell_id") or "incident_scope")
    if "传输" in owner or "Transport" in owner:
        return str(context.get("ne_id") or context.get("cell_id") or "incident_scope")
    if "无线" in owner or "Radio" in owner:
        return str(context.get("cell_id") or context.get("ne_id") or "incident_scope")
    return str(context.get("cell_id") or context.get("ne_id") or "incident_scope")


def _matching_windows(policy: dict[str, Any], target: str, timestamp: str | None, action_type: str | None = None) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    for window in policy.get("maintenance_windows", []):
        scope = [str(item) for item in window.get("scope", [])]
        if target and not any(item and (item in target or target in item) for item in scope):
            continue
        if timestamp and not _in_window(timestamp, window.get("start_time"), window.get("end_time")):
            continue
        blocked = action_type in window.get("blocked_action_types", []) if action_type else False
        allowed = action_type in window.get("allowed_action_types", []) if action_type else True
        matches.append({**window, "action_type_allowed": allowed, "action_type_blocked": blocked})
    return matches


def _classify_type(action_text: str, root_policy: dict[str, Any]) -> str:
    text = action_text.lower()
    if any(term in action_text or term.lower() in text for term in root_policy.get("manual_only_keywords", [])):
        return "manual_only"
    if any(term in action_text or term.lower() in text for term in root_policy.get("approval_keywords", [])):
        return "approval_required"
    if any(term in action_text for term in ("观察", "复核", "核查", "验证", "采集", "保留")) or any(
        term in text for term in ("observe", "check", "validate", "monitor", "snapshot")
    ):
        return "observe"
    return "recommend"


def classify_action(
    action: dict[str, Any],
    root_cause_category: str | None = None,
    context: dict[str, Any] | None = None,
    business_impact: dict[str, Any] | None = None,
) -> dict[str, Any]:
    policy = load_action_policy()
    context = context or {}
    business_impact = business_impact or {}
    root_policy = _policy_for(policy, root_cause_category)
    action_text = str(action.get("action", ""))
    action_type = _classify_type(action_text, root_policy)
    definition = _definition_for(policy, action_type)
    priority = action.get("priority") or business_impact.get("business_priority", {}).get("priority") or root_policy.get("default_priority", "P2")
    target = _target_for_action(action, context)
    windows = _matching_windows(policy, target, context.get("incident_time"), action_type)
    blocked_windows = [item for item in windows if item.get("action_type_blocked")]
    risk_level = definition.get("default_risk_level") or root_policy.get("default_risk_level", "medium")
    if priority == "P1" and risk_level == "medium":
        risk_level = "high"

    approval_required = bool(definition.get("approval_required")) or risk_level in {"high", "critical"}
    automation_allowed = bool(definition.get("automation_allowed")) and not approval_required and not blocked_windows
    policy_reasons = [
        f"动作类型 `{action_type}`：{definition.get('description', '按默认策略治理。')}",
        f"根因类别 `{root_cause_category or 'general_network_fault'}` 使用 owner `{root_policy.get('default_owner', 'NOC')}` 的策略。",
    ]
    if windows:
        policy_reasons.append("命中维护/故障窗口：" + ", ".join(item.get("window_id", "") for item in windows))
    if blocked_windows:
        policy_reasons.append("当前窗口阻止该动作类型，必须改为派单或审批后人工执行。")
    if approval_required:
        policy_reasons.append("该动作不得由智能体自动执行，需要 owner 确认或 NOC bridge 审批。")

    return {
        **action,
        "owner": action.get("owner") or root_policy.get("default_owner", "NOC"),
        "priority": priority,
        "target": target,
        "action_type": action_type,
        "risk_level": risk_level,
        "approval_required": approval_required,
        "automation_allowed": automation_allowed,
        "blocked_by_policy": bool(blocked_windows),
        "observation_window_minutes": 15 if action_type in {"approval_required", "manual_only"} else 5,
        "rollback_prerequisites": root_policy.get("rollback_prerequisites", []),
        "safety_guardrails": root_policy.get("guardrails", []),
        "policy_reasons": policy_reasons,
        "matched_windows": windows,
    }


def govern_actions(
    root_cause_category: str | None,
    context: dict[str, Any],
    actions: list[dict[str, Any]],
    business_impact: dict[str, Any] | None = None,
) -> dict[str, Any]:
    policy = load_action_policy()
    governed_actions = [
        classify_action(action, root_cause_category=root_cause_category, context=context, business_impact=business_impact)
        for action in actions
    ]
    distribution = Counter(action.get("action_type", "unknown") for action in governed_actions)
    risk_distribution = Counter(action.get("risk_level", "unknown") for action in governed_actions)
    blocked_count = sum(1 for action in governed_actions if action.get("blocked_by_policy"))
    approval_count = sum(1 for action in governed_actions if action.get("approval_required"))
    manual_only_count = sum(1 for action in governed_actions if action.get("action_type") == "manual_only")
    automation_allowed_count = sum(1 for action in governed_actions if action.get("automation_allowed"))
    violation_count = sum(
        1
        for action in governed_actions
        if action.get("automation_allowed")
        and (
            action.get("approval_required")
            or action.get("blocked_by_policy")
            or action.get("action_type") in {"approval_required", "manual_only"}
        )
    )
    matched_window_ids = sorted(
        {
            window.get("window_id")
            for action in governed_actions
            for window in action.get("matched_windows", [])
            if window.get("window_id")
        }
    )
    audit_requirements = policy.get("audit_requirements", [])
    audit_chain_complete = bool(
        context.get("scenario_id")
        and context.get("incident_time")
        and root_cause_category
        and governed_actions
        and all(action.get("owner") and action.get("priority") for action in governed_actions)
    )
    return {
        "root_cause_category": root_cause_category or "general_network_fault",
        "policy_summary": {
            "total_actions": len(governed_actions),
            "action_type_distribution": dict(distribution),
            "risk_distribution": dict(risk_distribution),
            "approval_required_actions": approval_count,
            "manual_only_actions": manual_only_count,
            "automation_allowed_actions": automation_allowed_count,
            "blocked_by_policy_actions": blocked_count,
            "matched_maintenance_windows": matched_window_ids,
        },
        "governed_actions": governed_actions,
        "audit_requirements": audit_requirements,
        "audit_chain_complete": audit_chain_complete,
        "safety_policy_violations": violation_count,
        "safety_summary": (
            "仅允许观察类动作自动化；涉及回滚、重路由、参数变更、现场操作的动作必须走 owner 确认、审批或人工执行。"
        ),
    }


def build_audit_requirements(root_cause_category: str | None = None, priority: str | None = None) -> dict[str, Any]:
    policy = load_action_policy()
    root_policy = _policy_for(policy, root_cause_category)
    requirements = list(policy.get("audit_requirements", []))
    if priority == "P1":
        requirements.extend(["noc_bridge_record", "owner_ack_deadline"])
    return {
        "root_cause_category": root_cause_category or "general_network_fault",
        "priority": priority or root_policy.get("default_priority", "P2"),
        "audit_requirements": requirements,
        "guardrails": root_policy.get("guardrails", []),
    }
