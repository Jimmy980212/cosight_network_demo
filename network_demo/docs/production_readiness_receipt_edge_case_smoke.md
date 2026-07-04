# 生产 就绪度 回执 Edge Case 冒烟检查

- 状态：`ok`
- case_count：`7`
- failed_cases：`[]`

## 检查项

- missing_required_receipt_sample_blocks_gate：`True`
- valid_required_receipt_sample_passes_gate_receipt_check：`True`
- bad_receipt_contract_blocks_gate：`True`
- receipt_redaction_leak_blocks_gate: `True`
- grey_receipt_not_closeout_ready_blocks_gate：`True`
- receipt_redaction_skip_blocks_production_gate：`True`
- receipt_closeout_skip_blocks_production_gate：`True`

## Cases

- `missing_required_receipt_sample_blocks_gate`：状态=`ok`，门=`failed`，receipt_ok=`False`
- `valid_required_receipt_sample_passes_gate_receipt_check`：状态=`ok`，门=`warning`，receipt_ok=`True`
- `bad_receipt_contract_blocks_gate`：状态=`ok`，门=`failed`，receipt_ok=`False`
- `receipt_redaction_leak_blocks_gate`：状态=`ok`，门=`failed`，receipt_ok=`False`
- `grey_receipt_not_closeout_ready_blocks_gate`：状态=`ok`，门=`failed`，receipt_ok=`False`
- `receipt_redaction_skip_blocks_production_gate`：状态=`ok`，门=`failed`，receipt_ok=`True`
- `receipt_closeout_skip_blocks_production_gate`：状态=`ok`，门=`failed`，receipt_ok=`True`
