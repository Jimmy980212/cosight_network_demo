# Real API 样例 Edge-Case 冒烟检查

- 状态：`ok`
- Case 数：`8`
- 失败 case：`[]`

## Cases

- `missing_dataset_sample`: `ok` - 配置文件检查失败并将 kpi_samples.json 报告为 缺失
- `bad_alarm_mapping`：`ok` - 当 alarm_events 负载与映射配置文件不匹配时，配置文件检查失败
- `readiness_gate_blocks_bad_mapping`：`ok` - 生产准备门通过 operator_sample_mapping 失败
- `operator_alias_field_mapping`：`ok` - 当 KPI 和警报样本使用操作员别名字段和单位变体时，配置文件检查通过
- `readiness_gate_accepts_operator_alias_mapping`：`ok` - 生产准备门接受 operator_sample_mapping 的已清理操作员别名样本
- `duplicate_record_quality_warning`：`ok` - 当检测到重复的操作员记录时，fail_on_warnings 配置文件检查失败
- `out_of_order_timestamp_quality_warning`：`ok` - 当时间序列样本无序时，fail_on_warnings 配置文件检查失败
- `pagination_conflict_quality_warning`：`ok` - 当样本中存在 real_api 分页冲突时，fail_on_warnings 配置文件检查失败
