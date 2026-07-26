# 最终获奖检查

- 状态： `ok`
- failed_checks: `0`
- competition_ready: `True`
- controlled_pilot_ready: `True`
- production_applicable: `False`
- scenario_count: `10`
- mcp_servers/tools: `9` / `47`
- affected_users_total: `4771`
- mttr_saved_minutes_total: `346`

## 检查项

| 检查 | OK | 证据 |
| --- | --- | --- |
| `presentation_artifacts_smoke` | `True` | `network_demo/docs/presentation_artifacts_smoke.json` |
| `cockpit_playwright_smoke` | `True` | `npm --prefix network_demo\docs\competition_cockpit test` |
| `dataset_realism_audit` | `True` | `D:\tmp\cosight_network_demo_publish\network_demo\docs\dataset_realism_audit.json` |
| `production_readiness_gate_boundary` | `True` | `D:\tmp\cosight_network_demo_publish\network_demo\docs\production_readiness_gate.json` |
| `benchmark_json_consistency` | `True` | `D:\tmp\cosight_network_demo_publish\network_demo\docs\tcegr_algorithm_benchmark.json` |
| `workflow_config_structure` | `True` | `D:\tmp\cosight_network_demo_publish\network_demo\workflows\network_diagnosis_workflow.json` |
| `product_and_submission_docs` | `True` | `network_demo/docs` |
| `scorecard_consistency` | `True` | `D:\tmp\cosight_network_demo_publish\network_demo\docs\scorecard.json` |
| `platform_demo_trace` | `True` | `D:\tmp\cosight_network_demo_publish\network_demo\docs\platform_demo_entry_trace.json` |
| `blocker_boundary_check` | `True` | `production gate + workflow + benchmark` |

## 生产阻塞项

- `noc_expert_feedback_production`
- `noc_receipt_contract_check`
- `operator_sample_mapping`
- `real_operator_profile`

## 边界

最终获奖检查用于验证全国赛交付包，同时继续保持 `production_applicable=false`。在真实运营商 profile 配置、已脱敏运营商样例、外部 NOC 回执证据和运营商专家反馈补齐前，仓库只能声明竞赛就绪和受控试点就绪，不能声明生产上线。
