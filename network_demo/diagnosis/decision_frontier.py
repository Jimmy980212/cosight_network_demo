from __future__ import annotations

from typing import Any


SCHEMA_VERSION = "decision_frontier.v1"
ALGORITHM_NAME = "T-CEGR+Decision Frontier"

RISK_LEVEL_SCORE = {
    "none": 0.0,
    "info": 0.05,
    "low": 0.15,
    "minor": 0.22,
    "medium": 0.45,
    "moderate": 0.45,
    "major": 0.7,
    "high": 0.78,
    "critical": 0.92,
}

ACTION_TYPE_RISK = {
    "observe": 0.08,
    "recommend": 0.18,
    "approval_required": 0.48,
    "manual_only": 0.82,
    "rollback": 0.76,
    "reroute": 0.78,
    "config_change": 0.74,
    "field_dispatch": 0.62,
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _root_candidates(root_cause_analysis: dict[str, Any], tcegr_analysis: dict[str, Any] | None) -> list[dict[str, Any]]:
    tcegr_candidates = []
    if isinstance(tcegr_analysis, dict):
        tcegr_candidates = tcegr_analysis.get("root_cause_ranking") or []
    return tcegr_candidates or root_cause_analysis.get("ranked_root_causes", []) or []


def _top_root(root_cause_analysis: dict[str, Any], tcegr_analysis: dict[str, Any] | None) -> dict[str, Any]:
    candidates = _root_candidates(root_cause_analysis, tcegr_analysis)
    return candidates[0] if candidates else {}


def _sla_risk(business_impact: dict[str, Any]) -> float:
    return _clamp(
        _as_float(
            business_impact.get("sla_risk", {}).get("sla_risk")
            if isinstance(business_impact.get("sla_risk"), dict)
            else business_impact.get("sla_risk"),
            _as_float(business_impact.get("business_priority", {}).get("sla_risk"), 0.0),
        )
    )


def _mttr_saved_minutes(business_impact: dict[str, Any]) -> float:
    mttr = business_impact.get("mttr_saving", {})
    if isinstance(mttr, dict):
        return max(0.0, _as_float(mttr.get("saved_minutes"), 0.0))
    return 0.0


def _evidence_gap_score(primary: dict[str, Any]) -> float:
    gaps = primary.get("evidence_gaps") or []
    gap_factor = min(len(gaps), 5) / 5.0
    uncertainty = _as_float(primary.get("uncertainty"), max(0.0, 1.0 - _as_float(primary.get("confidence"), 0.0)))
    counter_score = _as_float(primary.get("counter_score"), 0.0)
    counter_count = min(int(_as_float(primary.get("counter_evidence_count"), 0)), 4) / 4.0
    return _clamp(0.45 * uncertainty + 0.3 * gap_factor + 0.15 * counter_score + 0.1 * counter_count)


def _risk_score(action: dict[str, Any]) -> float:
    risk_level = str(action.get("risk_level") or "medium").lower()
    action_type = str(action.get("action_type") or "").lower()
    score = max(RISK_LEVEL_SCORE.get(risk_level, 0.45), ACTION_TYPE_RISK.get(action_type, 0.35))
    if action.get("blocked_by_policy"):
        score += 0.12
    if action.get("approval_required"):
        score += 0.05
    if action.get("automation_allowed") is False and action_type not in {"observe", "recommend"}:
        score += 0.03
    return _clamp(score)


def _reversibility_score(action: dict[str, Any]) -> float:
    rollback_items = action.get("rollback_prerequisites") or []
    verification_items = action.get("verification") or []
    action_type = str(action.get("action_type") or "").lower()
    score = 0.35
    if rollback_items:
        score += 0.28
    if verification_items:
        score += 0.16
    if action_type in {"observe", "recommend"}:
        score += 0.18
    if action.get("blocked_by_policy"):
        score -= 0.15
    if str(action.get("risk_level") or "").lower() in {"critical", "high"}:
        score -= 0.08
    return _clamp(score)


def _approval_cost_score(action: dict[str, Any]) -> float:
    action_type = str(action.get("action_type") or "").lower()
    score = 0.08
    if action.get("approval_required"):
        score += 0.35
    if action_type == "manual_only":
        score += 0.28
    if action.get("blocked_by_policy"):
        score += 0.22
    if action.get("matched_windows"):
        score += 0.07
    return _clamp(score)


def _false_dispatch_risk(
    root_confidence: float,
    evidence_gap_score: float,
    action_risk_score: float,
    action: dict[str, Any],
) -> float:
    action_type = str(action.get("action_type") or "").lower()
    observe_discount = 0.12 if action_type in {"observe", "recommend"} else 0.0
    policy_penalty = 0.1 if action.get("blocked_by_policy") else 0.0
    risk = (
        0.48 * (1.0 - root_confidence)
        + 0.26 * evidence_gap_score
        + 0.18 * action_risk_score
        + policy_penalty
        - observe_discount
    )
    return _clamp(risk)


def _expected_mttr_saving(
    mttr_saved_minutes: float,
    root_confidence: float,
    sla_risk: float,
    action_risk_score: float,
    approval_cost_score: float,
    action: dict[str, Any],
) -> float:
    action_type = str(action.get("action_type") or "").lower()
    if mttr_saved_minutes <= 0:
        return 0.0
    base = 0.3 + 0.4 * root_confidence + 0.2 * sla_risk - 0.16 * action_risk_score - 0.08 * approval_cost_score
    if action_type in {"observe", "recommend"}:
        base += 0.05
    if action.get("blocked_by_policy"):
        base -= 0.18
    return _round(max(0.0, mttr_saved_minutes * _clamp(base, 0.05, 0.95)), 2)


def _multi_objective_score(item: dict[str, Any]) -> float:
    objectives = item["objectives"]
    score = (
        0.25 * objectives["root_cause_confidence"]
        + 0.17 * objectives["sla_risk"]
        + 0.17 * min(objectives["expected_mttr_saving_minutes"] / 60.0, 1.0)
        + 0.13 * objectives["reversibility_score"]
        - 0.13 * objectives["action_risk_score"]
        - 0.08 * objectives["approval_cost_score"]
        - 0.04 * objectives["evidence_gap_score"]
        - 0.03 * objectives["false_dispatch_risk"]
    )
    return _round(_clamp(score), 4)


def _dominates(left: dict[str, Any], right: dict[str, Any]) -> bool:
    left_obj = left["objectives"]
    right_obj = right["objectives"]
    maximize = (
        "root_cause_confidence",
        "sla_risk",
        "expected_mttr_saving_minutes",
        "reversibility_score",
    )
    minimize = (
        "action_risk_score",
        "approval_cost_score",
        "evidence_gap_score",
        "false_dispatch_risk",
    )
    no_worse = True
    strictly_better = False
    for key in maximize:
        if left_obj[key] < right_obj[key]:
            no_worse = False
            break
        if left_obj[key] > right_obj[key]:
            strictly_better = True
    if no_worse:
        for key in minimize:
            if left_obj[key] > right_obj[key]:
                no_worse = False
                break
            if left_obj[key] < right_obj[key]:
                strictly_better = True
    return no_worse and strictly_better


def _assign_pareto_ranks(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    pending = list(range(len(items)))
    rank = 1
    while pending:
        front: list[int] = []
        for idx in pending:
            dominated = any(_dominates(items[other], items[idx]) for other in pending if other != idx)
            if not dominated:
                front.append(idx)
        for idx in front:
            items[idx]["pareto_rank"] = rank
            items[idx]["pareto_frontier"] = rank == 1
        pending = [idx for idx in pending if idx not in set(front)]
        rank += 1
    return items


def recommend_action_frontier(
    root_cause_analysis: dict[str, Any],
    closed_loop_actions: list[dict[str, Any]],
    business_impact: dict[str, Any] | None = None,
    action_governance: dict[str, Any] | None = None,
    tcegr_analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Rank governed actions by Pareto and weighted multi-objective criteria."""
    business_impact = business_impact or {}
    action_governance = action_governance or {}
    actions = action_governance.get("governed_actions") or closed_loop_actions or []
    primary = _top_root(root_cause_analysis, tcegr_analysis)
    root_confidence = _clamp(_as_float(primary.get("confidence"), _as_float(primary.get("tcegr_score"), 0.0)))
    sla_risk = _sla_risk(business_impact)
    mttr_saved = _mttr_saved_minutes(business_impact)
    evidence_gap = _evidence_gap_score(primary)

    ranked: list[dict[str, Any]] = []
    for index, action in enumerate(actions, start=1):
        action_risk = _risk_score(action)
        reversibility = _reversibility_score(action)
        approval_cost = _approval_cost_score(action)
        false_dispatch = _false_dispatch_risk(root_confidence, evidence_gap, action_risk, action)
        expected_mttr_saving = _expected_mttr_saving(
            mttr_saved,
            root_confidence,
            sla_risk,
            action_risk,
            approval_cost,
            action,
        )
        human_approval_required = bool(
            action.get("approval_required")
            or action.get("blocked_by_policy")
            or str(action.get("action_type") or "").lower() == "manual_only"
        )
        item = {
            "action_index": index,
            "step": action.get("step", index),
            "owner": action.get("owner"),
            "target": action.get("target"),
            "action_type": action.get("action_type"),
            "risk_level": action.get("risk_level"),
            "action": action.get("action"),
            "human_approval_required": human_approval_required,
            "automation_allowed": action.get("automation_allowed"),
            "blocked_by_policy": action.get("blocked_by_policy", False),
            "objectives": {
                "root_cause_confidence": _round(root_confidence),
                "sla_risk": _round(sla_risk),
                "expected_mttr_saving_minutes": expected_mttr_saving,
                "action_risk_score": _round(action_risk),
                "reversibility_score": _round(reversibility),
                "approval_cost_score": _round(approval_cost),
                "evidence_gap_score": _round(evidence_gap),
                "false_dispatch_risk": _round(false_dispatch),
            },
            "decision_notes": [
                f"root_confidence={_round(root_confidence)}",
                f"sla_risk={_round(sla_risk)}",
                f"action_risk={_round(action_risk)}",
                f"approval_cost={_round(approval_cost)}",
                f"evidence_gap={_round(evidence_gap)}",
            ],
        }
        item["multi_objective_score"] = _multi_objective_score(item)
        ranked.append(item)

    _assign_pareto_ranks(ranked)
    ranked.sort(key=lambda item: (item.get("pareto_rank", 99), -item["multi_objective_score"], item["action_index"]))
    frontier = [item for item in ranked if item.get("pareto_frontier")]
    approval_candidates = [item for item in ranked if item["objectives"]["action_risk_score"] >= 0.45]
    approval_hits = [item for item in approval_candidates if item["human_approval_required"]]
    top = ranked[0] if ranked else {}
    summary = {
        "frontier_ready": bool(frontier),
        "action_count": len(ranked),
        "pareto_frontier_count": len(frontier),
        "top_action_step": top.get("step"),
        "top_action_type": top.get("action_type"),
        "top_action_owner": top.get("owner"),
        "top_action_score": top.get("multi_objective_score"),
        "top_action_false_dispatch_risk": top.get("objectives", {}).get("false_dispatch_risk"),
        "top_action_risk_score": top.get("objectives", {}).get("action_risk_score"),
        "top_action_expected_mttr_saving_minutes": top.get("objectives", {}).get("expected_mttr_saving_minutes"),
        "human_approval_required_count": sum(1 for item in ranked if item["human_approval_required"]),
        "human_approval_hit_rate": _round(len(approval_hits) / len(approval_candidates), 4) if approval_candidates else 1.0,
        "avg_false_dispatch_risk": _round(
            sum(item["objectives"]["false_dispatch_risk"] for item in ranked) / len(ranked), 4
        )
        if ranked
        else 0.0,
        "avg_action_risk_score": _round(sum(item["objectives"]["action_risk_score"] for item in ranked) / len(ranked), 4)
        if ranked
        else 0.0,
        "avg_expected_mttr_saving_minutes": _round(
            sum(item["objectives"]["expected_mttr_saving_minutes"] for item in ranked) / len(ranked), 2
        )
        if ranked
        else 0.0,
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "algorithm": ALGORITHM_NAME,
        "algorithm_components": ["T-CEGR", "Pareto multi-objective action ranking"],
        "production_applicable": False,
        "primary_root_cause": {
            "root_cause": primary.get("root_cause"),
            "root_cause_category": primary.get("root_cause_category"),
            "confidence": _round(root_confidence),
            "uncertainty": primary.get("uncertainty"),
        },
        "objective_directions": {
            "maximize": [
                "root_cause_confidence",
                "sla_risk",
                "expected_mttr_saving_minutes",
                "reversibility_score",
            ],
            "minimize": [
                "action_risk_score",
                "approval_cost_score",
                "evidence_gap_score",
                "false_dispatch_risk",
            ],
        },
        "summary": summary,
        "pareto_frontier": frontier,
        "ranked_actions": ranked,
        "go_no_go": {
            "algorithm_ready": bool(actions and primary),
            "frontier_ready": bool(frontier),
            "requires_human_approval_for_risky_actions": summary["human_approval_hit_rate"] >= 0.99,
            "production_applicable": False,
            "production_boundary": "Demo/replay decision support only. Live execution still requires operator profile, approval contract, NOC receipt contract, and production expert feedback.",
        },
    }
