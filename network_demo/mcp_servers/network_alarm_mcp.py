from __future__ import annotations

from collections import Counter
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, data_source, in_time_range, load_json, match_optional, source_fields
except ModuleNotFoundError:
    from common import compact_json, data_source, in_time_range, load_json, match_optional, source_fields


mcp = FastMCP(
    "network_alarm_mcp",
    instructions="Alarm query and correlation tools for the Co-Sight communication-network demo.",
)


def _payload() -> dict[str, Any]:
    return load_json("alarm_events.json")


def _data_source() -> dict[str, Any]:
    return data_source("alarm_events.json")


def _records() -> list[dict[str, Any]]:
    return _payload()["records"]


def _filter_records(
    cell_id: str | None = None,
    site_id: str | None = None,
    ne_id: str | None = None,
    domain: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[dict[str, Any]]:
    return [
        record
        for record in _records()
        if match_optional(record, cell_id=cell_id, site_id=site_id, ne_id=ne_id, domain=domain, severity=severity, status=status)
        and in_time_range(record["timestamp"], start_time, end_time)
    ]


@mcp.tool()
def query_active_alarms(
    cell_id: str | None = None,
    site_id: str | None = None,
    ne_id: str | None = None,
    domain: str | None = None,
    severity: str | None = None,
) -> str:
    """Query active alarms by cell, site, NE, domain, and severity."""
    records = _filter_records(cell_id=cell_id, site_id=site_id, ne_id=ne_id, domain=domain, severity=severity, status="active")
    return compact_json({"count": len(records), "alarms": records, "data_source": _data_source()})


@mcp.tool()
def query_alarm_history(
    cell_id: str | None = None,
    site_id: str | None = None,
    ne_id: str | None = None,
    domain: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Query historical alarms in a time window."""
    records = _filter_records(
        cell_id=cell_id,
        site_id=site_id,
        ne_id=ne_id,
        domain=domain,
        start_time=start_time,
        end_time=end_time,
    )
    return compact_json({"count": len(records), "alarms": sorted(records, key=lambda item: item["timestamp"]), "data_source": _data_source()})


@mcp.tool()
def build_alarm_timeline(
    site_id: str | None = None,
    cell_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Build a timestamp-ordered alarm timeline for diagnosis."""
    records = _filter_records(site_id=site_id, cell_id=cell_id, start_time=start_time, end_time=end_time)
    timeline = [
        {
            "timestamp": record["timestamp"],
            "severity": record["severity"],
            "domain": record["domain"],
            "ne_id": record["ne_id"],
            "cell_id": record.get("cell_id"),
            "alarm_name": record["alarm_name"],
            "status": record["status"],
            **source_fields(record),
        }
        for record in sorted(records, key=lambda item: item["timestamp"])
    ]
    return compact_json({"count": len(timeline), "timeline": timeline, "data_source": _data_source()})


@mcp.tool()
def correlate_alarms(
    site_id: str | None = None,
    cell_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Correlate alarms and identify primary/secondary alarm candidates."""
    records = _filter_records(site_id=site_id, cell_id=cell_id, start_time=start_time, end_time=end_time)
    if not records:
        return compact_json({"correlations": [], "primary_candidates": [], "message": "No alarms matched.", "data_source": _data_source()})

    alarm_names = {record["alarm_name"] for record in records}
    rules = _payload().get("correlation_rules", [])
    correlations = []
    for rule in rules:
        primary_matches = sorted(set(rule.get("primary_alarm_names", [])) & alarm_names)
        secondary_matches = sorted(set(rule.get("secondary_alarm_names", [])) & alarm_names)
        if primary_matches or secondary_matches:
            score = round(len(primary_matches) * 0.45 + len(secondary_matches) * 0.2, 2)
            correlations.append(
                {
                    "rule_id": rule["rule_id"],
                    "name": rule["name"],
                    "primary_matches": primary_matches,
                    "secondary_matches": secondary_matches,
                    "score": min(score, 1.0),
                    "reason": rule["reason"],
                    **source_fields(rule),
                }
            )

    severity_counter = Counter(record["severity"] for record in records)
    domain_counter = Counter(record["domain"] for record in records)
    primary_candidates = []
    for record in records:
        base_score = {"critical": 0.95, "major": 0.75, "minor": 0.4}.get(record["severity"], 0.3)
        if record["domain"] == "Transport":
            base_score += 0.1
        primary_candidates.append(
            {
                "alarm_id": record["alarm_id"],
                "alarm_name": record["alarm_name"],
                "domain": record["domain"],
                "ne_id": record["ne_id"],
                "timestamp": record["timestamp"],
                "score": round(min(base_score, 1.0), 2),
                "probable_cause": record["probable_cause"],
                **source_fields(record),
            }
        )

    return compact_json(
        {
            "matched_alarm_count": len(records),
            "severity_distribution": dict(severity_counter),
            "domain_distribution": dict(domain_counter),
            "correlations": sorted(correlations, key=lambda item: item["score"], reverse=True),
            "primary_candidates": sorted(primary_candidates, key=lambda item: item["score"], reverse=True),
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def get_alarm_rules() -> str:
    """Return alarm correlation rules used by the demo diagnosis."""
    return compact_json({"correlation_rules": _payload().get("correlation_rules", []), "data_source": _data_source()})


if __name__ == "__main__":
    mcp.run(transport="stdio")
