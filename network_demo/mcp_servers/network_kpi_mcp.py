from __future__ import annotations

from statistics import mean
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, dataset_metadata, in_time_range, load_json, match_optional
except ModuleNotFoundError:
    from common import compact_json, dataset_metadata, in_time_range, load_json, match_optional


mcp = FastMCP(
    "network_kpi_mcp",
    instructions="KPI query and anomaly detection tools for the Co-Sight communication-network demo.",
)


DEGRADATION_RULES = {
    "dl_throughput_mbps": {"direction": "lower", "critical_drop_pct": 40},
    "ul_throughput_mbps": {"direction": "lower", "critical_drop_pct": 35},
    "rrc_success_rate_pct": {"direction": "lower", "critical_drop_pct": 2},
    "handover_success_rate_pct": {"direction": "lower", "critical_drop_pct": 3},
    "cqi_avg": {"direction": "lower", "critical_drop_pct": 20},
    "sinr_avg_db": {"direction": "lower", "critical_drop_pct": 25},
    "prb_utilization_pct": {"direction": "higher", "critical_rise_pct": 40},
    "drop_rate_pct": {"direction": "higher", "critical_rise_pct": 100},
    "backhaul_latency_ms": {"direction": "higher", "critical_rise_pct": 100},
    "packet_loss_pct": {"direction": "higher", "critical_rise_pct": 300},
    "core_latency_ms": {"direction": "higher", "critical_rise_pct": 80},
    "upf_cpu_utilization_pct": {"direction": "higher", "critical_rise_pct": 35},
    "pdu_session_success_rate_pct": {"direction": "lower", "critical_drop_pct": 2},
}


def _records() -> list[dict[str, Any]]:
    return load_json("kpi_samples.json")["records"]


def _baselines() -> list[dict[str, Any]]:
    return load_json("kpi_samples.json").get("baselines", [])


def _data_source() -> dict[str, Any]:
    return dataset_metadata("kpi_samples.json")


