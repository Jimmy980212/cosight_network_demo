from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, in_time_range, load_json, match_optional
except ModuleNotFoundError:
    from common import compact_json, in_time_range, load_json, match_optional


mcp = FastMCP(
    "network_config_mcp",
    instructions="Configuration snapshot, change-record, and risk-correlation tools for the Co-Sight communication-network demo.",
)


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
RISK_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
RISK_KEYWORDS = {
    "traffic migration": 0.25,
    "temporary": 0.15,
    "increased utilization": 0.25,
    "maintenance": 0.15,
    "bandwidth": 0.15,
    "power": 0.15,
    "scheduler": 0.15,
    "handover": 0.25,
    "time-to-trigger": 0.2,
    "mobility": 0.2,
    "radio link failures": 0.15,
    "suppressed": 0.25,
    "alarm suppression": 0.25,
    "heartbeat": 0.2,
    "qos": 0.2,
    "sla": 0.18,
    "gtp-u": 0.18,
}


def _payload() -> dict[str, Any]:
    return load_json("config_snapshots.json")


def _snapshots() -> list[dict[str, Any]]:
    return _payload().get("snapshots", [])


def _change_records() -> list[dict[str, Any]]:
    return _payload().get("change_records", [])


def _parse_time(value: str) -> datetime:
    return datetime.strptime(value, TIME_FORMAT)


def _format_time(value: datetime) -> str:
    return value.strftime(TIME_FORMAT)


def _risk_value(risk_level: str | None) -> int:
    return RISK_ORDER.get(str(risk_level or "").lower(), 0)


