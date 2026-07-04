# 受控 NOC 试点 验收

- 状态：`waiting_for_operator_evidence`
- 就绪：`False`
- next_best_action：使用生产配置文件、编辑样本、外部回执和批准的试点授权填充私人运营商捆绑包。
- production_applicable：`False`
- controlled_pilot_ready: `False`
- pilot_preflight_ready：`False`
- operator_evidence_status：`needs_operator_evidence`
- owner_action_queue_count：`9`
- operator_evidence_next_best_action：包含所有者、安全审查、编辑、保留和运行状况检查策略的完整 operator_onboarding_manifest.json。

## 验收 检查项

- baseline_rehearsal_ready：`True`
- strict_gate_status_ok：`False`
- strict_gate_production_applicable：`False`
- operator_evidence_intake_ready: `False`
- pilot_authorization_ready：`False`
- evidence_pack_production_applicable：`False`
- safety_controls_ready：`True`
- controlled_demo_ready：`not_requested`
- no_strict_gate_failed_errors：`False`

## 阻止项目

-`real_operator_profile`
-`operator_sample_mapping`
-`operator_sample_redaction`
-`operator_sample_quality_matrix`
- `noc_receipt_contract_check`
- `noc_expert_feedback_production`
- `manifest_not_ready`
-`sample_redaction_not_ready`
- `profile_missing`
- `sample_dir_missing`
- `receipt_sample_missing`
- `expert_feedback_missing`
- `reachability_profile_missing`
- `production_readiness_gate_not_applicable`
- `pilot_authorization_missing`
- `operator_data_contract_check_not_ready`
- `noc_receipt_contract_check_not_ready`

## 必需 输入

- bundle_dir：`D:\secure\operator_onboarding_bundle`
- 外形：`D:\secure\profiles\operator_noc_profile.json`
- sample_dir：`D:\secure\samples\operator_payloads`
- receipt_sample_path：`D:\secure\samples\noc_receipts.json`
- expert_feedback_path: `D:\secure\samples\noc_expert_feedback.json`
- pilot_authorization_path：`D:\secure\operator_onboarding_bundle\pilot_authorization.json`
- check_env：`False`
- require_endpoint_reachability：`True`
- mapping_profile：`mock_vendor_envelope`
- run_demo: `False`
- allow_external_submission：`False`
- scenario_id: `None`

## 证据摘要

- baseline_gate：`warning`
- strict_gate：`failed`
- operator_evidence_audit：`needs_operator_evidence`
- pilot_authorization: `failed`
- evidence_pack：`ready_for_operator_handoff`

## 授权范围诊断

- scope_ready：`False`
- external_submission_go_no_go：`False`
- requested_scenario_id：`CASE-5G-SPEED-DROP-001`
- allowed_scenarios: `[]`
- required_external_targets：`['operator_ticket_system', 'operator_receipt_system']`
- allowed_external_targets：`[]`
- required_action_modes：`['manual_only_high_risk', 'automation_dry_run_only']`
- allowed_action_modes：`[]`
开放项目：
- `pilot_authorization_file_not_ready:missing`
- `allowed_data_mode_must_be_real_api`
- `allowed_handoff_mode_must_be_real_api`
- `allowed_receipt_mode_must_be_real_api`
- `allowed_scenarios_missing`
- `allowed_external_targets_missing:operator_receipt_system,operator_ticket_system`
- `allowed_action_modes_missing:automation_dry_run_only,manual_only_high_risk`
- `operator_approved_missing_or_false`
- `redaction_checked_missing_or_false`
- `rollback_owner_configured_missing_or_false`
- `emergency_stop_contact_configured_missing_or_false`
- `pilot_approval_id`
- `pilot_window_start`
- `pilot_window_end`
- `pilot_approver`
- `pilot_authorization_file_missing`

## 运营商 证据 差距 报告

- 就绪：`False`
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

### 类别差距

