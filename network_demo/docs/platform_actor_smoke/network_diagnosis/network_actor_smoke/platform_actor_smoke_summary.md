# NetSight-CoPilot 平台 Actor 冒烟检查 报告

- 状态：`ok`
- Plan ID：`network_actor_smoke`
- 选择的通信网络 Actor：`network_diagnosis`
- 普通任务 fallback Actor：`task_actor`
- Top1 根因：`传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- MCP：`9` 个 server / `47` 个工具
- T-CEGR：Top1 类别=`transport_congestion`；置信度=`0.8653`；graph=`53` 节点 / `124` 边；ablation_top1=`1.0`；production_applicable=`False`
- 动作治理：`True`；审计链：`True`；安全违规：`0`
- 影响用户：`630`；优先级：`P1`；MTTR 节省：`40` 分钟
- 交接投递：mode=`real_api`；状态=`ok`；提交 `20`；失败 `0`
- 复测关单：state=`pending_manual_owner_execution`；复测 `9`；关单 `4`；审计回写 `True`

## 验收检查

- 决策前沿（Decision Frontier）: 就绪=`True`, pareto_actions=`3`, top_step=`1`, score=`0.5434`, production_applicable=`False`

- network_actor_selected：`True`
- generic_task_fallback：`True`
- plan_all_steps_completed：`True`
- all_artifacts_exist: `True`
- mcp_server_count_is_9：`True`
- tool_count_at_least_46：`True`
- tcegr_analysis_present：`True`
- tcegr_graph_ready：`True`
- tcegr_ablation_ready：`True`
- tcegr_可解释性_ready：`True`
- tcegr_keeps_production_false：`True`
- decision_frontier_present：`True`
- decision_frontier_ready：`True`
- decision_frontier_mcp_trace_present: `True`
- decision_frontier_keeps_production_false：`True`
- action_governance_present：`True`
- audit_chain_complete: `True`
- no_safety_policy_violations：`True`
- handoff_submission_present: `True`
- no_handoff_submission_failures: `True`
- verification_closeout_present：`True`
- audit_packet_update_ready：`True`
- runtime_config_recorded：`True`
- runtime_actor_env_override_expectation：`True`
- readiness_artifacts_exposed：`True`
- summary_note_links_operator_request_packet：`True`
- summary_note_links_preflight_and_delivery_status：`True`
- summary_note_links_judging_rubric_mapping：`True`
- summary_note_links_storyboard_and_safety: `True`
- summary_note_links_operator_mapping_profile_template: `True`
- summary_note_links_incident_evidence_graph：`True`
- summary_note_links_tcegr_artifacts：`True`

## 输出物


## Actor 运行时 Real API

- 状态：`ok`
- profile_path：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\actor_runtime_real_api\mock_noc_actor_runtime_full_loop.json`
- actor_env_overrides_used：`True`
- actor_env_override_count_at_least_5：`True`
- profile_path_persisted: `True`
- data_mode_real_api：`True`
- source_system_from_actor_profile：`True`
- source_fallback_disabled：`True`
- handoff_real_api：`True`
- handoff_submission_ok: `True`
- handoff_server_received_all：`True`
- receipt_real_api: `True`
- receipt_applied：`True`
- receipt_close_ready：`True`
- ticket_closure_ready：`True`
- markdown_report：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_report.md`
- json_report: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_report.json`
- html_dashboard：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_dashboard.html`
- replay_trace: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_replay_trace.json`
- 记分卡：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\scorecard.json`
- production_readiness_gate: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\production_readiness_gate.json`
- controlled_pilot_acceptance：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\controlled_pilot_acceptance.json`
- controlled_pilot_preflight：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\controlled_pilot_preflight.json`
- operator_evidence_intake_audit：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_intake_audit.json`
- operator_evidence_request_packet：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet.md`
- operator_delivery_status：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_delivery_status.json`
- operator_sample_quality_matrix：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_sample_quality_matrix.json`
- operator_mapping_profile_template_smoke：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_mapping_profile_template_smoke.json`
- incident_evidence_graph_smoke：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\incident_evidence_graph_smoke.json`
- noc_expert_feedback_audit：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_expert_feedback_audit.json`
- noc_expert_feedback_audit_smoke：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_expert_feedback_audit_smoke.json`
- noc_event_parser_smoke：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_event_parser_smoke.json`
- network_actor_input_context_smoke: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\network_actor_input_context_smoke.json`
- incident_input_demo_smoke：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\incident_input_demo_smoke.json`
- incident_input_real_api_full_loop_smoke：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\incident_input_real_api_full_loop_smoke.json`
- noc_pilot_evidence_archive：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_pilot_evidence_archive.json`
- judge_walkthrough：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\judge_walkthrough.md`
- competition_storyboard：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\competition_storyboard.md`
- judging_rubric_mapping：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\judging_rubric_mapping.md`
- safety_and_governance：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\safety_and_governance.md`
- demo_script_3min：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\demo_script_3min.md`
- algorithm_whitepaper：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\algorithm_whitepaper.md`
- tcegr_algorithm_benchmark_json: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\tcegr_algorithm_benchmark.json`
- tcegr_algorithm_benchmark_md：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\tcegr_algorithm_benchmark.md`
- work_submission_readme：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\work_submission_readme.md`
- submission_index: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\submission_index.md`
- competition_dashboard：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\competition_dashboard.html`
- platform_smoke_summary_json: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\platform_actor_smoke_summary.json`
- platform_smoke_summary_md: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\platform_actor_smoke_summary.md`