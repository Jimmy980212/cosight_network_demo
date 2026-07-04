from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, in_time_range, load_json, match_optional
except ModuleNotFoundError:
    from common import compact_json, in_time_range, load_json, match_optional


mcp = FastMCP(
    "network_ticket_mcp",
    instructions="Ticket, complaint, dispatch, and recovery-verification tools for the Co-Sight communication-network demo.",
)


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def _payload() -> dict[str, Any]:
    return load_json("tickets.json")


def _records() -> list[dict[str, Any]]:
    return _payload().get("records", [])


def _parse_time(value: str) -> datetime:
    return datetime.strptime(value, TIME_FORMAT)


def _format_time(value: datetime) -> str:
    return value.strftime(TIME_FORMAT)


def _filter_records(
    ticket_id: str | None = None,
    ticket_type: str | None = None,
    city: str | None = None,
    district: str | None = None,
    service: str | None = None,
    status: str | None = None,
    related_cell_id: str | None = None,
    related_ne_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[dict[str, Any]]:
    return [
        record
        for record in _records()
        if match_optional(
            record,
            ticket_id=ticket_id,
            type=ticket_type,
            city=city,
            district=district,
            service=service,
            status=status,
            related_cell_id=related_cell_id,
            related_ne_id=related_ne_id,
        )
        and in_time_range(record["created_at"], start_time, end_time)
    ]


def _ticket_score(record: dict[str, Any], incident_time: str | None = None, cell_id: str | None = None, ne_id: str | None = None) -> float:
    score = 0.1
    matches_cell = bool(cell_id and record.get("related_cell_id") == cell_id)
    matches_ne = bool(ne_id and record.get("related_ne_id") == ne_id)
    if matches_cell:
        score += 0.35
    if matches_ne:
        score += 0.35
    if record.get("type") == "customer_complaint" and matches_cell:
        score += 0.2
    if record.get("type") == "maintenance" and matches_ne:
        score += 0.15
    if incident_time:
        delta_minutes = abs((_parse_time(incident_time) - _parse_time(record["created_at"])).total_seconds()) / 60
        score += max(0.0, 0.25 - min(delta_minutes, 180) / 180 * 0.25)
    return round(min(score, 1.0), 2)


@mcp.tool()
def query_tickets(
    ticket_id: str | None = None,
    ticket_type: str | None = None,
    city: str | None = None,
    district: str | None = None,
    service: str | None = None,
    status: str | None = None,
    related_cell_id: str | None = None,
    related_ne_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Query tickets by identifiers, region, service, related object, status, and time window."""
    records = _filter_records(
        ticket_id=ticket_id,
        ticket_type=ticket_type,
        city=city,
        district=district,
        service=service,
        status=status,
        related_cell_id=related_cell_id,
        related_ne_id=related_ne_id,
        start_time=start_time,
        end_time=end_time,
    )
    return compact_json({"count": len(records), "tickets": sorted(records, key=lambda item: item["created_at"])})


@mcp.tool()
def query_complaints(
    city: str | None = None,
    district: str | None = None,
    service: str | None = None,
    status: str | None = None,
    related_cell_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Query customer complaint tickets."""
    records = _filter_records(
        ticket_type="customer_complaint",
        city=city,
        district=district,
        service=service,
        status=status,
        related_cell_id=related_cell_id,
        start_time=start_time,
        end_time=end_time,
    )
    return compact_json({"count": len(records), "complaints": sorted(records, key=lambda item: item["created_at"])})


@mcp.tool()
def correlate_tickets_with_incident(
    incident_time: str,
    cell_id: str | None = None,
    ne_id: str | None = None,
    lookback_minutes: int = 180,
    lookahead_minutes: int = 60,
) -> str:
    """Correlate nearby tickets and complaints with an incident time."""
    incident_at = _parse_time(incident_time)
    start_time = _format_time(incident_at - timedelta(minutes=lookback_minutes))
    end_time = _format_time(incident_at + timedelta(minutes=lookahead_minutes))
    records = _filter_records(start_time=start_time, end_time=end_time)
    correlated = []
    for record in records:
        reasons = []
        if cell_id and record.get("related_cell_id") == cell_id:
            reasons.append("Ticket matches the incident cell.")
        if ne_id and record.get("related_ne_id") == ne_id:
            reasons.append("Ticket matches the incident NE.")
        if record.get("type") == "customer_complaint" and cell_id and record.get("related_cell_id") == cell_id:
            reasons.append("Customer complaint confirms user-visible service impact.")
        if record.get("type") == "maintenance" and ne_id and record.get("related_ne_id") == ne_id:
            reasons.append("Maintenance ticket may explain concurrent network changes.")
        if reasons:
            correlated.append(
                {
                    **record,
                    "correlation_score": _ticket_score(record, incident_time, cell_id, ne_id),
                    "correlation_reasons": reasons,
                }
            )

    return compact_json(
        {
            "incident": {"cell_id": cell_id, "ne_id": ne_id, "incident_time": incident_time},
            "correlation_window": {"start_time": start_time, "end_time": end_time},
            "correlated_ticket_count": len(correlated),
            "correlated_tickets": sorted(correlated, key=lambda item: item["correlation_score"], reverse=True),
        }
    )


@mcp.tool()
def generate_dispatch_actions(
    incident_time: str | None = None,
    cell_id: str | None = None,
    ne_id: str | None = None,
    city: str | None = None,
    district: str | None = None,
) -> str:
    """Generate field and NOC dispatch actions from incident context and matching tickets."""
    if incident_time:
        incident_at = _parse_time(incident_time)
        start_time = _format_time(incident_at - timedelta(minutes=180))
        end_time = _format_time(incident_at + timedelta(minutes=60))
    else:
        start_time = None
        end_time = None

    tickets = _filter_records(city=city, district=district, related_cell_id=cell_id, start_time=start_time, end_time=end_time)
    if ne_id:
        tickets.extend(record for record in _filter_records(related_ne_id=ne_id, start_time=start_time, end_time=end_time) if record not in tickets)

    actions = [
        {
            "owner": "NOC",
            "priority": "P1",
            "action": "Validate current KPI, alarm, and topology evidence for the impacted cell before field dispatch.",
            "target": cell_id or ne_id or "incident_scope",
        }
    ]
    if ne_id and str(ne_id).upper().startswith("UPF"):
        actions.append(
            {
                "owner": "Core network team",
                "priority": "P1",
                "action": "Check UPF CPU, N6/GTP-U queue status, PDU session success rate, and rollback readiness for recent user-plane policy changes.",
                "target": ne_id or "related_core_ne",
            }
        )
    elif ne_id and str(ne_id).startswith("PTN"):
        actions.append(
            {
                "owner": "Transport team",
                "priority": "P1",
                "action": "Check maintenance or traffic-migration status, restore normal routing if congestion is confirmed, and report rollback ETA.",
                "target": ne_id or "related_transport_ne",
            }
        )
    elif any(record.get("type") in {"maintenance", "field_check"} for record in tickets) or ne_id:
        actions.append(
            {
                "owner": "Radio optimization team",
                "priority": "P1",
                "action": "Check radio alarms, recent parameter changes, interference evidence, and rollback readiness.",
                "target": ne_id or cell_id or "related_radio_ne",
            }
        )
    if any(record.get("type") == "customer_complaint" for record in tickets) or cell_id:
        actions.append(
            {
                "owner": "Customer care",
                "priority": "P2",
                "action": "Group duplicate complaints, provide incident acknowledgement, and keep open complaints linked to the recovery bridge.",
                "target": cell_id or "complaint_cluster",
            }
        )

    return compact_json({"matched_ticket_count": len(tickets), "matched_tickets": tickets, "dispatch_actions": actions})


@mcp.tool()
def suggest_recovery_verification(cell_id: str | None = None, ne_id: str | None = None) -> str:
    """Suggest verification checks after recovery or rollback."""
    checks = [
        {
            "check": "KPI recovery",
            "target": cell_id or "impacted_cell",
            "success_criteria": "Downlink throughput, packet loss, and backhaul latency return to baseline for two consecutive samples.",
        },
        {
            "check": "Alarm clearance",
            "target": ne_id or cell_id or "incident_scope",
            "success_criteria": "No active critical or major transport/service alarms remain on the impacted path.",
        },
        {
            "check": "Ticket validation",
            "target": cell_id or ne_id or "related_tickets",
            "success_criteria": "Customer complaints stop increasing and open tickets can be moved to monitoring or resolved.",
        },
        {
            "check": "Change closure",
            "target": ne_id or "related_change",
            "success_criteria": "Maintenance or migration change record contains rollback result, timestamp, and owner confirmation.",
        },
    ]
    return compact_json({"cell_id": cell_id, "ne_id": ne_id, "verification_checks": checks})


if __name__ == "__main__":
    mcp.run(transport="stdio")
