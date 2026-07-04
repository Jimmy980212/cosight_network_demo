# 运营商样例质量矩阵 冒烟检查

- 状态：`ok`
- case_count：`4`

## 检查项

- ready_case_passes：`True`
- ready_case_all_rows_ready：`True`
- missing_dataset_blocks：`True`
- redaction_leak_blocks: `True`
- quality_warning_blocks：`True`
- evidence_boundary_declared：`True`

## Cases

- `ready_sanitized_operator_samples`：状态=`ready`、production_sample_ready=`True`、next_best_action=Proceed 到严格的生产准备门，并提供配置文件和 NOC 收据证据。
- `missing_dataset_blocks_go_no_go`：状态=`waiting_for_operator_samples`、production_sample_ready=`False`、next_best_action=Collect 在飞行员开始/停止之前所有需要的已清理的操作员样本文件。
- `redaction_leak_blocks_go_no_go`：状态 = `blocked`，production_sample_ready = `False`，next_best_action=Fix 字段映射之前的示例修订结果可以支持生产证据。
- `quality_warning_blocks_go_no_go`：状态=`blocked`、production_sample_ready=`False`、next_best_action=Fix 操作员字段映射配置文件和样本质量warnings。
