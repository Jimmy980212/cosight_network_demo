# NOC 试点证据包

- 状态：`ready_for_operator_handoff`
- production_applicable：`False`
- controlled_pilot_ready：`False`
- next_best_action：使用真正可到达的端点填充私有捆绑包并清理运营商样例。
- blocking_items: `['manifest_not_ready', 'sample_redaction_not_ready', 'profile_missing', 'sample_dir_missing', 'receipt_sample_missing', 'expert_feedback_missing', 'reachability_profile_missing', 'production_readiness_gate_not_applicable', 'operator_data_contract_check_not_ready', 'noc_receipt_contract_check_not_ready']`
- safety_controls_ready：`True`

## 证据

- checklist_status：`ready_for_operator_handoff`
- bundle_status：`failed`
- contract_check_status：`missing`
- receipt_contract_check_状态： `missing`
- demo_status：`skipped`
- demo_ready：`False`
- demo_required：`False`
- demo_reason：run_demo_not_requested
- pilot_authorization_ready：`False`
- pilot_authorization_reason：run_demo_not_requested
- pilot_authorization_source：缺失
- pilot_authorization_file：无
- pilot_authorization_file_status：not_configured
- pilot_approval_id：无
- pilot_window_start：无
- pilot_window_end：无

## 授权范围诊断

- scope_ready：`False`
- external_submission_go_no_go：`False`
- requested_scenario_id：`CASE-5G-SPEED-DROP-001`
- authorization_file_状态： `not_configured`
- authorization_file_path：无
- approved_data_mode：`None`
- approved_handoff_mode：`None`
- approved_receipt_mode：`None`
- allowed_scenarios：`[]`
- required_external_targets: `['operator_ticket_system', 'operator_receipt_system']`
- allowed_external_targets：`[]`
- required_action_modes: `['manual_only_high_risk', 'automation_dry_run_only']`
- allowed_action_modes：`[]`
- missing_external_targets：`['operator_receipt_system', 'operator_ticket_system']`
- missing_action_modes：`['automation_dry_run_only', 'manual_only_high_risk']`

检查范围：
- data_mode_real_api：`False`
- handoff_mode_real_api：`False`
- receipt_mode_real_api：`False`
- scenario_authorized: `False`
- external_targets_authorized：`False`
- action_modes_authorized：`False`

安全控制检查：
- operator_approved：`False`
- redaction_checked：`False`
- rollback_owner_configured：`False`
- emergency_stop_contact_configured: `False`

授权范围开放项目：
-`pilot_authorization_file_not_ready:not_configured`
-`allowed_data_mode_must_be_real_api`
-`allowed_handoff_mode_must_be_real_api`
-`allowed_receipt_mode_must_be_real_api`
- `allowed_scenarios_missing`
- `allowed_external_targets_missing:operator_receipt_system,operator_ticket_system`
- `allowed_action_modes_missing:automation_dry_run_only,manual_only_high_risk`
-`operator_approved_missing_or_false`
- `redaction_checked_missing_or_false`
- `rollback_owner_configured_missing_or_false`
- `emergency_stop_contact_configured_missing_or_false`

## 阻止项目

-`manifest_not_ready`
-`sample_redaction_not_ready`
-`profile_missing`
-`sample_dir_missing`
- `receipt_sample_missing`
- `expert_feedback_missing`
- `reachability_profile_missing`
-`production_readiness_gate_not_applicable`
- `operator_data_contract_check_not_ready`
- `noc_receipt_contract_check_not_ready`

## 包 检查 未闭环事项

-`manifest_not_ready`
-`sample_redaction_not_ready`
-`profile_missing`
-`sample_dir_missing`
- `receipt_sample_missing`
- `expert_feedback_missing`
- `reachability_profile_missing`
-`production_readiness_gate_not_applicable`
样品质量汇总：`{'page_conflicts': 0, 'duplicate_records': 0, 'out_of_order_timestamps': 0, 'invalid_timestamps': 0, 'non_object_records': 0, 'mapping_profile_unmatched': []}`
回执样本errors：
- `receipt_sample_missing`
失败 闸门的就绪度检查：
- `real_operator_profile`
- `operator_sample_mapping`
- `noc_receipt_contract_check`
- `noc_expert_feedback_production`

