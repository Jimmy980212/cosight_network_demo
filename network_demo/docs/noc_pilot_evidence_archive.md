# NOC 试点证据归档

- 状态：`ready_for_operator_handoff_archive`
- rehearsal_ready：`True`
- production_applicable：`False`
- controlled_pilot_ready：`False`
- external_submission_allowed: `False`
- next_best_action：使用生产配置文件、编辑样本、外部回执和批准的试点授权填充私人运营商捆绑包。

## Go/No-Go

- baseline_rehearsal_ready：`True`
- source_gate_rehearsal_ready：`True`
- self_referential_gate_checks_excluded：`['noc_pilot_evidence_archive_smoke']`
- blocking_failed_gate_errors_without_self_reference: `[]`
- operator_external_evidence_ready：`False`
- strict_production_gate_ready：`False`
- controlled_pilot_preflight_ready：`False`
- controlled_pilot_acceptance_ready：`False`
- receipt_closeout_ready：`False`
- production_applicable：`False`
- external_submission_allowed：`False`
- failed_gate_items：`['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`

## 业务 Metrics

- scenario_count：`10`
- top1_accuracy：`1.0`
- top3_accuracy：`1.0`
- mcp_servers: `9`
- available_tool_count：`47`
- closed_loop_complete_rate：`1.0`
- affected_users_total：`4771`
- mttr_saved_minutes_total：`346`

## 运营商 证据 差距

- 状态：`needs_operator_evidence`
- 就绪：`False`
- category_gap_count：`9`
- dataset_gap_count：`8`
- next_best_action：完整的 operator_onboarding_manifest.json，包含所有者、安全审查、编辑、保留和运行状况检查策略。

### 负责人 动作 Queue

| Priority | Category | 负责人 | Deliverable | 未闭环事项 | 校验 |
| --- | --- | --- | --- | --- | --- |
| `1` | `manifest` |操作员飞行员所有者和安全审查员| operator_onboarding_manifest.json 与所有者、编辑策略、保留和运行状况检查策略 | `['manifest_missing']` | `run_operator_evidence_intake_audit.py --check-env --fail-on-gaps` |
| `2`| `profile` |运营商 OSS/NMS 集成所有者 |具有生产风格端点和环境引用秘密的 operator_noc_profile.json 或 operator_noc_profile.env.json | `['profile_missing']`| `run_integration_profile_check.py --production --check-env --fail-on-warnings`|
| `3`| `endpoint_reachability` |运营商 API 网关或集成所有者 |数据、切换和接收系统的可到达的非变异健康端点`['reachability_profile_missing']`| `run_integration_reachability_check.py --profile <operator-profile>`|
| `4`| `sample_payloads`|源系统数据所有者|为每个所需数据集清理 OSS/NMS/CMDB/ticket JSON 有效负载 | `['contract_missing_file', 'sample_dir_missing']` | `run_operator_data_contract_check.py --sample-dir <operator-samples> --require-redaction` |
| `5`| `sample_redaction`|安全审查员或数据脱敏所有者|经过安全审查的示例目录，没有原始机密、URL、IP、订户 ID 或类似位置的值 | `['sample_dir_missing']` | `run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env` |
| `6` | `noc_receipts`| NOC票据/审批/验证系统所有者|外部 NOC 批准、执行、验证和收尾收据样本 | `['receipt_sample_missing']` | `run_noc_receipt_contract_check.py --sample-path <noc-receipts> --require-redaction --require-closeout-ready` |
| `7`| `noc_expert_feedback`| NOC RCA 首席或试点专家评审员 |运营商批准的 NOC 专家反馈，涵盖 RCA、Top3、行动治理、关闭决策和 false 调度风险 | `['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']`| `run_noc_expert_feedback_audit.py --feedback-path <noc-expert-feedback> --require-production-feedback` |
| `8` | `pilot_authorization`| NOC 变更经理或试点审批者 |已批准 pilot_authorization.json，其中包含活动窗口、范围、回滚所有者和紧急联系人 | `['pilot_authorization_file_missing', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver']` | `run_pilot_authorization_check.py --authorization-path <pilot-authorization> --allow-external-submission` |
| `9` | `production_readiness_gate` |联合运营商和 Co-Sight 飞行员所有者 |通过真实的配置文件、样品、收据和端点检查进行严格的生产准备| `['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']` | `run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback` |

## 运营商数据合同 Diagnostics

