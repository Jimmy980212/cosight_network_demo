# 运营商 证据 请求: source-system data owner

- packet_status：`ready_for_operator_evidence_request`
- production_applicable：`False`
- external_submission_allowed：`False`
- top_priority: `4`
- 类别：`['sample_payloads']`

## 请求的交付成果

- 为每个所需数据集清理了 OSS/NMS/CMDB/ticket JSON 有效负载

## 必需 文件 Or 证据

-`kpi_samples.json`
-`alarm_events.json`
-`topology.json`
-`config_snapshots.json`
- `tickets.json`
- `fault_cases.json`
- `business_impact.json`
-`action_policy.json`

## 未闭环事项

- `contract_missing_file`
- `sample_dir_missing`

## 数据集 Requests

| 文件 | 来源提示 | 未闭环事项 | 期望 候选 |
| --- | --- | --- | --- |
| `kpi_samples.json` | OSS/NMS性能 KPI平台| `['sample_file_missing']` | `['D:\\secure\\samples\\operator_payloads\\kpi_samples.json', 'D:\\secure\\samples\\operator_payloads\\kpi_samples_response.json', 'D:\\secure\\samples\\operator_payloads\\kpi_samples.sample.json']`|
| `alarm_events.json` |报警或事件管理平台| `['sample_file_missing']` | `['D:\\secure\\samples\\operator_payloads\\alarm_events.json', 'D:\\secure\\samples\\operator_payloads\\alarm_events_response.json', 'D:\\secure\\samples\\operator_payloads\\alarm_events.sample.json']` |
| `topology.json` | CMDB、拓扑清单或网络清单 | `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\topology.json', 'D:\\secure\\samples\\operator_payloads\\topology_response.json', 'D:\\secure\\samples\\operator_payloads\\topology.sample.json']`|
| `config_snapshots.json`|配置、更改或参数管理平台| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\config_snapshots.json', 'D:\\secure\\samples\\operator_payloads\\config_snapshots_response.json', 'D:\\secure\\samples\\operator_payloads\\config_snapshots.sample.json']` |
| `tickets.json`|工单、投诉或客服平台| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\tickets.json', 'D:\\secure\\samples\\operator_payloads\\tickets_response.json', 'D:\\secure\\samples\\operator_payloads\\tickets.sample.json']`|
| `fault_cases.json`|故障知识库或历史事件存储库| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\fault_cases.json', 'D:\\secure\\samples\\operator_payloads\\fault_cases_response.json', 'D:\\secure\\samples\\operator_payloads\\fault_cases.sample.json']`|
| `business_impact.json`| CRM、SLA、VIP 客户或业务影响平台 | `['sample_file_missing']` | `['D:\\secure\\samples\\operator_payloads\\business_impact.json', 'D:\\secure\\samples\\operator_payloads\\business_impact_response.json', 'D:\\secure\\samples\\operator_payloads\\business_impact.sample.json']` |
| `action_policy.json`|变更政策、风险政策或自动化治理源| `['sample_file_missing']`| `['D:\\secure\\samples\\operator_payloads\\action_policy.json', 'D:\\secure\\samples\\operator_payloads\\action_policy_response.json', 'D:\\secure\\samples\\operator_payloads\\action_policy.sample.json']` |

## 校验 Commands

```powershell
create_operator_mapping_profile_template.py --sample-dir D:\secure\samples\operator_payloads --base-profile operator_variant_aliases --draft-profile-name operator_mapping_profile_draft --output-profile D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json
```

```powershell
run_operator_data_contract_check.py --sample-dir D:\secure\samples\operator_payloads --mapping-profile operator_mapping_profile_draft --mapping-path D:\secure\operator_onboarding_bundle\operator_mapping_profile.draft.json --require-redaction
```

## 安全 边界

- 请勿包含原始凭据、令牌、订户标识符、员工联系人、公共 URL、IP 地址、确切坐标或客户标识符。
- 外部提交保持blocked，直到严格的生产准备、受控焦点验收和试点授权全部通过。
- 除非单独批准，否则高风险操作必须保持仅手动或仅自动试运行。
