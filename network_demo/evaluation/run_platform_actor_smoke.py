from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import threading
import warnings
from contextlib import contextmanager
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
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SMOKE_TMP_DIR = REPO_ROOT / "network_demo" / "docs" / "platform_actor_smoke" / "_tmp"
SMOKE_TMP_DIR.mkdir(parents=True, exist_ok=True)
for _name in ("TMP", "TEMP", "TMPDIR"):
    os.environ[_name] = str(SMOKE_TMP_DIR)

warnings.simplefilter("ignore", ResourceWarning)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from app.agent_dispatcher.infrastructure.entity.AgentInstance import AgentInstance
from app.cosight.agent.actor.intent_classifier import IntentClassifier
from app.cosight.agent.actor.network_diagnosis import NetworkDiagnosisActor
from app.cosight.agent.actor.registry import get_default_agent_id, get_registered_actors
from app.cosight.task.task_manager import TaskManager
from app.cosight.task.todolist import Plan
from network_demo.adapters.mock_real_api_server import DATASET_FILES, create_server as create_data_server
from network_demo.adapters.mock_receipt_system_server import (
    DEFAULT_RECEIPT_PATH,
    create_server as create_receipt_server,
)
from network_demo.adapters.mock_ticket_system_server import create_server as create_ticket_server


DEFAULT_PLAN_ID = "network_actor_smoke"
DEFAULT_QUESTION = "南京鼓楼区5G小区NJ-GL-001-5G-01下行速率突降，请定位根因并给出闭环处置建议"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "network_demo" / "docs" / "platform_actor_smoke"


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


def _start_server(server: Any) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread


