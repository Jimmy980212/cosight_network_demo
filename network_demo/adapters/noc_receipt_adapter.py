from __future__ import annotations

import json
import os
import urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Any

from network_demo.adapters.integration_profile import (
    build_endpoint_url,
    profile_auth_headers,
    profile_endpoint_url,
    profile_file_path,
    profile_value,
)
from network_demo.runtime_paths import runtime_data_dir


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECEIPT_PATH = runtime_data_dir() / "noc_receipts.json"


def get_receipt_mode() -> str:
    configured = os.getenv("NETWORK_DEMO_RECEIPT_MODE", "").strip().lower()
    if configured:
        return configured
    return str(profile_value("receipt", "mode", "disabled")).strip().lower() or "disabled"


def apply_noc_receipts(
    noc_handoff: dict[str, Any],
    verification_closeout: dict[str, Any],
) -> dict[str, Any]:
    """Apply external NOC/ticket/verification receipts to a closeout view.

    The default mode is disabled so the main workflow does not pretend that
    risky network-changing actions were executed. Set NETWORK_DEMO_RECEIPT_MODE
    to replay_json or real_api to validate post-action callbacks.
    """

    incident_id = _incident_id(noc_handoff, verification_closeout)
    mode = get_receipt_mode()
    if mode in {"off", "disabled", "none"}:
        return {
            "mode": mode,
            "status": "skipped",
            "incident_id": incident_id,
            "applied_count": 0,
            "reason": "NETWORK_DEMO_RECEIPT_MODE disabled NOC receipt replay.",
        }

    try:
        receipt_payload = _load_receipt_payload(mode, incident_id)
    except Exception as exc:
        return {
            "mode": mode,
            "status": "failed",
            "incident_id": incident_id,
            "applied_count": 0,
            "error": str(exc),
        }

    if not receipt_payload:
        return {
            "mode": mode,
            "status": "missing",
            "incident_id": incident_id,
            "applied_count": 0,
            "reason": "No receipt payload matched the incident.",
        }

    return _apply_receipt_payload(mode, incident_id, verification_closeout, receipt_payload)


def _load_receipt_payload(mode: str, incident_id: str) -> dict[str, Any] | None:
    if mode in {"replay", "replay_json", "json", "local_json"}:
        configured_path = os.getenv("NETWORK_DEMO_RECEIPT_PATH", "").strip()
        path = Path(configured_path) if configured_path else (profile_file_path("receipt", "path") or DEFAULT_RECEIPT_PATH)
        payload = json.loads(path.read_text(encoding="utf-8"))
        return _select_incident_payload(payload, incident_id)
    if mode in {"real", "real_api", "api", "http"}:
        endpoint = _receipt_endpoint(incident_id)
        if not endpoint:
            raise ValueError("NOC receipt endpoint is not configured.")
        return _get_json(endpoint)
    raise ValueError("Unsupported NETWORK_DEMO_RECEIPT_MODE. Use replay_json, real_api, or disabled.")


def _select_incident_payload(payload: Any, incident_id: str) -> dict[str, Any] | None:
    if isinstance(payload, dict) and payload.get("incident_id") == incident_id:
        return payload
    if isinstance(payload, dict):
        receipts = payload.get("receipts", [])
    elif isinstance(payload, list):
        receipts = payload
    else:
        receipts = []
    for item in receipts:
        if isinstance(item, dict) and item.get("incident_id") == incident_id:
            return item
    return None


def _receipt_endpoint(incident_id: str) -> str | None:
    configured = os.getenv("NETWORK_DEMO_RECEIPT_URL", "").strip()
    if configured:
        return configured.replace("{incident_id}", incident_id)
    profile_url = str(profile_value("receipt", "url", "") or "").strip()
    if profile_url:
        base_url = os.getenv("NETWORK_DEMO_RECEIPT_BASE_URL", "").strip() or str(profile_value("receipt", "base_url", "")).strip()
        return build_endpoint_url(profile_url.replace("{incident_id}", incident_id), base_url)
    base_url = os.getenv("NETWORK_DEMO_RECEIPT_BASE_URL", "").strip() or str(profile_value("receipt", "base_url", "")).strip()
    endpoint = profile_endpoint_url("receipt", "incident_receipts")
    if endpoint:
        return build_endpoint_url(endpoint.replace("{incident_id}", incident_id), base_url)
    if not base_url:
        return None
    return f"{base_url.rstrip('/')}/incident-receipts/{incident_id}"


