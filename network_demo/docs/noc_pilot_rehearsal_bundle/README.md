# NOC 试点演练包

该捆绑包打包了经过净化的有效负载、外部回执样本、环境驱动的配置文件、
以及仅供排练的飞行员授权文件，以便可以对 NOC 入职路径进行端到端排练。

它不是生产证据。生产适用性仍需要真实运营商 profile 配置，
可达的运营商端点、已脱敏的运营商自有样例，以及外部 NOC 回执。

## Contents

-`operator_onboarding_manifest.json`
-`operator_noc_profile.env.json`
-`pilot_authorization.json`
-`receipts/noc_receipts.json`
- `samples/kpi_samples.json`
- `samples/alarm_events.json`
- `samples/topology.json`
-`samples/config_snapshots.json`
- `samples/tickets.json`
- `samples/fault_cases.json`
- `samples/business_impact.json`
- `samples/action_policy.json`

## Rehearsal 校验

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_pilot_authorization_check.py --authorization-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_pilot_rehearsal_bundle\pilot_authorization.json --allow-external-submission
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check.py --sample-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_pilot_rehearsal_bundle\samples --mapping-profile mock_vendor_envelope --require-redaction
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_pilot_rehearsal_bundle\receipts\noc_receipts.json --require-redaction --require-closeout-ready
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_pilot_rehearsal_bundle --skip-endpoint-reachability --skip-sample-smoke-artifacts
```

最后一个命令预计将保持非生产状态，因为该捆绑包使用排练/示例配置文件材料。
