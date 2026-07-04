# 运营商证据请求包

- 状态：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- action_count：`9`
- owner_count: `9`
- dataset_request_count：`8`
- next_best_action：包含所有者、安全审查、编辑、保留和运行状况检查策略的完整 operator_onboarding_manifest.json。

## Go/No-Go 边界

该包是运营商证据请求材料，本身不构成生产证据。
在严格生产门禁和受控试点验收基于真实运营商证据通过前，外部提交保持阻塞。

## 负责人 Requests

| Priority | 负责人 | Categories | Deliverables | 未闭环事项 | 负责人 文件 |
| --- | --- | --- | --- | --- | --- |
| `1` |操作员飞行员所有者和安全审查员| `['manifest']` | `['operator_onboarding_manifest.json with owners, redaction policy, retention, and health-check policy']` | `['manifest_missing']` | `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\01_operator_pilot_owner_and_security_reviewer.md` |
| `2`|运营商 OSS/NMS 集成所有者 | `['profile']` | `['operator_noc_profile.json or operator_noc_profile.env.json with production-style endpoints and env-referenced secrets']` | `['profile_missing']`| `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\02_operator_oss_nms_integration_owner.md`|
| `3`|运营商 API 网关或集成所有者 | `['endpoint_reachability']` | `['reachable non-mutating health endpoints for data, handoff, and receipt systems']`| `['reachability_profile_missing']`| `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\03_operator_api_gateway_or_integration_owner.md`|
| `4`|源系统数据所有者| `['sample_payloads']`| `['sanitized OSS/NMS/CMDB/ticket JSON payloads for every required dataset']`| `['contract_missing_file', 'sample_dir_missing']`| `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\04_source_system_data_owner.md`|
| `5` |安全审查员或数据脱敏所有者| `['sample_redaction']` | `['security-reviewed sample directory with no raw secrets, URLs, IPs, subscriber IDs, or location-like values']`| `['sample_dir_missing']`| `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\05_security_reviewer_or_data_desensitization_owner.md` |
| `6` | NOC票据/审批/验证系统所有者| `['noc_receipts']`| `['external NOC approval, execution, verification, and closeout receipt samples']`| `['receipt_sample_missing']`| `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\06_noc_ticket_approval_verification_system_owner.md` |
| `7` | NOC RCA 首席或试点专家评审员 | `['noc_expert_feedback']`| `['operator-approved NOC expert feedback covering RCA, Top3, action governance, closure decision, and false-dispatch risk']` | `['expert_feedback_missing', 'expert_feedback_not_production_evidence', 'expert_feedback_feedback_file_present']` | `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\07_noc_rca_lead_or_pilot_expert_reviewer.md`|
| `8` | NOC 变更经理或试点审批者 | `['pilot_authorization']` | `['approved pilot_authorization.json with active window, scope, rollback owner, and emergency contact']` | `['pilot_authorization_file_missing', 'pilot_approval_id', 'pilot_window_start', 'pilot_window_end', 'pilot_approver']` | `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\08_noc_change_manager_or_pilot_approver.md`|
| `9` |联合运营商和 Co-Sight 飞行员所有者 | `['production_readiness_gate']` | `['strict production readiness run with real profile, samples, receipts, and endpoint checks']` | `['real_operator_profile', 'operator_sample_mapping', 'noc_receipt_contract_check', 'noc_expert_feedback_production']`| `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_request_packet\09_joint_operator_and_co_sight_pilot_owner.md`|

## Requested 产物