## 运营商数据合同 Diagnostics

- contract_check_ready：`False`
- production_evidence：`False`
- readiness_scope：`external_sample_missing`
- external_sample_ready: `False`
- external_sample_gap_open_items：`['sample_dir_missing', 'operator_sample_payloads_not_ready', 'sample_redaction_not_ready', 'contract_missing_files', 'contract_failed_datasets']`
- external_sample_quality_summary：`{'page_conflicts': 0, 'duplicate_records': 0, 'out_of_order_timestamps': 0, 'invalid_timestamps': 0, 'non_object_records': 0, 'mapping_profile_unmatched': []}`
- external_sample_quality_open_items：`[]`
- evidence_boundary_note：未提供经过清理的操作员样本目录。证据包可以指导 NOC 切换准备，但它不是现场测绘或数据摄取的生产证据。

失踪合同样本文件：
-`kpi_samples.json`
-`alarm_events.json`
-`topology.json`
-`config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
-`action_policy.json`

数据集诊断失败：
- `kpi_samples.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `alarm_events.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `topology.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `config_snapshots.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `tickets.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `fault_cases.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `business_impact.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`
- `action_policy.json` 状态=`missing` 故障=`['missing_file']` warnings=`[]`

## 运营商数据合同 未闭环事项

- 在声明试点证据准备就绪之前提供经过清理的样本目录。
失踪文件：
-`kpi_samples.json`
-`alarm_events.json`
-`topology.json`
-`config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
-`action_policy.json`
失败数据集：
- `kpi_samples.json`
- `alarm_events.json`
- `topology.json`
- `config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
- `action_policy.json`
失败类别：
- `missing_file`：`8`
下一步行动：为所有必需的 OSS/NMS/CMDB/票据数据集提供经过净化的操作员负载样本。
错误：
- `sample_dir_missing`

## NOC 回执合同 未闭环事项

- 在声明清仓准备就绪之前，提供经过消毒的外部 NOC 收据样本。

## 校验 Commands

### create_bundle_template

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_onboarding_bundle_template.py --output-dir D:\secure\operator_onboarding_bundle
```

### create_noc_pilot_rehearsal_bundle

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_noc_pilot_rehearsal_bundle.py --output-dir D:\secure\operator_onboarding_bundle --force
```

### validate_bundle

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\secure\operator_onboarding_bundle --check-env
```

### operator_evidence_intake_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --check-env
```

### operator_evidence_intake_audit_strict

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --check-env --fail-on-gaps
```

### noc_expert_feedback_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_expert_feedback_audit.py --feedback-path D:\secure\samples\noc_expert_feedback.json --require-production-feedback
```

### operator_data_contract

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_data_contract.py
```

### operator_mapping_profile_template

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_mapping_profile_template.py --sample-dir D:\secure\samples\operator_payloads --base-profile operator_variant_aliases --draft-profile-name operator_mapping_profile_draft --output-profile D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json
```

### operator_data_contract_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check.py --sample-dir D:\secure\samples\operator_payloads --mapping-profile operator_mapping_profile_draft --mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --require-redaction
```

### noc_receipt_contract

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_noc_receipt_contract.py
```

### noc_receipt_contract_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction --require-closeout-ready
```

### production_readiness_receipt_edge_case_smoke

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_receipt_edge_case_smoke.py
```

### production_readiness_gate

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py --production-profile D:\secure\profiles\operator_noc_profile.json --require-production-profile --check-env --require-endpoint-reachability --sample-dir D:\secure\samples\operator_payloads --require-sample-dir --sample-profile operator_mapping_profile_draft --sample-mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --receipt-sample-path D:\secure\samples\noc_receipts.json --require-receipt-sample --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --require-expert-feedback
```

### pilot_authorization_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_pilot_authorization_check.py --authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

### noc_pilot_evidence_pack

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

### controlled_pilot_acceptance

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

### production_like_demo

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --data-mode real_api --handoff-mode real_api --receipt-mode real_api --integration-profile D:\secure\profiles\operator_noc_profile.json
```

