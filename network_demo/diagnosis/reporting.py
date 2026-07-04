from __future__ import annotations

import html
import json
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
def _line_items(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items]


def write_json_report(report: dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def write_markdown_report(report: dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    context = report["context"]
    root_causes = report["root_cause_analysis"]["ranked_root_causes"]
    primary = root_causes[0]
    acceptance = report.get("acceptance_metrics", {})
    knowledge = report.get("evidence", {}).get("knowledge_evidence", {})
    business = report.get("evidence", {}).get("business_impact", {})
    governance = report.get("evidence", {}).get("action_governance", {})
    noc_handoff = report.get("noc_handoff") or report.get("evidence", {}).get("noc_handoff", {})
    noc_handoff_submission = report.get("noc_handoff_submission") or report.get("evidence", {}).get("noc_handoff_submission", {})
    verification_closeout = report.get("verification_closeout") or report.get("evidence", {}).get("verification_closeout", {})
    noc_receipt_replay = report.get("noc_receipt_replay") or report.get("evidence", {}).get("noc_receipt_replay", {})
    operational_guardrails = report.get("operational_guardrails") or report.get("evidence", {}).get("operational_guardrails", {})
    incident_evidence_graph = report.get("incident_evidence_graph") or report.get("evidence", {}).get("incident_evidence_graph", {})
    tcegr_analysis = report.get("tcegr_analysis") or report.get("evidence", {}).get("tcegr_analysis", {})
    decision_frontier = report.get("decision_frontier") or report.get("evidence", {}).get("decision_frontier", {})
    tcegr_graph_summary = tcegr_analysis.get("graph", {}).get("summary", {})
    tcegr_ablation = tcegr_analysis.get("counterfactual_ablation", {})
    tcegr_baseline_comparison = tcegr_analysis.get("baseline_comparison", {})
    tcegr_top = tcegr_analysis.get("root_cause_ranking", [{}])[0] if tcegr_analysis.get("root_cause_ranking") else {}
    frontier_summary = decision_frontier.get("summary", {})
    graph_summary = incident_evidence_graph.get("summary", {})
    graph_go_no_go = incident_evidence_graph.get("go_no_go", {})
    source_summary = report.get("evidence_source_summary", {})
    data_modes = ", ".join(source_summary.get("data_modes", [])) or "unknown"
    source_systems = ", ".join(source_summary.get("source_systems", [])) or "unknown"
    source_datasets = ", ".join(source_summary.get("datasets", [])) or "unknown"

    lines = [
        "# NetSight-CoPilot 通信网络智能诊断报告",
        "",
        "## 1. 诊断对象",
        "",
        f"- 场景编号：`{context['scenario_id']}`",
        f"- 区域：`{context.get('city', '')}{context.get('district', '')}`",
        f"- 小区：`{context['cell_id']}`",
        f"- 站点：`{context['site_id']}`",
        f"- 故障发生点：`{context['incident_time']}`",
        f"- 时间窗口：`{context['start_time']}` 至 `{context['end_time']}`",
        f"- 业务：`{context['service']}`",
        f"- 数据模式：`{data_modes}`",
        f"- 数据来源系统：`{source_systems}`",
        f"- 数据集：`{source_datasets}`",
        f"- synthetic fallback：`{source_summary.get('fallback_used', False)}`",
        "",
        "## 2. 执行结论",
        "",
        f"首要根因：**{primary['root_cause']}**，置信度 `{primary['confidence']}`。",
        "",
        f"建议优先执行：{primary['recommended_action']} 完成后按验证指标复测，并保留回退证据。",
        "",
        "## 3. 诊断 DAG",
        "",
    ]
    for node in report["dag"]["nodes"]:
        depends_on = ", ".join(node.get("depends_on", [])) or "无"
        lines.append(f"- `{node['id']}` {node['name']}；依赖：{depends_on}")

    lines.extend(["", "## 4. 多角色协同轨迹", ""])
    agent_role_trace = report.get("agent_role_trace", [])
    if agent_role_trace:
        for role in agent_role_trace:
            tool_domains = ", ".join(role.get("tool_domains", [])) or "internal"
            dag_nodes = ", ".join(role.get("dag_nodes", [])) or "none"
            lines.append(
                f"- **{role['role']}**：status=`{role.get('status')}`；"
                f"DAG=`{dag_nodes}`；tools=`{tool_domains}`；"
                f"tool_calls=`{role.get('tool_call_count', 0)}`；{role.get('output_summary')}"
            )
    else:
        for role in report["roles"]:
            lines.append(f"- **{role['role']}**：{role['output']}")

    lines.extend(["", "## 5. 根因候选排序", ""])
    for item in root_causes:
        lines.extend(
            [
                f"### {item['root_cause']}",
                "",
                f"- 置信度：`{item['confidence']}`",
                f"- 证据强度：`{item['evidence_strength']}`",
                f"- 影响范围：`{json.dumps(item['affected_scope'], ensure_ascii=False)}`",
                f"- 处置建议：{item['recommended_action']}",
                f"- 回退方案：{item['rollback']}",
                "- 关键证据：",
            ]
        )
        lines.extend([f"  - {evidence}" for evidence in item["evidence"]])
        lines.append("- 验证指标：")
        lines.extend([f"  - {metric}" for metric in item["verification_kpis"]])
        lines.append("")

    lines.extend(["## 6. 冲突消解", ""])
    lines.extend(_line_items(report["root_cause_analysis"]["conflict_resolution"]))

    lines.extend(["", "## 6.1 Counter-Evidence Review", ""])
    for item in root_causes:
        lines.extend(
            [
                f"### {item['root_cause']}",
                "",
                f"- category: `{item.get('root_cause_category', 'unknown')}`",
                f"- explainability: {item.get('explainability_summary', 'not_available')}",
                "- counter-evidence:",
            ]
        )
        lines.extend([f"  - {entry}" for entry in item.get("counter_evidence", [])])
        lines.append("- evidence gaps / next probes:")
        lines.extend([f"  - {entry}" for entry in item.get("evidence_gaps", [])])
        lines.append("")

    lines.extend(["", "## 6.2 T-CEGR Temporal Causal Evidence Graph Reasoner", ""])
    if tcegr_analysis:
        lines.append(f"- algorithm: `{tcegr_analysis.get('algorithm')}` / `{tcegr_analysis.get('algorithm_name')}`")
        lines.append(f"- formula: `{tcegr_analysis.get('formula')}`")
        lines.append(
            f"- causal graph: nodes=`{tcegr_graph_summary.get('node_count', 0)}`, "
            f"edges=`{tcegr_graph_summary.get('edge_count', 0)}`, "
            f"support_edges=`{tcegr_graph_summary.get('support_edge_count', 0)}`, "
            f"counter_edges=`{tcegr_graph_summary.get('counter_evidence_edge_count', 0)}`"
        )
        lines.append(
            f"- top1: `{tcegr_top.get('root_cause')}`; category=`{tcegr_top.get('root_cause_category')}`; "
            f"confidence=`{tcegr_top.get('confidence')}`; uncertainty=`{tcegr_top.get('uncertainty')}`"
        )
        lines.append(
            f"- support/counter/gap: `{tcegr_top.get('support_score')}` / "
            f"`{tcegr_top.get('counter_score')}` / `{tcegr_top.get('evidence_gap_penalty')}`"
        )
        lines.append(
            f"- counterfactual ablation: top1_stability=`{tcegr_ablation.get('top1_stability_rate')}`, "
            f"top3_overlap=`{tcegr_ablation.get('avg_top3_overlap_rate')}`"
        )
        lines.append(
            f"- baseline comparison: top1_changed=`{tcegr_baseline_comparison.get('top1_changed')}`, "
            f"top3_overlap=`{tcegr_baseline_comparison.get('top3_overlap_rate')}`"
        )
        lines.append("- top evidence paths:")
        for path in tcegr_top.get("top_evidence_paths", [])[:5]:
            lines.append(
                f"  - domain=`{path.get('domain')}`, contribution=`{path.get('contribution')}`, "
                f"type=`{path.get('type')}`, reason={path.get('reason')}"
            )
        lines.append("- domain contribution:")
        for domain, contribution in sorted(
            tcegr_top.get("domain_contribution", {}).items(),
            key=lambda item: item[1],
            reverse=True,
        ):
            if contribution:
                lines.append(f"  - `{domain}`: `{contribution}`")
        lines.append("- next probes:")
        for probe in tcegr_analysis.get("next_probes", [])[:6]:
            lines.append(
                f"  - `{probe.get('root_cause_category')}`: {probe.get('probe')} "
                f"({probe.get('reason')})"
            )
        lines.append(
            f"- production_applicable: `{tcegr_analysis.get('go_no_go', {}).get('production_applicable', False)}`"
        )
    else:
        lines.append("- T-CEGR analysis was not generated.")

    lines.extend(["", "## 6.3 T-CEGR+Decision Frontier Action Ranking", ""])
    if decision_frontier:
        lines.append(f"- algorithm: `{decision_frontier.get('algorithm')}`")
        lines.append(f"- production_applicable: `{decision_frontier.get('production_applicable', False)}`")
        lines.append(
            f"- pareto_frontier_count: `{frontier_summary.get('pareto_frontier_count', 0)}`; "
            f"top_action_step: `{frontier_summary.get('top_action_step')}`; "
            f"top_action_score: `{frontier_summary.get('top_action_score')}`"
        )
        lines.append(
            f"- top false_dispatch_risk: `{frontier_summary.get('top_action_false_dispatch_risk')}`; "
            f"top action_risk_score: `{frontier_summary.get('top_action_risk_score')}`; "
            f"expected_mttr_saving_minutes: `{frontier_summary.get('top_action_expected_mttr_saving_minutes')}`"
        )
        lines.append(
            f"- human_approval_hit_rate: `{frontier_summary.get('human_approval_hit_rate')}`; "
            f"avg_false_dispatch_risk: `{frontier_summary.get('avg_false_dispatch_risk')}`"
        )
        lines.append("- Pareto frontier actions:")
        for item in decision_frontier.get("pareto_frontier", [])[:5]:
            obj = item.get("objectives", {})
            lines.append(
                f"  - step `{item.get('step')}` {item.get('action_type')}/{item.get('risk_level')}: "
                f"score=`{item.get('multi_objective_score')}`, "
                f"false_dispatch=`{obj.get('false_dispatch_risk')}`, "
                f"approval_required=`{item.get('human_approval_required')}`"
            )
    else:
        lines.append("- Decision Frontier analysis was not generated.")

    lines.extend(["", "## 7. 历史案例与处置知识", ""])
    similar_cases = knowledge.get("similar_fault_cases", {}).get("similar_cases", [])
    if similar_cases:
        lines.append("### 相似历史案例")
        lines.append("")
        for case in similar_cases[:3]:
            lines.append(
                f"- `{case.get('case_id')}` {case.get('title')}；"
                f"相似度 `{case.get('similarity_score')}`；owner：{case.get('owner')}"
            )
    playbooks = knowledge.get("fault_playbook", {}).get("playbooks", [])
    if playbooks:
        first_playbook = playbooks[0]
        lines.extend(["", "### 推荐处置剧本", ""])
        lines.append(f"- 责任专业：{first_playbook.get('owner')}")
        lines.append(f"- 回退方案：{first_playbook.get('rollback')}")
        lines.append("- 处置步骤：")
        lines.extend([f"  - {step}" for step in first_playbook.get("playbook", [])])
        if first_playbook.get("risk_notes"):
            lines.append("- 风险提示：")
            lines.extend([f"  - {note}" for note in first_playbook.get("risk_notes", [])])
    diagnosis_rule = knowledge.get("diagnosis_rule", {}).get("rule", {})
    if diagnosis_rule:
        lines.extend(["", "### 诊断规则解释", ""])
        lines.append(f"- 规则：{diagnosis_rule.get('rule_name')}")
        lines.append("- 正向证据：")
        lines.extend([f"  - {item}" for item in diagnosis_rule.get("positive_evidence", [])])
        lines.append("- 反证条件：")
        lines.extend([f"  - {item}" for item in diagnosis_rule.get("counter_evidence", [])])

    lines.extend(["", "## 8. 业务影响与价值评估", ""])
    affected_users = business.get("affected_users", {})
    sla_risk = business.get("sla_risk", {})
    priority = business.get("business_priority", {})
    mttr_saving = business.get("mttr_saving", {})
    customer_statement = business.get("customer_statement", {})
    if affected_users:
        lines.append(f"- 影响用户估算：`{affected_users.get('affected_users')}`，其中 VIP 用户约 `{affected_users.get('vip_users')}`。")
        lines.append(f"- 受影响客户/业务：{affected_users.get('customer_segment')}；{', '.join(affected_users.get('enterprise_services', [])) or '无专线业务标记'}。")
    if sla_risk:
        lines.append(f"- SLA 风险：`{sla_risk.get('sla_risk')}`，档位：`{sla_risk.get('sla_profile')}`。")
        lines.append("- 风险驱动：")
        lines.extend([f"  - {item}" for item in sla_risk.get("risk_drivers", [])])
    if priority:
        lines.append(f"- 业务优先级：`{priority.get('priority')}`；原因：{priority.get('priority_reason')}")
    if mttr_saving:
        lines.append(
            f"- MTTR 价值：人工估算 `{mttr_saving.get('manual_mttr_minutes')}` 分钟，"
            f"智能体辅助 `{mttr_saving.get('assisted_mttr_minutes')}` 分钟，节省 `{mttr_saving.get('saved_minutes')}` 分钟。"
        )
    if customer_statement:
        lines.append(f"- 客服口径：{customer_statement.get('customer_statement')}")

    lines.extend(["", "## 9. 动作治理与安全边界", ""])
    if governance:
        policy_summary = governance.get("policy_summary", {})
        action_types = policy_summary.get("action_type_distribution", {})
        risk_types = policy_summary.get("risk_distribution", {})
        lines.append(f"- 治理结论：{governance.get('safety_summary')}")
        lines.append(f"- 动作分级：{json.dumps(action_types, ensure_ascii=False)}")
        lines.append(f"- 风险分布：{json.dumps(risk_types, ensure_ascii=False)}")
        lines.append(
            f"- 需审批动作：`{policy_summary.get('approval_required_actions', 0)}`；"
            f"人工动作：`{policy_summary.get('manual_only_actions', 0)}`；"
            f"允许自动观察动作：`{policy_summary.get('automation_allowed_actions', 0)}`；"
            f"策略阻断：`{policy_summary.get('blocked_by_policy_actions', 0)}`"
        )
        if policy_summary.get("matched_maintenance_windows"):
            lines.append(f"- 命中维护/故障窗口：{', '.join(policy_summary.get('matched_maintenance_windows', []))}")
        lines.append(f"- 审计链完整：`{governance.get('audit_chain_complete')}`")
        lines.append("- 审计要求：")
        lines.extend([f"  - {item}" for item in governance.get("audit_requirements", [])])
    else:
        lines.append("- 未生成动作治理结果。")

    lines.extend(["", "## 9.1 NOC Operational Guardrails", ""])
    if operational_guardrails:
        go_no_go = operational_guardrails.get("go_no_go", {})
        owner_escalation = operational_guardrails.get("owner_escalation", {})
        automation_boundary = operational_guardrails.get("automation_boundary", {})
        verification_acceptance = operational_guardrails.get("verification_acceptance", {})
        lines.append(f"- status: `{operational_guardrails.get('status')}`")
        lines.append(
            f"- go/no-go: diagnosis=`{go_no_go.get('diagnosis_ready')}`, "
            f"operator_evidence=`{go_no_go.get('operator_evidence_ready')}`, "
            f"external_submission=`{go_no_go.get('external_submission_allowed')}`, "
            f"auto_execution=`{go_no_go.get('auto_execution_allowed')}`, "
            f"ticket_closure=`{go_no_go.get('ticket_closure_allowed')}`"
        )
        lines.append(
            f"- human_takeover_required: `{operational_guardrails.get('human_takeover_required')}`; "
            f"reasons: `{', '.join(operational_guardrails.get('human_takeover_reasons', []))}`"
        )
        lines.append(
            f"- hard_stops: `{operational_guardrails.get('triggered_hard_stop_count', 0)}`/"
            f"`{operational_guardrails.get('hard_stop_count', 0)}` triggered"
        )
        lines.append(
            f"- 负责人升级：primary=`{owner_escalation.get('primary_owner')}`, "
            f"noc_bridge_required=`{owner_escalation.get('noc_bridge_required')}`, "
            f"rollback_owner_required=`{owner_escalation.get('rollback_owner_required')}`"
        )
        lines.append(
            f"- automation boundary: observation_dry_run=`{automation_boundary.get('observation_dry_run_allowed')}`, "
            f"network_change_execution=`{automation_boundary.get('network_change_execution_allowed')}`, "
            f"non_automatable_actions=`{automation_boundary.get('non_automatable_action_count')}`"
        )
        lines.append(
            f"- verification acceptance: planned=`{verification_acceptance.get('planned_checkpoint_count')}`, "
            f"passed=`{verification_acceptance.get('passed_checkpoint_count')}`, "
            f"failed=`{verification_acceptance.get('failed_checkpoint_count')}`, "
            f"ticket_closure_allowed=`{verification_acceptance.get('ticket_closure_allowed')}`"
        )
        lines.append("- triggered hard stops:")
        for item in operational_guardrails.get("hard_stop_conditions", []):
            if item.get("triggered"):
                lines.append(
                    f"  - `{item.get('condition')}` severity=`{item.get('severity')}` "
                    f"owner=`{item.get('owner')}` action={item.get('action')}"
                )
        lines.append("- required external evidence:")
        for item in operational_guardrails.get("required_external_evidence", []):
            lines.append(
                f"  - `{item.get('name')}` ready=`{item.get('ready')}` owner=`{item.get('owner')}`"
            )
    else:
        lines.append("- Operational guardrails were not generated.")

    lines.extend(["", "## 9.2 Incident Evidence Graph", ""])
    if incident_evidence_graph:
        lines.append(f"- schema: `{incident_evidence_graph.get('schema_version')}`")
        lines.append(f"- status: `{incident_evidence_graph.get('status')}`")
        lines.append(
            f"- graph size: nodes=`{graph_summary.get('node_count', 0)}`, "
            f"edges=`{graph_summary.get('edge_count', 0)}`, "
            f"domains=`{graph_summary.get('domain_count', 0)}`"
        )
        lines.append(
            f"- 链路对象：root_causes=`{graph_summary.get('root_cause_count', 0)}`, "
            f"actions=`{graph_summary.get('action_count', 0)}`, "
            f"work_orders=`{graph_summary.get('work_order_count', 0)}`, "
            f"verification=`{graph_summary.get('verification_count', 0)}`"
        )
        lines.append(
            f"- counter-evidence edges: `{graph_summary.get('counter_evidence_edge_count', 0)}`; "
            f"receipt_applied: `{graph_summary.get('receipt_applied')}`"
        )
        lines.append(
            f"- go/no-go: multi_domain=`{graph_go_no_go.get('multi_domain_evidence_ready')}`, "
            f"rca_explainability=`{graph_go_no_go.get('rca_explainability_ready')}`, "
            f"closed_loop_chain=`{graph_go_no_go.get('closed_loop_chain_ready')}`, "
            f"receipt_reconciliation=`{graph_go_no_go.get('receipt_reconciliation_ready')}`"
        )
        lines.append(
            f"- operator evidence required for production: "
            f"`{graph_go_no_go.get('operator_evidence_required_for_production')}`"
        )
        lines.append(f"- domains: `{', '.join(incident_evidence_graph.get('domains', []))}`")
        lines.append(f"- edge types: `{', '.join(incident_evidence_graph.get('edge_types', []))}`")
    else:
        lines.append("- Incident evidence graph was not generated.")

    lines.extend(["", "## 10. NOC 工单/审批交接包", ""])
    handoff_summary = noc_handoff.get("handoff_summary", {})
    if noc_handoff:
        lines.append(
            f"- 工单草稿：`{handoff_summary.get('work_order_count', 0)}`；"
            f"审批请求：`{handoff_summary.get('approval_request_count', 0)}`；"
            f"人工派单：`{handoff_summary.get('manual_dispatch_count', 0)}`；"
            f"自动观察 dry-run：`{handoff_summary.get('automation_dry_run_count', 0)}`；"
            f"验证点：`{handoff_summary.get('verification_checkpoint_count', 0)}`"
        )
        if noc_handoff_submission:
            lines.append(
                f"- 交接投递：mode=`{noc_handoff_submission.get('mode')}`；"
                f"status=`{noc_handoff_submission.get('status')}`；"
                f"submitted=`{noc_handoff_submission.get('submitted_count', 0)}`；"
                f"failed=`{noc_handoff_submission.get('failed_count', 0)}`"
            )
            if noc_handoff_submission.get("outbox_dir"):
                lines.append(f"- 本地 outbox：`{noc_handoff_submission.get('outbox_dir')}`")
        customer_update = noc_handoff.get("customer_update", {})
        if customer_update:
            lines.append(f"- 客户说明状态：`{customer_update.get('status')}`；优先级：`{customer_update.get('priority')}`")
            lines.append(f"- 客户说明口径：{customer_update.get('customer_statement')}")
        lines.append("- 工单草稿：")
        for item in noc_handoff.get("work_order_drafts", []):
            lines.append(
                f"  - `{item.get('work_order_id')}` [{item.get('work_order_type')}/{item.get('status')}] "
                f"owner={item.get('owner')} target={item.get('target')} risk={item.get('risk_level')}"
            )
        approval_requests = noc_handoff.get("approval_requests", [])
        if approval_requests:
            lines.append("- 审批请求：")
            for item in approval_requests:
                lines.append(
                    f"  - `{item.get('approval_id')}` -> `{item.get('work_order_id')}`；"
                    f"状态：{item.get('status')}；路线：{', '.join(item.get('approval_route', []))}"
                )
        manual_dispatches = noc_handoff.get("manual_dispatches", [])
        if manual_dispatches:
            lines.append("- 人工派单：")
            for item in manual_dispatches:
                lines.append(
                    f"  - `{item.get('dispatch_id')}` owner={item.get('owner')} target={item.get('target')}；"
                    f"{item.get('bridge_instruction')}"
                )
        audit_packet = noc_handoff.get("audit_packet", {})
        if audit_packet:
            lines.append(f"- 审计包：`{audit_packet.get('audit_packet_id')}`；状态：`{audit_packet.get('status')}`")
    else:
        lines.append("- 未生成 NOC 交接包。")

    lines.extend(["", "## 11. 复测关单与审计回写", ""])
    closeout_summary = verification_closeout.get("closeout_summary", {})
    audit_packet_update = verification_closeout.get("audit_packet_update", {})
    receipt_summary = noc_receipt_replay.get("receipt_summary", {})
    if verification_closeout:
        lines.append(
            f"- 关单状态：`{closeout_summary.get('closeout_state')}`；"
            f"自动关单安全：`{closeout_summary.get('ready_for_auto_closure')}`；"
            f"审计回写就绪：`{closeout_summary.get('audit_packet_update_ready')}`"
        )
        lines.append(
            f"- 复测结果任务：`{closeout_summary.get('verification_result_count', 0)}`；"
            f"关单动作：`{closeout_summary.get('ticket_closeout_action_count', 0)}`；"
            f"人工/审批动作：`{closeout_summary.get('manual_or_approval_action_count', 0)}`"
        )
        if closeout_summary.get("verification_status_counts"):
            lines.append(f"- 复测状态分布：`{json.dumps(closeout_summary.get('verification_status_counts'), ensure_ascii=False)}`")
        if audit_packet_update:
            lines.append(
                f"- 审计回写：packet=`{audit_packet_update.get('audit_packet_id')}`；"
                f"status=`{audit_packet_update.get('status')}`；"
                f"submission=`{audit_packet_update.get('submission_status')}`/{audit_packet_update.get('submission_mode')}"
            )
        lines.append("- 复测任务预览：")
        for item in verification_closeout.get("verification_results", [])[:5]:
            lines.append(
                f"  - `{item.get('verification_result_id')}` checkpoint=`{item.get('checkpoint_id')}` "
                f"owner={item.get('owner')} status={item.get('status')}"
            )
    else:
        lines.append("- 未生成复测关单计划。")

    if noc_receipt_replay:
        receipt_summary = noc_receipt_replay.get("receipt_summary", {})
        lines.extend(["", "### 外部回执回放", ""])
        lines.append(
            f"- 回执状态：`{noc_receipt_replay.get('status')}`；"
            f"模式：`{noc_receipt_replay.get('mode')}`；"
            f"应用回执：`{noc_receipt_replay.get('applied_count', 0)}`；"
            f"回执后关单状态：`{noc_receipt_replay.get('closeout_state')}`"
        )
        if receipt_summary:
            lines.append(
                f"- 复测通过：`{receipt_summary.get('verification_pass_count', 0)}`；"
                f"复测失败：`{receipt_summary.get('verification_fail_count', 0)}`；"
                f"待补回执：`{receipt_summary.get('verification_pending_count', 0)}`；"
                f"可关单工单：`{receipt_summary.get('ticket_close_ready_count', 0)}`；"
                f"整体可关单：`{receipt_summary.get('ready_for_ticket_closure', False)}`"
            )

    lines.extend(["", "## 12. MCP 取证摘要", ""])
    for name, inventory in report["tool_inventory"].items():
        status = "可用" if inventory.get("tool_count", 0) > 0 else "不可用"
        lines.append(f"- `{name}`：{status}，工具数 `{inventory.get('tool_count', 0)}`")

    lines.extend(["", "## 13. 闭环动作", ""])
    for action in report["closed_loop_actions"]:
        lines.append(
            f"{action['step']}. [{action.get('action_type', 'unclassified')}/{action.get('risk_level', 'unknown')}] "
            f"{action['action']}"
        )
        lines.append(
            f"   - owner：{action.get('owner')}；priority：{action.get('priority')}；target：{action.get('target')}"
        )
        lines.append(
            f"   - 需审批：`{action.get('approval_required')}`；允许自动执行：`{action.get('automation_allowed')}`；"
            f"策略阻断：`{action.get('blocked_by_policy')}`"
        )
        lines.append(f"   - 验证：{', '.join(action['verification'])}")
        if action.get("rollback_prerequisites"):
            lines.append("   - 回退前置条件：")
            lines.extend([f"     - {item}" for item in action.get("rollback_prerequisites", [])])
        if action.get("policy_reasons"):
            lines.append("   - 策略原因：")
            lines.extend([f"     - {item}" for item in action.get("policy_reasons", [])])

    lines.extend(["", "## 13. 验收指标", ""])
    for key, value in acceptance.items():
        lines.append(f"- `{key}`：{value}")

    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")
    return output_path


def write_html_dashboard(report: dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    context = report["context"]
    root_causes = report["root_cause_analysis"]["ranked_root_causes"]
    primary = root_causes[0]
    knowledge = report.get("evidence", {}).get("knowledge_evidence", {})
    business = report.get("evidence", {}).get("business_impact", {})
    governance = report.get("evidence", {}).get("action_governance", {})
    noc_handoff = report.get("noc_handoff") or report.get("evidence", {}).get("noc_handoff", {})
    noc_handoff_submission = report.get("noc_handoff_submission") or report.get("evidence", {}).get("noc_handoff_submission", {})
    verification_closeout = report.get("verification_closeout") or report.get("evidence", {}).get("verification_closeout", {})
    noc_receipt_replay = report.get("noc_receipt_replay") or report.get("evidence", {}).get("noc_receipt_replay", {})
    operational_guardrails = report.get("operational_guardrails") or report.get("evidence", {}).get("operational_guardrails", {})
    incident_evidence_graph = report.get("incident_evidence_graph") or report.get("evidence", {}).get("incident_evidence_graph", {})
    tcegr_analysis = report.get("tcegr_analysis") or report.get("evidence", {}).get("tcegr_analysis", {})
    tcegr_graph_summary = tcegr_analysis.get("graph", {}).get("summary", {})
    tcegr_ablation = tcegr_analysis.get("counterfactual_ablation", {})
    tcegr_baseline_comparison = tcegr_analysis.get("baseline_comparison", {})
    tcegr_top = tcegr_analysis.get("root_cause_ranking", [{}])[0] if tcegr_analysis.get("root_cause_ranking") else {}
    graph_summary = incident_evidence_graph.get("summary", {})
    graph_go_no_go = incident_evidence_graph.get("go_no_go", {})
    source_summary = report.get("evidence_source_summary", {})
    data_modes = ", ".join(source_summary.get("data_modes", [])) or "unknown"
    source_systems = ", ".join(source_summary.get("source_systems", [])) or "unknown"
    source_datasets = ", ".join(source_summary.get("datasets", [])) or "unknown"
    policy_summary = governance.get("policy_summary", {})
    handoff_summary = noc_handoff.get("handoff_summary", {})
    submission_target = noc_handoff_submission.get("outbox_dir") or f"{noc_handoff_submission.get('endpoint_count', 0)} endpoints"
    closeout_summary = verification_closeout.get("closeout_summary", {})
    audit_packet_update = verification_closeout.get("audit_packet_update", {})
    receipt_summary = noc_receipt_replay.get("receipt_summary", {})
    guardrail_go_no_go = operational_guardrails.get("go_no_go", {})
    guardrail_owner = operational_guardrails.get("owner_escalation", {})

    root_cause_rows = "\n".join(
        f"<tr><td>{html.escape(item['root_cause'])}</td><td>{item['confidence']}</td>"
        f"<td>{html.escape(item['evidence_strength'])}</td><td>{html.escape(item['recommended_action'])}</td></tr>"
        for item in root_causes
    )
    counter_evidence_items = "\n".join(
        "<li>"
        f"<strong>{html.escape(item['root_cause'])}</strong>"
        f"<span>{html.escape(item.get('explainability_summary', 'not_available'))}</span>"
        "<span>Counter-evidence: "
        + html.escape("; ".join(item.get("counter_evidence", [])))
        + "</span>"
        "<span>Next probes: "
        + html.escape("; ".join(item.get("evidence_gaps", [])))
        + "</span>"
        "</li>"
        for item in root_causes
    )
    tcegr_path_items = "\n".join(
        "<li>"
        f"<strong>{html.escape(str(path.get('domain', 'unknown')))} / {html.escape(str(path.get('type', 'supports')))}</strong>"
        f"<span>contribution {html.escape(str(path.get('contribution', 0)))} 路 temporal {html.escape(str(path.get('temporal_alignment', '')))}</span>"
        f"<span>{html.escape(str(path.get('reason', '')))}</span>"
        "</li>"
        for path in tcegr_top.get("top_evidence_paths", [])[:6]
    )
    tcegr_domain_rows = "\n".join(
        f"<tr><td>{html.escape(str(domain))}</td><td>{html.escape(str(contribution))}</td></tr>"
        for domain, contribution in sorted(
            tcegr_top.get("domain_contribution", {}).items(),
            key=lambda item: item[1],
            reverse=True,
        )
        if contribution
    )
    tcegr_ablation_rows = "\n".join(
        f"<tr><td>{html.escape(str(item.get('removed_domain', '')))}</td>"
        f"<td>{html.escape(str(item.get('top1_stable', '')))}</td>"
        f"<td>{html.escape(str(item.get('ablated_top1', '')))}</td>"
        f"<td>{html.escape(str(item.get('top3_overlap_rate', '')))}</td></tr>"
        for item in tcegr_ablation.get("domain_results", [])[:8]
    )
    tcegr_probe_items = "\n".join(
        "<li>"
        f"<strong>{html.escape(str(probe.get('root_cause_category', '')))}</strong>"
        f"<span>{html.escape(str(probe.get('probe', '')))}</span>"
        f"<span>{html.escape(str(probe.get('reason', '')))}</span>"
        "</li>"
        for probe in tcegr_analysis.get("next_probes", [])[:6]
    )
    dag_nodes = "\n".join(
        f"<li><strong>{html.escape(node['name'])}</strong><span>{html.escape(', '.join(node.get('depends_on', [])) or '无依赖')}</span></li>"
        for node in report["dag"]["nodes"]
    )
    agent_role_trace = report.get("agent_role_trace", [])
    if agent_role_trace:
        role_items = "\n".join(
            f"<li><strong>{html.escape(role['role'])} · {html.escape(str(role.get('status', 'unknown')))}</strong>"
            f"<span>DAG: {html.escape(', '.join(role.get('dag_nodes', [])) or 'none')} · "
            f"tools: {html.escape(', '.join(role.get('tool_domains', [])) or 'internal')} · "
            f"calls: {html.escape(str(role.get('tool_call_count', 0)))}</span>"
            f"<span>{html.escape(role.get('output_summary', ''))}</span></li>"
            for role in agent_role_trace
        )
    else:
        role_items = "\n".join(
            f"<li><strong>{html.escape(role['role'])}</strong><span>{html.escape(role['output'])}</span></li>"
            for role in report["roles"]
        )
    action_items = "\n".join(
        f"<li><strong>{action['step']} · {html.escape(str(action.get('action_type', 'unclassified')))}"
        f" / {html.escape(str(action.get('risk_level', 'unknown')))}</strong>"
        f"<span>{html.escape(action['action'])}</span>"
        f"<span>owner: {html.escape(str(action.get('owner', '')))} · "
        f"审批: {html.escape(str(action.get('approval_required', '')))} · "
        f"自动执行: {html.escape(str(action.get('automation_allowed', '')))}</span></li>"
        for action in report["closed_loop_actions"]
    )
    handoff_rows = "\n".join(
        f"<tr><td>{html.escape(item.get('work_order_id', ''))}</td>"
        f"<td>{html.escape(item.get('work_order_type', ''))}</td>"
        f"<td>{html.escape(item.get('status', ''))}</td>"
        f"<td>{html.escape(str(item.get('owner', '')))}</td>"
        f"<td>{html.escape(str(item.get('target', '')))}</td>"
        f"<td>{html.escape(str(item.get('risk_level', '')))}</td></tr>"
        for item in noc_handoff.get("work_order_drafts", [])
    )
    approval_rows = "\n".join(
        f"<tr><td>{html.escape(item.get('approval_id', ''))}</td>"
        f"<td>{html.escape(item.get('work_order_id', ''))}</td>"
        f"<td>{html.escape(item.get('status', ''))}</td>"
        f"<td>{html.escape(', '.join(item.get('approval_route', [])))}</td></tr>"
        for item in noc_handoff.get("approval_requests", [])
    )
    verification_rows = "\n".join(
        f"<tr><td>{html.escape(item.get('verification_result_id', ''))}</td>"
        f"<td>{html.escape(str(item.get('checkpoint_id', '')))}</td>"
        f"<td>{html.escape(str(item.get('status', '')))}</td>"
        f"<td>{html.escape(str(item.get('owner', '')))}</td>"
        f"<td>{html.escape(str(item.get('metric', '')))}</td></tr>"
        for item in verification_closeout.get("verification_results", [])[:8]
    )
    receipt_verification_rows = "\n".join(
        f"<tr><td>{html.escape(item.get('verification_result_id', ''))}</td>"
        f"<td>{html.escape(str(item.get('checkpoint_id', '')))}</td>"
        f"<td>{html.escape(str(item.get('result_state', '')))}</td>"
        f"<td>{html.escape(str(item.get('metric_value', '')))}</td>"
        f"<td>{html.escape(str(item.get('external_system', '')))}</td></tr>"
        for item in noc_receipt_replay.get("updated_verification_results", [])[:8]
    )
    guardrail_rows = "\n".join(
        f"<tr><td>{html.escape(str(item.get('condition', '')))}</td>"
        f"<td>{html.escape(str(item.get('triggered', False)))}</td>"
        f"<td>{html.escape(str(item.get('severity', '')))}</td>"
        f"<td>{html.escape(str(item.get('owner', '')))}</td>"
        f"<td>{html.escape(str(item.get('action', '')))}</td></tr>"
        for item in operational_guardrails.get("hard_stop_conditions", [])
    )
    external_evidence_rows = "\n".join(
        f"<tr><td>{html.escape(str(item.get('name', '')))}</td>"
        f"<td>{html.escape(str(item.get('ready', False)))}</td>"
        f"<td>{html.escape(str(item.get('owner', '')))}</td></tr>"
        for item in operational_guardrails.get("required_external_evidence", [])
    )
    graph_domains = ", ".join(incident_evidence_graph.get("domains", []))
    graph_edge_types = ", ".join(incident_evidence_graph.get("edge_types", []))
    similar_case_items = "\n".join(
        f"<li><strong>{html.escape(case.get('case_id', ''))}</strong>"
        f"<span>{html.escape(case.get('title', ''))} · 相似度 {html.escape(str(case.get('similarity_score', '')))}</span></li>"
        for case in knowledge.get("similar_fault_cases", {}).get("similar_cases", [])[:3]
    )
    playbooks = knowledge.get("fault_playbook", {}).get("playbooks", [])
    playbook = playbooks[0] if playbooks else {}
    playbook_items = "\n".join(
        f"<li>{html.escape(step)}</li>"
        for step in playbook.get("playbook", [])
    )
    affected_users = business.get("affected_users", {})
    priority = business.get("business_priority", {})
    mttr_saving = business.get("mttr_saving", {})
    customer_statement = business.get("customer_statement", {})

    document = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>NetSight-CoPilot 诊断看板</title>
  <style>
    body {{ margin: 0; font-family: Arial, "Microsoft YaHei", sans-serif; color: #17202a; background: #f5f7fa; }}
    header {{ background: #18324a; color: #fff; padding: 28px 40px; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 24px; }}
    h1 {{ margin: 0 0 8px; font-size: 28px; letter-spacing: 0; }}
    h2 {{ font-size: 18px; margin: 0 0 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin-bottom: 16px; }}
    section {{ background: #fff; border: 1px solid #d8e0e8; border-radius: 6px; padding: 18px; }}
    .metric {{ font-size: 26px; font-weight: 700; color: #0f766e; }}
    .label {{ color: #5f6f82; font-size: 13px; margin-top: 4px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ border-bottom: 1px solid #e4e9ef; padding: 10px; text-align: left; vertical-align: top; }}
    th {{ background: #edf2f7; }}
    ul.flow {{ list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }}
    ul.flow li {{ border-left: 4px solid #2563eb; background: #f8fafc; padding: 10px 12px; display: grid; gap: 4px; }}
    ul.flow span {{ color: #607086; font-size: 13px; }}
    .formula {{ font-family: Consolas, monospace; font-size: 13px; background: #f8fafc; border: 1px solid #d8e0e8; padding: 10px; overflow-wrap: anywhere; }}
    .subtle {{ color: #607086; font-size: 13px; }}
    .actions li {{ margin-bottom: 8px; }}
  </style>
</head>
<body>
  <header>
    <h1>NetSight-CoPilot 通信网络智能诊断看板</h1>
    <div>{html.escape(context['cell_id'])} · {html.escape(context['start_time'])} 至 {html.escape(context['end_time'])}</div>
  </header>
  <main>
    <div class="grid">
      <section><h2>首要根因</h2><div class="metric">{html.escape(primary['root_cause'])}</div><div class="label">置信度 {primary['confidence']}</div></section>
      <section><h2>影响对象</h2><div class="metric">{html.escape(context['site_id'])}</div><div class="label">{html.escape(context['service'])}</div></section>
      <section><h2>工具覆盖</h2><div class="metric">{sum(v.get('tool_count', 0) for v in report['tool_inventory'].values())}</div><div class="label">MCP 工具总数</div></section>
      <section><h2>影响用户</h2><div class="metric">{html.escape(str(affected_users.get('affected_users', '')))}</div><div class="label">VIP 约 {html.escape(str(affected_users.get('vip_users', '')))} 人</div></section>
      <section><h2>业务优先级</h2><div class="metric">{html.escape(str(priority.get('priority', '')))}</div><div class="label">预计节省 {html.escape(str(mttr_saving.get('saved_minutes', '')))} 分钟 MTTR</div></section>
      <section><h2>动作治理</h2><div class="metric">{html.escape(str(policy_summary.get('approval_required_actions', 0)))}</div><div class="label">需审批动作，自动观察 {html.escape(str(policy_summary.get('automation_allowed_actions', 0)))} 项</div></section>
      <section><h2>NOC 交接</h2><div class="metric">{html.escape(str(handoff_summary.get('work_order_count', 0)))}</div><div class="label">工单草稿，审批 {html.escape(str(handoff_summary.get('approval_request_count', 0)))} 项，验证 {html.escape(str(handoff_summary.get('verification_checkpoint_count', 0)))} 点</div></section>
      <section><h2>交接投递</h2><div class="metric">{html.escape(str(noc_handoff_submission.get('status', 'unknown')))}</div><div class="label">{html.escape(str(noc_handoff_submission.get('mode', 'unknown')))} · submitted {html.escape(str(noc_handoff_submission.get('submitted_count', 0)))} · failed {html.escape(str(noc_handoff_submission.get('failed_count', 0)))} · {html.escape(str(submission_target))}</div></section>
      <section><h2>复测关单</h2><div class="metric">{html.escape(str(closeout_summary.get('closeout_state', 'unknown')))}</div><div class="label">复测 {html.escape(str(closeout_summary.get('verification_result_count', 0)))} 项 · 关单 {html.escape(str(closeout_summary.get('ticket_closeout_action_count', 0)))} 项 · audit {html.escape(str(closeout_summary.get('audit_packet_update_ready', False)))}</div></section>
      <section><h2>回执回放</h2><div class="metric">{html.escape(str(noc_receipt_replay.get('status', 'skipped')))}</div><div class="label">applied {html.escape(str(noc_receipt_replay.get('applied_count', 0)))} · closeout {html.escape(str(noc_receipt_replay.get('closeout_state', 'not_applied')))} · ready {html.escape(str(receipt_summary.get('ready_for_ticket_closure', False)))}</div></section>
      <section><h2>NOC Guardrails</h2><div class="metric">{html.escape(str(operational_guardrails.get('status', 'missing')))}</div><div class="label">takeover {html.escape(str(operational_guardrails.get('human_takeover_required', False)))} · hard stops {html.escape(str(operational_guardrails.get('triggered_hard_stop_count', 0)))}/{html.escape(str(operational_guardrails.get('hard_stop_count', 0)))} · external submit {html.escape(str(guardrail_go_no_go.get('external_submission_allowed', False)))}</div></section>
      <section><h2>Evidence Graph</h2><div class="metric">{html.escape(str(graph_summary.get('node_count', 0)))}</div><div class="label">nodes · edges {html.escape(str(graph_summary.get('edge_count', 0)))} · domains {html.escape(str(graph_summary.get('domain_count', 0)))} · RCA explainable {html.escape(str(graph_go_no_go.get('rca_explainability_ready', False)))}</div></section>
      <section><h2>数据来源</h2><div class="metric">{html.escape(data_modes)}</div><div class="label">{html.escape(source_systems)} · {html.escape(source_datasets)} · fallback {html.escape(str(source_summary.get('fallback_used', False)))}</div></section>
    </div>
    <section>
      <h2>根因排序</h2>
      <table><thead><tr><th>根因</th><th>置信度</th><th>证据强度</th><th>处置建议</th></tr></thead><tbody>{root_cause_rows}</tbody></table>
    </section>
    <section style="margin-top:16px;">
      <h2>Counter-Evidence Review</h2>
      <ul class="flow">{counter_evidence_items}</ul>
    </section>
    <section style="margin-top:16px;">
      <h2>T-CEGR Temporal Causal Evidence Graph Reasoner</h2>
      <p class="formula">{html.escape(str(tcegr_analysis.get('formula', 'not_available')))}</p>
      <div class="grid">
        <section><h2>Causal Graph</h2><div class="metric">{html.escape(str(tcegr_graph_summary.get('node_count', 0)))}</div><div class="label">nodes 路 {html.escape(str(tcegr_graph_summary.get('edge_count', 0)))} edges 路 support {html.escape(str(tcegr_graph_summary.get('support_edge_count', 0)))} 路 counter {html.escape(str(tcegr_graph_summary.get('counter_evidence_edge_count', 0)))}</div></section>
        <section><h2>Top1 Confidence</h2><div class="metric">{html.escape(str(tcegr_top.get('confidence', '')))}</div><div class="label">uncertainty {html.escape(str(tcegr_top.get('uncertainty', '')))} 路 category {html.escape(str(tcegr_top.get('root_cause_category', '')))}</div></section>
        <section><h2>Counterfactual Ablation</h2><div class="metric">{html.escape(str(tcegr_ablation.get('top1_stability_rate', '')))}</div><div class="label">top1 stability 路 top3 overlap {html.escape(str(tcegr_ablation.get('avg_top3_overlap_rate', '')))}</div></section>
        <section><h2>Baseline Compare</h2><div class="metric">{html.escape(str(tcegr_baseline_comparison.get('top1_changed', '')))}</div><div class="label">top1 changed 路 top3 overlap {html.escape(str(tcegr_baseline_comparison.get('top3_overlap_rate', '')))}</div></section>
      </div>
      <div class="grid">
        <section><h2>Top Evidence Paths</h2><ul class="flow">{tcegr_path_items}</ul></section>
        <section><h2>Domain Contribution</h2><table><thead><tr><th>Domain</th><th>Contribution</th></tr></thead><tbody>{tcegr_domain_rows}</tbody></table></section>
      </div>
      <div class="grid">
        <section><h2>Counterfactual Details</h2><table><thead><tr><th>Removed Domain</th><th>Top1 Stable</th><th>Ablated Top1</th><th>Top3 Overlap</th></tr></thead><tbody>{tcegr_ablation_rows}</tbody></table></section>
        <section><h2>Next Probes</h2><ul class="flow">{tcegr_probe_items}</ul><p class="subtle">production_applicable={html.escape(str(tcegr_analysis.get('go_no_go', {}).get('production_applicable', False)))}</p></section>
      </div>
    </section>
    <div class="grid" style="margin-top:16px;">
      <section><h2>相似历史案例</h2><ul class="flow">{similar_case_items}</ul></section>
      <section><h2>推荐处置剧本</h2><div class="label">责任专业 {html.escape(str(playbook.get('owner', '')))}</div><ol>{playbook_items}</ol></section>
    </div>
    <div class="grid" style="margin-top:16px;">
      <section><h2>诊断 DAG</h2><ul class="flow">{dag_nodes}</ul></section>
      <section><h2>多角色协同</h2><ul class="flow">{role_items}</ul></section>
    </div>
    <section>
      <h2>闭环动作与安全边界</h2>
      <p>{html.escape(str(governance.get('safety_summary', '')))}</p>
      <ol class="actions">{action_items}</ol>
    </section>
    <section style="margin-top:16px;">
      <h2>NOC Operational Guardrails</h2>
      <p>Status: {html.escape(str(operational_guardrails.get('status', 'missing')))} · human takeover: {html.escape(str(operational_guardrails.get('human_takeover_required', False)))} · primary owner: {html.escape(str(guardrail_owner.get('primary_owner', '')))}</p>
      <p>Go/no-go: diagnosis {html.escape(str(guardrail_go_no_go.get('diagnosis_ready', False)))} · operator evidence {html.escape(str(guardrail_go_no_go.get('operator_evidence_ready', False)))} · external submission {html.escape(str(guardrail_go_no_go.get('external_submission_allowed', False)))} · auto execution {html.escape(str(guardrail_go_no_go.get('auto_execution_allowed', False)))} · ticket closure {html.escape(str(guardrail_go_no_go.get('ticket_closure_allowed', False)))}</p>
      <table><thead><tr><th>Condition</th><th>Triggered</th><th>Severity</th><th>Owner</th><th>Action</th></tr></thead><tbody>{guardrail_rows}</tbody></table>
      <h2 style="margin-top:18px;">Required External Evidence</h2>
      <table><thead><tr><th>Evidence</th><th>Ready</th><th>Owner</th></tr></thead><tbody>{external_evidence_rows}</tbody></table>
    </section>
    <section style="margin-top:16px;">
      <h2>Incident Evidence Graph</h2>
      <p>Status: {html.escape(str(incident_evidence_graph.get('status', 'missing')))} · schema: {html.escape(str(incident_evidence_graph.get('schema_version', 'none')))}</p>
      <div class="grid">
        <section><h2>Graph Size</h2><div class="metric">{html.escape(str(graph_summary.get('node_count', 0)))}</div><div class="label">nodes · {html.escape(str(graph_summary.get('edge_count', 0)))} edges · {html.escape(str(graph_summary.get('domain_count', 0)))} domains</div></section>
        <section><h2>RCA Chain</h2><div class="metric">{html.escape(str(graph_summary.get('root_cause_count', 0)))}</div><div class="label">root causes · {html.escape(str(graph_summary.get('counter_evidence_edge_count', 0)))} counter-evidence edges</div></section>
        <section><h2>Closed Loop</h2><div class="metric">{html.escape(str(graph_summary.get('work_order_count', 0)))}</div><div class="label">work orders · {html.escape(str(graph_summary.get('verification_count', 0)))} verification nodes · receipt {html.escape(str(graph_summary.get('receipt_applied', False)))}</div></section>
      </div>
      <p>Go/no-go: multi-domain {html.escape(str(graph_go_no_go.get('multi_domain_evidence_ready', False)))} · RCA explainability {html.escape(str(graph_go_no_go.get('rca_explainability_ready', False)))} · closed-loop chain {html.escape(str(graph_go_no_go.get('closed_loop_chain_ready', False)))} · receipt reconciliation {html.escape(str(graph_go_no_go.get('receipt_reconciliation_ready', False)))} · operator evidence required {html.escape(str(graph_go_no_go.get('operator_evidence_required_for_production', True)))}</p>
      <p>Domains: {html.escape(graph_domains)}</p>
      <p>Edge types: {html.escape(graph_edge_types)}</p>
    </section>
    <section style="margin-top:16px;">
      <h2>NOC 工单/审批交接包</h2>
      <p>投递状态：{html.escape(str(noc_handoff_submission.get('status', 'unknown')))} · 模式：{html.escape(str(noc_handoff_submission.get('mode', 'unknown')))} · 成功 {html.escape(str(noc_handoff_submission.get('submitted_count', 0)))} · 失败 {html.escape(str(noc_handoff_submission.get('failed_count', 0)))} · {html.escape(str(submission_target))}</p>
      <table><thead><tr><th>工单</th><th>类型</th><th>状态</th><th>Owner</th><th>Target</th><th>风险</th></tr></thead><tbody>{handoff_rows}</tbody></table>
      <h2 style="margin-top:18px;">审批请求</h2>
      <table><thead><tr><th>审批</th><th>关联工单</th><th>状态</th><th>审批路线</th></tr></thead><tbody>{approval_rows}</tbody></table>
    </section>
    <section style="margin-top:16px;">
      <h2>复测关单与审计回写</h2>
      <p>关单状态：{html.escape(str(closeout_summary.get('closeout_state', 'unknown')))} · 自动关单安全：{html.escape(str(closeout_summary.get('ready_for_auto_closure', False)))} · 审计回写：{html.escape(str(audit_packet_update.get('status', 'unknown')))}</p>
      <table><thead><tr><th>复测任务</th><th>检查点</th><th>状态</th><th>Owner</th><th>指标</th></tr></thead><tbody>{verification_rows}</tbody></table>
      <h2 style="margin-top:18px;">外部回执回放</h2>
      <p>状态：{html.escape(str(noc_receipt_replay.get('status', 'skipped')))} · 模式：{html.escape(str(noc_receipt_replay.get('mode', 'disabled')))} · 应用 {html.escape(str(noc_receipt_replay.get('applied_count', 0)))} 条 · 可关单：{html.escape(str(receipt_summary.get('ready_for_ticket_closure', False)))}</p>
      <table><thead><tr><th>复测任务</th><th>检查点</th><th>结果</th><th>回执值</th><th>来源</th></tr></thead><tbody>{receipt_verification_rows}</tbody></table>
    </section>
    <section style="margin-top:16px;">
      <h2>客服口径</h2>
      <p>{html.escape(str(customer_statement.get('customer_statement', '')))}</p>
    </section>
  </main>
</body>
</html>
"""
    output_path.write_text(document, encoding="utf-8")
    return output_path