| Priority | Category | 负责人 | Deliverable | 必需 文件 | 校验 |
| --- | --- | --- | --- | --- | --- |
| `1` | `manifest` |操作员飞行员所有者和安全审查员| operator_onboarding_manifest.json 与所有者、编辑策略、保留和运行状况检查策略 | `['D:\\secure\\operator_onboarding_bundle\\operator_onboarding_manifest.json']` | `['run_operator_evidence_intake_audit.py --check-env --fail-on-gaps']` |
| `2`| `profile` |运营商 OSS/NMS 集成所有者 |具有生产风格端点和环境引用秘密的 operator_noc_profile.json 或 operator_noc_profile.env.json | `['D:\\secure\\profiles\\operator_noc_profile.json']`| `['run_integration_profile_check.py --production --check-env --fail-on-warnings']`|
| `3`| `endpoint_reachability` |运营商 API 网关或集成所有者 |数据、切换和接收系统的可到达的非变异健康端点`['D:\\secure\\profiles\\operator_noc_profile.json']`| `['run_integration_reachability_check.py --profile <operator-profile>']`|
| `4`| `sample_payloads`|源系统数据所有者|为每个所需数据集清理 OSS/NMS/CMDB/ticket JSON 有效负载 | `['kpi_samples.json', 'alarm_events.json', 'topology.json', 'config_snapshots.json', 'tickets.json', 'fault_cases.json', 'business_impact.json', 'action_policy.json']` | `['create_operator_mapping_profile_template.py --sample-dir D:\\secure\\samples\\operator_payloads --base-profile operator_variant_aliases --draft-profile-name operator_mapping_profile_draft --output-profile D:\\secure\\operator_onboarding_bundle\\operator_mapping_profile.draft.json', 'run_operator_data_contract_check.py --sample-dir D:\\secure\\samples\\operator_payloads --mapping-profile operator_mapping_profile_draft --mapping-path D:\\secure\\operator_onboarding_bundle\\operator_mapping_profile.draft.json --require-redaction']` |
| `5` | `sample_redaction` |安全审查员或数据脱敏所有者|经过安全审查的示例目录，没有原始机密、URL、IP、订户 ID 或类似位置的值 | `['D:\\secure\\samples\\operator_payloads\\kpi_samples.json', 'D:\\secure\\samples\\operator_payloads\\alarm_events.json', 'D:\\secure\\samples\\operator_payloads\\topology.json', 'D:\\secure\\samples\\operator_payloads\\config_snapshots.json', 'D:\\secure\\samples\\operator_payloads\\tickets.json', 'D:\\secure\\samples\\operator_payloads\\fault_cases.json', 'D:\\secure\\samples\\operator_payloads\\business_impact.json', 'D:\\secure\\samples\\operator_payloads\\action_policy.json']` | `['run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env']` |
| `6` | `noc_receipts`| NOC票据/审批/验证系统所有者 |外部 NOC 批准、执行、验证和收尾收据样本 | `['D:\\secure\\samples\\noc_receipts.json']` | `['run_noc_receipt_contract_check.py --sample-path <noc-receipts> --require-redaction --require-closeout-ready']` |
| `7`| `noc_expert_feedback`| NOC RCA 首席或试点专家评审员 |运营商批准的 NOC 专家反馈，涵盖 RCA、Top3、行动治理、关闭决策和 false 调度风险 | `['D:\\secure\\samples\\noc_expert_feedback.json']`| `['run_noc_expert_feedback_audit.py --feedback-path <noc-expert-feedback> --require-production-feedback']`|
| `8`| `pilot_authorization`| NOC 变更经理或试点审批者 |已批准 pilot_authorization.json，其中包含活动窗口、范围、回滚所有者和紧急联系人 | `['D:\\secure\\operator_onboarding_bundle\\pilot_authorization.json']` | `['run_pilot_authorization_check.py --authorization-path <pilot-authorization> --allow-external-submission']` |
| `9` | `production_readiness_gate` |联合运营商和 Co-Sight 飞行员所有者 |通过真实的配置文件、样品、收据和端点检查进行严格的生产准备| `['D:\\secure\\profiles\\operator_noc_profile.json', 'D:\\secure\\samples\\operator_payloads', 'D:\\secure\\samples\\noc_receipts.json', 'D:\\secure\\samples\\noc_expert_feedback.json', 'D:\\secure\\operator_onboarding_bundle\\pilot_authorization.json']` | `['run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback']` |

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