- 状态：`ok`
- 就绪：`True`
- contract_check_ready：`True`
- production_evidence：`False`
- readiness_scope: `local_canonical_rehearsal`
- external_sample_ready：`False`
- external_sample_gap_open_items：`['contract_missing_file', 'sample_dir_missing']`
- external_sample_quality_summary：`{'page_conflicts': 0, 'duplicate_records': 0, 'out_of_order_timestamps': 0, 'invalid_timestamps': 0, 'non_object_records': 0, 'mapping_profile_unmatched': []}`
- external_sample_quality_open_items：`[]`
- operator_sample_quality_matrix: `{'status': 'waiting_for_operator_samples', 'production_sample_ready': False, 'go_no_go': {'sample_coverage_ready': False, 'field_mapping_ready': False, 'contract_ready': True, 'redaction_ready': True, 'quality_ready': False, 'production_sample_ready': False}, 'summary': {'dataset_count': 8, 'present_count': 0, 'missing_count': 8, 'ready_count': 0, 'blocked_count': 8, 'failure_categories': {'missing_file': 8}, 'warning_categories': {}, 'profile_warnings': 0, 'contract_warnings': 0, 'redaction_findings': 0}, 'next_best_action': 'Collect all required sanitized operator sample files before pilot go/no-go.', 'evidence_boundary_note': 'This matrix proves sanitized operator sample readiness only when all rows are ready. It does not make the system production applicable without a real operator profile, endpoint reachability, NOC receipt evidence, and pilot authorization.'}`
- sample_mode：`canonical`
- mapping_profile： `None`
- failure_categories：`{}`
- warning_categories：`{}`
- missing_files：`[]`
- next_best_action：继续进行real_api配置文件检查和受控对策验收。
- evidence_boundary_note：规范的本地合同检查仅证明排练数据形状。外部操作员样品准备情况由 operator_evidence_gaps.category_gaps.sample_payloads 跟踪。

## 试点 Authorization 范围

- scope_ready：`False`
- external_submission_go_no_go：`False`
- requested_scenario_id：`CASE-5G-SPEED-DROP-001`
- authorization_file_状态： `missing`
- allowed_scenarios：`[]`
- required_external_targets：`['operator_ticket_system', 'operator_receipt_system']`
- allowed_external_targets：`[]`
- required_action_modes：`['manual_only_high_risk', 'automation_dry_run_only']`
- allowed_action_modes：`[]`
- missing_external_targets：`['operator_receipt_system', 'operator_ticket_system']`
- missing_action_modes：`['automation_dry_run_only', 'manual_only_high_risk']`
- open_items：`['pilot_authorization_file_not_ready:missing', 'allowed_data_mode_must_be_real_api', 'allowed_handoff_mode_must_be_real_api', 'allowed_receipt_mode_must_be_real_api', 'allowed_scenarios_missing', 'allowed_external_targets_missing:operator_receipt_system,operator_ticket_system', 'allowed_action_modes_missing:automation_dry_run_only,manual_only_high_risk', 'operator_approved_missing_or_false', 'redaction_checked_missing_or_false', 'rollback_owner_configured_missing_or_false', 'emergency_stop_contact_configured_missing_or_false', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver', 'pilot_authorization_file_missing']`

## 平台 Actor 运行时

