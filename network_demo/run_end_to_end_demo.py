from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any


try:
    from network_demo.markdown_localization import localize_markdown
except ModuleNotFoundError:
    import sys as _localize_sys
    from pathlib import Path as _LocalizePath

    for _localize_parent in _LocalizePath(__file__).resolve().parents:
        if (_localize_parent / "network_demo" / "markdown_localization.py").is_file():
            _localize_sys.path.insert(0, str(_localize_parent))
            break
    from network_demo.markdown_localization import localize_markdown
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.agent_dispatcher.domain.plan.action.skill.mcp.engine import MCPEngine


CELL_ID = "NJ-GL-001-5G-01"
SITE_ID = "NJ-GL-001"
START_TIME = "2026-06-17 09:30:00"
END_TIME = "2026-06-17 10:30:00"


def _suppress_mcp_stderr() -> bool:
    raw = os.environ.get("NETWORK_DEMO_SUPPRESS_MCP_STDERR", "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _server_config(script_name: str) -> dict[str, Any]:
    return {
        "command": sys.executable,
        "args": [str(REPO_ROOT / "network_demo" / "mcp_servers" / script_name)],
        "cwd": str(REPO_ROOT),
        "suppress_stderr": _suppress_mcp_stderr(),
    }


async def _call(server_name: str, config: dict[str, Any], tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
    raw = await MCPEngine.invoke_mcp_tool(server_name, config, tool_name, args)
    return json.loads(raw)


def _score_root_causes(kpi_anomalies: dict[str, Any], alarm_correlation: dict[str, Any], degraded_paths: dict[str, Any]) -> list[dict[str, Any]]:
    anomaly_metrics = {item["metric"] for item in kpi_anomalies.get("anomalies", [])}
    alarm_domains = alarm_correlation.get("domain_distribution", {})
    degraded_link_count = degraded_paths.get("degraded_link_count", 0)

    transport_score = 0.25
    if {"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics:
        transport_score += 0.35
    if alarm_domains.get("Transport", 0) >= 2:
        transport_score += 0.25
    if degraded_link_count > 0:
        transport_score += 0.15

    radio_score = 0.20
    if "prb_utilization_pct" in anomaly_metrics:
        radio_score += 0.25
    if {"cqi_avg", "sinr_avg_db"} & anomaly_metrics:
        radio_score += 0.15
    if alarm_domains.get("RAN", 0) >= 1:
        radio_score += 0.10

    return sorted(
        [
            {
                "root_cause": "传输汇聚链路拥塞或劣化",
                "confidence": round(min(transport_score, 0.98), 2),
                "evidence": [
                    "backhaul_latency_ms 与 packet_loss_pct 同窗口显著升高",
                    "存在 Backhaul Packet Loss High 与 Backhaul Latency High 告警",
                    "业务链路中 PTN 汇聚链路状态为 degraded/congested",
                ],
                "recommendation": "优先恢复或重平衡 PTN-NJ-GL-AGG-01 上 VLAN 5101 的临时迁移流量，必要时扩容或切换保护路径。",
                "verification": ["packet_loss_pct < 0.1", "backhaul_latency_ms < 10", "dl_throughput_mbps > 250"],
            },
            {
                "root_cause": "无线侧容量拥塞或无线质量劣化",
                "confidence": round(min(radio_score, 0.85), 2),
                "evidence": [
                    "PRB 利用率高且 CQI/SINR 下滑",
                    "存在 NR Cell DL PRB Utilization High 与 Average CQI Degradation 告警",
                ],
                "recommendation": "在传输侧处置后复核无线侧；若仍异常，再执行负载均衡、邻区参数和干扰排查。",
                "verification": ["prb_utilization_pct < 75", "sinr_avg_db > 15", "cqi_avg > 9"],
            },
        ],
        key=lambda item: item["confidence"],
        reverse=True,
    )


def _write_report(report: dict[str, Any]) -> Path:
    output_path = REPO_ROOT / "network_demo" / "docs" / "end_to_end_demo_report.md"
    root_causes = report["root_causes"]
    lines = [
        "# NetSight-CoPilot 第一阶段端到端演示报告",
        "",
        f"- 场景编号：`CASE-5G-SPEED-DROP-001`",
        f"- 诊断对象：`{CELL_ID}`",
        f"- 诊断窗口：`{START_TIME}` 至 `{END_TIME}`",
        "",
        "## 结论",
        "",
        f"首要根因：**{root_causes[0]['root_cause']}**，置信度 `{root_causes[0]['confidence']}`。",
        "",
        "## 根因候选",
        "",
    ]
    for item in root_causes:
        lines.extend(
            [
                f"### {item['root_cause']}",
                "",
                f"- 置信度：`{item['confidence']}`",
                f"- 处置建议：{item['recommendation']}",
                f"- 验证指标：{', '.join(item['verification'])}",
                "- 关键证据：",
            ]
        )
        for evidence in item["evidence"]:
            lines.append(f"  - {evidence}")
        lines.append("")

    lines.extend(
        [
            "## MCP 取证摘要",
            "",
            f"- KPI 异常数：`{len(report['kpi_anomalies'].get('anomalies', []))}`",
            f"- 告警关联命中数：`{len(report['alarm_correlation'].get('correlations', []))}`",
            f"- 劣化链路数：`{report['degraded_paths'].get('degraded_link_count', 0)}`",
            f"- 影响业务数：`{report['impacted_services'].get('impacted_count', 0)}`",
            "",
            "## 建议闭环动作",
            "",
            "1. 派发传输专业处理 `PTN-NJ-GL-AGG-01`，检查 VLAN 5101 临时迁移流量与汇聚链路利用率。",
            "2. 恢复或重平衡相邻接入环迁移流量，必要时启用保护路径。",
            "3. 处置后复测 15 分钟，确认丢包、时延、下行吞吐恢复。",
            "4. 若传输恢复后无线 KPI 仍异常，再进入无线干扰和容量优化流程。",
            "",
        ]
    )
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")
    return output_path


async def main() -> None:
    kpi_config = _server_config("network_kpi_mcp.py")
    alarm_config = _server_config("network_alarm_mcp.py")
    topology_config = _server_config("network_topology_mcp.py")

    kpi_tools = await MCPEngine.get_mcp_tools("network_kpi_mcp", kpi_config)
    alarm_tools = await MCPEngine.get_mcp_tools("network_alarm_mcp", alarm_config)
    topology_tools = await MCPEngine.get_mcp_tools("network_topology_mcp", topology_config)

    kpi_summary = await _call(
        "network_kpi_mcp",
        kpi_config,
        "summarize_kpi_window",
        {"cell_id": CELL_ID, "start_time": START_TIME, "end_time": END_TIME},
    )
    kpi_anomalies = await _call(
        "network_kpi_mcp",
        kpi_config,
        "detect_kpi_anomaly",
        {"cell_id": CELL_ID, "start_time": START_TIME, "end_time": END_TIME},
    )
    alarm_timeline = await _call(
        "network_alarm_mcp",
        alarm_config,
        "build_alarm_timeline",
        {"site_id": SITE_ID, "start_time": START_TIME, "end_time": END_TIME},
    )
    alarm_correlation = await _call(
        "network_alarm_mcp",
        alarm_config,
        "correlate_alarms",
        {"site_id": SITE_ID, "start_time": START_TIME, "end_time": END_TIME},
    )
    service_chain = await _call(
        "network_topology_mcp",
        topology_config,
        "query_service_chain",
        {"cell_id": CELL_ID, "service": "5G eMBB"},
    )
    degraded_paths = await _call(
        "network_topology_mcp",
        topology_config,
        "find_degraded_paths",
        {"cell_id": CELL_ID},
    )
    impacted_services = await _call(
        "network_topology_mcp",
        topology_config,
        "find_impacted_services",
        {"ne_id": "PTN-NJ-GL-AGG-01"},
    )

    report = {
        "tool_counts": {
            "network_kpi_mcp": len(kpi_tools),
            "network_alarm_mcp": len(alarm_tools),
            "network_topology_mcp": len(topology_tools),
        },
        "kpi_summary": kpi_summary,
        "kpi_anomalies": kpi_anomalies,
        "alarm_timeline": alarm_timeline,
        "alarm_correlation": alarm_correlation,
        "service_chain": service_chain,
        "degraded_paths": degraded_paths,
        "impacted_services": impacted_services,
        "root_causes": _score_root_causes(kpi_anomalies, alarm_correlation, degraded_paths),
    }
    output_path = _write_report(report)
    print(json.dumps({"status": "ok", "report": str(output_path), "tool_counts": report["tool_counts"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
