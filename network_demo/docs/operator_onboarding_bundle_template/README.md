# 运营商接入包

该专用捆绑包是操作员 NOC/分级系统和 NetSight-CoPilot 之间的切换点。

期望 layout:

```text
operator_onboarding_manifest.json
operator_noc_profile.env.json
pilot_authorization.json
samples/
receipts/
expert_feedback/
```

必需 sample files:

必需文件：kpi_samples.json、alarm_events.json、topology.json、config_snapshots.json、tickets.json、fault_cases.json、business_impact.json、action_policy.json

必需 receipt sample files:

noc_receipts.json

必需 NOC expert feedback files:

noc_expert_feedback.json

必需 pilot authorization files:

pilot_authorization.json

预试点验证命令：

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

只有在这些门通过批准的试点窗口后，才应使用 `--run-demo --allow-external-submission` 运行受控冲突。

生产适用性仍然需要真正可到达的端点和经过消毒的样本；在填充之前，此模板不是生产-就绪。
