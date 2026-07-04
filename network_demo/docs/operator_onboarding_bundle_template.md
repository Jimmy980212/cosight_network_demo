# 运营商接入包模板

- 状态：`ok`
- output_dir：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template`
- required_sample_count：`8`
- required_receipt_sample_count：`1`
- required_expert_feedback_count: `1`
- required_pilot_authorization_count：`1`
- files_written：`7`
- files_skipped：`0`

## 必需 Samples

-`kpi_samples.json`
-`alarm_events.json`
-`topology.json`
-`config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
-`action_policy.json`

## 必需 回执 Samples

- `noc_receipts.json`

## 必需 NOC 专家 反馈

- `noc_expert_feedback.json`

## 必需 试点 Authorization 文件

- `pilot_authorization.json`

## Pre-试点 Commands

### bundle_check

验证清单、资料、样品、编辑、收据和严格的生产关卡。

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --check-env
```

### operator_evidence_intake_audit_strict

试点执行前，只要缺少生产所需的运营商证据，就应快速失败。

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json --sample-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\samples --receipt-sample-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\receipts\noc_receipts.json --expert-feedback-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\expert_feedback\noc_expert_feedback.json --pilot-authorization-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\pilot_authorization.json --check-env --fail-on-gaps
```

### controlled_pilot_acceptance

运行 NOC go/no-go 门，无需外部提交；在启用 --run-demo 之前使用它。

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json --sample-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\samples --receipt-sample-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\receipts\noc_receipts.json --expert-feedback-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\expert_feedback\noc_expert_feedback.json --pilot-authorization-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\pilot_authorization.json --check-env
```

