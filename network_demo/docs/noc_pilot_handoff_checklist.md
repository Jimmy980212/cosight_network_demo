# NOC 试点交接清单

- 状态：`ready_for_operator_handoff`
- rehearsal_ready：`True`
- production_applicable：`False`
- next_best_action：使用真正可到达的端点填充私有捆绑包并清理运营商样例。

## 未闭环事项

- `real_operator_profile` (warning)：通过 --production-profile 配置 验证真实的运营商集成配置文件。
- `operator_sample_mapping` (warning)：使用经过净化的 OSS/NMS/CMDB/票据有效负载样本传递 --sample-dir，以证明 real_api 字段映射可以摄取运营商数据。
- `noc_receipt_contract_check` (warning)：使用经过消毒的外部 NOC 收据传递 --receipt-sample-path，以证明票证清仓是由操作员批准、执行和验证证据驱动的。
- `noc_expert_feedback_production` (warning)：通过运营商批准的 NOC 专家反馈和 --require-expert-feedback 通过 --expert-feedback-path，以证明 RCA、Top3 排名、行动治理、收尾决策和 false 调度风险已根据实际或试点事件进行了审查。

## 必需 运营商 输入

- `production_integration_profile`：私有操作员配置文件，没有占位符或本地 URL，没有内联机密、allow_synthetic_fallback=false 和敏感值的 env 引用。
- `reachable_health_endpoints`：数据、切换和接收系统的非变异健康检查。
- `sanitized_sample_payloads`：samples/ 中每个所需数据集的一个经过编辑的 JSON 样本，以及从这些样本生成的经过审查的 operator_mapping_profile.draft.json。
- `operator_onboarding_manifest`：数据所有者、安全审查者、编辑声明、保留和运行状况检查策略。
- `external_receipt_contract`：通过 NOC 收据合同和结清 就绪 门的票据、批准、执行和验证收据样本。
- `operator_approved_noc_expert_feedback`：NOC 专家评审确认了 RCA、Top3 排名、行动治理、关闭决策和 false 试点事件的调度风险。
- `pilot_authorization`：运营商批准的试点授权记录，包含审批 ID、审批人、有效 ISO-8601 试点窗口和外部提交范围。

## 必需 Sample 文件

运营商 evidence intake audit: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_evidence_intake_audit.md`
数据 contract: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_data_contract.md`
回执 contract: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_receipt_contract.md`
回执 readiness edge smoke: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\production_readiness_receipt_edge_case_smoke.md`

- `kpi_samples.json`：OSS/NMS性能KPI平台
- `alarm_events.json`：报警或事件管理平台
- `topology.json`：CMDB、拓扑清单或网络清单
- `config_snapshots.json`：配置、更改或参数管理平台
- `tickets.json`：票务、投诉或客户服务平台
- `fault_cases.json`：故障知识库或历史事件存储库
- `business_impact.json`：CRM、SLA、VIP 客户或业务影响平台
- `action_policy.json`：变更策略、风险策略或自动化治理源

## 校验 Commands

### create_bundle_template

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_onboarding_bundle_template.py --output-dir D:\secure\operator_onboarding_bundle
```

### create_noc_pilot_rehearsal_bundle

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_noc_pilot_rehearsal_bundle.py --output-dir D:\secure\operator_onboarding_bundle --force
```

### validate_bundle

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\secure\operator_onboarding_bundle --check-env
```

### operator_evidence_intake_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --check-env
```

### operator_evidence_intake_audit_strict

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --check-env --fail-on-gaps
```

### noc_expert_feedback_audit

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_expert_feedback_audit.py --feedback-path D:\secure\samples\noc_expert_feedback.json --require-production-feedback
```

### operator_data_contract

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_data_contract.py
```

### operator_mapping_profile_template

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_mapping_profile_template.py --sample-dir D:\secure\samples\operator_payloads --base-profile operator_variant_aliases --draft-profile-name operator_mapping_profile_draft --output-profile D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json
```

### operator_data_contract_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check.py --sample-dir D:\secure\samples\operator_payloads --mapping-profile operator_mapping_profile_draft --mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --require-redaction
```

### noc_receipt_contract

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_noc_receipt_contract.py
```

### noc_receipt_contract_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction --require-closeout-ready
```

### production_readiness_receipt_edge_case_smoke

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_receipt_edge_case_smoke.py
```

### production_readiness_gate

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py --production-profile D:\secure\profiles\operator_noc_profile.json --require-production-profile --check-env --require-endpoint-reachability --sample-dir D:\secure\samples\operator_payloads --require-sample-dir --sample-profile operator_mapping_profile_draft --sample-mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --receipt-sample-path D:\secure\samples\noc_receipts.json --require-receipt-sample --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --require-expert-feedback
```

### pilot_authorization_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_pilot_authorization_check.py --authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

### noc_pilot_evidence_pack

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

### controlled_pilot_acceptance

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

### production_like_demo

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --data-mode real_api --handoff-mode real_api --receipt-mode real_api --integration-profile D:\secure\profiles\operator_noc_profile.json
```

## 验收 Criteria

-`production_readiness_gate.status=ok`
-`production_readiness_gate.production_applicability_blockers_cleared=true`
-`operator_evidence_intake_audit.ready=true`
-`operator_evidence_intake_audit_strict exits 0 before pilot execution`
- `operator_evidence_intake_audit lists missing/invalid profile, samples, receipts, expert feedback, and authorization before pilot`
- `noc_expert_feedback_audit.production_feedback_evidence=true`
- `real_operator_profile.ok=true`
-`endpoint_reachability.ok=true`
- `operator_mapping_profile_template.status in {ready_for_contract_check, needs_mapping_review}`
- `operator_sample_mapping.ok=true`
- `operator_sample_redaction.ok=true`
- `noc_receipt_contract_check.status=ok`
- `noc_receipt_contract_check.closeout_ready=true`
- `production_readiness_receipt_edge_case_smoke.status=ok`
- `bad receipt, redaction leak, and grey-state receipt samples block production readiness`
- `source_fallback_used=false in production-like demo`
- `pilot_authorization_check.status=ok`
- `production-like demo requires --allow-external-submission plus pilot_authorization.json or equivalent pilot approval metadata`
- `controlled_pilot_acceptance.status=controlled_pilot_ready before claiming an operator-facing pilot`
- `controlled_pilot_acceptance blocks rehearsal-only bundles and authorization-only inputs`
- `ready_for_ticket_closure only after external receipts and verification evidence`
