# 平台演示入口 轨迹

- 状态： `ok`
- 问题： 南京鼓楼区 5G 小区 NJ-GL-001-5G-01 下行速率突降并伴随投诉，请使用 Co-Sight 平台完成 planner、actor、DAG、MCP 工具取证、T-CEGR、决策前沿（Decision Frontier） 和 NOC 闭环交付，但不要声称生产上线。
- actor: `network_diagnosis`
- competition_ready: `True`
- controlled_pilot_ready: `True`
- production_applicable: `False`
- DAG 节点: `16`
- MCP tool calls: `33`
- actor role trace: `13`

## Co-Sight Route

- 任务管理器 plan_id: `platform_demo_entry`
- 计划名称：`通信网络故障根因诊断与闭环处置平台 smoke`
- 计划状态：`{'识别通信网络故障对象与时间窗': 'completed', '采集 KPI、告警、拓扑证据并定位异常链路': 'completed', '关联配置变更、投诉工单和历史案例': 'completed', '运行 T-CEGR 时序因果证据图推理、反事实消融和下一步取证推荐': 'completed', '完成业务影响评估、闭环处置和动作治理': 'completed', '生成 NOC 根因诊断报告、看板和回放轨迹': 'completed'}`

## DAG

- `identify` 识别受影响对象与时间窗 depends_on=`[]`
- `kpi` KPI 与基线异常分析 depends_on=`['identify']`
- `alarm` 告警时间线与关联分析 depends_on=`['identify']`
- `topology` 拓扑服务链与劣化路径分析 depends_on=`['identify']`
- `config` 配置变更与割接风险分析 depends_on=`['identify']`
- `ticket` 投诉工单与维护单时间对齐 depends_on=`['identify']`
- `knowledge` 历史案例与处置知识检索 depends_on=`['kpi', 'alarm', 'topology', 'config', 'ticket']`
- `tcegr` T-CEGR 时序因果证据图推理与反事实消融 depends_on=`['knowledge']`
- `active_probe` 主动取证（Active Evidence Probe） / EIG 主动取证推荐 depends_on=`['tcegr', 'impact']`
- `rca` 多证据融合根因排序 depends_on=`['kpi', 'alarm', 'topology', 'config', 'ticket', 'knowledge', 'tcegr']`
- `impact` 业务影响与 SLA 风险评估 depends_on=`['rca']`
- `action` 生成处置、回退与验证方案 depends_on=`['rca', 'impact', 'active_probe']`
- `governance` 动作治理与审批边界校验 depends_on=`['action']`
- `decision_frontier` 决策前沿（Decision Frontier） 多目标动作排序 depends_on=`['governance']`
- `handoff` 生成 NOC 工单、审批与验证交接包 depends_on=`['decision_frontier']`
- `report` 生成闭环报告与演示看板 depends_on=`['handoff']`

## MCP Calls

- `network_kpi_mcp.summarize_kpi_window`状态=`ok`
- `network_kpi_mcp.detect_kpi_anomaly`状态=`ok`
- `network_alarm_mcp.build_alarm_timeline`状态=`ok`
- `network_alarm_mcp.correlate_alarms`状态=`ok`
- `network_topology_mcp.find_degraded_paths`状态=`ok`
- `network_topology_mcp.find_impacted_services`状态=`ok`
- `network_topology_mcp.query_service_chain`状态=`ok`
- `network_config_mcp.diff_config_snapshots`状态=`ok`
- `network_config_mcp.query_config_snapshots`状态=`ok`
- `network_config_mcp.query_change_records`状态=`ok`
- `network_ticket_mcp.query_tickets`状态=`ok`
- `network_config_mcp.correlate_changes_with_incident`状态=`ok`
- `network_config_mcp.identify_risky_changes`状态=`ok`
- `network_ticket_mcp.query_complaints`状态=`ok`
- `network_ticket_mcp.suggest_recovery_verification`状态=`ok`
- `network_ticket_mcp.correlate_tickets_with_incident`状态=`ok`
- `network_ticket_mcp.generate_dispatch_actions`状态=`ok`
- `network_knowledge_mcp.retrieve_similar_fault_cases`状态=`ok`