def _filter_snapshots(
    snapshot_id: str | None = None,
    cell_id: str | None = None,
    ne_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[dict[str, Any]]:
    return [
        snapshot
        for snapshot in _snapshots()
        if match_optional(snapshot, snapshot_id=snapshot_id, cell_id=cell_id, ne_id=ne_id)
        and in_time_range(snapshot["timestamp"], start_time, end_time)
    ]


def _filter_changes(
    change_id: str | None = None,
    ne_id: str | None = None,
    domain: str | None = None,
    risk_level: str | None = None,
    status: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[dict[str, Any]]:
    return [
        record
        for record in _change_records()
        if match_optional(record, change_id=change_id, ne_id=ne_id, domain=domain, risk_level=risk_level, status=status)
        and in_time_range(record["timestamp"], start_time, end_time)
    ]


def _snapshot_by_id(snapshot_id: str) -> dict[str, Any] | None:
    for snapshot in _snapshots():
        if snapshot.get("snapshot_id") == snapshot_id:
            return snapshot
    return None


def _diff_parameters(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    before_params = before.get("parameters", {})
    after_params = after.get("parameters", {})
    diffs = []
    for key in sorted(set(before_params) | set(after_params)):
        before_value = before_params.get(key)
        after_value = after_params.get(key)
        if before_value == after_value:
            continue
        diffs.append(
            {
                "parameter": key,
                "before": before_value,
                "after": after_value,
                "change_type": "added" if key not in before_params else "removed" if key not in after_params else "modified",
            }
        )
    return diffs


def _risk_reasons(record: dict[str, Any]) -> list[str]:
    text = " ".join(
        str(record.get(key, ""))
        for key in ("title", "description", "expected_impact", "domain", "risk_level")
    ).lower()
    reasons = []
    for keyword in RISK_KEYWORDS:
        if keyword in text:
            reasons.append(f"Contains risk signal: {keyword}.")
    if _risk_value(record.get("risk_level")) >= RISK_ORDER["high"]:
        reasons.append(f"Risk level is {record.get('risk_level')}.")
    return reasons


def _score_change(record: dict[str, Any], incident_time: str | None = None) -> float:
    score = _risk_value(record.get("risk_level")) * 0.2
    score += sum(weight for keyword, weight in RISK_KEYWORDS.items() if keyword in str(record).lower())
    if incident_time:
        delta_minutes = abs((_parse_time(incident_time) - _parse_time(record["timestamp"])).total_seconds()) / 60
        score += max(0.0, 0.35 - min(delta_minutes, 180) / 180 * 0.35)
    return round(min(score, 1.0), 2)


@mcp.tool()
def query_config_snapshots(
    snapshot_id: str | None = None,
    cell_id: str | None = None,
    ne_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Query configuration snapshots by snapshot, cell, NE, and time window."""
    records = _filter_snapshots(snapshot_id=snapshot_id, cell_id=cell_id, ne_id=ne_id, start_time=start_time, end_time=end_time)
    return compact_json({"count": len(records), "snapshots": sorted(records, key=lambda item: item["timestamp"])})


@mcp.tool()
def diff_config_snapshots(
    before_snapshot_id: str | None = None,
    after_snapshot_id: str | None = None,
    cell_id: str | None = None,
    ne_id: str | None = None,
) -> str:
    """Diff two configuration snapshots, or the earliest/latest matched snapshots."""
    before = _snapshot_by_id(before_snapshot_id) if before_snapshot_id else None
    after = _snapshot_by_id(after_snapshot_id) if after_snapshot_id else None

    if before is None or after is None:
        matched = sorted(_filter_snapshots(cell_id=cell_id, ne_id=ne_id), key=lambda item: item["timestamp"])
        if before is None and matched:
            before = matched[0]
        if after is None and matched:
            after = matched[-1]

    if before is None or after is None:
        return compact_json({"error": "Unable to find enough snapshots to diff.", "before_snapshot_id": before_snapshot_id, "after_snapshot_id": after_snapshot_id})

    differences = _diff_parameters(before, after)
    return compact_json(
        {
            "before_snapshot": before,
            "after_snapshot": after,
            "changed_parameter_count": len(differences),
            "parameter_differences": differences,
            "is_same_ne": before.get("ne_id") == after.get("ne_id"),
            "is_same_cell": before.get("cell_id") == after.get("cell_id"),
        }
    )


@mcp.tool()
def query_change_records(
    change_id: str | None = None,
    ne_id: str | None = None,
    domain: str | None = None,
    risk_level: str | None = None,
    status: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Query change records by change, NE, domain, risk, status, and time window."""
    records = _filter_changes(change_id=change_id, ne_id=ne_id, domain=domain, risk_level=risk_level, status=status, start_time=start_time, end_time=end_time)
    return compact_json({"count": len(records), "change_records": sorted(records, key=lambda item: item["timestamp"])})


@mcp.tool()
def identify_risky_changes(
    ne_id: str | None = None,
    domain: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    minimum_risk_level: str = "medium",
) -> str:
    """Identify implemented changes with elevated risk signals."""
    threshold = _risk_value(minimum_risk_level)
    records = _filter_changes(ne_id=ne_id, domain=domain, start_time=start_time, end_time=end_time)
    risky_changes = []
    for record in records:
        reasons = _risk_reasons(record)
        if _risk_value(record.get("risk_level")) >= threshold or reasons:
            risky_changes.append(
                {
                    **record,
                    "risk_score": _score_change(record),
                    "risk_reasons": reasons or [f"Risk level meets threshold: {record.get('risk_level')}."],
                }
            )
    return compact_json({"count": len(risky_changes), "risky_changes": sorted(risky_changes, key=lambda item: item["risk_score"], reverse=True)})


@mcp.tool()
def correlate_changes_with_incident(
    incident_time: str,
    cell_id: str | None = None,
    ne_id: str | None = None,
    lookback_minutes: int = 180,
    lookahead_minutes: int = 30,
) -> str:
    """Correlate recent configuration or maintenance changes with an incident time."""
    incident_at = _parse_time(incident_time)
    start_time = _format_time(incident_at - timedelta(minutes=lookback_minutes))
    end_time = _format_time(incident_at + timedelta(minutes=lookahead_minutes))
    candidates = []
    for record in _filter_changes(ne_id=ne_id, start_time=start_time, end_time=end_time):
        reasons = _risk_reasons(record)
        if ne_id and record.get("ne_id") == ne_id:
            reasons.append("Change matches the incident NE.")
        if not ne_id and record.get("domain") == "Transport":
            reasons.append("Transport-domain change may affect cell backhaul.")
        candidates.append(
            {
                **record,
                "correlation_score": _score_change(record, incident_time),
                "correlation_reasons": reasons,
            }
        )

    return compact_json(
        {
            "incident": {"cell_id": cell_id, "ne_id": ne_id, "incident_time": incident_time},
            "correlation_window": {"start_time": start_time, "end_time": end_time},
            "candidate_count": len(candidates),
            "change_candidates": sorted(candidates, key=lambda item: item["correlation_score"], reverse=True),
        }
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
