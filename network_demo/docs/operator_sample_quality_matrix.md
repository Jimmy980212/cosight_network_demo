# 运营商样例质量矩阵

- 状态：`waiting_for_operator_samples`
- production_sample_ready：`False`
- sample_dir：`None`
- mapping_profile：`mock_vendor_envelope`
- dataset_count: `8`
- present_count：`0`
- missing_count：`8`
- ready_count：`0`
- blocked_count：`8`
- next_best_action：在飞行员开始/停止之前收集所有必需的经过消毒的操作员样本文件。

## Go/No-Go

- sample_coverage_ready：`False`
- field_mapping_ready：`False`
- contract_ready：`True`
- redaction_ready: `True`
- quality_ready：`False`
- production_sample_ready：`False`

## 必需 文件

- `kpi_samples.json`：`present`
- `alarm_events.json`：`present`
- `topology.json`：`present`
- `config_snapshots.json`: `present`
- `tickets.json`：`present`
- `fault_cases.json`：`present`
- `business_impact.json`：`present`
- `action_policy.json`：`present`

## 数据集 矩阵

| 数据集 | 文件 | Present | profile 配置 | 合同 | Redaction | 就绪 | 未闭环事项 | Next 动作 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kpi_samples | `kpi_samples.json` | `False` | `ok` | `ok` | `ok`| `False` | `['sample_file_missing']` |为此数据集添加经过清理的操作员示例文件。 |
| alarm_events | `alarm_events.json` | `False`| `ok`| `ok`| `ok`| `False` | `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |
|拓扑 | `topology.json`| `False`| `ok`| `ok`| `ok`| `False`| `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |
| config_snapshots | `config_snapshots.json` | `False`| `ok`| `ok` | `ok` | `False` | `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |
|门票 | `tickets.json`| `False`| `ok` | `ok` | `ok`| `False`| `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |
| fault_cases | `fault_cases.json` | `False`| `ok`| `ok`| `ok` | `False` | `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |
| business_impact | `business_impact.json` | `False` | `ok` | `ok`| `ok`| `False`| `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |
| action_policy | `action_policy.json`| `False`| `ok`| `ok` | `ok`| `False`| `['sample_file_missing']`|为此数据集添加经过清理的操作员示例文件。 |

## 质量摘要

- failure_categories：`{'missing_file': 8}`
- warning_categories：`{}`
- profile_quality_summary：`{'page_conflicts': 0, 'duplicate_records': 0, 'out_of_order_timestamps': 0, 'invalid_timestamps': 0, 'non_object_records': 0, 'mapping_profile_unmatched': []}`
- redaction_状态： `ok`

## 证据 边界

仅当所有行均为 就绪 时，该矩阵才证明已清理的操作员样本已准备就绪。如果没有真实运营商配置文件、端点可达性、NOC 收据证据和飞行员授权，它不会使系统生产适用。
