from __future__ import annotations

import asyncio
import os
import re
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.agent_dispatcher.infrastructure.entity.AgentInstance import AgentInstance
from app.common.logger_util import logger
from app.cosight.task.plan_report_manager import plan_report_event_manager
from app.cosight.task.task_manager import TaskManager
from app.cosight.task.time_record_util import time_record
from network_demo.diagnosis import DiagnosisWorkflow, IncidentContext
from network_demo.diagnosis.reporting import (
    write_html_dashboard,
    write_json_report,
    write_markdown_report,
)
from network_demo.diagnosis.noc_event_parser import parse_noc_event_input
from network_demo.diagnosis.scenario_loader import (
    load_scenario_catalog,
    scenario_to_context_kwargs,
)


_REPORT_LOCKS: dict[str, threading.Lock] = {}
_REPORT_LOCKS_GUARD = threading.Lock()

_GLOBAL_ARTIFACTS: tuple[tuple[str, str, str], ...] = (
    (
        "scorecard",
        "network_demo/docs/scorecard.json",
        "多场景评测与比赛指标，包含准确率、MCP 工具覆盖和商业价值指标。",
    ),
    (
        "production_readiness_gate",
        "network_demo/docs/production_readiness_gate.json",
        "聚合生产门禁，当前用于区分 rehearsal ready 与 production applicable。",
    ),
    (
        "controlled_pilot_acceptance",
        "network_demo/docs/controlled_pilot_acceptance.json",
        "受控 NOC 试点 go/no-go 验收结果。",
    ),
    (
        "controlled_pilot_preflight",
        "network_demo/docs/controlled_pilot_preflight.json",
        "受控 NOC 试点执行前的只读预检，明确外部提交安全边界和 hard stop。",
    ),
    (
        "operator_evidence_intake_audit",
        "network_demo/docs/operator_evidence_intake_audit.json",
        "运营商真实 profile、脱敏样例、外部回执和授权的证据缺口审计。",
    ),
    (
        "operator_evidence_request_packet",
        "network_demo/docs/operator_evidence_request_packet.md",
        "按 owner 拆分的运营商证据请求包，可直接用于真实 NOC 试点材料收集。",
    ),
    (
        "operator_delivery_status",
        "network_demo/docs/operator_delivery_status.json",
        "运营商侧交付状态总览，汇总 owner 进展、数据集清单、阻塞项和可运行验证命令。",
    ),
    (
        "operator_sample_quality_matrix",
        "network_demo/docs/operator_sample_quality_matrix.json",
        "Dataset-level go/no-go matrix for sanitized operator samples, field mapping, redaction, and quality.",
    ),
    (
        "operator_mapping_profile_template_smoke",
        "network_demo/docs/operator_mapping_profile_template_smoke.json",
        "Smoke evidence that sanitized operator samples can produce a draft mapping profile and pass contract checks.",
    ),
    (
        "incident_evidence_graph_smoke",
        "network_demo/docs/incident_evidence_graph_smoke.json",
        "Smoke evidence that each NOC incident has a multi-domain evidence graph linking RCA, actions, work orders, receipts, and guardrails.",
    ),
    (
        "noc_expert_feedback_audit",
        "network_demo/docs/noc_expert_feedback_audit.json",
        "NOC 专家复核反馈审计，计算根因、Top3、动作治理、关单决策一致率并声明生产证据边界。",
    ),
    (
        "noc_expert_feedback_audit_smoke",
        "network_demo/docs/noc_expert_feedback_audit_smoke.json",
        "NOC 专家反馈审计 smoke，验证缺失复核、专家不同意和生产反馈要求会阻断 go/no-go。",
    ),
    (
        "noc_event_parser_smoke",
        "network_demo/docs/noc_event_parser_smoke.json",
        "NOC 现场事件输入解析 smoke，验证 JSON、键值文本和自由文本可归一化为诊断上下文。",
    ),
    (
        "network_actor_input_context_smoke",
        "network_demo/docs/network_actor_input_context_smoke.json",
        "平台 Actor 输入上下文 smoke，验证真实 NOC JSON 字段进入 IncidentContext。",
    ),
    (
        "incident_input_demo_smoke",
        "network_demo/docs/incident_input_demo_smoke.json",
        "NOC incident JSON 驱动的端到端 demo smoke，验证真实事件文件可生成诊断、handoff、报告和 manifest。",
    ),
    (
        "incident_input_real_api_full_loop_smoke",
        "network_demo/docs/incident_input_real_api_full_loop_smoke.json",
        "NOC incident JSON + real_api 取数、工单投递、外部回执和 closeout 的准现场全链路 smoke。",
    ),
    (
        "noc_pilot_evidence_archive",
        "network_demo/docs/noc_pilot_evidence_archive.json",
        "NOC 试点证据归档，索引 demo、门禁、runbook、请求包和外部缺口。",
    ),
    (
        "judge_walkthrough",
        "network_demo/docs/judge_walkthrough.md",
        "比赛评审演示走查材料。",
    ),
    (
        "competition_storyboard",
        "network_demo/docs/competition_storyboard.md",
        "5 到 7 分钟全国赛现场演示 storyboard，串联 NOC 痛点、闭环 demo、安全边界和评分收束。",
    ),
    (
        "judging_rubric_mapping",
        "network_demo/docs/judging_rubric_mapping.md",
        "全国赛评分项、代码证据、运行产物和 go/no-go 状态映射。",
    ),
    (
        "safety_and_governance",
        "network_demo/docs/safety_and_governance.md",
        "NOC 试点安全治理边界，声明外部提交、自动化执行、hard stop 和生产证据要求。",
    ),
    (
        "demo_script_3min",
        "network_demo/docs/demo_script_3min.md",
        "三分钟答辩演示脚本。",
    ),
    (
        "algorithm_whitepaper",
        "network_demo/docs/algorithm_whitepaper.md",
        "T-CEGR 时序因果证据图推理算法白皮书，说明评分公式、消融和生产边界。",
    ),
    (
        "tcegr_algorithm_benchmark_json",
        "network_demo/docs/tcegr_algorithm_benchmark.json",
        "T-CEGR 算法专项评测 JSON，覆盖多场景 Top1/Top3、反证、消融和鲁棒性指标。",
    ),
    (
        "tcegr_algorithm_benchmark_md",
        "network_demo/docs/tcegr_algorithm_benchmark.md",
        "T-CEGR 算法专项评测 Markdown 摘要，可直接用于答辩展示。",
    ),
    (
        "work_submission_readme",
        "network_demo/docs/work_submission_readme.md",
        "NetSight-CoPilot 全国赛作品说明，汇总痛点、创新点、架构、算法、运行方式、评分映射和生产边界。",
    ),
    (
        "submission_index",
        "network_demo/docs/submission_index.md",
        "评委入口索引，链接平台入口、看板、scorecard、gate、benchmark、smoke 和生产边界证据。",
    ),
    (
        "competition_dashboard",
        "network_demo/docs/competition_dashboard.html",
        "比赛 HTML 看板，包含 T-CEGR evidence paths、domain contribution、counterfactual ablation 和 next probes。",
    ),
)


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value or "network_diagnosis").strip("_")


