# 运营商交付状态

- 状态：`waiting_for_operator_evidence`
- current_phase：`waiting_for_operator_evidence`
- production_applicable：`False`
- external_submission_allowed：`False`
- next_best_action：完整的 operator_onboarding_manifest.json，包含所有者、安全审查、编辑、保留和运行状况检查策略。

## Go/No-Go

- rehearsal_ready：`True`
- operator_evidence_ready：`False`
- production_gate_ready：`False`
- controlled_pilot_ready: `False`
- controlled_pilot_preflight_ready：`False`
- archive_ready：`True`
- production_applicable：`False`
- external_submission_allowed：`False`
- failed_gate_items：`['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`
- baseline_failed_gate_items：`[]`
- current_phase：`waiting_for_operator_evidence`

## 当前 阻塞项

- 计数：`32`
-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
- `noc_expert_feedback_production`
- `manifest_not_ready`
- `sample_redaction_not_ready`
-`profile_missing`
- `sample_dir_missing`
- `receipt_sample_missing`
- `expert_feedback_missing`
- `reachability_profile_missing`
- `production_readiness_gate_not_applicable`
- `pilot_authorization_missing`
- `operator_manifest`
- `endpoint_reachability`
- `operator_payload_samples`
- `sample_redaction`
- `external_noc_receipts`
- `operator_approved_noc_expert_feedback`
- `pilot_authorization`
- `strict_production_gate`
- `production_evidence_pack`
- `operator_sample_redaction`
- `operator_sample_quality_matrix`
- `operator_data_contract_check_not_ready`
- `noc_receipt_contract_check_not_ready`
- `manifest`
- `profile`
- `sample_payloads`
- `noc_receipts`
- `noc_expert_feedback`
- `production_readiness_gate`

## 负责人 Progress

| Priority | 负责人 | Categories | State | 未闭环事项 | 校验 |
| --- | --- | --- | --- | --- | --- |
| `1` |操作员飞行员所有者和安全审查员| `['manifest']` | `blocked` | `['manifest_missing']` | `['run_operator_evidence_intake_audit.py --check-env --fail-on-gaps']` |
| `2`|运营商 OSS/NMS 集成所有者 | `['profile']` | `blocked` | `['profile_missing']`| `['run_integration_profile_check.py --production --check-env --fail-on-warnings']`|
| `3`|运营商 API 网关或集成所有者 | `['endpoint_reachability']` | `blocked`| `['reachability_profile_missing']`| `['run_integration_reachability_check.py --profile <operator-profile>']`|
| `4`|源系统数据所有者| `['sample_payloads']`| `blocked`| `['contract_missing_file', 'sample_dir_missing']`| `['create_operator_mapping_profile_template.py --sample-dir D:\\secure\\samples\\operator_payloads --base-profile operator_variant_aliases --draft-profile-name operator_mapping_profile_draft --output-profile D:\\secure\\operator_onboarding_bundle\\operator_mapping_profile.draft.json', 'run_operator_data_contract_check.py --sample-dir D:\\secure\\samples\\operator_payloads --mapping-profile operator_mapping_profile_draft --mapping-path D:\\secure\\operator_onboarding_bundle\\operator_mapping_profile.draft.json --require-redaction']`|
| `5` |安全审查员或数据脱敏所有者| `['sample_redaction']` | `blocked`| `['sample_dir_missing']`| `['run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env']` |
| `6` | NOC票据/审批/验证系统所有者| `['noc_receipts']`| `blocked`| `['receipt_sample_missing']`| `['run_noc_receipt_contract_check.py --sample-path <noc-receipts> --require-redaction --require-closeout-ready']` |
| `7` | NOC RCA 首席或试点专家评审员 | `['noc_expert_feedback']`| `blocked` | `['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']` | `['run_noc_expert_feedback_audit.py --feedback-path <noc-expert-feedback> --require-production-feedback']`|
| `8`| NOC 变更经理或试点审批者 | `['pilot_authorization']` | `blocked` | `['pilot_authorization_file_missing', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver']`| `['run_pilot_authorization_check.py --authorization-path <pilot-authorization> --allow-external-submission']` |
| `9` |联合运营商和 Co-Sight 飞行员所有者 | `['production_readiness_gate']` | `blocked` | `['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']` | `['run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback']`|

## 必需 数据集 Samples

| 文件 | 状态 | 已找到 | 未闭环事项 |
| --- | --- | --- | --- |
| `kpi_samples.json` | `failed` | `None` | `['sample_file_missing']` |
| `alarm_events.json` | `failed`| `None` | `['sample_file_missing']` |
| `topology.json` | `failed` | `None`| `['sample_file_missing']`|
| `config_snapshots.json`| `failed`| `None` | `['sample_file_missing']`|
| `tickets.json`| `failed`| `None`| `['sample_file_missing']`|
| `fault_cases.json`| `failed`| `None`| `['sample_file_missing']` |
| `business_impact.json` | `failed`| `None`| `['sample_file_missing']` |
| `action_policy.json` | `failed` | `None`| `['sample_file_missing']`|

