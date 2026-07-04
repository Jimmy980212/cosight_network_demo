# 运营商 证据 请求: joint operator 和 Co-Sight pilot owner

- packet_status：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- top_priority: `9`
- 类别：`['production_readiness_gate']`

## 请求的交付成果

- 通过真实的配置文件、样品、收据和端点检查进行严格的生产准备运行

## 必需 文件 Or 证据

-`D:\secure\profiles\operator_noc_profile.json`
-`D:\secure\samples\operator_payloads`
-`D:\secure\samples\noc_receipts.json`
-`D:\secure\samples\noc_expert_feedback.json`
- `D:\secure\operator_onboarding_bundle\pilot_authorization.json`

## 未闭环事项

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

## 校验 Commands

```powershell
run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback
```

## 安全 边界

- 请勿包含原始凭据、令牌、订户标识符、员工联系人、公共 URL、IP 地址、确切坐标或客户标识符。
- 外部提交保持blocked，直到严格的生产准备、受控焦点验收和试点授权全部通过。
- 除非单独批准，否则高风险操作必须保持仅手动或仅自动试运行。
