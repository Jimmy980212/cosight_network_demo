from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.diagnosis.action_governance import (
        build_audit_requirements as _build_audit_requirements,
        classify_action as _classify_action,
        govern_actions,
        load_action_policy,
    )
    from network_demo.mcp_servers.common import compact_json, data_source
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from network_demo.diagnosis.action_governance import (
        build_audit_requirements as _build_audit_requirements,
        classify_action as _classify_action,
        govern_actions,
        load_action_policy,
    )
    from network_demo.mcp_servers.common import compact_json, data_source


mcp = FastMCP(
    "network_policy_mcp",
    instructions="NOC action-governance tools for classifying mitigation risk, approval boundaries, maintenance windows, and audit requirements.",
)


def _loads(payload: str | None, fallback: Any) -> Any:
    if not payload:
        return fallback
    if isinstance(payload, (dict, list)):
        return payload
    try:
        return json.loads(payload)
    except (json.JSONDecodeError, TypeError):
        return fallback


def _data_source() -> dict[str, Any]:
    return data_source("action_policy.json")


@mcp.tool()
def list_action_policies(root_cause_category: str | None = None) -> str:
    """List action governance definitions and optionally the policy for a root-cause category."""
    policy = load_action_policy()
    category_policy = None
    if root_cause_category:
        category_policy = policy.get("root_cause_policies", {}).get(root_cause_category)
    return compact_json(
        {
            "action_type_definitions": policy.get("action_type_definitions", []),
            "root_cause_category": root_cause_category,
            "root_cause_policy": category_policy,
            "maintenance_window_count": len(policy.get("maintenance_windows", [])),
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def classify_action(
    action: str,
    root_cause_category: str | None = None,
    owner: str | None = None,
    target: str | None = None,
    priority: str | None = None,
    incident_time: str | None = None,
) -> str:
    """Classify a single action into observe, recommend, approval_required, or manual_only."""
    result = _classify_action(
        {"step": 1, "owner": owner, "priority": priority, "target": target, "action": action, "verification": []},
        root_cause_category=root_cause_category,
        context={"incident_time": incident_time, "ne_id": target, "cell_id": target},
        business_impact={},
    )
    result["data_source"] = _data_source()
    return compact_json(result)


@mcp.tool()
def govern_closed_loop_actions(
    root_cause_category: str,
    context_json: Any,
    actions_json: Any,
    business_impact_json: Any = None,
) -> str:
    """Apply NOC action governance to a list of closed-loop actions."""
    context = _loads(context_json, {})
    actions = _loads(actions_json, [])
    business_impact = _loads(business_impact_json, {})
    if not isinstance(actions, list):
        actions = []
    result = govern_actions(root_cause_category, context, actions, business_impact)
    result["data_source"] = _data_source()
    return compact_json(result)


@mcp.tool()
def check_maintenance_window(target: str, timestamp: str, action_type: str | None = None) -> str:
    """Check whether an action target is inside a restricted maintenance or incident window."""
    policy = load_action_policy()
    matches = []
    for window in policy.get("maintenance_windows", []):
        scope = [str(item) for item in window.get("scope", [])]
        if target and not any(item and (item in target or target in item) for item in scope):
            continue
        allowed = action_type in window.get("allowed_action_types", []) if action_type else True
        blocked = action_type in window.get("blocked_action_types", []) if action_type else False
        matches.append({**window, "action_type_allowed": allowed, "action_type_blocked": blocked, "checked_timestamp": timestamp})
    return compact_json({"target": target, "timestamp": timestamp, "action_type": action_type, "matches": matches, "data_source": _data_source()})


@mcp.tool()
def build_audit_requirements(root_cause_category: str | None = None, priority: str | None = None) -> str:
    """Build audit requirements for an incident action plan."""
    result = _build_audit_requirements(root_cause_category=root_cause_category, priority=priority)
    result["data_source"] = _data_source()
    return compact_json(result)


if __name__ == "__main__":
    mcp.run(transport="stdio")