## 运营商样例质量矩阵

- 状态：`waiting_for_operator_samples`
- production_sample_ready：`False`
- go_no_go：`{'sample_coverage_ready': False, 'field_mapping_ready': False, 'contract_ready': True, 'redaction_ready': True, 'quality_ready': False, 'production_sample_ready': False}`
- 摘要：`{'dataset_count': 8, 'present_count': 0, 'missing_count': 8, 'ready_count': 0, 'blocked_count': 8, 'failure_categories': {'missing_file': 8}, 'warning_categories': {}, 'profile_warnings': 0, 'contract_warnings': 0, 'redaction_findings': 0}`
- next_best_action：在试点开始/停止之前收集所有必需的经过消毒的操作员样本文件。

## Can 运行 Now

### competition_demo_rehearsal

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

### benchmark_scorecard

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
```

### production_readiness_gate_baseline

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
```

### operator_evidence_intake_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py
```

### operator_evidence_request_packet

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_evidence_request_packet.py
```

### controlled_pilot_preflight

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_preflight.py
```

### platform_actor_smoke

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_actor_smoke.py
```


## Blocked Until 运营商 证据

### strict_production_gate

- 需要：`['real_operator_profile', 'operator_payload_samples', 'operator_mapping_profile_draft', 'external_noc_receipt_samples', 'operator_approved_noc_expert_feedback']`

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py --production-profile D:\secure\profiles\operator_noc_profile.json --require-production-profile --check-env --require-endpoint-reachability --sample-dir D:\secure\samples\operator_payloads --require-sample-dir --sample-profile operator_mapping_profile_draft --sample-mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --receipt-sample-path D:\secure\samples\noc_receipts.json --require-receipt-sample --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --require-expert-feedback
```

### noc_expert_feedback_audit

- 需要：`['operator_approved_noc_expert_feedback']`

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_expert_feedback_audit.py --feedback-path D:\secure\samples\noc_expert_feedback.json --require-production-feedback
```

### controlled_pilot_acceptance

- 需要：`['strict_production_gate', 'pilot_authorization', 'external_submission_scope']`

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --check-env
```

### external_submission_demo

- 需要：`['production_applicability_blockers_cleared', 'controlled_pilot_ready_true', 'operator_approved_authorization']`

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

## 证据 边界

- local_rehearsal_is_not_production_evidence：`True`
- external_submission_requires_production_gate：`True`
- external_submission_requires_controlled_pilot_acceptance：`True`
- external_submission_requires_operator_authorization: `True`
- high_risk_actions_remain_manual_or_dry_run：`True`

## 产物 Inventory

| 产物 | 存在 | 状态 | 适用生产 | 用途 |
| --- | --- | --- | --- | --- |
| `production_readiness_gate` | `True` | `warning` | `False` |聚合生产准备门。 |
| `controlled_pilot_preflight` | `True`| `waiting_for_operator_evidence` | `False` |只读受控选项预检。 |
| `controlled_pilot_acceptance` | `True` | `waiting_for_operator_evidence`| `False`| 受控飞行员走/不走。 |
| `operator_evidence_intake_audit`| `True`| `needs_operator_evidence` | `False`| 运营商证据差距审计。 |
| `operator_evidence_request_packet`| `True`| `ready_for_operator_evidence_request`| `False`| 负责人-路由证据请求数据包。 |
| `operator_sample_quality_matrix`| `True`| `waiting_for_operator_samples`| `None` | 数据集级操作员样本质量通过/不通过矩阵。 |
| `operator_onboarding_bundle_check` | `True`| `failed`| `False` |私人运营商捆绑验证器。 |
| `noc_pilot_evidence_pack` | `True` | `ready_for_operator_handoff`| `False`| 证据包。 |
| `noc_pilot_evidence_archive`| `True` | `ready_for_operator_handoff_archive` | `False`| NOC 飞行员档案。 |
| `judge_walkthrough`| `True` | `ok` | `None`|法官和操作员演练。 |
| `competition_storyboard`| `True`| `ok` | `None` | 5-7 分钟的 NOC 演示故事板。 |
| `judging_rubric_mapping` | `True` | `ok` | `None` | 竞赛标题到证据映射。 |
| `safety_and_governance`| `True`| `ok`| `None`| NOC飞行员安全和治理边界。 |
| `demo_script_3min`| `True`| `ok`| `None` |简短的竞赛演示脚本。 |
| `presentation_artifacts_smoke`| `True`| `ok`| `False` |证据图、标题和生产边界的演示材料烟雾。 |
| `platform_actor_smoke` | `True` | `ok`| `None` | Co-Sight actor 路由和模拟 real_api 运行时烟雾。 |