def _get_json(endpoint: str) -> dict[str, Any]:
    request = urllib.request.Request(endpoint, method="GET")
    request.add_header("Accept", "application/json")
    _add_headers(request)
    timeout = float(
        os.getenv("NETWORK_DEMO_RECEIPT_TIMEOUT_SECONDS", "").strip()
        or profile_value("receipt", "timeout_seconds", "5")
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        text = response.read().decode("utf-8")
    payload = json.loads(text or "{}")
    if not isinstance(payload, dict):
        raise ValueError("NOC receipt API response must be a JSON object.")
    return payload


def _add_headers(request: urllib.request.Request) -> None:
    for key, value in profile_auth_headers("receipt").items():
        request.add_header(key, value)
    token = os.getenv("NETWORK_DEMO_RECEIPT_TOKEN", "").strip()
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    api_key = os.getenv("NETWORK_DEMO_RECEIPT_API_KEY", "").strip()
    if api_key:
        header = os.getenv("NETWORK_DEMO_RECEIPT_API_KEY_HEADER", "X-API-Key").strip() or "X-API-Key"
        request.add_header(header, api_key)
    custom_headers = os.getenv("NETWORK_DEMO_RECEIPT_HEADERS_JSON", "").strip()
    if custom_headers:
        headers = json.loads(custom_headers)
        if not isinstance(headers, dict):
            raise ValueError("NETWORK_DEMO_RECEIPT_HEADERS_JSON must be a JSON object.")
        for key, value in headers.items():
            if value is not None:
                request.add_header(str(key), str(value))


def _apply_receipt_payload(
    mode: str,
    incident_id: str,
    verification_closeout: dict[str, Any],
    receipt_payload: dict[str, Any],
) -> dict[str, Any]:
    verification_results = deepcopy(verification_closeout.get("verification_results", []))
    ticket_closeout_actions = deepcopy(verification_closeout.get("ticket_closeout_actions", []))
    audit_packet_update = deepcopy(verification_closeout.get("audit_packet_update", {}))

    work_order_receipts = {
        str(item.get("work_order_id")): item
        for item in receipt_payload.get("work_order_receipts", [])
        if isinstance(item, dict) and item.get("work_order_id")
    }
    approval_receipts = {
        str(item.get("approval_id")): item
        for item in receipt_payload.get("approval_receipts", [])
        if isinstance(item, dict) and item.get("approval_id")
    }
    approval_receipts_by_work_order = {
        str(item.get("work_order_id")): item
        for item in receipt_payload.get("approval_receipts", [])
        if isinstance(item, dict) and item.get("work_order_id")
    }
    verification_receipts = _verification_receipt_index(receipt_payload.get("verification_receipts", []))
    approval_decision_counts = _approval_decision_counts(approval_receipts.values())
    approval_rejected = approval_decision_counts.get("rejected", 0)
    approval_needs_evidence = approval_decision_counts.get("needs_evidence", 0)

    verification_pass = 0
    verification_fail = 0
    verification_pending = 0
    execution_state_counts = {
        "executed": 0,
        "timeout": 0,
        "failed": 0,
        "partial": 0,
        "pending": 0,
        "missing": 0,
        "other": 0,
    }
    execution_missing_after_approval = 0
    for item in verification_results:
        work_order_id = str(item.get("work_order_id") or "")
        approval_receipt = approval_receipts_by_work_order.get(work_order_id)
        approval_state = _approval_state(approval_receipt)
        receipt = _matching_verification_receipt(item, verification_receipts)
        if not receipt:
            if approval_state in {"rejected", "needs_evidence"}:
                item.update(
                    {
                        "status": "approval_rejected" if approval_state == "rejected" else "needs_evidence",
                        "result_state": "blocked_by_approval" if approval_state == "rejected" else "awaiting_supplemental_evidence",
                        "receipt_id": approval_receipt.get("receipt_id") if approval_receipt else None,
                        "external_system": approval_receipt.get("source_system") if approval_receipt else None,
                        "evidence_refs": approval_receipt.get("evidence_refs", []) if approval_receipt else [],
                    }
                )
            verification_pending += 1
            continue
        result_state = str(receipt.get("result_state") or "").lower()
        item.update(
            {
                "status": "verified_passed" if result_state in {"pass", "passed", "ok"} else "verified_failed",
                "result_state": "passed" if result_state in {"pass", "passed", "ok"} else "failed",
                "receipt_id": receipt.get("receipt_id"),
                "collected_at": receipt.get("collected_at"),
                "metric_value": receipt.get("metric_value"),
                "evidence_refs": receipt.get("evidence_refs", []),
                "external_system": receipt.get("source_system"),
            }
        )
        if item["result_state"] == "passed":
            verification_pass += 1
        else:
            verification_fail += 1

    passed_checkpoint_ids = {
        str(item.get("checkpoint_id"))
        for item in verification_results
        if item.get("checkpoint_id") and item.get("result_state") == "passed"
    }
    close_ready = 0
    for item in ticket_closeout_actions:
        work_order_id = str(item.get("work_order_id") or "")
        has_work_order_receipt = work_order_id in work_order_receipts
        receipt = work_order_receipts.get(work_order_id, {})
        approval_receipt = approval_receipts_by_work_order.get(work_order_id)
        approval_state = _approval_state(approval_receipt)
        required_checkpoint_ids = {str(value) for value in item.get("required_checkpoint_ids", [])}
        all_verification_passed = required_checkpoint_ids.issubset(passed_checkpoint_ids)
        owner_ack = bool(receipt.get("owner_acknowledgement"))
        execution_state = _execution_state(receipt if has_work_order_receipt else None)
        execution_state_counts[execution_state if execution_state in execution_state_counts else "other"] += 1
        if approval_state == "approved" and not has_work_order_receipt:
            execution_missing_after_approval += 1
        executed = execution_state == "executed"
        ready = (
            approval_state not in {"rejected", "needs_evidence"}
            and all_verification_passed
            and owner_ack
            and executed
            and verification_fail == 0
        )
        status = "close_ready" if ready else "pending_external_receipt"
        if approval_state == "rejected":
            status = "approval_rejected"
        elif approval_state == "needs_evidence":
            status = "needs_evidence"
        elif approval_state == "approved" and not has_work_order_receipt:
            status = "execution_receipt_missing"
        elif execution_state == "timeout":
            status = "external_work_order_timeout"
        elif execution_state == "failed":
            status = "execution_failed"
        elif execution_state == "partial":
            status = "execution_partial"
        elif execution_state == "pending":
            status = "execution_pending"
        elif executed and owner_ack and not all_verification_passed:
            status = "verification_pending"
        item.update(
            {
                "external_ticket_id": receipt.get("external_ticket_id"),
                "approval_receipt_id": approval_receipt.get("receipt_id") if approval_receipt else None,
                "approval_decision": approval_receipt.get("decision") if approval_receipt else None,
                "approval_note": approval_receipt.get("approval_note") if approval_receipt else None,
                "execution_status": receipt.get("execution_status") or receipt.get("status"),
                "execution_state": execution_state,
                "owner_acknowledgement": owner_ack,
                "owner_acknowledged_at": receipt.get("owner_acknowledged_at"),
                "status": status,
            }
        )
        if ready:
            close_ready += 1

    all_close_ready = bool(ticket_closeout_actions) and close_ready == len(ticket_closeout_actions)
    if approval_rejected:
        closeout_state = "approval_rejected"
    elif approval_needs_evidence:
        closeout_state = "needs_evidence"
    elif verification_fail:
        closeout_state = "verification_failed"
    elif execution_state_counts["timeout"]:
        closeout_state = "external_work_order_timeout"
    elif execution_state_counts["failed"]:
        closeout_state = "execution_failed"
    elif execution_missing_after_approval:
        closeout_state = "execution_missing"
    elif execution_state_counts["partial"]:
        closeout_state = "execution_partial"
    elif execution_state_counts["pending"]:
        closeout_state = "execution_pending"
    elif verification_pending:
        closeout_state = "verification_pending"
    elif all_close_ready:
        closeout_state = "close_ready"
    else:
        closeout_state = "receipt_partial"
    audit_status, pending_records = _audit_status(closeout_state)
    audit_packet_update.update(
        {
            "status": audit_status,
            "records_added": sorted(set(audit_packet_update.get("records_added", []) + ["external_noc_receipts"])),
            "pending_records": pending_records,
            "receipt_mode": mode,
            "receipt_status": "applied",
            "closeout_state": closeout_state,
        }
    )

    applied_count = len(work_order_receipts) + len(approval_receipts) + len(verification_receipts)
    return {
        "mode": mode,
        "status": "applied",
        "incident_id": incident_id,
        "applied_count": applied_count,
        "work_order_receipt_count": len(work_order_receipts),
        "approval_receipt_count": len(approval_receipts),
        "verification_receipt_count": len(verification_receipts),
        "closeout_state": closeout_state,
        "updated_verification_results": verification_results,
        "updated_ticket_closeout_actions": ticket_closeout_actions,
        "audit_packet_update": audit_packet_update,
        "receipt_summary": {
            "verification_pass_count": verification_pass,
            "verification_fail_count": verification_fail,
            "verification_pending_count": verification_pending,
            "ticket_close_ready_count": close_ready,
            "ticket_closeout_action_count": len(ticket_closeout_actions),
            "ready_for_ticket_closure": all_close_ready,
            "approval_approved_count": approval_decision_counts.get("approved", 0),
            "approval_rejected_count": approval_rejected,
            "approval_needs_evidence_count": approval_needs_evidence,
            "approval_decisions": {
                key: value.get("decision")
                for key, value in approval_receipts.items()
            },
            "execution_state_counts": execution_state_counts,
            "execution_timeout_count": execution_state_counts["timeout"],
            "execution_failed_count": execution_state_counts["failed"],
            "execution_partial_count": execution_state_counts["partial"],
            "execution_pending_count": execution_state_counts["pending"],
            "execution_missing_after_approval_count": execution_missing_after_approval,
        },
    }


def _execution_state(receipt: dict[str, Any] | None) -> str:
    if not isinstance(receipt, dict):
        return "missing"
    value = str(receipt.get("execution_status") or receipt.get("status") or "").strip().lower()
    if value in {"executed", "observed", "closed", "verified", "complete", "completed", "success", "succeeded"}:
        return "executed"
    if value in {"timeout", "timed_out", "expired", "sla_timeout", "no_response"}:
        return "timeout"
    if value in {"failed", "failure", "error", "errored", "cancelled", "canceled", "aborted"}:
        return "failed"
    if value in {"partial", "partially_executed", "partial_success", "partially_completed"}:
        return "partial"
    if value in {"pending", "queued", "running", "in_progress", "submitted", "accepted", "scheduled", "delayed"}:
        return "pending"
    return value or "missing"


def _approval_state(receipt: dict[str, Any] | None) -> str:
    if not isinstance(receipt, dict):
        return "missing"
    value = str(receipt.get("decision") or receipt.get("status") or receipt.get("outcome") or "").strip().lower()
    if value in {"approved", "approve", "pass", "passed", "ok"}:
        return "approved"
    if value in {"rejected", "reject", "denied", "deny", "declined", "not_approved"}:
        return "rejected"
    if value in {
        "needs_evidence",
        "need_evidence",
        "more_evidence",
        "pending_evidence",
        "requires_evidence",
        "supplement_required",
        "supplemental_evidence_required",
    }:
        return "needs_evidence"
    return value or "missing"


def _approval_decision_counts(receipts: Any) -> dict[str, int]:
    counts = {"approved": 0, "rejected": 0, "needs_evidence": 0, "other": 0}
    for receipt in receipts:
        state = _approval_state(receipt)
        if state in counts:
            counts[state] += 1
        else:
            counts["other"] += 1
    return counts


def _audit_status(closeout_state: str) -> tuple[str, list[str]]:
    if closeout_state == "close_ready":
        return "close_ready", []
    if closeout_state == "approval_rejected":
        return "approval_rejected", ["approval_resolution_or_replan"]
    if closeout_state == "needs_evidence":
        return "needs_evidence", ["supplemental_evidence"]
    if closeout_state == "verification_failed":
        return "verification_failed", ["failed_verification_followup"]
    if closeout_state == "external_work_order_timeout":
        return "external_work_order_timeout", ["external_work_order_timeout_followup"]
    if closeout_state == "execution_failed":
        return "execution_failed", ["failed_execution_followup"]
    if closeout_state == "execution_missing":
        return "execution_missing", ["missing_execution_receipt"]
    if closeout_state == "execution_partial":
        return "execution_partial", ["partial_execution_followup"]
    if closeout_state == "execution_pending":
        return "execution_pending", ["pending_execution_receipt"]
    if closeout_state == "verification_pending":
        return "verification_pending", ["delayed_verification_evidence"]
    return "awaiting_external_receipts", ["missing_or_failed_external_receipts"]


def _verification_receipt_index(receipts: Any) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    if not isinstance(receipts, list):
        return indexed
    for item in receipts:
        if not isinstance(item, dict):
            continue
        for key in ("verification_result_id", "checkpoint_id"):
            value = item.get(key)
            if value:
                indexed[str(value)] = item
    return indexed


def _matching_verification_receipt(
    verification_result: dict[str, Any],
    receipts: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    for key in ("verification_result_id", "checkpoint_id"):
        value = verification_result.get(key)
        if value and str(value) in receipts:
            return receipts[str(value)]
    return None


def _incident_id(noc_handoff: dict[str, Any], verification_closeout: dict[str, Any]) -> str:
    return str(
        noc_handoff.get("incident_summary", {}).get("incident_id")
        or verification_closeout.get("incident_id")
        or "INC-UNKNOWN"
    )