def _compact(value: Any, limit: int = 900) -> str:
    text = str(value)
    return text if len(text) <= limit else text[:limit] + "..."


def _get_plan_lock(plan_id: str) -> threading.Lock:
    with _REPORT_LOCKS_GUARD:
        if plan_id not in _REPORT_LOCKS:
            _REPORT_LOCKS[plan_id] = threading.Lock()
        return _REPORT_LOCKS[plan_id]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[5]


_RUNTIME_ENV_BINDINGS: tuple[tuple[str, str, str], ...] = (
    ("data_mode", "NETWORK_DIAGNOSIS_DATA_MODE", "NETWORK_DEMO_DATA_MODE"),
    ("handoff_mode", "NETWORK_DIAGNOSIS_HANDOFF_MODE", "NETWORK_DEMO_HANDOFF_MODE"),
    ("receipt_mode", "NETWORK_DIAGNOSIS_RECEIPT_MODE", "NETWORK_DEMO_RECEIPT_MODE"),
    (
        "integration_profile_path",
        "NETWORK_DIAGNOSIS_INTEGRATION_PROFILE_PATH",
        "NETWORK_DEMO_INTEGRATION_PROFILE_PATH",
    ),
    ("receipt_path", "NETWORK_DIAGNOSIS_RECEIPT_PATH", "NETWORK_DEMO_RECEIPT_PATH"),
    (
        "allow_synthetic_fallback",
        "NETWORK_DIAGNOSIS_ALLOW_SYNTHETIC_FALLBACK",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK",
    ),
)


