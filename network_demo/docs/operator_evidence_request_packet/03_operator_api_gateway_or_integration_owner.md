# 运营商 证据 请求: 运营商 API 网关或集成负责人

- packet_status：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- top_priority: `3`
- 类别：`['endpoint_reachability']`

## 请求的交付成果

- 数据、切换和接收系统的可到达的非变异健康端点

## 必需 文件 Or 证据

- `D:\secure\profiles\operator_noc_profile.json`

## 未闭环事项

- `reachability_profile_missing`

## 校验 Commands

```powershell
run_integration_reachability_check.py --profile <operator-profile>
```

## 安全 边界

- 请勿包含原始凭据、令牌、订户标识符、员工联系人、公共 URL、IP 地址、确切坐标或客户标识符。
- 外部提交保持blocked，直到严格的生产准备、受控焦点验收和试点授权全部通过。
- 除非单独批准，否则高风险操作必须保持仅手动或仅自动试运行。
