# NOC 回执 Edge Case Real API 冒烟检查

- 状态：`ok`
- scenario_id：`CASE-5G-SPEED-DROP-001`
- case_count：`8`

## Cases

### approval_rejected

- closeout_state：`approval_rejected`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `2`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`1`
- approval_needs_evidence_count：`0`
- verification_fail_count：`0`
- execution_timeout_count：`0`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`0`

### needs_evidence

- closeout_state：`needs_evidence`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `2`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`1`
- verification_fail_count：`0`
- execution_timeout_count：`0`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`0`

### verification_failed

- closeout_state：`verification_failed`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `6`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`0`
- verification_fail_count：`1`
- execution_timeout_count：`0`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`0`

### work_order_timeout

- closeout_state：`external_work_order_timeout`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `3`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`0`
- verification_fail_count：`0`
- execution_timeout_count：`1`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`0`

### partial_execution

- closeout_state：`execution_partial`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `3`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`0`
- verification_fail_count：`0`
- execution_timeout_count：`0`
- execution_partial_count：`1`
- execution_missing_after_approval_count：`0`

### execution_missing_after_approval

- closeout_state：`execution_missing`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `2`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`0`
- verification_fail_count：`0`
- execution_timeout_count：`0`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`1`

### verification_delayed

- closeout_state：`verification_pending`
- receipt_status：`applied`
- mock_request_count：`1`
- applied_count: `13`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`0`
- verification_fail_count：`0`
- execution_timeout_count：`0`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`0`

### api_auth_failure

- closeout_state：`None`
- receipt_status：`failed`
- mock_request_count：`0`
- applied_count: `0`
- ready_for_ticket_closure：`False`
- approval_rejected_count：`0`
- approval_needs_evidence_count：`0`
- verification_fail_count：`0`
- execution_timeout_count：`0`
- execution_partial_count：`0`
- execution_missing_after_approval_count：`0`
