# 运营商接入包 Edge Case 冒烟检查

- 状态：`ok`
- case_count：`5`
- failed_cases：`[]`

## Cases

- `missing_manifest`：状态=`ok`，blocking_items=`['manifest_not_ready', 'profile_not_production_ready', 'receipt_sample_missing', 'production_readiness_gate_not_applicable']`
- `unsafe_health_method`：状态=`ok`，blocking_items=`['manifest_not_ready', 'profile_not_production_ready', 'receipt_sample_missing', 'production_readiness_gate_not_applicable']`
- `sample_redaction_leak`：状态=`ok`，blocking_items=`['sample_redaction_not_ready', 'profile_not_production_ready', 'receipt_sample_missing', 'production_readiness_gate_not_applicable']`
- `missing_receipt_sample`：状态=`ok`，blocking_items=`['profile_not_production_ready', 'receipt_sample_missing', 'production_readiness_gate_not_applicable']`
- `bad_receipt_sample`：状态=`ok`，blocking_items=`['profile_not_production_ready', 'receipt_sample_not_ready', 'production_readiness_gate_not_applicable']`