- 状态：`ok`
- 就绪：`True`
- production_evidence：`False`
- evidence_scope：`mock_real_api_platform_actor_rehearsal`
- profile_path: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\actor_runtime_real_api\mock_noc_actor_runtime_full_loop.json`
- actor_env_overrides_used：`True`
- data_mode_real_api：`True`
- handoff_real_api：`True`
- receipt_real_api：`True`
- source_fallback_disabled: `True`
- post_receipt_closeout_state：`close_ready`
- evidence_boundary_note：平台 actor real_api 运行时烟雾证明 Co-Sight actor 路由可以通过集成配置文件驱动数据、切换和接收适配器。在提供操作员资料、编辑样本、外部回执和飞行员授权之前，它仍然是模拟排练证据。

## 事件证据图（Incident Evidence Graph）

- 状态：`ok`
- graph_status：`ready`
- 就绪：`True`
- production_evidence：`False`
- evidence_scope: `local_rehearsal_incident_evidence_graph`
- scenario_id：`CASE-5G-SPEED-DROP-001`
- node_count：`77`
- edge_count：`152`
- domain_count：`15`
- counter_evidence_edge_count: `28`
- closed_loop_ready：`True`
- rca_可解释性_ready: `True`
- receipt_reconciliation_ready：`True`
- operator_evidence_required_for_production：`True`
- evidence_boundary_note：事件证据图证明本地 RCA、反证据、缓解、移交、接收和收尾可追溯性。只有得到操作员资料、经过消毒的样品、外部回执、飞行员授权和操作员批准的专家反馈支持后，它才成为生产证据。

## 产物 索引

| 产物 | 存在 | 生产 证据 | Type | 用途 |
| --- | --- | --- | --- | --- |
| `scorecard` | `True` | `False` | `rehearsal_metric` | 基准测试和评分指标。 |
| `competition_manifest` | `True`| `False` | `rehearsal_demo` |主要演示清单。 |
| `competition_report` | `True` | `False`| `rehearsal_demo`|结构化诊断报告。 |
| `competition_dashboard`| `True`| `False` | `presentation`|法官和操作员仪表板。 |
| `judge_walkthrough`| `True`| `False`| `presentation`|法官和操作员演练。 |
| `competition_storyboard`| `True`| `False`| `presentation` |用于竞赛交付的 5-7 分钟 NOC 演示故事板。 |
| `judging_rubric_mapping`| `True`| `False` | `presentation` | 竞赛标题到代码、证据和进行/不进行映射。 |
| `safety_and_governance` | `True`| `False`| `governance`| NOC 飞行员安全边界、硬停止和生产证据要求。 |
| `demo_script_3min` | `True`| `False`| `presentation`|简短的竞赛演示脚本。 |
| `presentation_artifacts_smoke` | `True` | `False`| `gate`|证据图、标题和生产边界的演示材料烟雾。 |
| `replay_trace`| `True` | `False` | `trace`| DAG 和工具调用重放跟踪。 |
| `production_readiness_gate` | `True` | `False` | `gate`|聚合生产准备门。 |
| `controlled_pilot_preflight`| `True`| `False`| `gate` |只读受控选项预检。 |
| `controlled_pilot_acceptance`| `True`| `False`| `gate` | 受控试点通过/不通过结果。 |
| `operator_evidence_intake_audit`| `True`| `False`| `gate` | 运营商证据差距审计。 |
| `operator_evidence_request_packet` | `True` | `False`| `handoff` | 面向运营商的证据请求数据包按责任所有者分组。 |
| `operator_delivery_status`| `True` | `False` | `handoff`| 面向运营商的交付状态、所有者进度、可运行命令以及执行/不执行边界。 |
| `operator_data_contract_check`| `True`| `False` | `gate` | 数据集级操作员样本合同诊断。 |
| `operator_sample_quality_matrix`| `True` | `False` | `gate` | 用于净化操作员样本质量的数据集级通过/不通过矩阵。 |
| `operator_mapping_profile_template_smoke` | `True`| `False`| `gate` |草稿映射配置文件模板烟雾，用于净化操作员样本入职。 |
| `incident_evidence_graph_smoke` | `True` | `False`| `trace` | RCA 的事件证据图烟雾、反证据、缓解、移交、收据和收尾可追溯性。 |
| `noc_pilot_handoff_checklist` | `True` | `False`| `handoff`| NOC 飞行员切换检查表。 |
| `noc_pilot_evidence_pack` | `True` | `False` | `handoff` | 证据包。 |
| `noc_pilot_runbook` | `True`| `False` | `runbook` | 受控试点运行手册。 |
| `platform_actor_real_api_runtime` | `True` | `False`| `rehearsal_integration`| 平台 Actor real_api 运行时烟雾摘要，用于数据、切换和接收配置文件接线。 |
| `platform_actor_real_api_profile`| `True` | `False`| `rehearsal_integration_profile`|平台 Actor real_api 运行时烟雾使用的持久模拟集成配置文件。 |
| `noc_handoff_outbox`| `True`| `False`| `rehearsal_handoff`| 本地切换发件箱。 |
| `local_replay_receipts`| `True` | `False` | `rehearsal_receipt`| 本地重播收据样本。 |
| `real_operator_profile`| `False` | `False` | `external_required` | 由运营商提供的生产集成配置文件。 |
| `operator_payload_samples`| `False`| `False`| `external_required` |已清理 OSS/NMS/CMDB/票据有效负载样本以进行字段映射。 |
| `external_noc_receipt_samples`| `False`| `False` | `external_required` |清理外部 NOC 批准、执行和验证收据。 |
| `operator_approved_noc_expert_feedback`| `False`| `False` | `external_required` | 运营商批准的针对 RCA、Top3、行动治理、关闭和 false 调度风险的 NOC 专家评审。 |
| `pilot_authorization` | `False` | `False`| `external_required`| 运营商批准的受控飞行员授权。 |

## Hard Stops

- `production_applicable_false`：停止试点执行，直到严格的生产准备通过真正的运营商证据。
- `operator_evidence_intake_not_ready`：将证据差距报告返回给列出的 NOC/运营商所有者。
- `pilot_authorization_not_ready`：请勿在批准的试点窗口之外提交外部票证或运行类似生产的演示。
- `receipt_closeout_not_ready`：保持工作订单开放，直到外部批准、执行和验证收据通过。
- `controlled_demo_not_ready`：仅运行前检查；请勿启用 --run-demo --allow-external-submission。
- `source_fallback_used`：如果任何类似生产的运行回退到合成或本地演示数据，则停止。
- `emergency_stop_triggered`：中止提交、保留证据、通知回滚所有者并保持票证开放。

## 归档 说明

- 本地演练产物证明工作流形态和评分能力，不证明生产适用性。
- 生产适用性需要真实运营商 profile 配置、已脱敏 payload 样例、外部 NOC 回执、运营商批准的专家反馈和已批准的试点授权。
- 在生产适用性阻塞项清除且受控试点授权获批前，外部提交仍保持阻塞；当前仓库基线仍为 production_applicable=false。