def _filter_records(
    cell_id: str | None = None,
    site_id: str | None = None,
    city: str | None = None,
    district: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[dict[str, Any]]:
    return [
        record
        for record in _records()
        if match_optional(record, cell_id=cell_id, site_id=site_id, city=city, district=district)
        and in_time_range(record["timestamp"], start_time, end_time)
    ]


def _baseline_for(cell_id: str) -> dict[str, Any] | None:
    for baseline in _baselines():
        if baseline.get("cell_id") == cell_id:
            return baseline
    return None


def _pct_change(current: float, baseline: float) -> float:
    if baseline == 0:
        return 0.0
    return round((current - baseline) / baseline * 100, 2)


@mcp.tool()
def query_kpi(
    cell_id: str | None = None,
    site_id: str | None = None,
    city: str | None = None,
    district: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> str:
    """Query KPI records by cell, site, region, and time window."""
    records = _filter_records(cell_id, site_id, city, district, start_time, end_time)
    return compact_json(
        {
            "count": len(records),
            "filters": {
                "cell_id": cell_id,
                "site_id": site_id,
                "city": city,
                "district": district,
                "start_time": start_time,
                "end_time": end_time,
            },
            "data_source": _data_source(),
            "records": records,
        }
    )


@mcp.tool()
def compare_baseline(cell_id: str, timestamp: str | None = None) -> str:
    """Compare a cell's KPI sample with its same-hour historical baseline."""
    records = _filter_records(cell_id=cell_id)
    if timestamp:
        records = [record for record in records if record["timestamp"] == timestamp]
    if not records:
        return compact_json({"cell_id": cell_id, "error": "No KPI records found.", "data_source": _data_source()})
    record = records[-1]
    baseline = _baseline_for(cell_id)
    if baseline is None:
        return compact_json({"cell_id": cell_id, "error": "No baseline found.", "record": record, "data_source": _data_source()})

    comparisons = {}
    for key, base_value in baseline.items():
        if key in {"cell_id", "window"} or key not in record:
            continue
        current_value = record[key]
        if isinstance(current_value, (int, float)) and isinstance(base_value, (int, float)):
            comparisons[key] = {
                "current": current_value,
                "baseline": base_value,
                "pct_change": _pct_change(float(current_value), float(base_value)),
            }

    return compact_json(
        {
            "cell_id": cell_id,
            "timestamp": record["timestamp"],
            "baseline_window": baseline.get("window"),
            "comparisons": comparisons,
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def detect_kpi_anomaly(cell_id: str, start_time: str | None = None, end_time: str | None = None) -> str:
    """Detect major KPI anomalies against configured baselines and rank likely symptom groups."""
    records = _filter_records(cell_id=cell_id, start_time=start_time, end_time=end_time)
    if not records:
        return compact_json({"cell_id": cell_id, "anomalies": [], "error": "No KPI records found.", "data_source": _data_source()})

    baseline = _baseline_for(cell_id)
    if baseline is None:
        return compact_json({"cell_id": cell_id, "anomalies": [], "error": "No baseline found.", "data_source": _data_source()})

    latest = records[-1]
    anomalies = []
    for metric, rule in DEGRADATION_RULES.items():
        if metric not in latest or metric not in baseline:
            continue
        current_value = float(latest[metric])
        baseline_value = float(baseline[metric])
        pct_change = _pct_change(current_value, baseline_value)
        direction = rule["direction"]
        if direction == "lower" and pct_change <= -float(rule["critical_drop_pct"]):
            anomalies.append(
                {
                    "metric": metric,
                    "direction": "drop",
                    "current": latest[metric],
                    "baseline": baseline[metric],
                    "pct_change": pct_change,
                    "severity": "critical" if pct_change <= -60 else "major",
                }
            )
        if direction == "higher" and pct_change >= float(rule["critical_rise_pct"]):
            anomalies.append(
                {
                    "metric": metric,
                    "direction": "rise",
                    "current": latest[metric],
                    "baseline": baseline[metric],
                    "pct_change": pct_change,
                    "severity": "critical" if pct_change >= 300 else "major",
                }
            )

    symptom_groups = []
    anomaly_metrics = {item["metric"] for item in anomalies}
    if {"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics:
        symptom_groups.append(
            {
                "name": "transport_impairment",
                "evidence_metrics": sorted({"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics),
                "weight": 0.9,
            }
        )
    if {"core_latency_ms", "upf_cpu_utilization_pct", "pdu_session_success_rate_pct"} & anomaly_metrics:
        symptom_groups.append(
            {
                "name": "core_user_plane_impairment",
                "evidence_metrics": sorted(
                    {"core_latency_ms", "upf_cpu_utilization_pct", "pdu_session_success_rate_pct"} & anomaly_metrics
                ),
                "weight": 0.92,
            }
        )
    if {"prb_utilization_pct", "dl_throughput_mbps"} <= anomaly_metrics:
        symptom_groups.append(
            {
                "name": "radio_or_capacity_congestion",
                "evidence_metrics": sorted({"prb_utilization_pct", "dl_throughput_mbps"} & anomaly_metrics),
                "weight": 0.65,
            }
        )
    if {"cqi_avg", "sinr_avg_db"} & anomaly_metrics:
        symptom_groups.append(
            {
                "name": "radio_quality_degradation",
                "evidence_metrics": sorted({"cqi_avg", "sinr_avg_db"} & anomaly_metrics),
                "weight": 0.55,
            }
        )

    return compact_json(
        {
            "cell_id": cell_id,
            "window": {"start_time": start_time, "end_time": end_time},
            "latest_timestamp": latest["timestamp"],
            "anomalies": anomalies,
            "symptom_groups": sorted(symptom_groups, key=lambda item: item["weight"], reverse=True),
            "data_source": _data_source(),
        }
    )


@mcp.tool()
def rank_degraded_cells(
    city: str | None = None,
    district: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    limit: int = 10,
) -> str:
    """Rank cells by throughput degradation and transport impairment signals."""
    records = _filter_records(city=city, district=district, start_time=start_time, end_time=end_time)
    latest_by_cell: dict[str, dict[str, Any]] = {}
    for record in records:
        latest_by_cell[record["cell_id"]] = record

    ranked = []
    for cell_id, record in latest_by_cell.items():
        baseline = _baseline_for(cell_id)
        if not baseline:
            continue
        throughput_drop = max(0.0, -_pct_change(float(record["dl_throughput_mbps"]), float(baseline["dl_throughput_mbps"])))
        latency_rise = max(0.0, _pct_change(float(record["backhaul_latency_ms"]), float(baseline["backhaul_latency_ms"])))
        loss_rise = max(0.0, _pct_change(float(record["packet_loss_pct"]), float(baseline["packet_loss_pct"])))
        score = round(throughput_drop * 0.5 + min(latency_rise, 500) * 0.25 + min(loss_rise, 1000) * 0.25, 2)
        ranked.append(
            {
                "cell_id": cell_id,
                "cell_name": record.get("cell_name"),
                "timestamp": record["timestamp"],
                "score": score,
                "dl_throughput_mbps": record["dl_throughput_mbps"],
                "throughput_drop_pct": round(throughput_drop, 2),
                "backhaul_latency_ms": record["backhaul_latency_ms"],
                "packet_loss_pct": record["packet_loss_pct"],
            }
        )

    return compact_json(
        {
            "count": len(ranked),
            "data_source": _data_source(),
            "ranked_cells": sorted(ranked, key=lambda item: item["score"], reverse=True)[:limit],
        }
    )


@mcp.tool()
def summarize_kpi_window(cell_id: str, start_time: str | None = None, end_time: str | None = None) -> str:
    """Summarize KPI averages, min/max values, and the main degradation signals."""
    records = _filter_records(cell_id=cell_id, start_time=start_time, end_time=end_time)
    if not records:
        return compact_json({"cell_id": cell_id, "error": "No KPI records found.", "data_source": _data_source()})

    numeric_keys = [
        "dl_throughput_mbps",
        "ul_throughput_mbps",
        "prb_utilization_pct",
        "drop_rate_pct",
        "cqi_avg",
        "sinr_avg_db",
        "backhaul_latency_ms",
        "packet_loss_pct",
        "core_latency_ms",
        "upf_cpu_utilization_pct",
        "pdu_session_success_rate_pct",
        "active_users",
    ]
    summary = {}
    for key in numeric_keys:
        values = [float(record[key]) for record in records if key in record]
        if values:
            summary[key] = {
                "avg": round(mean(values), 2),
                "min": round(min(values), 2),
                "max": round(max(values), 2),
            }

    return compact_json(
        {
            "cell_id": cell_id,
            "start_timestamp": records[0]["timestamp"],
            "end_timestamp": records[-1]["timestamp"],
            "sample_count": len(records),
            "summary": summary,
            "data_source": _data_source(),
        }
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