## Actor Roles

- `noc_planner` NOC 规划者 状态=`ok` tools=`0`
- `evidence_collector` 证据 Collector 状态=`ok` tools=`17`
- `knowledge_retriever` 知识检索者 状态=`ok` tools=`5`
- `tcegr_reasoner` T-CEGR 时序因果证据图推理器（时序因果证据图推理器（Temporal 因果证据图 Reasoner）） 状态=`ok` tools=`5`
- `active_evidence_probe_planner` 主动取证（Active Evidence Probe） / EIG 规划器 状态=`ok` tools=`5`
- `rca_analyst` RCA 分析师 状态=`ok` tools=`0`
- `business_impact_analyst` 业务 影响 Analyst 状态=`ok` tools=`5`
- `action_governor` 动作 Governor 状态=`ok` tools=`1`
- `decision_frontier_optimizer` 决策前沿（Decision Frontier） Optimizer 状态=`ok` tools=`5`
- `noc_handoff_coordinator` NOC 交接 Coordinator 状态=`ok` tools=`0`
- `verification_closeout_coordinator` 验证闭环协调者 状态=`ok` tools=`0`
- `noc_receipt_reconciler` NOC 回执 Reconciler 状态=`skipped` tools=`0`
- `report_writer` 报告 Writer 状态=`ok` tools=`0`

## 产物

- `markdown_report`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_report.md`
- `json_report`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_report.json`
- `html_dashboard`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_dashboard.html`
- `replay_trace`: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_replay_trace.json`
- `scorecard`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\scorecard.json`
- `production_readiness_gate`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\production_readiness_gate.json`
- `controlled_pilot_acceptance`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\controlled_pilot_acceptance.json`
- `controlled_pilot_preflight`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\controlled_pilot_preflight.json`
- `operator_evidence_intake_audit`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_intake_audit.json`
- `operator_evidence_request_packet`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet.md`
- `operator_delivery_status`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_delivery_status.json`
- `operator_sample_quality_matrix`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_sample_quality_matrix.json`
- `operator_mapping_profile_template_smoke`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_mapping_profile_template_smoke.json`
- `incident_evidence_graph_smoke`: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\incident_evidence_graph_smoke.json`
- `noc_expert_feedback_audit`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_expert_feedback_audit.json`
- `noc_expert_feedback_audit_smoke`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_expert_feedback_audit_smoke.json`
- `noc_event_parser_smoke`: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_event_parser_smoke.json`
- `network_actor_input_context_smoke`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\network_actor_input_context_smoke.json`
- `incident_input_demo_smoke`: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\incident_input_demo_smoke.json`
- `incident_input_real_api_full_loop_smoke`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\incident_input_real_api_full_loop_smoke.json`
- `noc_pilot_evidence_archive`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_pilot_evidence_archive.json`
- `judge_walkthrough`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\judge_walkthrough.md`
- `competition_storyboard`: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\competition_storyboard.md`
- `judging_rubric_mapping`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\judging_rubric_mapping.md`
- `safety_and_governance`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\safety_and_governance.md`
- `demo_script_3min`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\demo_script_3min.md`
- `algorithm_whitepaper`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\algorithm_whitepaper.md`
- `tcegr_algorithm_benchmark_json`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\tcegr_algorithm_benchmark.json`
- `tcegr_algorithm_benchmark_md`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\tcegr_algorithm_benchmark.md`
- `work_submission_readme`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\work_submission_readme.md`
- `submission_index`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\submission_index.md`
- `competition_dashboard`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\competition_dashboard.html`
- `platform_smoke_summary_json`: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\platform_actor_smoke_summary.json`
- `platform_smoke_summary_md`：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\platform_actor_smoke_summary.md`

## 边界

这是一个受控竞赛和试点示范赛道。它会保留 production_applicable=false，直到提供真实运营商简介、样品、NOC 收据合同和专家反馈。
