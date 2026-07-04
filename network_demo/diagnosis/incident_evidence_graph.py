from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any


EVIDENCE_DOMAIN_KEYS = {
    "kpi": ("kpi_summary", "kpi_anomalies", "baseline_comparison", "degraded_cells"),
    "alarm": ("active_alarms", "alarm_history", "alarm_timeline", "alarm_correlation", "alarm_rules"),
    "topology": ("cell_topology", "service_chain", "ne_dependency", "impacted_services", "degraded_paths"),
    "config": ("config_evidence", "config_snapshots", "config_diff", "change_records", "incident_change_correlation", "risk_changes"),
    "ticket": ("ticket_evidence", "tickets", "complaints", "incident_ticket_correlation", "dispatch_actions", "recovery_verification"),
    "knowledge": ("knowledge_evidence",),
    "business_impact": ("business_impact",),
    "action_governance": ("action_governance",),
}


def _as_dict(value: Any) -> dict[str, Any]:
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, dict):
        return value
    return {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _compact(value: Any, fallback: str = "unknown") -> str:
    text = str(value if value not in (None, "") else fallback)
    compacted = "".join(ch.lower() if ch.isalnum() else "-" for ch in text).strip("-")
    while "--" in compacted:
        compacted = compacted.replace("--", "-")
    return compacted or fallback


def _count_records(value: Any) -> int:
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict):
        for key in (
            "items",
            "records",
            "anomalies",
            "alarms",
            "events",
            "tickets",
            "complaints",
            "paths",
            "services",
            "changes",
            "similar_cases",
            "playbooks",
            "governed_actions",
        ):
            child = value.get(key)
            if isinstance(child, list):
                return len(child)
        return 1 if value else 0
    return 0


def _first_present(values: list[Any]) -> Any:
    for value in values:
        if value not in (None, "", [], {}):
            return value
    return None