def _stop_server(server: Any, thread: threading.Thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _base_url(server: Any) -> str:
    host, port = server.server_address
    return f"http://{host}:{port}"


def _dataset_endpoints() -> dict[str, str]:
    return {
        Path(filename).stem: f"/datasets/{filename}?page_size=5&require_headers=1&format=vendor"
        for filename in DATASET_FILES
    }


def _write_mock_profile(path: Path, data_base_url: str, handoff_base_url: str, receipt_base_url: str) -> None:
    profile = {
        "profile_name": "mock_noc_actor_runtime_full_loop",
        "data_sources": {
            "mode": "real_api",
            "source_system": "mock_oss_nms_actor_profile",
            "base_url": data_base_url,
            "endpoints": _dataset_endpoints(),
            "auth": {
                "api_key": "mock-api-key",
                "api_key_header": "X-API-Key",
                "headers": {"X-NOC-Tenant": "network-demo"},
            },
            "timeout_seconds": 5,
            "max_pages": 20,
            "allow_synthetic_fallback": False,
            "field_mapping_path": "network_demo/adapters/vendor_field_mappings.json",
            "field_mapping_profile": "mock_vendor_envelope",
        },
        "handoff": {
            "mode": "real_api",
            "base_url": handoff_base_url,
            "auth": {
                "api_key": "mock-handoff-key",
                "api_key_header": "X-NOC-Handoff-Key",
                "headers": {"X-NOC-Tenant": "network-demo"},
            },
            "timeout_seconds": 5,
        },
        "receipt": {
            "mode": "real_api",
            "base_url": receipt_base_url,
            "url": "/incident-receipts/{incident_id}",
            "auth": {
                "api_key": "mock-receipt-key",
                "api_key_header": "X-NOC-Receipt-Key",
                "headers": {"X-NOC-Tenant": "network-demo"},
            },
            "timeout_seconds": 5,
        },
    }
    path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")


def _clear_demo_env() -> dict[str, str]:
    env = {
        "NETWORK_DEMO_INTEGRATION_PROFILE_PATH": "",
        "NETWORK_DEMO_DATA_MODE": "",
        "NETWORK_DEMO_REAL_API_BASE_URL": "",
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM": "",
        "NETWORK_DEMO_REAL_API_API_KEY": "",
        "NETWORK_DEMO_REAL_API_API_KEY_HEADER": "",
        "NETWORK_DEMO_REAL_API_HEADERS_JSON": "",
        "NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH": "",
        "NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE": "",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK": "",
        "NETWORK_DEMO_HANDOFF_MODE": "",
        "NETWORK_DEMO_HANDOFF_BASE_URL": "",
        "NETWORK_DEMO_HANDOFF_API_KEY": "",
        "NETWORK_DEMO_HANDOFF_API_KEY_HEADER": "",
        "NETWORK_DEMO_HANDOFF_HEADERS_JSON": "",
        "NETWORK_DEMO_RECEIPT_MODE": "",
        "NETWORK_DEMO_RECEIPT_BASE_URL": "",
        "NETWORK_DEMO_RECEIPT_URL": "",
        "NETWORK_DEMO_RECEIPT_API_KEY": "",
        "NETWORK_DEMO_RECEIPT_API_KEY_HEADER": "",
        "NETWORK_DEMO_RECEIPT_HEADERS_JSON": "",
        "NETWORK_DEMO_RECEIPT_PATH": "",
    }
    for filename in DATASET_FILES:
        stem = Path(filename).stem.upper()
        env[f"NETWORK_DEMO_{stem}_URL"] = ""
    return env


def _clear_actor_env() -> dict[str, str]:
    return {
        "NETWORK_DIAGNOSIS_DATA_MODE": "",
        "NETWORK_DIAGNOSIS_HANDOFF_MODE": "",
        "NETWORK_DIAGNOSIS_RECEIPT_MODE": "",
        "NETWORK_DIAGNOSIS_INTEGRATION_PROFILE_PATH": "",
        "NETWORK_DIAGNOSIS_RECEIPT_PATH": "",
        "NETWORK_DIAGNOSIS_ALLOW_SYNTHETIC_FALLBACK": "",
    }


class _DeterministicFallbackLLM:
    def chat_to_llm(self, messages: list[dict[str, Any]]) -> str:
        return get_default_agent_id()


def _build_agent_instance() -> AgentInstance:
    return AgentInstance(
        instance_id="network_diagnosis_smoke",
        instance_name=NetworkDiagnosisActor.AGENT_ID,
        template_name=NetworkDiagnosisActor.AGENT_ID,
        template_version="1.0",
        display_name_zh="NetSight-CoPilot NOC 智能体",
        display_name_en="NetSight-CoPilot NOC Agent",
        description_zh=NetworkDiagnosisActor.DESCRIPTION,
        description_en=NetworkDiagnosisActor.DESCRIPTION,
        service_name=NetworkDiagnosisActor.AGENT_ID,
        service_version="1.0",
        template=None,
    )


def _configure_logging(verbose: bool) -> None:
    if verbose:
        return
    co_sight_logger = logging.getLogger("co-sight")
    co_sight_logger.setLevel(logging.WARNING)
    for handler in co_sight_logger.handlers:
        handler.setLevel(logging.WARNING)


def _build_plan(work_space_path: Path) -> Plan:
    steps = [
        "识别通信网络故障对象与时间窗",
        "采集 KPI、告警、拓扑证据并定位异常链路",
        "关联配置变更、投诉工单和历史案例",
        "运行 T-CEGR 时序因果证据图推理、反事实消融和下一步取证推荐",
        "完成业务影响评估、闭环处置和动作治理",
        "生成 NOC 根因诊断报告、看板和回放轨迹",
    ]
    return Plan(
        title="通信网络故障根因诊断与闭环处置平台 smoke",
        steps=steps,
        work_space_path=str(work_space_path),
    )


def _classify_actor(question: str, step_text: str, title: str) -> str:
    classifier = IntentClassifier(_DeterministicFallbackLLM())
    return classifier.classify(
        question=question,
        step_text=step_text,
        plan_title=title,
        openclaw_available=False,
    )


def _artifact_exists(artifacts: dict[str, str]) -> dict[str, bool]:
    return {name: Path(path).exists() for name, path in artifacts.items()}


def _write_markdown(summary: dict[str, Any], output_path: Path) -> None:
    checks = summary["checks"]
    metrics = summary["acceptance_metrics"]
    lines = [
        "# NetSight-CoPilot 平台 Actor Smoke 报告",
        "",
        f"- 状态：`{summary['status']}`",
        f"- Plan ID：`{summary['plan_id']}`",
        f"- 选择的通信网络 Actor：`{summary['actor_selection']['network_question_agent']}`",
        f"- 普通任务 fallback Actor：`{summary['actor_selection']['generic_question_agent']}`",
        f"- Top1 根因：`{summary['primary_root_cause']}`",
        f"- MCP：`{metrics.get('mcp_servers')}` 个 server / `{metrics.get('available_tool_count')}` 个工具",
        f"- T-CEGR：top1_category=`{metrics.get('tcegr_top1_category')}`；confidence=`{metrics.get('tcegr_top1_confidence')}`；graph=`{metrics.get('tcegr_graph_node_count')}` nodes / `{metrics.get('tcegr_graph_edge_count')}` edges；ablation_top1=`{metrics.get('tcegr_ablation_top1_stability_rate')}`；production_applicable=`{metrics.get('tcegr_production_applicable')}`",
        f"- 动作治理：`{metrics.get('has_action_governance')}`；审计链：`{metrics.get('audit_chain_complete')}`；安全违规：`{metrics.get('safety_policy_violations')}`",
        f"- 影响用户：`{metrics.get('affected_users')}`；优先级：`{metrics.get('business_priority')}`；MTTR 节省：`{metrics.get('mttr_saved_minutes')}` 分钟",
        f"- 交接投递：mode=`{metrics.get('handoff_submission_mode')}`；status=`{metrics.get('handoff_submission_status')}`；提交 `{metrics.get('handoff_submitted_count')}`；失败 `{metrics.get('handoff_failed_count')}`",
        f"- 复测关单：state=`{metrics.get('closeout_state')}`；复测 `{metrics.get('verification_result_count')}`；关单 `{metrics.get('ticket_closeout_action_count')}`；审计回写 `{metrics.get('audit_packet_update_ready')}`",
        "",
        "## 验收检查",
        "",
    ]
    lines.append(
        f"- Decision Frontier: ready=`{metrics.get('decision_frontier_ready')}`, pareto_actions=`{metrics.get('decision_frontier_pareto_action_count')}`, top_step=`{metrics.get('decision_frontier_top_action_step')}`, score=`{metrics.get('decision_frontier_top_action_score')}`, production_applicable=`{metrics.get('decision_frontier_production_applicable')}`"
    )
    lines.append("")
    for name, ok in checks.items():
        lines.append(f"- {name}: `{ok}`")
    lines.extend(["", "## 输出物", ""])
    actor_runtime = summary.get("actor_runtime_real_api", {})
    if actor_runtime:
        lines.extend(["", "## Actor Runtime Real API", ""])
        lines.append(f"- status: `{actor_runtime.get('status')}`")
        lines.append(f"- profile_path: `{actor_runtime.get('profile_path')}`")
        for name, ok in actor_runtime.get("checks", {}).items():
            lines.append(f"- {name}: `{ok}`")
    for name, path in summary["artifacts"].items():
        lines.append(f"- {name}: `{path}`")
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def _run_smoke(
    plan_id: str,
    question: str,
    output_root: Path,
    *,
    expect_actor_env_overrides: bool = False,
) -> dict[str, Any]:
    output_root = output_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    plan = _build_plan(output_root)
    TaskManager.set_plan(plan_id, plan)
    try:
        agent = NetworkDiagnosisActor(
            agent_instance=_build_agent_instance(),
            plan_id=plan_id,
            work_space_path=str(output_root),
        )
        network_question_agent = _classify_actor(question, plan.steps[0], plan.title)
        generic_question_agent = _classify_actor("请帮我整理一份普通会议纪要", "撰写会议纪要", "文档整理")

        step_notes: list[str] = []
        for step_index in range(len(plan.steps)):
            step_notes.append(agent.act(question, step_index))

        report = getattr(plan, "_network_diagnosis_report", None)
        if not report:
            raise RuntimeError("NetworkDiagnosisActor did not attach _network_diagnosis_report to the plan.")

        metrics = report.get("acceptance_metrics", {})
        artifacts = report.get("artifacts", {})
        artifact_checks = _artifact_exists(artifacts)
        readiness_artifact_names = {
            str(item.get("name"))
            for item in report.get("artifact_catalog", [])
            if isinstance(item, dict)
            and item.get("scope") == "network_demo_readiness"
            and item.get("exists") is True
        }
        runtime_config = report.get("runtime_config", {})
        primary = report["root_cause_analysis"]["ranked_root_causes"][0]
        tcegr = report.get("tcegr_analysis", {})
        tcegr_graph = tcegr.get("graph", {}).get("summary", {})
        tcegr_ablation = tcegr.get("counterfactual_ablation", {})

        checks = {
            "network_actor_selected": network_question_agent == NetworkDiagnosisActor.AGENT_ID,
            "generic_task_fallback": generic_question_agent == get_default_agent_id(),
            "plan_all_steps_completed": all(status == "completed" for status in plan.step_statuses.values()),
            "all_artifacts_exist": bool(artifact_checks) and all(artifact_checks.values()),
            "mcp_server_count_is_9": metrics.get("mcp_servers") == 9,
            "tool_count_at_least_46": int(metrics.get("available_tool_count") or 0) >= 46,
            "tcegr_analysis_present": bool(tcegr),
            "tcegr_graph_ready": metrics.get("tcegr_causal_graph_ready") is True
            and int(tcegr_graph.get("node_count") or 0) > 0
            and int(tcegr_graph.get("edge_count") or 0) > 0,
            "tcegr_ablation_ready": metrics.get("tcegr_counterfactual_ablation_ready") is True
            and float(tcegr_ablation.get("top1_stability_rate") or 0.0) >= 0.8,
            "tcegr_explainability_ready": metrics.get("tcegr_explainability_ready") is True
            and int(metrics.get("tcegr_next_probe_count") or 0) > 0,
            "tcegr_keeps_production_false": metrics.get("tcegr_production_applicable") is False,
            "decision_frontier_present": metrics.get("has_decision_frontier") is True,
            "decision_frontier_ready": metrics.get("decision_frontier_ready") is True
            and int(metrics.get("decision_frontier_pareto_action_count") or 0) > 0,
            "decision_frontier_mcp_trace_present": any(
                item.get("server") == "network_causal_mcp"
                and item.get("tool") == "recommend_action_frontier"
                and item.get("status") == "ok"
                for item in report.get("trace", [])
            ),
            "decision_frontier_keeps_production_false": metrics.get("decision_frontier_production_applicable")
            is False,
            "action_governance_present": metrics.get("has_action_governance") is True,
            "audit_chain_complete": metrics.get("audit_chain_complete") is True,
            "no_safety_policy_violations": metrics.get("safety_policy_violations") == 0,
            "handoff_submission_present": metrics.get("has_handoff_submission") is True,
            "no_handoff_submission_failures": metrics.get("handoff_failed_count") == 0,
            "verification_closeout_present": metrics.get("has_verification_closeout") is True,
            "audit_packet_update_ready": metrics.get("audit_packet_update_ready") is True,
            "runtime_config_recorded": runtime_config.get("schema") == "network_diagnosis_actor_runtime_v1",
            "runtime_actor_env_override_expectation": runtime_config.get("uses_actor_runtime_overrides")
            is expect_actor_env_overrides,
            "readiness_artifacts_exposed": {
                "production_readiness_gate",
                "controlled_pilot_acceptance",
                "controlled_pilot_preflight",
                "operator_evidence_request_packet",
                "operator_delivery_status",
                "operator_sample_quality_matrix",
                "operator_mapping_profile_template_smoke",
                "incident_evidence_graph_smoke",
                "noc_expert_feedback_audit",
                "noc_expert_feedback_audit_smoke",
                "incident_input_real_api_full_loop_smoke",
                "noc_pilot_evidence_archive",
                "competition_storyboard",
                "judging_rubric_mapping",
                "safety_and_governance",
                "demo_script_3min",
                "algorithm_whitepaper",
                "tcegr_algorithm_benchmark_json",
                "tcegr_algorithm_benchmark_md",
                "work_submission_readme",
                "submission_index",
                "competition_dashboard",
            }.issubset(readiness_artifact_names),
            "summary_note_links_operator_request_packet": any(
                "运营商证据请求包" in note and "operator_evidence_request_packet" in note
                for note in step_notes
            ),
            "summary_note_links_preflight_and_delivery_status": any(
                "受控试点预检" in note
                and "controlled_pilot_preflight" in note
                and "运营商交付状态" in note
                and "operator_delivery_status" in note
                for note in step_notes
            ),
            "summary_note_links_judging_rubric_mapping": any(
                "评分映射" in note and "judging_rubric_mapping" in note
                for note in step_notes
            ),
            "summary_note_links_storyboard_and_safety": any(
                "比赛 Storyboard" in note
                and "competition_storyboard" in note
                and "安全治理边界" in note
                and "safety_and_governance" in note
                for note in step_notes
            ),
            "summary_note_links_operator_mapping_profile_template": any(
                "Operator mapping profile template smoke" in note
                and "operator_mapping_profile_template_smoke" in note
                for note in step_notes
            ),
            "summary_note_links_incident_evidence_graph": any(
                "Incident evidence graph smoke" in note
                and "incident_evidence_graph_smoke" in note
                for note in step_notes
            ),
            "summary_note_links_tcegr_artifacts": any(
                "T-CEGR" in note
                and (
                    "tcegr_algorithm_benchmark_json" in note
                    or "tcegr_algorithm_benchmark.json" in note
                )
                and "algorithm_whitepaper" in note
                and "competition_dashboard" in note
                for note in step_notes
            ),
        }

        smoke_dir = output_root / "network_diagnosis" / plan_id
        summary_path = smoke_dir / "platform_actor_smoke_summary.json"
        summary_md_path = smoke_dir / "platform_actor_smoke_summary.md"
        summary = {
            "status": "ok" if all(checks.values()) else "failed",
            "plan_id": plan_id,
            "question": question,
            "actor_selection": {
                "network_question_agent": network_question_agent,
                "generic_question_agent": generic_question_agent,
                "registered_actors": get_registered_actors(openclaw_available=False),
            },
            "plan": {
                "title": plan.title,
                "steps": plan.steps,
                "step_statuses": plan.step_statuses,
                "step_note_preview": [note[:320] for note in step_notes],
            },
            "primary_root_cause": primary.get("root_cause"),
            "confidence": primary.get("confidence"),
            "tcegr_summary": {
                "top1_category": metrics.get("tcegr_top1_category"),
                "top1_confidence": metrics.get("tcegr_top1_confidence"),
                "top1_uncertainty": metrics.get("tcegr_top1_uncertainty"),
                "graph_node_count": metrics.get("tcegr_graph_node_count"),
                "graph_edge_count": metrics.get("tcegr_graph_edge_count"),
                "ablation_top1_stability_rate": metrics.get("tcegr_ablation_top1_stability_rate"),
                "ablation_top3_overlap_rate": metrics.get("tcegr_ablation_avg_top3_overlap_rate"),
                "baseline_top1_changed": metrics.get("tcegr_baseline_top1_changed"),
                "production_applicable": metrics.get("tcegr_production_applicable"),
            },
            "decision_frontier_summary": {
                "ready": metrics.get("decision_frontier_ready"),
                "pareto_action_count": metrics.get("decision_frontier_pareto_action_count"),
                "top_action_step": metrics.get("decision_frontier_top_action_step"),
                "top_action_score": metrics.get("decision_frontier_top_action_score"),
                "false_dispatch_risk": metrics.get("decision_frontier_false_dispatch_risk"),
                "action_risk_score": metrics.get("decision_frontier_action_risk_score"),
                "expected_mttr_saving_minutes": metrics.get(
                    "decision_frontier_expected_mttr_saving_minutes"
                ),
                "human_approval_hit_rate": metrics.get("decision_frontier_human_approval_hit_rate"),
                "production_applicable": metrics.get("decision_frontier_production_applicable"),
            },
            "acceptance_metrics": metrics,
            "runtime_config": runtime_config,
            "artifacts": artifacts,
            "artifact_catalog": report.get("artifact_catalog", []),
            "artifact_checks": artifact_checks,
            "readiness_artifact_names": sorted(readiness_artifact_names),
            "checks": checks,
        }
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_markdown(summary, summary_md_path)
        summary["artifacts"]["platform_smoke_summary_json"] = str(summary_path)
        summary["artifacts"]["platform_smoke_summary_md"] = str(summary_md_path)
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return summary
    finally:
        TaskManager.remove_plan(plan_id)


def _run_actor_runtime_real_api_smoke(plan_id: str, question: str, output_root: Path) -> dict[str, Any]:
    data_server = create_data_server("127.0.0.1", 0)
    handoff_server = create_ticket_server(
        "127.0.0.1",
        0,
        required_headers={"X-NOC-Handoff-Key": "mock-handoff-key", "X-NOC-Tenant": "network-demo"},
    )
    receipt_server = create_receipt_server(
        "127.0.0.1",
        0,
        receipt_path=DEFAULT_RECEIPT_PATH,
        required_headers={"X-NOC-Receipt-Key": "mock-receipt-key", "X-NOC-Tenant": "network-demo"},
    )
    threads = [
        _start_server(data_server),
        _start_server(handoff_server),
        _start_server(receipt_server),
    ]
    try:
        profile_dir = output_root.resolve() / "network_diagnosis" / plan_id / "actor_runtime_real_api"
        profile_dir.mkdir(parents=True, exist_ok=True)
        profile_path = profile_dir / "mock_noc_actor_runtime_full_loop.json"
        _write_mock_profile(
            profile_path,
            _base_url(data_server),
            _base_url(handoff_server),
            _base_url(receipt_server),
        )
        env = _clear_demo_env()
        env.update(
            {
                "NETWORK_DIAGNOSIS_DATA_MODE": "real_api",
                "NETWORK_DIAGNOSIS_HANDOFF_MODE": "real_api",
                "NETWORK_DIAGNOSIS_RECEIPT_MODE": "real_api",
                "NETWORK_DIAGNOSIS_INTEGRATION_PROFILE_PATH": str(profile_path),
                "NETWORK_DIAGNOSIS_ALLOW_SYNTHETIC_FALLBACK": "false",
            }
        )
        with _temporary_env(env):
            summary = _run_smoke(
                plan_id,
                question,
                output_root,
                expect_actor_env_overrides=True,
            )

        metrics = summary.get("acceptance_metrics", {})
        runtime_config = summary.get("runtime_config", {})
        received_total = sum(int(value or 0) for value in handoff_server.received_counts.values())
        checks = {
            "actor_env_overrides_used": runtime_config.get("uses_actor_runtime_overrides") is True,
            "actor_env_override_count_at_least_5": int(runtime_config.get("actor_env_override_count") or 0) >= 5,
            "profile_path_persisted": profile_path.exists(),
            "data_mode_real_api": metrics.get("data_modes") == ["real_api"],
            "source_system_from_actor_profile": "mock_oss_nms_actor_profile" in metrics.get("source_systems", []),
            "source_fallback_disabled": metrics.get("source_fallback_used") is False,
            "handoff_real_api": metrics.get("handoff_submission_mode") == "real_api",
            "handoff_submission_ok": metrics.get("handoff_submission_status") == "ok"
            and metrics.get("handoff_failed_count") == 0,
            "handoff_server_received_all": received_total == metrics.get("handoff_submitted_count"),
            "receipt_real_api": metrics.get("noc_receipt_replay_mode") == "real_api",
            "receipt_applied": metrics.get("noc_receipt_replay_status") == "applied",
            "receipt_close_ready": metrics.get("post_receipt_closeout_state") == "close_ready",
            "ticket_closure_ready": metrics.get("post_receipt_ready_for_ticket_closure") is True,
        }
        summary["actor_runtime_real_api"] = {
            "status": "ok" if all(checks.values()) else "failed",
            "profile_path": str(profile_path),
            "data_base_url": _base_url(data_server),
            "handoff_base_url": _base_url(handoff_server),
            "receipt_base_url": _base_url(receipt_server),
            "handoff_received_counts": dict(handoff_server.received_counts),
            "receipt_request_count": len(receipt_server.received_requests),
            "checks": checks,
        }
        summary["status"] = "ok" if summary["status"] == "ok" and all(checks.values()) else "failed"

        smoke_dir = output_root.resolve() / "network_diagnosis" / plan_id
        summary_path = smoke_dir / "platform_actor_smoke_summary.json"
        summary_md_path = smoke_dir / "platform_actor_smoke_summary.md"
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_markdown(summary, summary_md_path)
        summary["artifacts"]["platform_smoke_summary_json"] = str(summary_path)
        summary["artifacts"]["platform_smoke_summary_md"] = str(summary_md_path)
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return summary
    finally:
        _stop_server(data_server, threads[0])
        _stop_server(handoff_server, threads[1])
        _stop_server(receipt_server, threads[2])


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a platform-level smoke test for NetworkDiagnosisActor.")
    parser.add_argument("--plan-id", default=DEFAULT_PLAN_ID)
    parser.add_argument("--question", default=DEFAULT_QUESTION)
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT))
    parser.add_argument("--verbose", action="store_true", help="Keep Co-Sight INFO logs on stdout/stderr.")
    args = parser.parse_args()

    _configure_logging(args.verbose)
    with _temporary_env(_clear_actor_env()):
        _run_smoke(
            plan_id=args.plan_id,
            question=args.question,
            output_root=Path(args.output_root),
        )
    summary = _run_actor_runtime_real_api_smoke(
        plan_id=args.plan_id,
        question=args.question,
        output_root=Path(args.output_root),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["status"] == "ok" else 1


if __name__ == "__main__":
    exit_code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    # On Windows, MCP/asyncio transports can leave Proactor finalizers that emit
    # ResourceWarning after the smoke result has been written. Use the explicit
    # smoke status as the process status so this script remains a stable gate.
    os._exit(exit_code)