def _non_empty_env(name: str) -> str | None:
    value = os.environ.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _runtime_config_from_env() -> tuple[dict[str, str], dict[str, Any]]:
    """Map actor-scoped runtime env vars to the existing network_demo adapters."""
    overrides: dict[str, str] = {}
    settings: dict[str, dict[str, Any]] = {}

    for name, actor_env, demo_env in _RUNTIME_ENV_BINDINGS:
        actor_value = _non_empty_env(actor_env)
        demo_value = _non_empty_env(demo_env)
        effective_value = actor_value if actor_value is not None else demo_value
        source = "actor_env" if actor_value is not None else ("demo_env" if demo_value is not None else "default")

        if actor_value is not None:
            overrides[demo_env] = actor_value

        setting: dict[str, Any] = {
            "actor_env": actor_env,
            "demo_env": demo_env,
            "source": source,
            "value": effective_value,
            "actor_override_applied": actor_value is not None,
        }
        if name.endswith("_path") and effective_value:
            path = Path(effective_value)
            if not path.is_absolute():
                path = _repo_root() / path
            setting["resolved_path"] = str(path)
            setting["path_exists"] = path.exists()
        settings[name] = setting

    return overrides, {
        "schema": "network_diagnosis_actor_runtime_v1",
        "actor_env_prefix": "NETWORK_DIAGNOSIS_",
        "demo_env_prefix": "NETWORK_DEMO_",
        "actor_env_override_count": len(overrides),
        "uses_actor_runtime_overrides": bool(overrides),
        "settings": settings,
    }


