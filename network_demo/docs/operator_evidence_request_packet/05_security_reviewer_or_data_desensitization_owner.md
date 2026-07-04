# 运营商 证据 请求: 安全审查或数据脱敏负责人

- packet_status：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- top_priority: `5`
- 类别：`['sample_redaction']`

## 请求的交付成果

- 经过安全审查的示例目录，没有原始秘密、URL、IP、订户 ID 或类似位置的值

## 必需 文件 Or 证据

-`D:\secure\samples\operator_payloads\kpi_samples.json`
-`D:\secure\samples\operator_payloads\alarm_events.json`
-`D:\secure\samples\operator_payloads\topology.json`
-`D:\secure\samples\operator_payloads\config_snapshots.json`
- `D:\secure\samples\operator_payloads\tickets.json`
- `D:\secure\samples\operator_payloads\fault_cases.json`
- `D:\secure\samples\operator_payloads\business_impact.json`
-`D:\secure\samples\operator_payloads\action_policy.json`

## 未闭环事项

- `sample_dir_missing`

## 校验 Commands

```powershell
run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env
```

## 安全 边界

- 请勿包含原始凭据、令牌、订户标识符、员工联系人、公共 URL、IP 地址、确切坐标或客户标识符。
- 外部提交保持blocked，直到严格的生产准备、受控焦点验收和试点授权全部通过。
- 除非单独批准，否则高风险操作必须保持仅手动或仅自动试运行。
