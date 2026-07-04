# 受控 NOC 试点 预检

- 状态：`waiting_for_operator_evidence`
- ready_for_controlled_pilot_execution：`False`
- production_applicable：`False`
- safe_to_run_external_submission：`False`
- external_submission_performed: `False`
- next_best_action：完整的 operator_onboarding_manifest.json，包含所有者、安全审查、编辑、保留和运行状况检查策略。

## 就绪度

- baseline_rehearsal_ready：`True`
- strict_production_gate_ready：`False`
- operator_evidence_ready：`False`
- pilot_authorization_ready: `False`
- pilot_authorization_scope_ready：`False`
- evidence_pack_production_applicable：`False`
- evidence_pack_did_not_run_demo：`True`
- external_submission_not_performed：`True`

## Hard Stops

- `operator_manifest`：状态=`blocked`，所有者=运营商飞行员所有者和安全审查员，open_items=`['manifest_missing']`
- `real_operator_profile`：状态=`blocked`，所有者=运营商OSS/NMS集成所有者，open_items=`['profile_missing']`
- `endpoint_reachability`：状态=`blocked`，所有者=运营商API网关或集成所有者，open_items=`['reachability_profile_missing']`
- `operator_payload_samples`：状态=`blocked`，所有者=源系统数据所有者，open_items=`['contract_missing_file', 'sample_dir_missing']`
- `sample_redaction`：状态=`blocked`，所有者=安全审核者或数据脱敏所有者，open_items=`['sample_dir_missing']`
- `external_noc_receipts`：状态=`blocked`，所有者=NOC票据/审批/验证系统所有者，open_items=`['receipt_sample_missing']`
- `operator_approved_noc_expert_feedback`：州=`blocked`，所有者=NOC RCA 首席或试点专家评审员，open_items=`['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']`
- `pilot_authorization`：状态=`blocked`，所有者=NOC 变更经理或试点审批者，open_items=`['pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver', 'pilot_authorization_file_missing']`
- `strict_production_gate`：状态=`blocked`，所有者=联合运营商和Co-Sight飞行员所有者，open_items=`['real_operator_profile', 'operator_sample_mapping', 'operator_sample_redaction', 'operator_sample_quality_matrix', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`
- `production_evidence_pack`：状态=`blocked`，所有者=联合运营商和Co-Sight飞行员所有者，open_items=`['manifest_not_ready', 'sample_redaction_not_ready', 'profile_missing', 'sample_dir_missing', 'receipt_sample_missing', 'expert_feedback_missing', 'reachability_profile_missing', 'production_readiness_gate_not_applicable', 'operator_data_contract_check_not_ready', 'noc_receipt_contract_check_not_ready']`

## 负责人 动作 Queue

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

## 必需 数据集 Samples

| 文件 | 状态 | 来源提示 | 未闭环事项 |
| --- | --- | --- | --- |
| `kpi_samples.json` | `failed` | OSS/NMS性能KPI平台| `['sample_file_missing']`|
| `alarm_events.json` | `failed` |报警或事件管理平台| `['sample_file_missing']` |
| `topology.json` | `failed`| CMDB、拓扑清单或网络清单 | `['sample_file_missing']`|
| `config_snapshots.json`| `failed`|配置、更改或参数管理平台| `['sample_file_missing']` |
| `tickets.json`| `failed`|工单、投诉或客服平台| `['sample_file_missing']`|
| `fault_cases.json`| `failed`|故障知识库或历史事件存储库| `['sample_file_missing']`|
| `business_impact.json`| `failed`| CRM、SLA、VIP 客户或业务影响平台 | `['sample_file_missing']` |
| `action_policy.json`| `failed`|变更政策、风险政策或自动化治理源| `['sample_file_missing']` |

## Commands


### run_now

#### controlled_pilot_preflight

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_preflight.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --mapping-profile mock_vendor_envelope --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --scenario-id CASE-5G-SPEED-DROP-001
```

#### operator_evidence_intake_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --mapping-profile mock_vendor_envelope --expert-feedback-path D:\secure\samples\noc_expert_feedback.json
```

#### pilot_authorization_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_pilot_authorization_check.py --authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission --scenario-id CASE-5G-SPEED-DROP-001
```


### blocked_until_ready

#### strict_production_gate

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py --production-profile D:\secure\profiles\operator_noc_profile.json --require-production-profile --check-env --require-endpoint-reachability --sample-dir D:\secure\samples\operator_payloads --require-sample-dir --receipt-sample-path D:\secure\samples\noc_receipts.json --require-receipt-sample --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --require-expert-feedback
```

#### controlled_pilot_acceptance

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --mapping-profile mock_vendor_envelope --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --check-env --run-demo --allow-external-submission --scenario-id CASE-5G-SPEED-DROP-001
```

#### external_submission_demo

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --mapping-profile mock_vendor_envelope --check-env --run-demo --allow-external-submission --scenario-id CASE-5G-SPEED-DROP-001
```


## 安全 边界

- read_only_preflight：`True`
- external_submission_performed：`False`
- external_submission_requires_ready_for_controlled_pilot_execution：`True`
- external_submission_requires_operator_authorization: `True`
- external_submission_requires_controlled_pilot_acceptance：`True`
- high_risk_actions_remain_manual_or_dry_run：`True`
- rehearsal_bundle_is_not_production_evidence：`True`
