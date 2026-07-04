# 运营商 证据 请求: 运营商试点 owner 与安全审查人

- packet_status：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- top_priority: `1`
- 类别：`['manifest']`

## 请求的交付成果

- operator_onboarding_manifest.json 包含所有者、编辑策略、保留和运行状况检查策略

## 必需 文件 Or 证据

- `D:\secure\operator_onboarding_bundle\operator_onboarding_manifest.json`

## 未闭环事项

- `manifest_missing`

## 校验 Commands

```powershell
run_operator_evidence_intake_audit.py --check-env --fail-on-gaps
```

## 安全 边界

- 请勿包含原始凭据、令牌、订户标识符、员工联系人、公共 URL、IP 地址、确切坐标或客户标识符。
- 外部提交保持blocked，直到严格的生产准备、受控焦点验收和试点授权全部通过。
- 除非单独批准，否则高风险操作必须保持仅手动或仅自动试运行。
