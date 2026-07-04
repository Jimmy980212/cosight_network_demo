# 运营商 证据 请求: 运营商 OSS/NMS 集成负责人

- packet_status：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- top_priority: `2`
- 类别：`['profile']`

## 请求的交付成果

- operator_noc_profile.json 或 operator_noc_profile.env.json 具有生产风格端点和环境引用的秘密

## 必需 文件 Or 证据

- `D:\secure\profiles\operator_noc_profile.json`

## 未闭环事项

- `profile_missing`

## 校验 Commands

```powershell
run_integration_profile_check.py --production --check-env --fail-on-warnings
```

## 安全 边界

- 请勿包含原始凭据、令牌、订户标识符、员工联系人、公共 URL、IP 地址、确切坐标或客户标识符。
- 外部提交保持blocked，直到严格的生产准备、受控焦点验收和试点授权全部通过。
- 除非单独批准，否则高风险操作必须保持仅手动或仅自动试运行。
