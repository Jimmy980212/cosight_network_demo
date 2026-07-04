from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.agent_dispatcher.domain.plan.action.skill.mcp.engine import MCPEngine
from network_demo.adapters.noc_handoff_adapter import submit_noc_handoff
from network_demo.adapters.noc_receipt_adapter import apply_noc_receipts
from network_demo.diagnosis.incident_evidence_graph import build_incident_evidence_graph
from network_demo.diagnosis.noc_handoff import build_noc_handoff
from network_demo.diagnosis.operational_guardrails import build_operational_guardrails
from network_demo.diagnosis.scoring import score_root_causes
from network_demo.diagnosis.decision_frontier import recommend_action_frontier
from network_demo.diagnosis.active_evidence_probe import recommend_active_evidence_probes
from network_demo.diagnosis.temporal_causal_evidence import rank_root_causes_tcegr
from network_demo.diagnosis.verification_closeout import build_verification_closeout


def _suppress_mcp_stderr() -> bool:
    raw = os.environ.get("NETWORK_DEMO_SUPPRESS_MCP_STDERR", "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


@dataclass
class IncidentContext:
    incident_id: str | None = None
    scenario_id: str = "CASE-5G-SPEED-DROP-001"
    question: str = "南京鼓楼区 NJ-GL-001-5G-01 小区 5G 下行速率突降，请定位根因并给出处置建议。"
    city: str = "南京"
    district: str = "鼓楼区"
    cell_id: str = "NJ-GL-001-5G-01"
    site_id: str = "NJ-GL-001"
    ne_id: str = "PTN-NJ-GL-AGG-01"
    service: str = "5G eMBB"
    incident_time: str = "2026-06-17 10:00:00"
    start_time: str = "2026-06-17 09:30:00"
    end_time: str = "2026-06-17 10:30:00"
    input_metadata: dict[str, Any] = field(default_factory=dict)


def _server_config(script_name: str) -> dict[str, Any]:
    env = dict(os.environ)
    pythonpath = env.get("PYTHONPATH", "")
    repo_root = str(REPO_ROOT)
    env["PYTHONPATH"] = repo_root if not pythonpath else repo_root + os.pathsep + pythonpath
    return {
        "command": sys.executable,
        "args": [str(REPO_ROOT / "network_demo" / "mcp_servers" / script_name)],
        "cwd": str(REPO_ROOT),
        "env": env,
        "suppress_stderr": _suppress_mcp_stderr(),
    }


def _root_cause_category(root_cause: str) -> str:
    if root_cause.startswith("告警抑制") or "漏告警" in root_cause:
        return "alarm_suppressed_outage"
    if root_cause.startswith("误告警") or "低业务影响" in root_cause:
        return "false_alarm_low_impact"
    if any(token in root_cause for token in ("UPF", "核心网", "Core", "GTP", "N6")):
        return "core_upf_latency"
    if root_cause.startswith("传输"):
        return "transport_congestion"
    if root_cause.startswith("无线"):
        return "radio_interference"
    if root_cause.startswith("切换"):
        return "mobility_parameter"
    return "general_network_fault"


SOURCE_METADATA_KEYS = (
    "mode",
    "source_system",
    "dataset",
    "source_path",
    "endpoint",
    "fallback_used",
    "fallback_reason",
)


def _source_metadata_from_record(record: dict[str, Any]) -> dict[str, Any] | None:
    source_system = record.get("source_system")
    source_mode = record.get("source_mode")
    if not source_system or not source_mode:
        return None
    metadata = {
        "mode": source_mode,
        "source_system": source_system,
        "dataset": record.get("source_dataset"),
        "source_collection": record.get("source_collection"),
        "source_record_id": record.get("source_record_id"),
        "fallback_used": record.get("source_fallback_used", False),
        "fallback_reason": record.get("source_fallback_reason"),
        "endpoint": record.get("source_endpoint"),
    }
    return {key: value for key, value in metadata.items() if value not in (None, "")}


def _extract_source_metadata(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if isinstance(value.get("data_source"), dict):
            found.append({key: item for key, item in value["data_source"].items() if key in SOURCE_METADATA_KEYS})
        record_metadata = _source_metadata_from_record(value)
        if record_metadata:
            found.append(record_metadata)
        for child in value.values():
            found.extend(_extract_source_metadata(child))
    elif isinstance(value, list):
        for item in value:
            found.extend(_extract_source_metadata(item))
    return found


def _dedupe_source_metadata(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    deduped: list[dict[str, Any]] = []
    for item in items:
        key = (
            item.get("mode"),
            item.get("source_system"),
            item.get("dataset"),
            item.get("source_collection"),
            item.get("endpoint"),
            bool(item.get("fallback_used")),
            item.get("fallback_reason"),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return deduped


def _summarize_source_metadata(items: list[dict[str, Any]]) -> dict[str, Any]:
    sources = _dedupe_source_metadata(items)
    return {
        "sources": sources,
        "data_modes": sorted({str(item.get("mode")) for item in sources if item.get("mode")}),
        "source_systems": sorted({str(item.get("source_system")) for item in sources if item.get("source_system")}),
        "datasets": sorted({str(item.get("dataset")) for item in sources if item.get("dataset")}),
        "fallback_used": any(bool(item.get("fallback_used")) for item in sources),
    }


def _collect_source_summary(evidence: dict[str, Any]) -> dict[str, Any]:
    evidence_items: dict[str, dict[str, Any]] = {}
    all_sources: list[dict[str, Any]] = []
    for key, value in evidence.items():
        sources = _extract_source_metadata(value)
        if sources:
            item_summary = _summarize_source_metadata(sources)
            evidence_items[key] = item_summary
            all_sources.extend(item_summary["sources"])

    global_summary = _summarize_source_metadata(all_sources)
    fallback_items = [
        key
        for key, item in evidence_items.items()
        if bool(item.get("fallback_used"))
    ]
    return {
        "evidence_items": evidence_items,
        "data_modes": global_summary["data_modes"],
        "source_systems": global_summary["source_systems"],
        "datasets": global_summary["datasets"],
        "fallback_used": bool(fallback_items),
        "fallback_items": fallback_items,
    }


class DiagnosisWorkflow:
    """Deterministic multi-role workflow for the competition-grade network demo."""

    def __init__(self, context: IncidentContext | None = None) -> None:
        self.context = context or IncidentContext()
        self.servers = {
            "network_kpi_mcp": _server_config("network_kpi_mcp.py"),
            "network_alarm_mcp": _server_config("network_alarm_mcp.py"),
            "network_topology_mcp": _server_config("network_topology_mcp.py"),
            "network_config_mcp": _server_config("network_config_mcp.py"),
            "network_ticket_mcp": _server_config("network_ticket_mcp.py"),
            "network_knowledge_mcp": _server_config("network_knowledge_mcp.py"),
            "network_impact_mcp": _server_config("network_impact_mcp.py"),
            "network_policy_mcp": _server_config("network_policy_mcp.py"),
            "network_causal_mcp": _server_config("network_causal_mcp.py"),
        }
        self.trace: list[dict[str, Any]] = []

    def _build_dag(self) -> dict[str, Any]:
        return {
            "title": "通信网络故障根因诊断与闭环处置",
            "nodes": [
                {"id": "identify", "name": "识别受影响对象与时间窗", "depends_on": []},
                {"id": "kpi", "name": "KPI 与基线异常分析", "depends_on": ["identify"]},
                {"id": "alarm", "name": "告警时间线与关联分析", "depends_on": ["identify"]},
                {"id": "topology", "name": "拓扑服务链与劣化路径分析", "depends_on": ["identify"]},
                {"id": "config", "name": "配置变更与割接风险分析", "depends_on": ["identify"]},
                {"id": "ticket", "name": "投诉工单与维护单时间对齐", "depends_on": ["identify"]},
                {"id": "knowledge", "name": "历史案例与处置知识检索", "depends_on": ["kpi", "alarm", "topology", "config", "ticket"]},
                {"id": "tcegr", "name": "T-CEGR 时序因果证据图推理与反事实消融", "depends_on": ["knowledge"]},
                {"id": "active_probe", "name": "Active Evidence Probe / EIG 主动取证推荐", "depends_on": ["tcegr", "impact"]},
                {"id": "rca", "name": "多证据融合根因排序", "depends_on": ["kpi", "alarm", "topology", "config", "ticket", "knowledge", "tcegr"]},
                {"id": "impact", "name": "业务影响与 SLA 风险评估", "depends_on": ["rca"]},
                {"id": "action", "name": "生成处置、回退与验证方案", "depends_on": ["rca", "impact", "active_probe"]},
                {"id": "governance", "name": "动作治理与审批边界校验", "depends_on": ["action"]},
                {"id": "decision_frontier", "name": "Decision Frontier 多目标动作排序", "depends_on": ["governance"]},
                {"id": "handoff", "name": "生成 NOC 工单、审批与验证交接包", "depends_on": ["decision_frontier"]},
                {"id": "report", "name": "生成闭环报告与演示看板", "depends_on": ["handoff"]},
            ],
        }

    async def _list_tools(self) -> dict[str, Any]:
        inventory = {}
        for name, config in self.servers.items():
            started = time.perf_counter()
            tools = await MCPEngine.get_mcp_tools(name, config)
            inventory[name] = {
                "tool_count": len(tools),
                "tools": [getattr(tool, "name", "") for tool in tools],
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        return inventory

    async def _call(self, server_name: str, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        started = time.perf_counter()
        trace_item = {"server": server_name, "tool": tool_name, "args": args}
        try:
            raw = await MCPEngine.invoke_mcp_tool(server_name, self.servers[server_name], tool_name, args)
            result = json.loads(raw)
            sources = _dedupe_source_metadata(_extract_source_metadata(result))
            if sources:
                trace_item["data_sources"] = sources
                if len(sources) == 1:
                    trace_item["data_source"] = sources[0]
            trace_item.update({"status": "ok", "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)})
            self.trace.append(trace_item)
            return result
        except Exception as exc:
            trace_item.update(
                {
                    "status": "error",
                    "error": str(exc),
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                }
            )
            self.trace.append(trace_item)
            return {"error": str(exc), "server": server_name, "tool": tool_name}

    async def _collect_evidence(self) -> dict[str, Any]:
        c = self.context
        tasks = {
            "kpi_summary": self._call(
                "network_kpi_mcp",
                "summarize_kpi_window",
                {"cell_id": c.cell_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "kpi_anomalies": self._call(
                "network_kpi_mcp",
                "detect_kpi_anomaly",
                {"cell_id": c.cell_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "alarm_timeline": self._call(
                "network_alarm_mcp",
                "build_alarm_timeline",
                {"site_id": c.site_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "alarm_correlation": self._call(
                "network_alarm_mcp",
                "correlate_alarms",
                {"site_id": c.site_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "service_chain": self._call(
                "network_topology_mcp",
                "query_service_chain",
                {"cell_id": c.cell_id, "service": c.service},
            ),
            "degraded_paths": self._call(
                "network_topology_mcp",
                "find_degraded_paths",
                {"cell_id": c.cell_id},
            ),
            "impacted_services": self._call(
                "network_topology_mcp",
                "find_impacted_services",
                {"ne_id": c.ne_id},
            ),
            "config_snapshots": self._call(
                "network_config_mcp",
                "query_config_snapshots",
                {"cell_id": c.cell_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "config_diff": self._call(
                "network_config_mcp",
                "diff_config_snapshots",
                {"cell_id": c.cell_id},
            ),
            "change_records": self._call(
                "network_config_mcp",
                "query_change_records",
                {"ne_id": c.ne_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "incident_change_correlation": self._call(
                "network_config_mcp",
                "correlate_changes_with_incident",
                {"cell_id": c.cell_id, "ne_id": c.ne_id, "incident_time": c.incident_time},
            ),
            "risk_changes": self._call(
                "network_config_mcp",
                "identify_risky_changes",
                {"ne_id": c.ne_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "tickets": self._call(
                "network_ticket_mcp",
                "query_tickets",
                {"start_time": c.start_time, "end_time": c.end_time},
            ),
            "complaints": self._call(
                "network_ticket_mcp",
                "query_complaints",
                {"related_cell_id": c.cell_id, "start_time": c.start_time, "end_time": c.end_time},
            ),
            "incident_ticket_correlation": self._call(
                "network_ticket_mcp",
                "correlate_tickets_with_incident",
                {"cell_id": c.cell_id, "ne_id": c.ne_id, "incident_time": c.incident_time},
            ),
            "dispatch_actions": self._call(
                "network_ticket_mcp",
                "generate_dispatch_actions",
                {
                    "cell_id": c.cell_id,
                    "ne_id": c.ne_id,
                    "incident_time": c.incident_time,
                    "city": c.city,
                    "district": c.district,
                },
            ),
            "recovery_verification": self._call(
                "network_ticket_mcp",
                "suggest_recovery_verification",
                {"cell_id": c.cell_id, "ne_id": c.ne_id},
            ),
        }
        results = await asyncio.gather(*tasks.values())
        evidence = dict(zip(tasks.keys(), results, strict=True))
        evidence["context"] = asdict(c)
        evidence["config_evidence"] = {
            "snapshots": evidence["config_snapshots"],
            "config_diff": evidence["config_diff"],
            "change_records": evidence["change_records"],
            "incident_change_correlation": evidence["incident_change_correlation"],
            "risk_changes": evidence["risk_changes"],
        }
        evidence["ticket_evidence"] = {
            "tickets": evidence["tickets"],
            "complaints": evidence["complaints"],
            "incident_ticket_correlation": evidence["incident_ticket_correlation"],
            "dispatch_actions": evidence["dispatch_actions"],
            "recovery_verification": evidence["recovery_verification"],
        }
        return evidence

    async def _collect_knowledge(self, preliminary_rca: dict[str, Any]) -> dict[str, Any]:
        primary = preliminary_rca["ranked_root_causes"][0]
        scoring_inputs = preliminary_rca.get("scoring_inputs", {})
        root_cause_hint = primary["root_cause"]
        root_cause_category = _root_cause_category(root_cause_hint)
        kpi_metrics = ",".join(scoring_inputs.get("anomaly_metrics", []))
        alarm_names = ",".join(scoring_inputs.get("alarm_names", []))
        evidence_gaps = "; ".join(preliminary_rca.get("conflict_resolution", []))

        tasks = {
            "similar_fault_cases": self._call(
                "network_knowledge_mcp",
                "retrieve_similar_fault_cases",
                {
                    "symptom_text": self.context.question,
                    "root_cause_hint": root_cause_hint,
                    "kpi_metrics": kpi_metrics,
                    "alarm_names": alarm_names,
                    "limit": 3,
                },
            ),
            "fault_playbook": self._call(
                "network_knowledge_mcp",
                "query_fault_playbook",
                {"root_cause_category": root_cause_category, "root_cause_hint": root_cause_hint},
            ),
            "diagnosis_rule": self._call(
                "network_knowledge_mcp",
                "explain_diagnosis_rule",
                {"root_cause_category": root_cause_category, "root_cause_hint": root_cause_hint},
            ),
            "next_probe": self._call(
                "network_knowledge_mcp",
                "recommend_next_probe",
                {"root_cause_hint": root_cause_hint, "evidence_gaps": evidence_gaps},
            ),
            "case_lessons": self._call(
                "network_knowledge_mcp",
                "summarize_case_lessons",
                {"root_cause_category": root_cause_category, "root_cause_hint": root_cause_hint},
            ),
        }
        results = await asyncio.gather(*tasks.values())
        knowledge = dict(zip(tasks.keys(), results, strict=True))
        knowledge["root_cause_category"] = root_cause_category
        return knowledge

    async def _collect_business_impact(self, evidence: dict[str, Any], rca: dict[str, Any]) -> dict[str, Any]:
        primary = rca["ranked_root_causes"][0]
        root_cause_category = _root_cause_category(primary["root_cause"])
        impacted_service_count = int(evidence.get("impacted_services", {}).get("impacted_count", 1) or 1)
        complaint_count = int(evidence.get("complaints", {}).get("count", 0) or 0)

        affected_users = await self._call(
            "network_impact_mcp",
            "estimate_affected_users",
            {
                "cell_id": self.context.cell_id,
                "root_cause_category": root_cause_category,
                "degradation_ratio": max(primary["confidence"], 0.5),
                "impacted_service_count": impacted_service_count,
                "complaint_count": complaint_count,
            },
        )
        affected_count = int(affected_users.get("affected_users", 0) or 0)
        sla_risk = await self._call(
            "network_impact_mcp",
            "estimate_sla_risk",
            {
                "cell_id": self.context.cell_id,
                "root_cause_category": root_cause_category,
                "affected_users": affected_count,
                "complaint_count": complaint_count,
            },
        )
        priority = await self._call(
            "network_impact_mcp",
            "rank_business_priority",
            {
                "cell_id": self.context.cell_id,
                "root_cause_category": root_cause_category,
                "affected_users": affected_count,
                "sla_risk": float(sla_risk.get("sla_risk", 0.0) or 0.0),
                "complaint_count": complaint_count,
            },
        )
        mttr_saving = await self._call(
            "network_impact_mcp",
            "estimate_mttr_saving",
            {
                "root_cause_category": root_cause_category,
                "evidence_domain_count": 7,
                "tool_call_count": len(self.trace),
            },
        )
        customer_statement = await self._call(
            "network_impact_mcp",
            "generate_customer_statement",
            {
                "cell_id": self.context.cell_id,
                "incident_time": self.context.incident_time,
                "root_cause_category": root_cause_category,
                "priority": priority.get("priority", "P2"),
            },
        )
        return {
            "root_cause_category": root_cause_category,
            "affected_users": affected_users,
            "sla_risk": sla_risk,
            "business_priority": priority,
            "mttr_saving": mttr_saving,
            "customer_statement": customer_statement,
        }

    def _closed_loop_actions(self, rca: dict[str, Any]) -> list[dict[str, Any]]:
        primary = rca["ranked_root_causes"][0]
        root_cause = primary["root_cause"]
        if root_cause.startswith("告警抑制") or "漏告警" in root_cause:
            first_owner = "监控值班"
            first_action = f"复核 {self.context.ne_id} 的告警抑制、心跳告警和小区服务状态，保留配置、KPI、拓扑和投诉快照。"
            fallback_owner = "无线维护"
            fallback_action = "若恢复告警升级后小区仍不可用，派无线维护 owner 处理退服并回传复测证据。"
            fallback_verification = ["cell_oper_state == enabled", "RRC 成功率恢复", "无新增客户投诉"]
        elif root_cause.startswith("误告警") or "低业务影响" in root_cause:
            first_owner = "监控值班"
            first_action = f"保留 {self.context.cell_id} 的告警、KPI、拓扑和工单快照，确认当前不满足故障升级条件。"
            fallback_owner = "NOC"
            fallback_action = "若后续出现 KPI 劣化、major/critical 告警或客户投诉，再按对应根因重新建单并升级专业 owner。"
            fallback_verification = ["无新增 major/critical 告警", "KPI 保持基线附近", "投诉量为 0"]
        elif any(token in root_cause for token in ("UPF", "核心网", "Core", "GTP", "N6")):
            first_owner = "核心网专业"
            first_action = f"核查 {self.context.ne_id} 的 UPF CPU、N6/GTP-U 队列、PDU 会话成功率和用户面路径时延。"
            fallback_owner = "传输专业"
            fallback_action = "若 UPF/N6 侧恢复后 KPI 仍异常，复核接入回传链路、传输汇聚和无线侧负荷。"
            fallback_verification = ["backhaul_latency_ms < 10", "packet_loss_pct < 0.1", "PRB/CQI/SINR 指标恢复"]
        elif root_cause.startswith("传输"):
            first_owner = "传输专业"
            first_action = f"核查 {self.context.ne_id} 上相关业务 VLAN 的临时迁移流量、链路利用率、丢包和时延。"
            fallback_owner = "无线优化"
            fallback_action = "若传输恢复后无线 KPI 仍异常，进入无线干扰、容量和参数复核流程。"
            fallback_verification = ["PRB/CQI/SINR 指标恢复", "RRC/切换成功率恢复"]
        elif root_cause.startswith("无线"):
            first_owner = "无线优化"
            first_action = f"核查 {self.context.cell_id} 的 SINR/CQI、干扰噪声、邻区负荷和现场干扰源。"
            fallback_owner = "传输专业"
            fallback_action = "若干扰排查后吞吐仍未恢复，复核传输时延、丢包和业务链状态。"
            fallback_verification = ["packet_loss_pct < 0.1", "backhaul_latency_ms < 10"]
        elif root_cause.startswith("切换"):
            first_owner = "无线优化"
            first_action = f"核查 {self.context.ne_id} 最近的切换参数、邻区关系和变更单执行记录。"
            fallback_owner = "监控值班"
            fallback_action = "若参数回滚后投诉仍增长，扩展排查邻区覆盖、干扰和终端分布。"
            fallback_verification = ["投诉量不再增加", "无线链路失败告警清除"]
        else:
            first_owner = "NOC"
            first_action = "复核首要根因对应证据链，确认处置 owner 与回退窗口。"
            fallback_owner = "NOC"
            fallback_action = "若首要根因处置无效，按候选根因排序进入下一专业复核。"
            fallback_verification = ["关键 KPI 恢复", "无新增 critical 告警"]

        return [
            {
                "step": 1,
                "owner": first_owner,
                "priority": None,
                "action": first_action,
                "verification": ["确认故障对象与时间窗匹配", "确认首要证据链成立"],
            },
            {
                "step": 2,
                "owner": first_owner,
                "priority": None,
                "action": primary["recommended_action"],
                "verification": primary["verification_kpis"],
            },
            {
                "step": 3,
                "owner": "监控值班",
                "priority": None,
                "action": "处置后观察 15 分钟，持续采集 KPI、告警、业务链状态。",
                "verification": ["无新增 critical 传输告警", "投诉量不再增加"],
            },
            {
                "step": 4,
                "owner": fallback_owner,
                "priority": None,
                "action": fallback_action,
                "verification": fallback_verification,
            },
        ]

    async def _govern_closed_loop_actions(
        self,
        root_cause_analysis: dict[str, Any],
        closed_loop_actions: list[dict[str, Any]],
        business_impact: dict[str, Any],
    ) -> dict[str, Any]:
        primary = root_cause_analysis["ranked_root_causes"][0]
        root_cause_category = business_impact.get("root_cause_category") or _root_cause_category(primary["root_cause"])
        context = {
            **asdict(self.context),
            "root_cause": primary["root_cause"],
            "root_cause_category": root_cause_category,
        }
        return await self._call(
            "network_policy_mcp",
            "govern_closed_loop_actions",
            {
                "root_cause_category": root_cause_category,
                "context_json": json.dumps(context, ensure_ascii=False),
                "actions_json": json.dumps(closed_loop_actions, ensure_ascii=False),
                "business_impact_json": json.dumps(business_impact, ensure_ascii=False),
            },
        )

    async def _run_tcegr_analysis(
        self,
        evidence: dict[str, Any],
        baseline_root_cause_analysis: dict[str, Any],
        phase: str,
    ) -> dict[str, Any]:
        candidates = baseline_root_cause_analysis.get("ranked_root_causes", [])
        result = await self._call(
            "network_causal_mcp",
            "rank_root_causes_tcegr",
            {
                "evidence_json": json.dumps(evidence, ensure_ascii=False, default=str),
                "root_cause_candidates_json": json.dumps(candidates, ensure_ascii=False, default=str),
                "baseline_root_cause_analysis_json": json.dumps(
                    baseline_root_cause_analysis,
                    ensure_ascii=False,
                    default=str,
                ),
            },
        )
        if result.get("error"):
            result = rank_root_causes_tcegr(evidence, candidates, baseline_root_cause_analysis)
            result["mcp_fallback_used"] = True
            result["mcp_fallback_error"] = self.trace[-1].get("error") if self.trace else result.get("error")
        result["phase"] = phase
        result["production_applicable"] = False
        return result

    async def _run_active_evidence_probe(
        self,
        evidence: dict[str, Any],
        tcegr_analysis: dict[str, Any],
        business_impact: dict[str, Any],
        phase: str,
    ) -> dict[str, Any]:
        rankings = tcegr_analysis.get("root_cause_ranking") or tcegr_analysis.get("root_cause_analysis", {}).get(
            "ranked_root_causes",
            [],
        )
        result = await self._call(
            "network_causal_mcp",
            "recommend_active_evidence_probes",
            {
                "evidence_json": json.dumps(evidence, ensure_ascii=False, default=str),
                "tcegr_rankings_json": json.dumps(rankings, ensure_ascii=False, default=str),
                "business_impact_json": json.dumps(business_impact, ensure_ascii=False, default=str),
                "max_items": 6,
            },
        )
        if result.get("error"):
            result = recommend_active_evidence_probes(
                evidence=evidence,
                tcegr_rankings=rankings,
                business_impact=business_impact,
                max_items=6,
            )
            result["mcp_fallback_used"] = True
            result["mcp_fallback_error"] = self.trace[-1].get("error") if self.trace else result.get("error")
        result["phase"] = phase
        result["production_applicable"] = False
        return result

    async def _run_decision_frontier(
        self,
        root_cause_analysis: dict[str, Any],
        closed_loop_actions: list[dict[str, Any]],
        business_impact: dict[str, Any],
        action_governance: dict[str, Any],
        tcegr_analysis: dict[str, Any],
    ) -> dict[str, Any]:
        result = await self._call(
            "network_causal_mcp",
            "recommend_action_frontier",
            {
                "root_cause_analysis_json": json.dumps(root_cause_analysis, ensure_ascii=False, default=str),
                "closed_loop_actions_json": json.dumps(closed_loop_actions, ensure_ascii=False, default=str),
                "business_impact_json": json.dumps(business_impact, ensure_ascii=False, default=str),
                "action_governance_json": json.dumps(action_governance, ensure_ascii=False, default=str),
                "tcegr_analysis_json": json.dumps(tcegr_analysis, ensure_ascii=False, default=str),
            },
        )
        if result.get("error"):
            result = recommend_action_frontier(
                root_cause_analysis=root_cause_analysis,
                closed_loop_actions=closed_loop_actions,
                business_impact=business_impact,
                action_governance=action_governance,
                tcegr_analysis=tcegr_analysis,
            )
            result["mcp_fallback_used"] = True
            result["mcp_fallback_error"] = self.trace[-1].get("error") if self.trace else result.get("error")
        result["production_applicable"] = False
        return result

    def _tool_count_for_servers(self, server_names: list[str]) -> int:
        server_set = set(server_names)
        return sum(1 for item in self.trace if item.get("server") in server_set)

    def _build_agent_role_trace(
        self,
        dag: dict[str, Any],
        tool_inventory: dict[str, Any],
        evidence: dict[str, Any],
        root_cause_analysis: dict[str, Any],
        business_impact: dict[str, Any],
        closed_loop_actions: list[dict[str, Any]],
        action_governance: dict[str, Any],
        decision_frontier: dict[str, Any],
        source_summary: dict[str, Any],
        noc_handoff: dict[str, Any],
        noc_handoff_submission: dict[str, Any],
        verification_closeout: dict[str, Any],
        noc_receipt_replay: dict[str, Any],
    ) -> list[dict[str, Any]]:
        root_causes = root_cause_analysis.get("ranked_root_causes", [])
        primary = root_causes[0] if root_causes else {}
        business_priority = business_impact.get("business_priority", {})
        affected_users = business_impact.get("affected_users", {})
        mttr_saving = business_impact.get("mttr_saving", {})
        policy_summary = action_governance.get("policy_summary", {})
        handoff_summary = noc_handoff.get("handoff_summary", {})
        closeout_summary = verification_closeout.get("closeout_summary", {})
        receipt_summary = noc_receipt_replay.get("receipt_summary", {})
        knowledge = evidence.get("knowledge_evidence", {})
        tcegr_analysis = evidence.get("tcegr_analysis") or evidence.get("tcegr_analysis_initial") or {}
        tcegr_graph_summary = tcegr_analysis.get("graph", {}).get("summary", {})
        tcegr_summary = tcegr_analysis.get("root_cause_analysis", {}).get("tcegr_summary", {})
        tcegr_ablation = tcegr_analysis.get("counterfactual_ablation", {})
        tcegr_next_probes = tcegr_analysis.get("next_probes", [])
        active_probe = evidence.get("active_evidence_probe") or evidence.get("active_evidence_probe_initial") or {}
        active_probe_summary = active_probe.get("summary", {})
        active_probe_go_no_go = active_probe.get("go_no_go", {})
        active_probe_items = active_probe.get("active_probes", [])
        frontier_summary = decision_frontier.get("summary", {})
        frontier_go_no_go = decision_frontier.get("go_no_go", {})
        similar_cases = knowledge.get("similar_fault_cases", {}).get("similar_cases", [])
        playbooks = knowledge.get("fault_playbook", {}).get("playbooks", [])
        counter_evidence_covered = sum(1 for item in root_causes if item.get("counter_evidence"))
        counter_evidence_rate = round(counter_evidence_covered / len(root_causes), 4) if root_causes else 0.0

        def role(
            role_id: str,
            role_name: str,
            status: str,
            dag_nodes: list[str],
            tool_domains: list[str],
            output_summary: str,
            evidence_summary: dict[str, Any],
            handoff_contract: str,
        ) -> dict[str, Any]:
            return {
                "role_id": role_id,
                "role": role_name,
                "status": status,
                "dag_nodes": dag_nodes,
                "tool_domains": tool_domains,
                "tool_call_count": self._tool_count_for_servers(tool_domains),
                "input_contract": {
                    "scenario_id": self.context.scenario_id,
                    "cell_id": self.context.cell_id,
                    "time_window": [self.context.start_time, self.context.end_time],
                },
                "output_summary": output_summary,
                "evidence_summary": evidence_summary,
                "handoff_contract": handoff_contract,
            }

        receipt_status = "ok" if noc_receipt_replay.get("status") == "applied" else "skipped"
        if noc_receipt_replay.get("status") in {"error", "failed"}:
            receipt_status = "needs_attention"

        return [
            role(
                "noc_planner",
                "NOC Planner",
                "ok" if dag.get("nodes") else "needs_attention",
                ["identify"],
                [],
                "生成通信网络诊断 DAG，并定义并行取证、RCA、治理、交接和报告节点。",
                {"dag_node_count": len(dag.get("nodes", []))},
                "incident_context -> evidence_plan",
            ),
            role(
                "evidence_collector",
                "Evidence Collector",
                "ok" if len(source_summary.get("datasets", [])) >= 5 and not source_summary.get("fallback_used") else "needs_attention",
                ["kpi", "alarm", "topology", "config", "ticket"],
                [
                    "network_kpi_mcp",
                    "network_alarm_mcp",
                    "network_topology_mcp",
                    "network_config_mcp",
                    "network_ticket_mcp",
                ],
                "并行采集 KPI、告警、拓扑、配置、工单/投诉证据并保留来源元数据。",
                {
                    "datasets": source_summary.get("datasets", []),
                    "source_systems": source_summary.get("source_systems", []),
                    "fallback_used": source_summary.get("fallback_used", False),
                },
                "evidence_plan -> shared_evidence",
            ),
            role(
                "knowledge_retriever",
                "Knowledge Retriever",
                "ok" if similar_cases and playbooks else "needs_attention",
                ["knowledge"],
                ["network_knowledge_mcp"],
                "检索历史案例、处置剧本、诊断规则和下一步 probe 建议。",
                {"similar_case_count": len(similar_cases), "playbook_count": len(playbooks)},
                "shared_evidence -> knowledge_evidence",
            ),
            role(
                "tcegr_reasoner",
                "T-CEGR Temporal Causal Evidence Graph Reasoner",
                "ok"
                if tcegr_analysis.get("go_no_go", {}).get("algorithm_ready")
                and tcegr_analysis.get("go_no_go", {}).get("counterfactual_ablation_ready")
                else "needs_attention",
                ["tcegr", "rca"],
                ["network_causal_mcp"],
                "Builds a typed temporal causal evidence graph, ranks RCA candidates, runs counterfactual ablation, and recommends next probes.",
                {
                    "algorithm": tcegr_analysis.get("algorithm", "T-CEGR"),
                    "top1_category": tcegr_summary.get("top1_category"),
                    "top1_confidence": tcegr_summary.get("top1_confidence"),
                    "graph_nodes": tcegr_graph_summary.get("node_count", 0),
                    "graph_edges": tcegr_graph_summary.get("edge_count", 0),
                    "ablation_top1_stability_rate": tcegr_ablation.get("top1_stability_rate"),
                    "ablation_avg_top3_overlap_rate": tcegr_ablation.get("avg_top3_overlap_rate"),
                    "next_probe_count": len(tcegr_next_probes),
                    "production_applicable": tcegr_analysis.get("go_no_go", {}).get("production_applicable", False),
                },
                "knowledge_evidence + baseline_rca -> tcegr_ranked_root_causes",
            ),
            role(
                "active_evidence_probe_planner",
                "Active Evidence Probe / EIG Planner",
                "ok"
                if active_probe_go_no_go.get("algorithm_ready")
                and active_probe_go_no_go.get("expected_information_gain_ready")
                and active_probe_go_no_go.get("production_applicable") is False
                else "needs_attention",
                ["active_probe"],
                ["network_causal_mcp"],
                "Ranks next MCP evidence calls by expected information gain, uncertainty reduction, business risk, and probe cost.",
                {
                    "algorithm": active_probe.get("algorithm_name", "Active Evidence Probe / Expected Information Gain"),
                    "probe_count": active_probe_summary.get("probe_count", len(active_probe_items)),
                    "top_probe_id": active_probe_summary.get("top_probe_id"),
                    "top_mcp_tool": active_probe_summary.get("top_mcp_tool"),
                    "top_information_gain": active_probe_summary.get("top_information_gain"),
                    "avg_expected_uncertainty_reduction": active_probe_summary.get(
                        "avg_expected_uncertainty_reduction"
                    ),
                    "production_applicable": active_probe_go_no_go.get("production_applicable", False),
                },
                "tcegr_ranked_root_causes + business_impact -> eig_ranked_mcp_probes",
            ),
            role(
                "rca_analyst",
                "RCA Analyst",
                "ok" if primary and counter_evidence_rate >= 1.0 else "needs_attention",
                ["rca"],
                [],
                f"输出首要根因 `{primary.get('root_cause', 'unknown')}`，并给出候选排序、反证和置信度。",
                {
                    "candidate_count": len(root_causes),
                    "primary_confidence": primary.get("confidence"),
                    "counter_evidence_coverage_rate": counter_evidence_rate,
                },
                "shared_evidence + knowledge_evidence -> ranked_root_causes",
            ),
            role(
                "business_impact_analyst",
                "Business Impact Analyst",
                "ok" if affected_users.get("affected_users") and business_priority.get("priority") else "needs_attention",
                ["impact"],
                ["network_impact_mcp"],
                "量化影响用户、SLA 风险、业务优先级、MTTR 节省和客户沟通口径。",
                {
                    "affected_users": affected_users.get("affected_users"),
                    "priority": business_priority.get("priority"),
                    "sla_risk": business_priority.get("sla_risk"),
                    "mttr_saved_minutes": mttr_saving.get("saved_minutes"),
                },
                "ranked_root_causes -> business_impact",
            ),
            role(
                "action_governor",
                "Action Governor",
                "ok"
                if action_governance.get("audit_chain_complete")
                and int(action_governance.get("safety_policy_violations", 0) or 0) == 0
                else "needs_attention",
                ["action", "governance"],
                ["network_policy_mcp"],
                "校验动作风险、审批边界、维护窗口、回退前置条件和审计要求。",
                {
                    "governed_action_count": policy_summary.get("total_actions", len(closed_loop_actions)),
                    "approval_required_actions": policy_summary.get("approval_required_actions", 0),
                    "manual_only_actions": policy_summary.get("manual_only_actions", 0),
                    "safety_policy_violations": action_governance.get("safety_policy_violations", 0),
                },
                "business_impact + actions -> governed_actions",
            ),
            role(
                "decision_frontier_optimizer",
                "Decision Frontier Optimizer",
                "ok"
                if frontier_go_no_go.get("algorithm_ready") and frontier_go_no_go.get("frontier_ready")
                else "needs_attention",
                ["decision_frontier"],
                ["network_causal_mcp"],
                "Ranks governed actions with Pareto objectives over confidence, SLA risk, action risk, reversibility, approval cost, evidence gaps, and false-dispatch risk.",
                {
                    "algorithm": decision_frontier.get("algorithm", "T-CEGR+Decision Frontier"),
                    "pareto_frontier_count": frontier_summary.get("pareto_frontier_count", 0),
                    "top_action_step": frontier_summary.get("top_action_step"),
                    "top_action_score": frontier_summary.get("top_action_score"),
                    "false_dispatch_risk": frontier_summary.get("top_action_false_dispatch_risk"),
                    "expected_mttr_saving_minutes": frontier_summary.get("top_action_expected_mttr_saving_minutes"),
                    "production_applicable": decision_frontier.get("production_applicable", False),
                },
                "governed_actions + tcegr_ranked_root_causes -> pareto_action_frontier",
            ),
            role(
                "noc_handoff_coordinator",
                "NOC Handoff Coordinator",
                "ok"
                if handoff_summary.get("work_order_count", 0) > 0
                and noc_handoff_submission.get("status") in {"ok", "partial"}
                else "needs_attention",
                ["handoff"],
                [],
                "生成并提交工单草稿、审批请求、人工派单、客户说明、验证计划和审计包。",
                {
                    "work_orders": handoff_summary.get("work_order_count", 0),
                    "approval_requests": handoff_summary.get("approval_request_count", 0),
                    "submitted_count": noc_handoff_submission.get("submitted_count", 0),
                    "failed_count": noc_handoff_submission.get("failed_count", 0),
                    "submission_mode": noc_handoff_submission.get("mode"),
                },
                "governed_actions -> noc_handoff_package",
            ),
            role(
                "verification_closeout_coordinator",
                "Verification Closeout Coordinator",
                "ok" if closeout_summary.get("verification_result_count", 0) > 0 else "needs_attention",
                ["handoff", "report"],
                [],
                "生成处置后复测任务、关单条件、owner 确认要求和审计回写摘要。",
                {
                    "verification_result_count": closeout_summary.get("verification_result_count", 0),
                    "ticket_closeout_action_count": closeout_summary.get("ticket_closeout_action_count", 0),
                    "closeout_state": closeout_summary.get("closeout_state"),
                    "audit_packet_update_ready": closeout_summary.get("audit_packet_update_ready", False),
                },
                "noc_handoff_package -> verification_closeout",
            ),
            role(
                "noc_receipt_reconciler",
                "NOC Receipt Reconciler",
                receipt_status,
                ["handoff", "report"],
                [],
                "接收或回放外部工单、审批、执行和复测回执，推进 closeout 状态。",
                {
                    "receipt_status": noc_receipt_replay.get("status"),
                    "mode": noc_receipt_replay.get("mode"),
                    "applied_count": noc_receipt_replay.get("applied_count", 0),
                    "ready_for_ticket_closure": receipt_summary.get("ready_for_ticket_closure", False),
                    "closeout_state": noc_receipt_replay.get("closeout_state"),
                },
                "external_receipts -> closeout_update",
            ),
            role(
                "report_writer",
                "Report Writer",
                "ok",
                ["report"],
                [],
                "汇总结构化 JSON、Markdown 报告、HTML 看板、trace 和 scorecard 所需指标。",
                {
                    "trace_call_count": len(self.trace),
                    "mcp_server_count": len(tool_inventory),
                    "available_tool_count": sum(item.get("tool_count", 0) for item in tool_inventory.values()),
                },
                "all_outputs -> report_bundle",
            ),
        ]

    async def run(self) -> dict[str, Any]:
        started = time.perf_counter()
        dag = self._build_dag()
        roles = [
            {"role": "Planner", "output": "生成通信网络诊断 DAG，要求 KPI/告警/拓扑/配置/工单并行取证。"},
        ]
        tool_inventory = await self._list_tools()
        evidence = await self._collect_evidence()
        roles.append({"role": "Evidence Collector", "output": "完成 KPI、告警、拓扑、配置、工单并行取证，并写入共享证据对象。"})
        preliminary_root_cause_analysis = score_root_causes(evidence)
        knowledge_evidence = await self._collect_knowledge(preliminary_root_cause_analysis)
        evidence["knowledge_evidence"] = knowledge_evidence
        roles.append({"role": "Knowledge Retriever", "output": "检索历史相似案例、处置剧本、诊断规则和下一步取证建议，补强 RCA 可解释性。"})
        baseline_root_cause_analysis = score_root_causes(evidence)
        evidence["baseline_root_cause_analysis"] = baseline_root_cause_analysis
        tcegr_analysis_initial = await self._run_tcegr_analysis(
            evidence,
            baseline_root_cause_analysis,
            phase="post_knowledge",
        )
        evidence["tcegr_analysis_initial"] = tcegr_analysis_initial
        root_cause_analysis = tcegr_analysis_initial.get("root_cause_analysis", baseline_root_cause_analysis)
        roles.append({"role": "T-CEGR Reasoner", "output": "构建时序因果证据图，执行根因重排、反事实消融和下一步取证推荐。"})
        roles.append({"role": "RCA Analyst", "output": "融合 KPI、告警、拓扑、配置、工单和知识库证据，完成根因候选排序和冲突消解。"})
        business_impact = await self._collect_business_impact(evidence, root_cause_analysis)
        evidence["business_impact"] = business_impact
        roles.append({"role": "Business Impact Analyst", "output": "量化影响用户、SLA 风险、业务优先级、MTTR 节省和客户沟通口径。"})
        active_evidence_probe_initial = await self._run_active_evidence_probe(
            evidence,
            tcegr_analysis_initial,
            business_impact,
            phase="pre_action",
        )
        evidence["active_evidence_probe_initial"] = active_evidence_probe_initial
        closed_loop_actions = self._closed_loop_actions(root_cause_analysis)
        action_governance = await self._govern_closed_loop_actions(root_cause_analysis, closed_loop_actions, business_impact)
        if action_governance.get("governed_actions"):
            closed_loop_actions = action_governance["governed_actions"]
        evidence["action_governance"] = action_governance
        decision_frontier = await self._run_decision_frontier(
            root_cause_analysis,
            closed_loop_actions,
            business_impact,
            action_governance,
            tcegr_analysis_initial,
        )
        evidence["decision_frontier"] = decision_frontier
        source_summary = _collect_source_summary(evidence)
        noc_handoff = build_noc_handoff(
            self.context,
            root_cause_analysis,
            business_impact,
            action_governance,
            closed_loop_actions,
            source_summary,
        )
        noc_handoff_submission = submit_noc_handoff(noc_handoff)
        verification_closeout = build_verification_closeout(noc_handoff, noc_handoff_submission)
        noc_receipt_replay = apply_noc_receipts(noc_handoff, verification_closeout)
        operational_guardrails = build_operational_guardrails(
            self.context,
            root_cause_analysis,
            business_impact,
            action_governance,
            noc_handoff,
            noc_handoff_submission,
            verification_closeout,
            noc_receipt_replay,
            source_summary,
        )
        evidence["noc_handoff"] = noc_handoff
        evidence["noc_handoff_submission"] = noc_handoff_submission
        evidence["verification_closeout"] = verification_closeout
        evidence["noc_receipt_replay"] = noc_receipt_replay
        evidence["operational_guardrails"] = operational_guardrails
        tcegr_analysis = await self._run_tcegr_analysis(
            evidence,
            baseline_root_cause_analysis,
            phase="final_closed_loop",
        )
        evidence["tcegr_analysis"] = tcegr_analysis
        root_cause_analysis = tcegr_analysis.get("root_cause_analysis", root_cause_analysis)
        active_evidence_probe = await self._run_active_evidence_probe(
            evidence,
            tcegr_analysis,
            business_impact,
            phase="final_closed_loop",
        )
        evidence["active_evidence_probe"] = active_evidence_probe
        incident_evidence_graph = build_incident_evidence_graph(
            self.context,
            evidence,
            root_cause_analysis,
            closed_loop_actions,
            noc_handoff,
            verification_closeout,
            noc_receipt_replay,
            operational_guardrails,
            self.trace,
        )
        evidence["incident_evidence_graph"] = incident_evidence_graph
        roles.append({"role": "Action Governor", "output": "校验处置动作风险、审批边界、维护窗口、回退前置条件和审计要求。"})
        roles.append({"role": "Decision Frontier Optimizer", "output": "基于根因置信度、SLA 风险、动作风险、可逆性、审批成本和证据缺口生成 Pareto 动作前沿。"})
        roles.append({"role": "NOC Handoff Coordinator", "output": "生成并提交工单草稿、审批请求、人工派单、客户说明、验证计划和审计包。"})
        roles.append({"role": "Verification Closeout Coordinator", "output": "生成处置后复测任务、关单条件和审计回写摘要。"})
        if noc_receipt_replay.get("status") == "applied":
            roles.append({"role": "NOC Receipt Reconciler", "output": "回放外部工单、审批、执行和复测回执，生成可关单状态。"})
        roles.append({"role": "Report Writer", "output": "生成闭环报告、JSON 结果、HTML 看板和回放轨迹。"})

        agent_role_trace = self._build_agent_role_trace(
            dag,
            tool_inventory,
            evidence,
            root_cause_analysis,
            business_impact,
            closed_loop_actions,
            action_governance,
            decision_frontier,
            source_summary,
            noc_handoff,
            noc_handoff_submission,
            verification_closeout,
            noc_receipt_replay,
        )
        roles = [
            {
                "role": item["role"],
                "output": item["output_summary"],
                "status": item["status"],
                "tool_call_count": item["tool_call_count"],
            }
            for item in agent_role_trace
        ]
        orchestration_ready = all(item["status"] in {"ok", "skipped"} for item in agent_role_trace)
        agent_role_ok_count = sum(1 for item in agent_role_trace if item["status"] == "ok")
        agent_role_skipped_count = sum(1 for item in agent_role_trace if item["status"] == "skipped")

        available_tool_count = sum(item.get("tool_count", 0) for item in tool_inventory.values())
        root_cause_candidates = root_cause_analysis["ranked_root_causes"]
        counter_evidence_covered = sum(1 for item in root_cause_candidates if item.get("counter_evidence"))
        counter_evidence_total = len(root_cause_candidates)
        similar_cases = knowledge_evidence.get("similar_fault_cases", {}).get("similar_cases", [])
        playbooks = knowledge_evidence.get("fault_playbook", {}).get("playbooks", [])
        priority = business_impact.get("business_priority", {})
        affected_users = business_impact.get("affected_users", {})
        mttr_saving = business_impact.get("mttr_saving", {})
        policy_summary = action_governance.get("policy_summary", {})
        closeout_summary = verification_closeout.get("closeout_summary", {})
        receipt_summary = noc_receipt_replay.get("receipt_summary", {})
        guardrail_go_no_go = operational_guardrails.get("go_no_go", {})
        graph_summary = incident_evidence_graph.get("summary", {})
        graph_go_no_go = incident_evidence_graph.get("go_no_go", {})
        tcegr_graph_summary = tcegr_analysis.get("graph", {}).get("summary", {})
        tcegr_ablation = tcegr_analysis.get("counterfactual_ablation", {})
        tcegr_go_no_go = tcegr_analysis.get("go_no_go", {})
        tcegr_summary = tcegr_analysis.get("root_cause_analysis", {}).get("tcegr_summary", {})
        tcegr_baseline_comparison = tcegr_analysis.get("baseline_comparison", {})
        tcegr_next_probes = tcegr_analysis.get("next_probes", [])
        tcegr_top = tcegr_analysis.get("root_cause_ranking", [{}])[0] if tcegr_analysis.get("root_cause_ranking") else {}
        active_probe = evidence.get("active_evidence_probe") or evidence.get("active_evidence_probe_initial") or {}
        active_probe_summary = active_probe.get("summary", {})
        active_probe_go_no_go = active_probe.get("go_no_go", {})
        active_probe_items = active_probe.get("active_probes", [])
        frontier_summary = decision_frontier.get("summary", {})
        frontier_go_no_go = decision_frontier.get("go_no_go", {})
        report = {
            "context": asdict(self.context),
            "dag": dag,
            "roles": roles,
            "agent_role_trace": agent_role_trace,
            "tool_inventory": tool_inventory,
            "evidence": evidence,
            "evidence_source_summary": source_summary,
            "baseline_root_cause_analysis": baseline_root_cause_analysis,
            "tcegr_analysis": tcegr_analysis,
            "decision_frontier": decision_frontier,
            "root_cause_analysis": root_cause_analysis,
            "closed_loop_actions": closed_loop_actions,
            "noc_handoff": noc_handoff,
            "noc_handoff_submission": noc_handoff_submission,
            "verification_closeout": verification_closeout,
            "noc_receipt_replay": noc_receipt_replay,
            "operational_guardrails": operational_guardrails,
            "incident_evidence_graph": incident_evidence_graph,
            "trace": self.trace,
            "acceptance_metrics": {
                "mcp_servers": len(tool_inventory),
                "available_tool_count": available_tool_count,
                "agent_role_count": len(agent_role_trace),
                "agent_role_ok_count": agent_role_ok_count,
                "agent_role_skipped_count": agent_role_skipped_count,
                "agent_orchestration_ready": orchestration_ready,
                "evidence_domains": "KPI/告警/拓扑/配置/工单/知识库/业务影响/动作治理/回执/复测/guardrails/T-CEGR",
                "has_tcegr_analysis": tcegr_go_no_go.get("algorithm_ready", False),
                "tcegr_causal_graph_ready": tcegr_go_no_go.get("causal_graph_ready", False),
                "tcegr_counterfactual_ablation_ready": tcegr_go_no_go.get("counterfactual_ablation_ready", False),
                "tcegr_explainability_ready": tcegr_go_no_go.get("explainability_ready", False),
                "tcegr_production_applicable": tcegr_go_no_go.get("production_applicable", False),
                "tcegr_top1_category": tcegr_summary.get("top1_category"),
                "tcegr_top1_confidence": tcegr_summary.get("top1_confidence"),
                "tcegr_top1_uncertainty": tcegr_top.get("uncertainty"),
                "tcegr_top1_support_score": tcegr_top.get("support_score"),
                "tcegr_top1_counter_score": tcegr_top.get("counter_score"),
                "tcegr_score_gap_top1_top2": tcegr_summary.get("score_gap_top1_top2"),
                "tcegr_ablation_top1_stability_rate": tcegr_ablation.get("top1_stability_rate"),
                "tcegr_ablation_avg_top3_overlap_rate": tcegr_ablation.get("avg_top3_overlap_rate"),
                "tcegr_ablation_stable": tcegr_ablation.get("stable"),
                "tcegr_baseline_top1_changed": tcegr_baseline_comparison.get("top1_changed"),
                "tcegr_baseline_top3_overlap_rate": tcegr_baseline_comparison.get("top3_overlap_rate"),
                "tcegr_graph_node_count": tcegr_graph_summary.get("node_count", 0),
                "tcegr_graph_edge_count": tcegr_graph_summary.get("edge_count", 0),
                "tcegr_graph_support_edge_count": tcegr_graph_summary.get("support_edge_count", 0),
                "tcegr_graph_counter_evidence_edge_count": tcegr_graph_summary.get("counter_evidence_edge_count", 0),
                "tcegr_next_probe_count": len(tcegr_next_probes),
                "has_active_evidence_probe": bool(active_probe_items),
                "active_probe_ready": active_probe_go_no_go.get("algorithm_ready", False),
                "active_probe_expected_information_gain_ready": active_probe_go_no_go.get(
                    "expected_information_gain_ready",
                    False,
                ),
                "active_probe_count": active_probe_summary.get("probe_count", len(active_probe_items)),
                "active_probe_top_probe_id": active_probe_summary.get("top_probe_id"),
                "active_probe_top_mcp_tool": active_probe_summary.get("top_mcp_tool"),
                "active_probe_top_information_gain": active_probe_summary.get("top_information_gain"),
                "active_probe_avg_information_gain": active_probe_summary.get("avg_information_gain"),
                "active_probe_avg_expected_uncertainty_reduction": active_probe_summary.get(
                    "avg_expected_uncertainty_reduction"
                ),
                "active_probe_production_applicable": active_probe_go_no_go.get("production_applicable", False),
                "has_decision_frontier": frontier_go_no_go.get("algorithm_ready", False),
                "decision_frontier_ready": frontier_go_no_go.get("frontier_ready", False),
                "decision_frontier_pareto_action_count": frontier_summary.get("pareto_frontier_count", 0),
                "decision_frontier_top_action_step": frontier_summary.get("top_action_step"),
                "decision_frontier_top_action_score": frontier_summary.get("top_action_score"),
                "decision_frontier_false_dispatch_risk": frontier_summary.get("top_action_false_dispatch_risk"),
                "decision_frontier_action_risk_score": frontier_summary.get("top_action_risk_score"),
                "decision_frontier_expected_mttr_saving_minutes": frontier_summary.get(
                    "top_action_expected_mttr_saving_minutes"
                ),
                "decision_frontier_human_approval_hit_rate": frontier_summary.get("human_approval_hit_rate"),
                "decision_frontier_production_applicable": decision_frontier.get("production_applicable", False),
                "root_cause_candidates": len(root_cause_candidates),
                "has_rollback": all("rollback" in item for item in root_cause_analysis["ranked_root_causes"]),
                "has_verification_kpis": all(item.get("verification_kpis") for item in root_cause_analysis["ranked_root_causes"]),
                "has_counter_evidence": counter_evidence_total > 0 and counter_evidence_covered == counter_evidence_total,
                "counter_evidence_candidate_count": counter_evidence_covered,
                "counter_evidence_total_candidates": counter_evidence_total,
                "counter_evidence_coverage_rate": round(counter_evidence_covered / counter_evidence_total, 4)
                if counter_evidence_total
                else 0.0,
                "historical_case_count": len(similar_cases),
                "has_knowledge_cases": bool(similar_cases),
                "has_fault_playbook": bool(playbooks),
                "affected_users": affected_users.get("affected_users"),
                "business_priority": priority.get("priority"),
                "sla_risk": priority.get("sla_risk"),
                "mttr_saved_minutes": mttr_saving.get("saved_minutes"),
                "has_business_impact": bool(priority.get("priority") and affected_users.get("affected_users")),
                "has_action_governance": bool(action_governance.get("governed_actions")),
                "governed_action_count": policy_summary.get("total_actions", 0),
                "approval_required_actions": policy_summary.get("approval_required_actions", 0),
                "manual_only_actions": policy_summary.get("manual_only_actions", 0),
                "automation_allowed_actions": policy_summary.get("automation_allowed_actions", 0),
                "blocked_by_policy_actions": policy_summary.get("blocked_by_policy_actions", 0),
                "audit_chain_complete": action_governance.get("audit_chain_complete", False),
                "safety_policy_violations": action_governance.get("safety_policy_violations", 0),
                "has_noc_handoff": bool(noc_handoff.get("work_order_drafts")),
                "handoff_work_order_count": noc_handoff.get("handoff_summary", {}).get("work_order_count", 0),
                "approval_request_count": noc_handoff.get("handoff_summary", {}).get("approval_request_count", 0),
                "manual_dispatch_count": noc_handoff.get("handoff_summary", {}).get("manual_dispatch_count", 0),
                "automation_dry_run_count": noc_handoff.get("handoff_summary", {}).get("automation_dry_run_count", 0),
                "customer_update_ready": noc_handoff.get("handoff_summary", {}).get("customer_update_ready", False),
                "verification_plan_count": noc_handoff.get("handoff_summary", {}).get("verification_checkpoint_count", 0),
                "audit_packet_ready": noc_handoff.get("handoff_summary", {}).get("audit_packet_ready", False),
                "has_handoff_submission": noc_handoff_submission.get("status") in {"ok", "partial"},
                "handoff_submission_mode": noc_handoff_submission.get("mode"),
                "handoff_submission_status": noc_handoff_submission.get("status"),
                "handoff_submitted_count": noc_handoff_submission.get("submitted_count", 0),
                "handoff_failed_count": noc_handoff_submission.get("failed_count", 0),
                "has_verification_closeout": verification_closeout.get("status") in {"ready", "needs_attention"},
                "verification_result_count": closeout_summary.get("verification_result_count", 0),
                "ticket_closeout_action_count": closeout_summary.get("ticket_closeout_action_count", 0),
                "audit_packet_update_ready": closeout_summary.get("audit_packet_update_ready", False),
                "closeout_state": closeout_summary.get("closeout_state"),
                "ready_for_auto_closure": closeout_summary.get("ready_for_auto_closure", False),
                "has_noc_receipt_replay": noc_receipt_replay.get("status") == "applied",
                "noc_receipt_replay_mode": noc_receipt_replay.get("mode"),
                "noc_receipt_replay_status": noc_receipt_replay.get("status"),
                "noc_receipt_applied_count": noc_receipt_replay.get("applied_count", 0),
                "post_receipt_closeout_state": noc_receipt_replay.get("closeout_state"),
                "post_receipt_ready_for_ticket_closure": receipt_summary.get("ready_for_ticket_closure", False),
                "post_receipt_verification_pass_count": receipt_summary.get("verification_pass_count", 0),
                "post_receipt_verification_fail_count": receipt_summary.get("verification_fail_count", 0),
                "post_receipt_ticket_close_ready_count": receipt_summary.get("ticket_close_ready_count", 0),
                "has_operational_guardrails": bool(operational_guardrails.get("schema_version")),
                "guardrail_status": operational_guardrails.get("status"),
                "guardrail_hard_stop_count": operational_guardrails.get("hard_stop_count", 0),
                "guardrail_triggered_hard_stop_count": operational_guardrails.get("triggered_hard_stop_count", 0),
                "guardrail_human_takeover_required": operational_guardrails.get("human_takeover_required", False),
                "guardrail_diagnosis_ready": guardrail_go_no_go.get("diagnosis_ready", False),
                "guardrail_operator_evidence_ready": guardrail_go_no_go.get("operator_evidence_ready", False),
                "guardrail_external_submission_allowed": guardrail_go_no_go.get("external_submission_allowed", False),
                "guardrail_automated_observation_allowed": guardrail_go_no_go.get("automated_observation_allowed", False),
                "guardrail_auto_execution_allowed": guardrail_go_no_go.get("auto_execution_allowed", False),
                "guardrail_ticket_closure_allowed": guardrail_go_no_go.get("ticket_closure_allowed", False),
                "has_incident_evidence_graph": incident_evidence_graph.get("status") == "ready",
                "evidence_graph_node_count": graph_summary.get("node_count", 0),
                "evidence_graph_edge_count": graph_summary.get("edge_count", 0),
                "evidence_graph_domain_count": graph_summary.get("domain_count", 0),
                "evidence_graph_root_cause_count": graph_summary.get("root_cause_count", 0),
                "evidence_graph_action_count": graph_summary.get("action_count", 0),
                "evidence_graph_work_order_count": graph_summary.get("work_order_count", 0),
                "evidence_graph_verification_count": graph_summary.get("verification_count", 0),
                "evidence_graph_counter_evidence_edge_count": graph_summary.get("counter_evidence_edge_count", 0),
                "evidence_graph_closed_loop_ready": graph_go_no_go.get("closed_loop_chain_ready", False),
                "evidence_graph_rca_explainability_ready": graph_go_no_go.get("rca_explainability_ready", False),
                "evidence_graph_receipt_reconciliation_ready": graph_go_no_go.get("receipt_reconciliation_ready", False),
                "evidence_graph_operator_evidence_required_for_production": graph_go_no_go.get(
                    "operator_evidence_required_for_production", True
                ),
                "data_modes": source_summary.get("data_modes", []),
                "source_systems": source_summary.get("source_systems", []),
                "source_datasets": source_summary.get("datasets", []),
                "source_fallback_used": source_summary.get("fallback_used", False),
                "elapsed_seconds": round(time.perf_counter() - started, 2),
            },
        }
        return report
