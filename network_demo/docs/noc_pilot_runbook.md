# NOC 受控 试点 运行手册

- 状态：`ready_for_operator_handoff`
- production_applicable：`False`
- controlled_pilot_status：`waiting_for_operator_evidence`
- next_best_action：使用生产配置文件、编辑样本、外部回执和批准的试点授权填充私人运营商捆绑包。

## 硬停止条件

| Condition | 来源 | 当前 价值 | 动作 |
| --- | --- | --- | --- |
| `production_applicable_false` | production_readiness_gate | `False` |停止试点执行，直到严格的生产准备通过真正的运营商证据。 |
| `operator_evidence_intake_not_ready` | controlled_pilot_acceptance.operator_evidence_audit | `False` |将证据差距报告返回给列出的 NOC/操作员所有者。 |
| `pilot_authorization_not_ready` | controlled_pilot_acceptance.pilot_authorization_check | `False`|不要在批准的试点窗口之外提交外部票证或运行类似生产的演示。 |
| `receipt_closeout_not_ready`| controlled_pilot_acceptance.evidence_pack.receipt_contract_check | `None`|保持工作订单开放，直到外部批准、执行和验证收据通过。 |
| `controlled_demo_not_ready`| controlled_pilot_acceptance| `False`| 仅运行前检查；请勿启用 --run-demo --allow-external-submission。 |
| `source_fallback_used`| production_like_demo | `must_be_false` |如果任何类似生产的运行回落到合成或本地演示数据，请停止。 |
| `emergency_stop_triggered`| NOC桥| `operator_signal_required` |中止提交、保留证据、通知回滚所有者并保持票证开放。 |

## 当前 Blocking Items

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`
- `operator_sample_redaction`
- `operator_sample_quality_matrix`
- `manifest_not_ready`
-`sample_redaction_not_ready`
- `profile_missing`
- `sample_dir_missing`
- `receipt_sample_missing`
- `expert_feedback_missing`
- `reachability_profile_missing`
- `production_readiness_gate_not_applicable`
- `pilot_authorization_missing`
- `operator_data_contract_check_not_ready`
- `noc_receipt_contract_check_not_ready`

## 运行手册 Phases

### intake

- 目标：收集私人运营商资料、消毒样本、收据、舱单和飞行员授权。
- 所有者：`['operator pilot owner', 'security reviewer', 'Co-Sight integration owner']`
- entry_criteria：
  - 生成交接清单。
  - 运营商捆绑路径已达成一致。
- 行动：
  - 创建或刷新操作员入门包。
  - 填充所有必需的样本和收据文件。
  - 分配配置文件、端点可访问性、样本有效负载、收据样本和授权的所有者。
- exit_criteria：
  - 所有必需的文件都存在于私有包中。
  - 不存在原始秘密或客户标识符。

Commands:

#### create_bundle_template

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\create_operator_onboarding_bundle_template.py --output-dir D:\secure\operator_onboarding_bundle
```

#### bundle_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --check-env
```

### preflight_go_no_go

- 目标: 运行 在不对外提交的前提下运行严格门禁，并产出 go/no-go 决策。
- owners: `['NOC change manager', 'Co-Sight pilot owner']`
- entry_criteria:
  - 私有证据包已填充。
  - 试点 authorization candidate is present.
- actions:
  - 运行 strict 运营商证据 intake audit 与 --fail-on-gaps.
  - 运行 生产就绪门禁需要真实 profile 配置、样例、回执和端点检查。
  - 运行 受控试点 acceptance without --run-demo first.
- exit_criteria:
  - production_readiness_gate.production_applicability_blockers_cleared=true
  - operator_evidence_intake_audit.就绪=true
  - controlled_pilot_acceptance.状态 为 pilot_preflight_ready 或 controlled_pilot_ready

Commands:

#### operator_evidence_intake_audit_strict

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_evidence_intake_audit.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json --sample-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\samples --receipt-sample-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\receipts\noc_receipts.json --expert-feedback-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\expert_feedback\noc_expert_feedback.json --pilot-authorization-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\pilot_authorization.json --check-env --fail-on-gaps
```

