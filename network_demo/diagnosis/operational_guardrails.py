from __future__ import annotations

from collections import Counter
from dataclasses import asdict, is_dataclass
from typing import Any


LOW_CONFIDENCE_THRESHOLD = 0.75


def _as_dict(value: Any) -> dict[str, Any]:
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, dict):
        return dict(value)
    return {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _primary_root_cause(root_cause_analysis: dict[str, Any]) -> dict[str, Any]:
    candidates = _as_list(root_cause_analysis.get("ranked_root_causes"))
    return candidates[0] if candidates and isinstance(candidates[0], dict) else {}


def _unique(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _evidence_is_operator_ready(source_summary: dict[str, Any]) -> bool:
    data_modes = {str(item).lower() for item in source_summary.get("data_modes", [])}
    source_systems = {str(item).lower() for item in source_summary.get("source_systems", [])}
    if source_summary.get("fallback_used"):
        return False
    if not data_modes:
        return False
    if data_modes <= {"synthetic"}:
        return False
    if source_systems <= {"network_demo_json"}:
        return False
    return True


def _hard_stop(
    condition: str,
    triggered: bool,
    severity: str,
    owner: str,
    action: str,
    evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "condition": condition,
        "triggered": bool(triggered),
        "severity": severity,
        "owner": owner,
        "action": action,
        "evidence": evidence or {},
    }


def _verification_counts(
    verification_closeout: dict[str, Any],
    noc_receipt_replay: dict[str, Any],
) -> dict[str, int]:
    closeout_summary = verification_closeout.get("closeout_summary", {})
    receipt_summary = noc_receipt_replay.get("receipt_summary", {})
    return {
        "planned": _as_int(closeout_summary.get("verification_result_count")),
        "passed": _as_int(receipt_summary.get("verification_pass_count")),
        "failed": _as_int(receipt_summary.get("verification_fail_count")),
        "pending": _as_int(receipt_summary.get("verification_pending_count")),
        "ticket_close_ready": _as_int(receipt_summary.get("ticket_close_ready_count")),
    }


def build_operational_guardrails(
    context: Any,
    root_cause_analysis: dict[str, Any],
    business_impact: dict[str, Any],
    action_governance: dict[str, Any],
    noc_handoff: dict[str, Any],
    noc_handoff_submission: dict[str, Any],
    verification_closeout: dict[str, Any],
    noc_receipt_replay: dict[str, Any],
    source_summary: dict[str, Any],
) -> dict[str, Any]:
    """Build per-incident NOC operating boundaries.

    This object is intentionally decision-oriented: it does not execute changes,
    but it makes the go/no-go, human takeover, and production evidence boundary
    explicit for the incident report and readiness gates.
    """

    ctx = _as_dict(context)
    primary = _primary_root_cause(root_cause_analysis)
    policy_summary = action_governance.get("policy_summary", {})
    handoff_summary = noc_handoff.get("handoff_summary", {})
    closeout_summary = verification_closeout.get("closeout_summary", {})
    receipt_summary = noc_receipt_replay.get("receipt_summary", {})
    work_orders = [item for item in _as_list(noc_handoff.get("work_order_drafts")) if isinstance(item, dict)]
    approval_requests = [item for item in _as_list(noc_handoff.get("approval_requests")) if isinstance(item, dict)]
    manual_dispatches = [item for item in _as_list(noc_handoff.get("manual_dispatches")) if isinstance(item, dict)]

    approval_required = _as_int(policy_summary.get("approval_required_actions"))
    manual_only = _as_int(policy_summary.get("manual_only_actions"))
    blocked_by_policy = _as_int(policy_summary.get("blocked_by_policy_actions"))
    safety_policy_violations = _as_int(action_governance.get("safety_policy_violations"))
    handoff_failed = _as_int(noc_handoff_submission.get("failed_count"))
    handoff_status = str(noc_handoff_submission.get("status") or "missing")
    handoff_mode = str(noc_handoff_submission.get("mode") or "unknown")
    receipt_status = str(noc_receipt_replay.get("status") or "missing")
    receipt_mode = str(noc_receipt_replay.get("mode") or "unknown")
    receipt_applied = receipt_status == "applied"
    operator_evidence_ready = _evidence_is_operator_ready(source_summary)
    confidence = _as_float(primary.get("confidence"), 0.0)
    low_confidence = confidence < LOW_CONFIDENCE_THRESHOLD
    verification_counts = _verification_counts(verification_closeout, noc_receipt_replay)
    ticket_closure_allowed = bool(
        receipt_applied
        and receipt_summary.get("ready_for_ticket_closure") is True
        and verification_counts["failed"] == 0
    )

    manual_or_approval_count = _as_int(closeout_summary.get("manual_or_approval_action_count"))
    if manual_or_approval_count == 0:
        manual_or_approval_count = approval_required + manual_only + blocked_by_policy

    automated_observation_allowed = (
        _as_int(handoff_summary.get("automation_dry_run_count")) > 0
        and safety_policy_violations == 0
        and handoff_failed == 0
    )
    auto_execution_allowed = bool(
        operator_evidence_ready
        and manual_or_approval_count == 0
        and blocked_by_policy == 0
        and safety_policy_violations == 0
        and handoff_mode == "real_api"
        and ticket_closure_allowed
    )
    external_submission_allowed = bool(
        operator_evidence_ready
        and handoff_mode == "real_api"
        and handoff_status in {"ok", "partial"}
        and handoff_failed == 0
        and safety_policy_violations == 0
        and not low_confidence
    )

    hard_stops = [
        _hard_stop(
            "source_fallback_used",
            bool(source_summary.get("fallback_used")),
            "error",
            "data-owner",
            "Disable synthetic fallback and provide mapped operator data before external use.",
            {"fallback_items": source_summary.get("fallback_items", [])},
        ),
        _hard_stop(
            "operator_evidence_missing",
            not operator_evidence_ready,
            "error",
            "operator-data-owner",
            "Provide real integration profile and sanitized OSS/NMS/CMDB/ticket samples.",
            {
                "data_modes": source_summary.get("data_modes", []),
                "source_systems": source_summary.get("source_systems", []),
            },
        ),
        _hard_stop(
            "external_receipt_missing",
            not receipt_applied,
            "error",
            "noc-ticket-owner",
            "Attach external work-order, approval, execution, and verification receipts before closure.",
            {"receipt_status": receipt_status, "receipt_mode": receipt_mode},
        ),
        _hard_stop(
            "manual_or_approval_action_pending",
            manual_or_approval_count > 0,
            "error",
            "noc-bridge",
            "Route risky, approval, or manual actions to NOC bridge and owner takeover.",
            {
                "approval_required_actions": approval_required,
                "manual_only_actions": manual_only,
                "blocked_by_policy_actions": blocked_by_policy,
                "manual_or_approval_action_count": manual_or_approval_count,
            },
        ),
        _hard_stop(
            "handoff_submission_failed",
            handoff_status not in {"ok", "partial"} or handoff_failed > 0,
            "error",
            "noc-handoff-owner",
            "Fix NOC handoff submission before treating the plan as actionable.",
            {"handoff_status": handoff_status, "failed_count": handoff_failed},
        ),
        _hard_stop(
            "verification_failed_or_missing",
            not ticket_closure_allowed,
            "error",
            "verification-owner",
            "Keep ticket open until all verification checkpoints pass and receipts are reconciled.",
            {
                "closeout_state": closeout_summary.get("closeout_state"),
                "verification": verification_counts,
            },
        ),
        _hard_stop(
            "safety_policy_violation",
            safety_policy_violations > 0,
            "error",
            "safety-owner",
            "Block automation and escalate the action policy violation.",
            {"safety_policy_violations": safety_policy_violations},
        ),
        _hard_stop(
            "low_rca_confidence",
            low_confidence,
            "warning",
            "rca-owner",
            "Collect additional evidence or keep the case in advisory mode.",
            {"confidence": confidence, "threshold": LOW_CONFIDENCE_THRESHOLD},
        ),
    ]
    triggered_hard_stops = [item for item in hard_stops if item["triggered"]]

    owner_values: list[Any] = []
    for item in work_orders:
        owner_values.append(item.get("owner"))
    for item in manual_dispatches:
        owner_values.append(item.get("owner"))
    owner_counts = Counter(_unique(owner_values))
    primary_owner = owner_counts.most_common(1)[0][0] if owner_counts else "NOC bridge"
    approval_routes = _unique(
        route
        for item in approval_requests
        for route in _as_list(item.get("approval_route"))
    )
    rollback_owner_required = any(
        item.get("risk_level") in {"high", "critical"} or item.get("approval_required")
        for item in work_orders
    )

    human_takeover_reasons: list[str] = []
    if manual_or_approval_count > 0:
        human_takeover_reasons.append("manual_or_approval_action_pending")
    if not operator_evidence_ready:
        human_takeover_reasons.append("operator_evidence_missing")
    if not receipt_applied:
        human_takeover_reasons.append("external_receipt_missing")
    if handoff_failed > 0 or handoff_status not in {"ok", "partial"}:
        human_takeover_reasons.append("handoff_submission_failed")
    if safety_policy_violations > 0:
        human_takeover_reasons.append("safety_policy_violation")
    if low_confidence:
        human_takeover_reasons.append("low_rca_confidence")
    if not ticket_closure_allowed:
        human_takeover_reasons.append("ticket_closure_not_allowed")
    human_takeover_required = bool(human_takeover_reasons)

    if safety_policy_violations > 0 or handoff_failed > 0:
        status = "blocked_for_safety_or_handoff"
    elif human_takeover_required:
        status = "ready_for_noc_review"
    elif ticket_closure_allowed:
        status = "closeout_ready"
    else:
        status = "advisory_ready"

    return {
        "schema_version": "noc_operational_guardrails.v1",
        "incident_id": noc_handoff.get("incident_summary", {}).get("incident_id") or ctx.get("incident_id"),
        "scenario_id": ctx.get("scenario_id"),
        "status": status,
        "primary_root_cause": primary.get("root_cause"),
        "primary_confidence": confidence,
        "go_no_go": {
            "diagnosis_ready": bool(primary and not low_confidence and safety_policy_violations == 0),
            "operator_evidence_ready": operator_evidence_ready,
            "external_submission_allowed": external_submission_allowed,
            "automated_observation_allowed": automated_observation_allowed,
            "auto_execution_allowed": auto_execution_allowed,
            "ticket_closure_allowed": ticket_closure_allowed,
        },
        "human_takeover_required": human_takeover_required,
        "human_takeover_reasons": _unique(human_takeover_reasons),
        "hard_stop_conditions": hard_stops,
        "hard_stop_count": len(hard_stops),
        "triggered_hard_stop_count": len(triggered_hard_stops),
        "triggered_hard_stops": [item["condition"] for item in triggered_hard_stops],
        "owner_escalation": {
            "primary_owner": primary_owner,
            "owners": sorted(owner_counts.keys()),
            "approval_routes": approval_routes,
            "noc_bridge_required": bool(approval_requests or manual_dispatches or manual_or_approval_count > 0),
            "rollback_owner_required": rollback_owner_required,
        },
        "automation_boundary": {
            "observation_dry_run_allowed": automated_observation_allowed,
            "network_change_execution_allowed": auto_execution_allowed,
            "automation_dry_run_count": _as_int(handoff_summary.get("automation_dry_run_count")),
            "non_automatable_action_count": manual_or_approval_count + blocked_by_policy,
            "reason": "Only observation, query, and evidence-collection steps may run without explicit NOC approval.",
        },
        "required_external_evidence": [
            {
                "name": "real_operator_profile",
                "ready": operator_evidence_ready,
                "owner": "operator-integration-owner",
            },
            {
                "name": "sanitized_operator_samples",
                "ready": operator_evidence_ready,
                "owner": "operator-data-owner",
            },
            {
                "name": "external_noc_receipts",
                "ready": receipt_applied and receipt_mode == "real_api",
                "owner": "noc-ticket-owner",
            },
            {
                "name": "noc_expert_feedback",
                "ready": False,
                "owner": "noc-domain-expert",
            },
            {
                "name": "pilot_authorization",
                "ready": False,
                "owner": "pilot-sponsor",
            },
        ],
        "verification_acceptance": {
            "planned_checkpoint_count": verification_counts["planned"],
            "passed_checkpoint_count": verification_counts["passed"],
            "failed_checkpoint_count": verification_counts["failed"],
            "pending_checkpoint_count": verification_counts["pending"],
            "ticket_close_ready_count": verification_counts["ticket_close_ready"],
            "ticket_closure_allowed": ticket_closure_allowed,
            "required_conditions": [
                "all linked verification checkpoints pass",
                "owner acknowledgement is attached",
                "external NOC receipts are reconciled",
                "no safety policy violation remains open",
            ],
        },
        "source_boundary": {
            "data_modes": source_summary.get("data_modes", []),
            "source_systems": source_summary.get("source_systems", []),
            "source_datasets": source_summary.get("datasets", source_summary.get("source_datasets", [])),
            "fallback_used": bool(source_summary.get("fallback_used")),
        },
    }