| Category | State | 负责人 | 未闭环事项 | Remediation |
| --- | --- | --- | --- | --- |
| `manifest` | `missing` |操作员飞行员所有者和安全审查员| `['manifest_missing']` | 包含所有者、安全审查、编辑、保留和运行状况检查策略的完整 operator_onboarding_manifest.json。 |
| `profile` | `missing`|运营商 OSS/NMS 集成所有者 | `['profile_missing']` |提供真正的生产风格配置文件，没有占位符/本地 URL，也没有内联机密。 |
| `endpoint_reachability` | `missing`|运营商 API 网关或集成所有者 | `['reachability_profile_missing']`|使用非变异 GET/HEAD/OPTIONS 检查使配置的运行状况端点可访问。 |
| `sample_payloads`| `missing` |源系统数据所有者| `['contract_missing_file', 'sample_dir_missing']`|为每个所需的 OSS/NMS/CMDB/票据数据集提供一个经过净化的 JSON 有效负载并验证字段映射。 |
| `sample_redaction`| `missing`|安全审查员或数据脱敏所有者| `['sample_dir_missing']`|从运营商样例中删除原始机密、URL、IP、订阅者标识符和原始位置类值。 |
| `noc_receipts`| `missing` | NOC票据/审批/验证系统所有者| `['receipt_sample_missing']`|提供外部回执样本，用于工作订单执行、批准、验证和收尾准备。 |
| `noc_expert_feedback`| `missing` | NOC RCA 首席或试点专家评审员 | `['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']`|提供运营商批准的 NOC 专家反馈，确认 RCA、Top3、操作治理、关闭和 false 调度风险。 |
| `pilot_authorization` | `missing`| NOC 变更经理或试点审批者 | `['pilot_authorization_file_missing', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver']`|提供经过批准的试点授权，具有有效的时间窗口和明确的外部提交范围。 |
| `production_readiness_gate` | `missing` |联合运营商和 Co-Sight 飞行员所有者 | `['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`|在声明操作员适用性之前解决所有严格的生产准备检查。 |

### 数据集 Sample 差距

| 文件 | 来源提示 | 未闭环事项 | 期望 候选 |
| --- | --- | --- | --- |
| `kpi_samples.json` | OSS/NMS性能 KPI平台| `['sample_file_missing']` | `['D:\\secure\\samples\\operator_payloads\\kpi_samples.json', 'D:\\secure\\samples\\operator_payloads\\kpi_samples_response.json', 'D:\\secure\\samples\\operator_payloads\\kpi_samples.sample.json']`|
| `alarm_events.json` |报警或事件管理平台| `['sample_file_missing']` | `['D:\\secure\\samples\\operator_payloads\\alarm_events.json', 'D:\\secure\\samples\\operator_payloads\\alarm_events_response.json', 'D:\\secure\\samples\\operator_payloads\\alarm_events.sample.json']` |
| `topology.json` | CMDB、拓扑清单或网络清单 | `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\topology.json', 'D:\\secure\\samples\\operator_payloads\\topology_response.json', 'D:\\secure\\samples\\operator_payloads\\topology.sample.json']`|
| `config_snapshots.json`|配置、更改或参数管理平台| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\config_snapshots.json', 'D:\\secure\\samples\\operator_payloads\\config_snapshots_response.json', 'D:\\secure\\samples\\operator_payloads\\config_snapshots.sample.json']` |
| `tickets.json`|工单、投诉或客服平台| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\tickets.json', 'D:\\secure\\samples\\operator_payloads\\tickets_response.json', 'D:\\secure\\samples\\operator_payloads\\tickets.sample.json']`|
| `fault_cases.json`|故障知识库或历史事件存储库| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\fault_cases.json', 'D:\\secure\\samples\\operator_payloads\\fault_cases_response.json', 'D:\\secure\\samples\\operator_payloads\\fault_cases.sample.json']`|
| `business_impact.json`| CRM、SLA、VIP 客户或业务影响平台 | `['sample_file_missing']` | `['D:\\secure\\samples\\operator_payloads\\business_impact.json', 'D:\\secure\\samples\\operator_payloads\\business_impact_response.json', 'D:\\secure\\samples\\operator_payloads\\business_impact.sample.json']` |
| `action_policy.json`|变更政策、风险政策或自动化治理源| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\action_policy.json', 'D:\\secure\\samples\\operator_payloads\\action_policy_response.json', 'D:\\secure\\samples\\operator_payloads\\action_policy.sample.json']` |
