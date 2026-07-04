# 运营商接入包 检查

- 状态：`failed`
- production_applicable：`False`
- bundle_dir：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template`
- profile_path：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json`
- sample_dir: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\samples`
- manifest_path：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_onboarding_manifest.json`
- blocking_items：`['profile_not_production_ready', 'samples_not_production_ready', 'receipt_sample_missing', 'production_readiness_gate_not_applicable']`

## 摘要

- manifest_ready：`True`
- sample_redaction_ready：`True`
- profile_ready：`False`
- sample_ready: `False`
- receipt_ready：`False`
- reachability_ok：`False`
- gate_status：`failed`

## 阻止项目

-`profile_not_production_ready`
-`samples_not_production_ready`
-`receipt_sample_missing`
-`production_readiness_gate_not_applicable`

## Sample 映射 未闭环事项

丢失样本文件：
-`kpi_samples.json`
-`alarm_events.json`
-`topology.json`
-`config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
-`action_policy.json`
失败数据集：
- `kpi_samples`
- `alarm_events`
- `topology`
- `config_snapshots`
- `tickets`
- `fault_cases`
- `business_impact`
- `action_policy`
预检查 errors：
- `Missing external sample payloads: ['kpi_samples.json', 'alarm_events.json', 'topology.json', 'config_snapshots.json', 'tickets.json', 'fault_cases.json', 'business_impact.json', 'action_policy.json'].`

## 回执 合同 未闭环事项

顶级errors：
-`receipt_sample_missing`

## 就绪度 门禁 未闭环事项

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`

## 生产 演示 Command

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --data-mode real_api --handoff-mode real_api --receipt-mode real_api --integration-profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json
```
