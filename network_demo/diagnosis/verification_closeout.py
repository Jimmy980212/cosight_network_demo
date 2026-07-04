from __future__ import annotations

from collections import Counter
from typing import Any


def _submission_ok(handoff_submission: dict[str, Any]) -> bool:
    return handoff_submission.get("status") in {"ok", "partial"} and int(handoff_submission.get("failed_count", 0) or 0) == 0


def _submission_ids_by_resource(handoff_submission: dict[str, Any]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = {}
    for result in handoff_submission.get("results", []) or []:
        if not isinstance(result, dict):
            continue
        resource = str(result.get("resource") or "")
        response = result.get("response", {})
        submission_ids = response.get("submission_ids", []) if isinstance(response, dict) else []
        if resource:
            ids[resource] = [str(item) for item in submission_ids]
    return ids


def _checkpoint_status(work_order: dict[str, Any] | None, submission_ready: bool) -> str:
    if not submission_ready:
        return "blocked_submission_failed"
    if not work_order:
        return "waiting_owner_execution"
    if work_order.get("blocked_by_policy") or work_order.get("action_type") == "manual_only":
        return "waiting_manual_execution_result"
    if work_order.get("approval_required"):
        return "waiting_approval_and_execution_result"
    return "ready_for_post_action_collection"


def _closeout_state(work_orders: list[dict[str, Any]], submission_ready: bool) -> str:
    if not submission_ready:
        return "blocked_submission_failed"
    if any(item.get("blocked_by_policy") or item.get("action_type") == "manual_only" for item in work_orders):
        return "pending_manual_owner_execution"
    if any(item.get("approval_required") for item in work_orders):
        return "pending_noc_bridge_approval"
    return "pending_post_action_observation"


def build_verification_closeout(
    noc_handoff: dict[str, Any],
    handoff_submission: dict[str, Any],
) -> dict[str, Any]:
    """Build post-handoff verification tasks and closeout/audit records."""

    incident = noc_handoff.get("incident_summary", {})
    incident_id = str(incident.get("incident_id") or "INC-UNKNOWN")
    verification_plan = [item for item in noc_handoff.get("verification_plan", []) if isinstance(item, dict)]
    work_orders = [item for item in noc_handoff.get("work_order_drafts", []) if isinstance(item, dict)]
    work_order_by_step = {
        int(item.get("source_action_step", index + 1) or index + 1): item
        for index, item in enumerate(work_orders)
    }
    submission_ready = _submission_ok(handoff_submission)
    submission_ids = _submission_ids_by_resource(handoff_submission)

    verification_results: list[dict[str, Any]] = []
    for index, checkpoint in enumerate(verification_plan, start=1):
        source_step = int(checkpoint.get("source_action_step", 0) or 0)
        work_order = work_order_by_step.get(source_step)
        verification_results.append(
            {
                "verification_result_id": f"VR-{incident_id.removeprefix('INC-')}-{index:02d}",
                "checkpoint_id": checkpoint.get("checkpoint_id"),
                "source_action_step": source_step,
                "work_order_id": work_order.get("work_order_id") if work_order else None,
                "metric": checkpoint.get("metric"),
                "owner": checkpoint.get("owner") or "监控值班",
                "status": _checkpoint_status(work_order, submission_ready),
                "result_state": "pending_external_evidence",
                "observation_window_minutes": checkpoint.get("observation_window_minutes", 5),
                "evidence_to_collect": checkpoint.get("evidence_to_collect", []),
                "pass_condition": "owner confirms action result and post-action evidence meets the metric condition.",
            }
        )

    checkpoint_ids_by_step: dict[int, list[str]] = {}
    for item in verification_results:
        step = int(item.get("source_action_step", 0) or 0)
        checkpoint_id = item.get("checkpoint_id")
        if checkpoint_id:
            checkpoint_ids_by_step.setdefault(step, []).append(str(checkpoint_id))

    ticket_closeout_actions: list[dict[str, Any]] = []
    work_order_submission_ids = submission_ids.get("work_orders", [])
    for index, work_order in enumerate(work_orders, start=1):
        step = int(work_order.get("source_action_step", index) or index)
        ticket_closeout_actions.append(
            {
                "closeout_id": f"CLOSE-{work_order.get('work_order_id', f'{incident_id}-{index:02d}')}",
                "work_order_id": work_order.get("work_order_id"),
                "submission_id": work_order_submission_ids[index - 1] if index <= len(work_order_submission_ids) else None,
                "status": "pending_verification" if submission_ready else "blocked_submission_failed",
                "owner": work_order.get("owner"),
                "required_checkpoint_ids": checkpoint_ids_by_step.get(step, []),
                "close_condition": "all linked verification checkpoints pass and owner acknowledgement is attached.",
            }
        )

    status_counts = dict(Counter(item["status"] for item in verification_results))
    audit_packet = noc_handoff.get("audit_packet", {})
    audit_packet_update = {
        "audit_packet_id": audit_packet.get("audit_packet_id"),
        "incident_id": incident_id,
        "status": "awaiting_verification_evidence" if submission_ready else "blocked_submission_failed",
        "records_added": ["handoff_submission_result", "verification_closeout_tasks", "ticket_closeout_actions"],
        "pending_records": ["owner_acknowledgement", "verification_result", "ticket_close_result"],
        "submission_status": handoff_submission.get("status"),
        "submission_mode": handoff_submission.get("mode"),
    }

    manual_or_approval_actions = sum(
        1
        for item in work_orders
        if item.get("blocked_by_policy") or item.get("action_type") == "manual_only" or item.get("approval_required")
    )
    closeout_state = _closeout_state(work_orders, submission_ready)
    closeout_summary = {
        "verification_result_count": len(verification_results),
        "ticket_closeout_action_count": len(ticket_closeout_actions),
        "audit_packet_update_ready": True,
        "submission_ready": submission_ready,
        "manual_or_approval_action_count": manual_or_approval_actions,
        "ready_for_auto_closure": submission_ready and manual_or_approval_actions == 0,
        "closeout_state": closeout_state,
        "verification_status_counts": status_counts,
    }

    return {
        "mode": "verification_replay",
        "status": "ready" if submission_ready else "needs_attention",
        "incident_id": incident_id,
        "closeout_state": closeout_state,
        "verification_results": verification_results,
        "ticket_closeout_actions": ticket_closeout_actions,
        "audit_packet_update": audit_packet_update,
        "closeout_summary": closeout_summary,
    }
