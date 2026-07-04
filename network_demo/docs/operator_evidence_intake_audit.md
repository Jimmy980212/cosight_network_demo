# 运营商证据接入审计

- 状态：`needs_operator_evidence`
- 就绪：`False`
- production_applicable：`False`
- next_best_action：完整的 operator_onboarding_manifest.json，包含所有者、安全审查、编辑、保留和运行状况检查策略。

## 负责人 动作 Queue

| Priority | Category | 负责人 | Deliverable | 证据 | 未闭环事项 | 校验 |
| --- | --- | --- | --- | --- | --- | --- |
| `1` | `manifest` |操作员飞行员所有者和安全审查员| operator_onboarding_manifest.json 与所有者、编辑策略、保留和运行状况检查策略 | `D:\secure\operator_onboarding_bundle\operator_onboarding_manifest.json` | `['manifest_missing']` | `run_operator_evidence_intake_audit.py --check-env --fail-on-gaps`|
| `2` | `profile` |运营商 OSS/NMS 集成所有者 |具有生产风格端点和环境引用秘密的 operator_noc_profile.json 或 operator_noc_profile.env.json | `D:\secure\profiles\operator_noc_profile.json`| `['profile_missing']`| `run_integration_profile_check.py --production --check-env --fail-on-warnings` |
| `3`| `endpoint_reachability`|运营商 API 网关或集成所有者 |数据、切换和接收系统的可到达的非变异健康端点`D:\secure\profiles\operator_noc_profile.json`| `['reachability_profile_missing']`| `run_integration_reachability_check.py --profile <operator-profile>`|
| `4`| `sample_payloads`|源系统数据所有者|为每个所需数据集清理 OSS/NMS/CMDB/ticket JSON 有效负载 | `D:\secure\samples\operator_payloads`| `['contract_missing_file', 'sample_dir_missing']` | `run_operator_data_contract_check.py --sample-dir <operator-samples> --require-redaction` |
| `5` | `sample_redaction`|安全审查员或数据脱敏所有者|经过安全审查的示例目录，没有原始机密、URL、IP、订户 ID 或类似位置的值 | `D:\secure\samples\operator_payloads`| `['sample_dir_missing']`| `run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env` |
| `6` | `noc_receipts`| NOC票据/审批/验证系统所有者|外部 NOC 批准、执行、验证和收尾收据样本 | `D:\secure\samples\noc_receipts.json` | `['receipt_sample_missing']` | `run_noc_receipt_contract_check.py --sample-path <noc-receipts> --require-redaction --require-closeout-ready`|
| `7`| `noc_expert_feedback`| NOC RCA 首席或试点专家评审员 |运营商批准的 NOC 专家反馈，涵盖 RCA、Top3、行动治理、关闭决策和 false 调度风险 | `D:\secure\samples\noc_expert_feedback.json` | `['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']` | `run_noc_expert_feedback_audit.py --feedback-path <noc-expert-feedback> --require-production-feedback`|
| `8` | `pilot_authorization` | NOC 变更经理或试点审批者 |已批准 pilot_authorization.json，其中包含活动窗口、范围、回滚所有者和紧急联系人 | `D:\secure\operator_onboarding_bundle\pilot_authorization.json` | `['pilot_authorization_file_missing', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver']`| `run_pilot_authorization_check.py --authorization-path <pilot-authorization> --allow-external-submission` |
| `9` | `production_readiness_gate` |联合运营商和 Co-Sight 飞行员所有者 |通过真实的配置文件、样品、收据和端点检查进行严格的生产准备| `None`| `['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`| `run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback`|

## 证据 Categories

