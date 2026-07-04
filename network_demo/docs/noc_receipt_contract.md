# NOC 回执合同

- 状态： `ok`
- schema_version: `1.0`
- default_sample: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\data\noc_receipts.json`

## 必需 Payload Shape

- 单个事件对象
- 带 receipts[] 事件列表的对象
- 事件对象列表

## 集合

### work_order_receipts
- 必需： `True`
- min_records: `1`
- required_fields: `['receipt_id', 'work_order_id', 'external_ticket_id', 'owner_acknowledgement']`
- any_of: `[['status', 'execution_status']]`
- allowed_states: `['aborted', 'accepted', 'blocked', 'canceled', 'cancelled', 'closed', 'complete', 'completed', 'delayed', 'error', 'errored', 'executed', 'expired', 'failed', 'failure', 'in_progress', 'no_response', 'not_executed', 'observed', 'partial', 'partial_success', 'partially_completed', 'partially_executed', 'pending', 'queued', 'running', 'scheduled', 'skipped', 'sla_timeout', 'submitted', 'succeeded', 'success', 'timed_out', 'timeout', 'verified']`

### approval_receipts
- 必需： `True`
- min_records: `0`
- required_fields: `['receipt_id', 'approval_id', 'work_order_id', 'decision']`
- allowed_states: `['approve', 'approved', 'declined', 'denied', 'deny', 'more_evidence', 'need_evidence', 'needs_evidence', 'not_approved', 'ok', 'pass', 'passed', 'pending_evidence', 'reject', 'rejected', 'requires_evidence', 'supplement_required', 'supplemental_evidence_required']`

### verification_receipts
- 必需： `True`
- min_records: `0`
- required_fields: `['receipt_id', 'result_state', 'collected_at', 'source_system', 'evidence_refs']`
- any_of: `[['checkpoint_id', 'verification_result_id']]`
- allowed_states: `['fail', 'failed', 'ng', 'not_ok', 'ok', 'pass', 'passed']`

## 校验 Commands

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction
```

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check.py --sample-path D:\secure\samples\noc_receipts.json --require-redaction --require-closeout-ready
```

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_contract_check_smoke.py
```

## 验收 Criteria

- 外部回执样例通过结构化合同校验。
- 样例通过脱敏扫描，且无发现项。
- 只有执行、审批、owner 确认和验证回执全部完整时，闭环就绪证据才通过。
- 审批拒绝、缺少执行、部分执行、验证失败和超时样例仍不满足闭环就绪。
- 只有 real_api 演示或回执回放应用外部回执后，才允许声明 ready_for_ticket_closure。