def build_incident_evidence_graph(
    context: Any,
    evidence: dict[str, Any],
    root_cause_analysis: dict[str, Any],
    closed_loop_actions: list[dict[str, Any]],
    noc_handoff: dict[str, Any],
    verification_closeout: dict[str, Any],
    noc_receipt_replay: dict[str, Any],
    operational_guardrails: dict[str, Any],
    trace: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a deterministic incident graph for audit and NOC handoff.

    The graph is intentionally compact: it links the incident to evidence
    domains, ranked root causes, counter-evidence, governed actions, work
    orders, verification checkpoints, external receipts, and guardrails.
    """

    ctx = _as_dict(context)
    scenario_id = str(ctx.get("scenario_id") or "UNKNOWN")
    incident_id = str(
        ctx.get("incident_id")
        or noc_handoff.get("incident_summary", {}).get("incident_id")
        or verification_closeout.get("incident_id")
        or f"INC-{scenario_id}"
    )
    nodes_by_id: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    edge_keys: set[tuple[str, str, str]] = set()

    def add_node(node_id: str, node_type: str, domain: str, **attrs: Any) -> str:
        if node_id in nodes_by_id:
            nodes_by_id[node_id].update({key: value for key, value in attrs.items() if value not in (None, "", [], {})})
            return node_id
        node = {
            "id": node_id,
            "type": node_type,
            "domain": domain,
        }
        node.update({key: value for key, value in attrs.items() if value not in (None, "", [], {})})
        nodes_by_id[node_id] = node
        return node_id

    def add_edge(source: str, target: str, edge_type: str, **attrs: Any) -> None:
        if source not in nodes_by_id or target not in nodes_by_id:
            return
        key = (source, target, edge_type)
        if key in edge_keys:
            return
        edge_keys.add(key)
        edge = {
            "source": source,
            "target": target,
            "type": edge_type,
        }
        edge.update({item_key: value for item_key, value in attrs.items() if value not in (None, "", [], {})})
        edges.append(edge)

    incident_node = add_node(
        f"incident:{_compact(incident_id)}",
        "incident",
        "context",
        incident_id=incident_id,
        scenario_id=scenario_id,
        cell_id=ctx.get("cell_id"),
        site_id=ctx.get("site_id"),
        ne_id=ctx.get("ne_id"),
        service=ctx.get("service"),
        incident_time=ctx.get("incident_time"),
        start_time=ctx.get("start_time"),
        end_time=ctx.get("end_time"),
    )

    evidence_nodes: dict[str, str] = {}
    for domain, keys in EVIDENCE_DOMAIN_KEYS.items():
        present_keys = [key for key in keys if key in evidence and evidence.get(key) not in (None, {}, [])]
        if not present_keys:
            continue
        record_count = sum(_count_records(evidence.get(key)) for key in present_keys)
        node_id = add_node(
            f"evidence:{domain}",
            "evidence_domain",
            domain,
            evidence_keys=present_keys,
            record_count=record_count,
            tool_calls=sum(1 for item in trace if str(item.get("server", "")).startswith("network") and domain in str(item.get("server", ""))),
        )
        evidence_nodes[domain] = node_id
        add_edge(incident_node, node_id, "has_evidence")

    root_cause_nodes: list[str] = []
    root_causes = [
        item
        for item in _as_list(root_cause_analysis.get("ranked_root_causes"))
        if isinstance(item, dict)
    ]
    for index, candidate in enumerate(root_causes, start=1):
        category = str(candidate.get("root_cause_category") or f"candidate-{index}")
        node_id = add_node(
            f"rca:{_compact(category)}:{index}",
            "root_cause",
            "rca",
            rank=index,
            primary=index == 1,
            category=category,
            root_cause=candidate.get("root_cause"),
            confidence=candidate.get("confidence"),
            evidence_strength=candidate.get("evidence_strength"),
            recommended_action=candidate.get("recommended_action"),
        )
        root_cause_nodes.append(node_id)
        add_edge(incident_node, node_id, "has_root_cause_candidate", rank=index)
        for domain, evidence_node in evidence_nodes.items():
            if domain in {"action_governance"}:
                continue
            add_edge(evidence_node, node_id, "supports", support_scope=domain)
        for counter_index, counter in enumerate(candidate.get("counter_evidence", []) or [], start=1):
            counter_id = add_node(
                f"counter:{_compact(category)}:{index}:{counter_index}",
                "counter_evidence",
                "counter_evidence",
                text=str(counter),
                root_cause_rank=index,
            )
            add_edge(counter_id, node_id, "challenges")
        for gap_index, gap in enumerate(candidate.get("evidence_gaps", []) or [], start=1):
            gap_id = add_node(
                f"gap:{_compact(category)}:{index}:{gap_index}",
                "evidence_gap",
                "counter_evidence",
                text=str(gap),
                root_cause_rank=index,
            )
            add_edge(gap_id, node_id, "needs_probe")

    primary_rca = root_cause_nodes[0] if root_cause_nodes else None
    if "business_impact" in evidence_nodes and primary_rca:
        add_edge(evidence_nodes["business_impact"], primary_rca, "prioritizes")

    action_nodes: dict[int, str] = {}
    for index, action in enumerate(closed_loop_actions, start=1):
        if not isinstance(action, dict):
            continue
        step = int(action.get("step", index) or index)
        node_id = add_node(
            f"action:{step}",
            "action",
            "action_governance",
            step=step,
            owner=action.get("owner"),
            action_type=action.get("action_type"),
            risk_level=action.get("risk_level"),
            approval_required=bool(action.get("approval_required")),
            automation_allowed=bool(action.get("automation_allowed")),
            blocked_by_policy=bool(action.get("blocked_by_policy")),
            verification_count=len(action.get("verification", []) or []),
        )
        action_nodes[step] = node_id
        if primary_rca:
            add_edge(primary_rca, node_id, "mitigated_by")
        if "action_governance" in evidence_nodes:
            add_edge(evidence_nodes["action_governance"], node_id, "governs")

    work_order_nodes: dict[str, str] = {}
    for work_order in _as_list(noc_handoff.get("work_order_drafts")):
        if not isinstance(work_order, dict):
            continue
        work_order_id = str(work_order.get("work_order_id") or "")
        if not work_order_id:
            continue
        step = int(work_order.get("source_action_step", 0) or 0)
        node_id = add_node(
            f"work_order:{_compact(work_order_id)}",
            "work_order",
            "handoff",
            work_order_id=work_order_id,
            status=work_order.get("status"),
            work_order_type=work_order.get("work_order_type"),
            owner=work_order.get("owner"),
            priority=work_order.get("priority"),
            risk_level=work_order.get("risk_level"),
            approval_required=bool(work_order.get("approval_required")),
            automation_allowed=bool(work_order.get("automation_allowed")),
        )
        work_order_nodes[work_order_id] = node_id
        action_node = action_nodes.get(step)
        if action_node:
            add_edge(action_node, node_id, "materialized_as")

    for approval in _as_list(noc_handoff.get("approval_requests")):
        if not isinstance(approval, dict):
            continue
        approval_id = str(approval.get("approval_id") or "")
        work_order_id = str(approval.get("work_order_id") or "")
        if not approval_id:
            continue
        approval_node = add_node(
            f"approval:{_compact(approval_id)}",
            "approval",
            "handoff",
            approval_id=approval_id,
            status=approval.get("status"),
            risk_level=approval.get("risk_level"),
            approval_route=approval.get("approval_route", []),
        )
        add_edge(work_order_nodes.get(work_order_id, ""), approval_node, "requires_approval")

    for dispatch in _as_list(noc_handoff.get("manual_dispatches")):
        if not isinstance(dispatch, dict):
            continue
        dispatch_id = str(dispatch.get("dispatch_id") or "")
        work_order_id = str(dispatch.get("work_order_id") or "")
        if not dispatch_id:
            continue
        dispatch_node = add_node(
            f"dispatch:{_compact(dispatch_id)}",
            "manual_dispatch",
            "handoff",
            dispatch_id=dispatch_id,
            status=dispatch.get("status"),
            owner=dispatch.get("owner"),
        )
        add_edge(work_order_nodes.get(work_order_id, ""), dispatch_node, "requires_manual_dispatch")

    verification_nodes: dict[str, str] = {}
    receipt_verification_results = {
        str(item.get("verification_result_id")): item
        for item in _as_list(noc_receipt_replay.get("updated_verification_results"))
        if isinstance(item, dict) and item.get("verification_result_id")
    }
    verification_results = _as_list(verification_closeout.get("verification_results"))
    for verification in verification_results:
        if not isinstance(verification, dict):
            continue
        verification_id = str(verification.get("verification_result_id") or verification.get("checkpoint_id") or "")
        if not verification_id:
            continue
        updated = receipt_verification_results.get(verification_id, {})
        node_id = add_node(
            f"verification:{_compact(verification_id)}",
            "verification",
            "verification_closeout",
            verification_result_id=verification_id,
            checkpoint_id=verification.get("checkpoint_id"),
            work_order_id=verification.get("work_order_id"),
            metric=verification.get("metric"),
            status=updated.get("status") or verification.get("status"),
            result_state=updated.get("result_state") or verification.get("result_state"),
            receipt_id=updated.get("receipt_id"),
        )
        verification_nodes[verification_id] = node_id
        work_order_node = work_order_nodes.get(str(verification.get("work_order_id") or ""))
        if work_order_node:
            add_edge(work_order_node, node_id, "verified_by")

    for closeout in _as_list(verification_closeout.get("ticket_closeout_actions")):
        if not isinstance(closeout, dict):
            continue
        closeout_id = str(closeout.get("closeout_id") or "")
        if not closeout_id:
            continue
        closeout_node = add_node(
            f"closeout:{_compact(closeout_id)}",
            "ticket_closeout",
            "verification_closeout",
            closeout_id=closeout_id,
            work_order_id=closeout.get("work_order_id"),
            status=closeout.get("status"),
            required_checkpoint_count=len(closeout.get("required_checkpoint_ids", []) or []),
        )
        work_order_node = work_order_nodes.get(str(closeout.get("work_order_id") or ""))
        if work_order_node:
            add_edge(work_order_node, closeout_node, "closed_by")
        for checkpoint_id in closeout.get("required_checkpoint_ids", []) or []:
            for verification in verification_results:
                if isinstance(verification, dict) and verification.get("checkpoint_id") == checkpoint_id:
                    verification_node = verification_nodes.get(str(verification.get("verification_result_id") or ""))
                    if verification_node:
                        add_edge(verification_node, closeout_node, "gates_closeout")

    receipt_summary = noc_receipt_replay.get("receipt_summary", {})
    receipt_node = add_node(
        f"receipt:{_compact(noc_receipt_replay.get('status') or 'not-applied')}",
        "receipt_reconciliation",
        "receipt",
        status=noc_receipt_replay.get("status"),
        mode=noc_receipt_replay.get("mode"),
        applied_count=noc_receipt_replay.get("applied_count", 0),
        closeout_state=noc_receipt_replay.get("closeout_state"),
        ready_for_ticket_closure=receipt_summary.get("ready_for_ticket_closure"),
    )
    if primary_rca:
        add_edge(primary_rca, receipt_node, "reconciled_by")
    for verification_node in verification_nodes.values():
        add_edge(receipt_node, verification_node, "updates")

    guardrail_node = add_node(
        "guardrail:noc-operational-boundary",
        "guardrail",
        "guardrail",
        status=operational_guardrails.get("status"),
        human_takeover_required=operational_guardrails.get("human_takeover_required"),
        hard_stop_count=operational_guardrails.get("hard_stop_count", 0),
        triggered_hard_stop_count=operational_guardrails.get("triggered_hard_stop_count", 0),
    )
    add_edge(incident_node, guardrail_node, "bounded_by")
    for action_node in action_nodes.values():
        add_edge(guardrail_node, action_node, "governs")
    for stop in _as_list(operational_guardrails.get("hard_stop_conditions")):
        if not isinstance(stop, dict):
            continue
        stop_node = add_node(
            f"guardrail:{_compact(stop.get('condition'))}",
            "hard_stop",
            "guardrail",
            condition=stop.get("condition"),
            triggered=bool(stop.get("triggered")),
            severity=stop.get("severity"),
            owner=stop.get("owner"),
        )
        add_edge(guardrail_node, stop_node, "has_hard_stop")

    domains = sorted({node["domain"] for node in nodes_by_id.values()})
    edge_types = sorted({edge["type"] for edge in edges})
    counter_edge_count = sum(1 for edge in edges if edge["type"] in {"challenges", "needs_probe"})
    receipt_applied = noc_receipt_replay.get("status") == "applied"
    closed_loop_ready = bool(
        work_order_nodes
        and verification_nodes
        and operational_guardrails.get("schema_version")
        and (receipt_applied or noc_receipt_replay.get("status") in {"disabled", "skipped"})
    )
    receipt_reconciliation_ready = bool(
        receipt_applied and receipt_summary.get("ready_for_ticket_closure") is True
    )

    return {
        "schema_version": "incident_evidence_graph.v1",
        "status": "ready" if nodes_by_id and edges else "empty",
        "summary": {
            "node_count": len(nodes_by_id),
            "edge_count": len(edges),
            "domain_count": len(domains),
            "root_cause_count": len(root_cause_nodes),
            "action_count": len(action_nodes),
            "work_order_count": len(work_order_nodes),
            "verification_count": len(verification_nodes),
            "counter_evidence_edge_count": counter_edge_count,
            "receipt_applied": receipt_applied,
            "closed_loop_ready": closed_loop_ready,
        },
        "domains": domains,
        "edge_types": edge_types,
        "nodes": list(nodes_by_id.values()),
        "edges": edges,
        "go_no_go": {
            "multi_domain_evidence_ready": len(evidence_nodes) >= 8,
            "rca_explainability_ready": bool(root_cause_nodes) and counter_edge_count >= len(root_cause_nodes),
            "closed_loop_chain_ready": closed_loop_ready,
            "receipt_reconciliation_ready": receipt_reconciliation_ready,
            "operator_evidence_required_for_production": True,
        },
        "production_boundary": {
            "production_applicable": False,
            "reason": "Graph proves the incident chain, but production applicability still requires real operator profile, sanitized samples, external NOC receipts, and expert feedback.",
        },
        "primary_path": _first_present(
            [
                [
                    incident_node,
                    evidence_nodes.get("kpi"),
                    evidence_nodes.get("alarm"),
                    evidence_nodes.get("topology"),
                    primary_rca,
                    next(iter(action_nodes.values()), None),
                    next(iter(work_order_nodes.values()), None),
                    next(iter(verification_nodes.values()), None),
                    receipt_node,
                    guardrail_node,
                ]
            ]
        ),
    }