@contextmanager
def _temporary_env(updates: dict[str, str]):
    previous = {key: os.environ.get(key) for key in updates}
    for key, value in updates.items():
        os.environ[key] = value
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class NetworkDiagnosisActor:
    """Deterministic NOC-facing actor backed by the network_demo diagnosis workflow."""

    AGENT_ID = "network_diagnosis"
    DESCRIPTION = (
        "通信网络 NOC 根因诊断与闭环处置执行器。适用于 5G/LTE/RAN/Core/Transport 故障，"
        "可调用 KPI、告警、拓扑、配置、工单、知识库、业务影响和动作治理 MCP，输出根因排序、"
        "影响用户、SLA 风险、处置建议、审批边界、回退方案和恢复验证。"
    )
    ICON_FILENAME = "fault_agent.svg"

    def __init__(
        self,
        agent_instance: AgentInstance,
        llm=None,
        vision_llm=None,
        tool_llm=None,
        plan_id: str | None = None,
        functions: dict | None = None,
        work_space_path: str | None = None,
    ):
        self.agent_instance = agent_instance
        self.plan_id = plan_id or ""
        self.work_space_path = work_space_path or os.environ.get("WORKSPACE_PATH") or os.getcwd()
        self.plan = TaskManager.get_plan(self.plan_id)
        if self.plan is None:
            raise ValueError(
                f"Plan with id '{self.plan_id}' not found in TaskManager. "
                f"Available plans: {list(TaskManager.plans.keys())}"
            )

    def _select_scenario(self, question: str) -> dict[str, Any]:
        scenarios = load_scenario_catalog()
        text = (question or "").lower()
        for scenario in scenarios:
            scenario_id = str(scenario.get("scenario_id", "")).lower()
            affected_object = str(scenario.get("affected_object", "")).lower()
            if scenario_id and scenario_id in text:
                return scenario
            if affected_object and affected_object in text:
                return scenario

        if any(term in text for term in ("切换", "handover", "移动性", "掉线", "参数")):
            return next((s for s in scenarios if s.get("scenario_id") == "CASE-MOBILITY-PARAM-003"), scenarios[0])
        if any(term in text for term in ("干扰", "sinr", "cqi", "无线质量", "interference")):
            return next((s for s in scenarios if s.get("scenario_id") == "CASE-RADIO-INTERFERENCE-002"), scenarios[0])
        return next((s for s in scenarios if s.get("scenario_id") == "CASE-5G-SPEED-DROP-001"), scenarios[0])

    def _build_context(self, question: str) -> IncidentContext:
        fallback_scenario = self._select_scenario(question)
        parsed_event = parse_noc_event_input(question, load_scenario_catalog(), fallback_scenario)
        scenario = parsed_event.scenario
        context_kwargs = scenario_to_context_kwargs(scenario)
        context_kwargs.update(parsed_event.context_overrides)
        if question:
            context_kwargs["question"] = question
        context_kwargs["input_metadata"] = parsed_event.metadata
        return IncidentContext(**context_kwargs)

    def _output_dir(self) -> Path:
        return Path(self.work_space_path) / "network_diagnosis" / _safe_name(self.plan_id)

    def _global_artifacts(self) -> dict[str, str]:
        repo_root = _repo_root()
        artifacts: dict[str, str] = {}
        for name, relative_path, _purpose in _GLOBAL_ARTIFACTS:
            path = repo_root / relative_path
            if path.exists():
                artifacts[name] = str(path)
        return artifacts

    def _artifact_catalog(self, local_artifacts: dict[str, str]) -> list[dict[str, Any]]:
        repo_root = _repo_root()
        catalog: list[dict[str, Any]] = []
        for name in ("markdown_report", "json_report", "html_dashboard", "replay_trace"):
            path_text = local_artifacts.get(name)
            if not path_text:
                continue
            path = Path(path_text)
            catalog.append(
                {
                    "name": name,
                    "path": str(path),
                    "exists": path.exists(),
                    "scope": "plan_run",
                    "purpose": {
                        "markdown_report": "本次平台诊断的 Markdown 报告。",
                        "json_report": "本次平台诊断的结构化 JSON 报告。",
                        "html_dashboard": "本次平台诊断的 HTML 看板。",
                        "replay_trace": "本次平台诊断的 DAG 和工具调用回放轨迹。",
                    }.get(name, "本次平台诊断产物。"),
                }
            )
        for name, relative_path, purpose in _GLOBAL_ARTIFACTS:
            path = repo_root / relative_path
            catalog.append(
                {
                    "name": name,
                    "path": str(path),
                    "exists": path.exists(),
                    "scope": "network_demo_readiness",
                    "purpose": purpose,
                }
            )
        return catalog

    def _run_workflow_once(self, question: str) -> dict[str, Any]:
        cached = getattr(self.plan, "_network_diagnosis_report", None)
        if cached:
            return cached

        lock = _get_plan_lock(self.plan_id)
        with lock:
            cached = getattr(self.plan, "_network_diagnosis_report", None)
            if cached:
                return cached

            context = self._build_context(question)
            logger.info(
                f"NetworkDiagnosisActor running workflow: plan_id={self.plan_id}, "
                f"scenario_id={context.scenario_id}, cell_id={context.cell_id}"
            )
            runtime_overrides, runtime_config = _runtime_config_from_env()
            with _temporary_env(runtime_overrides):
                report = asyncio.run(DiagnosisWorkflow(context).run())
            report["runtime_config"] = runtime_config
            report.setdefault("acceptance_metrics", {})[
                "platform_actor_runtime_uses_actor_env"
            ] = runtime_config["uses_actor_runtime_overrides"]
            report["acceptance_metrics"][
                "platform_actor_runtime_override_count"
            ] = runtime_config["actor_env_override_count"]
            output_dir = self._output_dir()
            output_dir.mkdir(parents=True, exist_ok=True)

            markdown_path = write_markdown_report(report, output_dir / "network_diagnosis_report.md")
            html_path = write_html_dashboard(report, output_dir / "network_diagnosis_dashboard.html")
            trace_path = write_json_report(
                {"trace": report["trace"], "dag": report["dag"]},
                output_dir / "network_diagnosis_replay_trace.json",
            )
            report["artifacts"] = {
                "markdown_report": str(markdown_path),
                "json_report": str(output_dir / "network_diagnosis_report.json"),
                "html_dashboard": str(html_path),
                "replay_trace": str(trace_path),
            }
            report["artifacts"].update(self._global_artifacts())
            report["artifact_catalog"] = self._artifact_catalog(report["artifacts"])
            json_path = write_json_report(report, output_dir / "network_diagnosis_report.json")
            report["artifacts"]["json_report"] = str(json_path)
            report["artifact_catalog"] = self._artifact_catalog(report["artifacts"])
            write_json_report(report, json_path)
            setattr(self.plan, "_network_diagnosis_report", report)
            return report

    def _step_specific_note(self, step_text: str, report: dict[str, Any]) -> str:
        text = step_text or ""
        evidence = report.get("evidence", {})
        tcegr = report.get("tcegr_analysis") or evidence.get("tcegr_analysis", {})
        if any(term in text for term in ("T-CEGR", "因果", "证据图", "消融", "取证")):
            top = (tcegr.get("root_cause_ranking") or [{}])[0]
            graph = tcegr.get("graph", {}).get("summary", {})
            ablation = tcegr.get("counterfactual_ablation", {})
            probes = tcegr.get("next_probes", [])
            return "\n".join(
                [
                    "T-CEGR 时序因果证据图推理完成：",
                    f"Top1={top.get('root_cause')}，confidence={top.get('confidence')}，uncertainty={top.get('uncertainty')}",
                    f"Graph nodes={graph.get('node_count')}，edges={graph.get('edge_count')}，counter_edges={graph.get('counter_evidence_edge_count')}",
                    f"Counterfactual ablation top1_stability={ablation.get('top1_stability_rate')}，top3_overlap={ablation.get('avg_top3_overlap_rate')}",
                    f"Next probes={len(probes)}，production_applicable={tcegr.get('go_no_go', {}).get('production_applicable', False)}",
                ]
            )
        if any(term in text for term in ("KPI", "指标", "基线", "异常")):
            return "KPI 取证完成：\n" + _compact(evidence.get("kpi_anomalies") or evidence.get("kpi_summary"))
        if any(term in text for term in ("告警", "时间线")):
            return "告警关联完成：\n" + _compact(evidence.get("alarm_correlation") or evidence.get("alarm_timeline"))
        if any(term in text for term in ("拓扑", "业务链", "路径", "网元")):
            return "拓扑与业务链分析完成：\n" + _compact(evidence.get("degraded_paths") or evidence.get("service_chain"))
        if any(term in text for term in ("配置", "变更", "割接", "参数")):
            return "配置/变更关联完成：\n" + _compact(evidence.get("config_evidence"))
        if any(term in text for term in ("审批", "交接", "客户说明", "验证计划", "审计包")) or (
            "派单" in text and any(term in text for term in ("闭环", "审批", "交接", "处置"))
        ):
            return "NOC 工单/审批交接包已生成：\n" + _compact(report.get("noc_handoff") or evidence.get("noc_handoff"))
        if any(term in text for term in ("复测", "关单", "审计回写")):
            return "复测关单计划已生成：\n" + _compact(report.get("verification_closeout") or evidence.get("verification_closeout"))
        if any(term in text for term in ("工单", "投诉", "派单")):
            return "投诉工单闭环分析完成：\n" + _compact(evidence.get("ticket_evidence"))
        if any(term in text for term in ("知识", "案例", "playbook", "剧本")):
            return "历史案例与处置知识检索完成：\n" + _compact(evidence.get("knowledge_evidence"))
        if any(term in text for term in ("影响", "SLA", "优先级", "MTTR", "业务")):
            return "业务影响评估完成：\n" + _compact(evidence.get("business_impact"))
        if any(term in text for term in ("处置", "回退", "验证", "恢复")):
            return "闭环处置方案生成完成：\n" + _compact(report.get("closed_loop_actions"))
        return self._summary_note(report)

    def _summary_note(self, report: dict[str, Any]) -> str:
        context = report.get("context", {})
        primary = report["root_cause_analysis"]["ranked_root_causes"][0]
        metrics = report.get("acceptance_metrics", {})
        artifacts = report.get("artifacts", {})
        catalog = report.get("artifact_catalog", [])
        tcegr = report.get("tcegr_analysis") or report.get("evidence", {}).get("tcegr_analysis", {})
        tcegr_top = (tcegr.get("root_cause_ranking") or [{}])[0]
        tcegr_graph = tcegr.get("graph", {}).get("summary", {})
        tcegr_ablation = tcegr.get("counterfactual_ablation", {})
        readiness_artifacts = [
            item for item in catalog if item.get("scope") == "network_demo_readiness" and item.get("exists")
        ]
        lines = [
            "通信网络 NOC 诊断已完成。",
            f"场景：{context.get('scenario_id')}，对象：{context.get('cell_id')}，时间：{context.get('incident_time')}",
            f"Top1 根因：{primary.get('root_cause')}，置信度：{primary.get('confidence')}",
            f"业务影响：影响用户 {metrics.get('affected_users')}，优先级 {metrics.get('business_priority')}，SLA 风险 {metrics.get('sla_risk')}，预计 MTTR 节省 {metrics.get('mttr_saved_minutes')} 分钟",
            f"NOC交接：工单 {metrics.get('handoff_work_order_count')}，审批 {metrics.get('approval_request_count')}，人工派单 {metrics.get('manual_dispatch_count')}，自动观察 {metrics.get('automation_dry_run_count')}，验证点 {metrics.get('verification_plan_count')}",
            f"交接投递：mode={metrics.get('handoff_submission_mode')}，status={metrics.get('handoff_submission_status')}，submitted={metrics.get('handoff_submitted_count')}，failed={metrics.get('handoff_failed_count')}",
            f"复测关单：state={metrics.get('closeout_state')}，复测任务 {metrics.get('verification_result_count')}，关单动作 {metrics.get('ticket_closeout_action_count')}，审计回写 {metrics.get('audit_packet_update_ready')}",
            f"MCP：{metrics.get('mcp_servers')} 个 server，{metrics.get('available_tool_count')} 个工具，trace {len(report.get('trace', []))} 次",
            f"T-CEGR：Top1 {tcegr_top.get('root_cause_category')}，confidence={tcegr_top.get('confidence')}，uncertainty={tcegr_top.get('uncertainty')}，graph={tcegr_graph.get('node_count')} nodes/{tcegr_graph.get('edge_count')} edges，ablation_top1={tcegr_ablation.get('top1_stability_rate')}，production_applicable={tcegr.get('go_no_go', {}).get('production_applicable', False)}",
        ]
        if artifacts:
            lines.extend(
                [
                    "输出物：",
                    f"- Markdown：{artifacts.get('markdown_report')}",
                    f"- JSON：{artifacts.get('json_report')}",
                    f"- HTML：{artifacts.get('html_dashboard')}",
                    f"- Trace：{artifacts.get('replay_trace')}",
                    f"- 生产门禁：{artifacts.get('production_readiness_gate')}",
                    f"- 受控试点验收：{artifacts.get('controlled_pilot_acceptance')}",
                    f"- 受控试点预检：{artifacts.get('controlled_pilot_preflight')}",
                    f"- 运营商证据请求包：{artifacts.get('operator_evidence_request_packet')}",
                    f"- 运营商交付状态：{artifacts.get('operator_delivery_status')}",
                    f"- NOC 专家复核审计：{artifacts.get('noc_expert_feedback_audit')}",
                    f"- NOC 输入解析：{artifacts.get('noc_event_parser_smoke')}",
                    f"- Actor 输入上下文：{artifacts.get('network_actor_input_context_smoke')}",
                    f"- Incident 文件端到端：{artifacts.get('incident_input_demo_smoke')}",
                    f"- Incident real_api 全闭环：{artifacts.get('incident_input_real_api_full_loop_smoke')}",
                    f"- NOC 试点证据归档：{artifacts.get('noc_pilot_evidence_archive')}",
                    f"- 比赛 Storyboard：{artifacts.get('competition_storyboard')}",
                    f"- 评分映射：{artifacts.get('judging_rubric_mapping')}",
                    f"- 安全治理边界：{artifacts.get('safety_and_governance')}",
                    f"- T-CEGR 算法白皮书：{artifacts.get('algorithm_whitepaper')}",
                    f"- T-CEGR benchmark JSON：{artifacts.get('tcegr_algorithm_benchmark_json')}",
                    f"- T-CEGR benchmark Markdown：{artifacts.get('tcegr_algorithm_benchmark_md')}",
                    f"- 比赛 HTML 看板：{artifacts.get('competition_dashboard')}",
                ]
            )
        if readiness_artifacts:
            lines.append(f"平台可直达试点/评审材料：{len(readiness_artifacts)} 个 readiness artifact。")
        if artifacts.get("operator_mapping_profile_template_smoke"):
            lines.append(
                "Operator mapping profile template smoke: "
                f"{artifacts.get('operator_mapping_profile_template_smoke')}"
            )
        if artifacts.get("incident_evidence_graph_smoke"):
            lines.append(
                "Incident evidence graph smoke: "
                f"{artifacts.get('incident_evidence_graph_smoke')}"
            )
        return "\n".join(lines)

    @time_record
    def act(self, question: str, step_index: int) -> str:
        if self.plan is None:
            raise ValueError("Plan is None. Cannot execute network diagnosis step.")

        self.plan.mark_step(step_index, step_status="in_progress")
        plan_report_event_manager.publish("plan_process", self.plan)

        try:
            report = self._run_workflow_once(question)
            step_text = self.plan.steps[step_index] if 0 <= step_index < len(self.plan.steps) else ""
            note = self._step_specific_note(step_text, report)
            self.plan.mark_step(step_index, step_status="completed", step_notes=note)
            try:
                self.plan.add_tool_call(
                    step_index,
                    "network_diagnosis_workflow",
                    report.get("context", {}).get("scenario_id", ""),
                    self._summary_note(report),
                )
            except Exception as exc:
                logger.warning(f"Failed to attach network diagnosis tool call: {exc}")
            plan_report_event_manager.publish("plan_process", self.plan)
            return note
        except Exception as exc:
            logger.error(f"NetworkDiagnosisActor.act error: {exc}", exc_info=True)
            err_msg = str(exc)
            self.plan.mark_step(step_index, step_status="blocked", step_notes=err_msg)
            plan_report_event_manager.publish("plan_process", self.plan)
            return err_msg
