# NOC 回执 Multi-场景 冒烟检查

- 状态：`ok`
- evidence_boundary：`local_replay_only_not_production_evidence`
- production_applicable：`False`
- scenario_count：`10`
- passed_count: `10`
- failed_count：`0`
- receipt_reconciliation_ready_rate：`1.0`
- ticket_closure_ready_rate：`1.0`
- total_applied_receipts：`251`
- total_verification_results: `98`
- total_ticket_closeout_actions：`40`
- receipt_payload_path: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_receipt_multi_scenario_receipts.json`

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

### CASE-RADIO-INTERFERENCE-002 无线电干扰和质量下降

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`9/9`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-MOBILITY-PARAM-003 参数更改后移动性 KPI 下降

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`9/9`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-NEIGHBOR-MISSING-004 邻居关系变化导致边界流动性下降

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`9/9`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-RADIO-CAPACITY-005 活动时间无线电质量和容量下降

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`9/9`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-TRANSPORT-MULTICELL-006 多小区传输聚合拥塞

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`9/9`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-UPF-LATENCY-007 核心 UPF 用户平面延迟和 N6 拥塞

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`11/11`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-ALARM-SUPPRESSED-008 警报抑制配置文件隐藏了小区中断

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`11/11`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-FALSE-ALARM-009 轻微 RAN 警报，没有用户可见的影响

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`11/11`
- ticket_closeout：`4/4`
- failed_checks：``

### CASE-ENTERPRISE-SLA-010 白金切片上的企业 SLA 延迟抖动

- 状态：`ok`
- receipt_status：`applied`
- post_receipt_closeout_state：`close_ready`
- ready_for_ticket_closure：`True`
- 验证：`11/11`
- ticket_closeout：`4/4`
- failed_checks：``