| Category | 就绪 | State | 证据 | 未闭环事项 | 负责人 提示 |
| --- | --- | --- | --- | --- | --- |
| `manifest` | `False` | `missing` | `D:\secure\operator_onboarding_bundle\operator_onboarding_manifest.json` | `['manifest_missing']` |操作员飞行员所有者和安全审查员|
| `profile`| `False` | `missing` | `D:\secure\profiles\operator_noc_profile.json` | `['profile_missing']` |运营商 OSS/NMS 集成所有者 |
| `endpoint_reachability`| `False`| `missing` | `D:\secure\profiles\operator_noc_profile.json`| `['reachability_profile_missing']`|运营商 API 网关或集成所有者 |
| `sample_payloads`| `False`| `missing`| `D:\secure\samples\operator_payloads`| `['contract_missing_file', 'sample_dir_missing']`|源系统数据所有者|
| `sample_redaction` | `False` | `missing`| `D:\secure\samples\operator_payloads`| `['sample_dir_missing']` |安全审查员或数据脱敏所有者|
| `noc_receipts` | `False` | `missing`| `D:\secure\samples\noc_receipts.json`| `['receipt_sample_missing']`| NOC票据/审批/验证系统所有者|
| `noc_expert_feedback` | `False`| `missing`| `D:\secure\samples\noc_expert_feedback.json`| `['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']` | NOC RCA 首席或试点专家评审员 |
| `pilot_authorization`| `False`| `missing` | `D:\secure\operator_onboarding_bundle\pilot_authorization.json` | `['pilot_authorization_file_missing', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver']`| NOC 变更经理或试点审批者 |
| `production_readiness_gate` | `False` | `missing` | `None`| `['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`|联合运营商和 Co-Sight 飞行员所有者 |

## 数据集 Samples

| 文件 | 状态 | 来源提示 | 已找到 | 未闭环事项 |
| --- | --- | --- | --- | --- |
| `kpi_samples.json` | `failed` | OSS/NMS性能KPI平台| `None`| `['sample_file_missing']` |
| `alarm_events.json` | `failed` |报警或事件管理平台| `None` | `['sample_file_missing']`|
| `topology.json`| `failed`| CMDB、拓扑清单或网络清单 | `None`| `['sample_file_missing']` |
| `config_snapshots.json`| `failed`|配置、更改或参数管理平台| `None`| `['sample_file_missing']`|
| `tickets.json`| `failed`|工单、投诉或客服平台| `None`| `['sample_file_missing']`|
| `fault_cases.json` | `failed` |故障知识库或历史事件存储库| `None`| `['sample_file_missing']`|
| `business_impact.json` | `failed` | CRM、SLA、VIP 客户或业务影响平台 | `None`| `['sample_file_missing']`|
| `action_policy.json`| `failed` |变更政策、风险政策或自动化治理源| `None` | `['sample_file_missing']`|

## 运营商 Sample profile 配置 检查

- 状态：`missing`
- production_sample_ready：`False`
- 外形：`None`
- 摘要：`{'failed': 1, 'warnings': 0, 'precheck_errors': 1}`
- quality_summary：`{'page_conflicts': 0, 'duplicate_records': 0, 'out_of_order_timestamps': 0, 'invalid_timestamps': 0, 'non_object_records': 0, 'mapping_profile_unmatched': []}`
- quality_open_items: `[]`

## 运营商数据合同 检查

- 状态：`missing`
- 就绪：`False`
- 摘要：`{}`
- failure_categories：`{'missing_file': 8}`
- warning_categories: `{}`
- missing_files：`['kpi_samples.json', 'alarm_events.json', 'topology.json', 'config_snapshots.json', 'tickets.json', 'fault_cases.json', 'business_impact.json', 'action_policy.json']`
- failed_datasets：`[]`
- next_best_action：为所有必需的数据集添加经过清理的操作员示例有效负载。

## 校验 Commands

### operator_evidence_intake_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --check-env
```

### operator_onboarding_bundle_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env
```

### noc_expert_feedback_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_expert_feedback_audit.py --feedback-path D:\secure\samples\noc_expert_feedback.json --require-production-feedback
```

### controlled_pilot_acceptance

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --check-env --run-demo --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

