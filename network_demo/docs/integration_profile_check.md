# 集成 profile 配置 检查

- 状态：`ok`
- production_ready：`False`
- profile_path：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\adapters\noc_integration_profile.template.json`
- profile_name：`production_noc_profile`
- errors: `0`
- warnings：`0`

## 章节

- data_sources：模式=`real_api`，ok=`True`
- 切换：模式=`real_api`，ok=`True`
- 收据：模式=`real_api`，ok=`True`
- operational_controls：模式=`None`，ok=`True`

## 操作控制

- no_inline_secrets：预期=`True`，实际=`True`，ok=`True`
- allow_synthetic_fallback：预期=`False`，实际=`False`，ok=`True`
- audit_required：预期=`True`，实际=`True`，ok=`True`
- ticket_closure_requires_external_receipts：预期=`True`，实际=`True`，ok=`True`
- high_risk_action_policy：`manual_only_or_approval_required`
- high_risk_action_policy_ok：`True`

## 环境参考

- env_refs：`NOC_DATA_API_KEY, NOC_HANDOFF_API_KEY, NOC_RECEIPT_API_KEY`
- required_env_refs：`NOC_DATA_API_KEY, NOC_HANDOFF_API_KEY, NOC_RECEIPT_API_KEY`
- optional_env_refs：`none`
- unresolved_env_refs: `NOC_DATA_API_KEY, NOC_HANDOFF_API_KEY, NOC_RECEIPT_API_KEY`
- `profile.data_sources.auth.api_key_env` 需要 `NOC_DATA_API_KEY`
- `profile.handoff.auth.api_key_env` 需要 `NOC_HANDOFF_API_KEY`
- `profile.receipt.auth.api_key_env` 需要 `NOC_RECEIPT_API_KEY`

## 生产 演示 Command

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --data-mode real_api --handoff-mode real_api --receipt-mode real_api --integration-profile D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\adapters\noc_integration_profile.template.json
```
- requires_reachable_endpoints：`True`
- requires_env_refs：`NOC_DATA_API_KEY, NOC_HANDOFF_API_KEY, NOC_RECEIPT_API_KEY`
- optional_env_refs：`none`
- unresolved_env_refs: `NOC_DATA_API_KEY, NOC_HANDOFF_API_KEY, NOC_RECEIPT_API_KEY`
