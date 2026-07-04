# NOC 回执 Multi-场景 冒烟检查

- 状态：`ok`
- evidence_boundary：`local_replay_only_not_production_evidence`
- production_applicable：`False`
- scenario_count：`1`
- passed_count: `1`
- failed_count：`0`
- receipt_reconciliation_ready_rate：`1.0`
- ticket_closure_ready_rate：`1.0`
- total_applied_receipts：`23`
- total_verification_results: `9`
- total_ticket_closeout_actions：`4`
- receipt_payload_path: `network_demo\docs\noc_receipt_multi_scenario_receipts_one.json`

## 检查项

- all_scenarios_passed：`True`
- receipt_reconciliation_ready_all_scenarios：`True`
- ticket_closure_ready_all_scenarios：`True`
- all_verification_results_通过： `True`
- all_ticket_closeout_actions_ready：`True`
- production_boundary_preserved：`True`

## 场景 结果

### CASE-5G-SPEED-DROP-001 5G 下行链路吞吐量下降

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`9/9`
- ticket_closeout：`4/4`
- failed_checks：``