#### production_readiness_gate

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py --production-profile D:\secure\profiles\operator_noc_profile.json --require-production-profile --check-env --require-endpoint-reachability --sample-dir D:\secure\samples\operator_payloads --require-sample-dir --sample-profile operator_mapping_profile_draft --sample-mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --receipt-sample-path D:\secure\samples\noc_receipts.json --require-receipt-sample --expert-feedback-path D:\secure\samples\noc_expert_feedback.json --require-expert-feedback
```

#### controlled_pilot_acceptance

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json --sample-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\samples --receipt-sample-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\receipts\noc_receipts.json --expert-feedback-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\expert_feedback\noc_expert_feedback.json --pilot-authorization-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\pilot_authorization.json --check-env
```

### approved_execution_window

- 目标：仅在批准的试点窗口内运行类似生产的诊断和切换。
- 所有者：`['NOC bridge', 'rollback owner', 'Co-Sight operator']`
- entry_criteria：
  ——预检闸门通行证。
  - 授权已激活并指定回滚所有者以及紧急联系人。
- 行动：
  - 运行受控策略接受 --run-demo --allow-external-submission。
  - 监控移交提交、收据轮询和 source_fallback_used。
  - 如果观察到 emergency_stop_triggered 或 source_fallback_used，请立即停止。
- exit_criteria：
  - 外部 NOC 收据确认批准、执行和验证。
  - 没有激活紧急停止条件。

Commands:

#### controlled_pilot_acceptance

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_acceptance.py --bundle-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template --profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json --sample-dir D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\samples --receipt-sample-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\receipts\noc_receipts.json --expert-feedback-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\expert_feedback\noc_expert_feedback.json --pilot-authorization-path D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\operator_onboarding_bundle_template\pilot_authorization.json --check-env
```

#### production_like_demo

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --data-mode real_api --handoff-mode real_api --receipt-mode real_api --integration-profile D:\secure\profiles\operator_noc_profile.json
```

### receipt_closeout

- 目标：仅从外部回执和验证证据中关闭工单。
- 所有者：`['NOC ticket owner', 'verification owner']`
- entry_criteria：
  - 可提供外部收据。
  - 交接提交 ID 映射到 NOC 工作订单。
- 行动：
  - 验证收据合同和编辑。
  - 只有在批准、执行和验证证据后才确认ready_for_ticket_closure。
  - 归档收据证据以及诊断轨迹和报告。
- exit_criteria：
  - noc_receipt_contract_check.closeout_ready=true
  -ready_for_ticket_closure=true

Commands:

#### noc_receipt_contract_check

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction --require-closeout-ready
```

#### production_readiness_receipt_edge_case_smoke

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_receipt_edge_case_smoke.py
```

### rollback_and_emergency_stop

- 目标：将所有影响网络的行为置于人工机器人和回滚治理之下。
- 所有者：`['rollback owner', 'NOC bridge', 'change manager']`
- entry_criteria：
  - 任何硬停止条件被触发，或者验证失败。
- 行动：
  - 如果外部提交尚未开始，则中止外部提交。
  - 如果创建了工作订单，请将其保持打开状态并附加回滚说明。
  - 保留 KPI、警报、拓扑、配置、票据、收据和操作员决策证据。
- exit_criteria：
  - 回滚所有者确认状态。
  - NOC 桥决定是否恢复或结束试点。
### evidence_archive

- 目标：包含用于审计、业务价值审查和下一次迭代的试点证据。
- 所有者：`['Co-Sight pilot owner', 'operator pilot owner']`
- entry_criteria：
  - 焦点执行或 blocked 预检已完成。
- 行动：
  - 归档生产准备门、受控验收、移交发件箱、收据和记分卡。
  - 记录 MTTR、切换成功、结束准备情况、后备计数和未解决的阻止程序。
  - 根据证据差距和事件审查更新下一个试点范围。
- exit_criteria：
  - 证据包已完成。
  - 记录下一个试点决定。

Commands:

#### noc_pilot_evidence_pack

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_pack.py --bundle-dir D:\secure\operator_onboarding_bundle --profile D:\secure\profiles\operator_noc_profile.json --sample-dir D:\secure\samples\operator_payloads --receipt-sample-path D:\secure\samples\noc_receipts.json --check-env --run-demo --pilot-authorization-path D:\secure\operator_onboarding_bundle\pilot_authorization.json --allow-external-submission
```

