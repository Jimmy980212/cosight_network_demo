# 运营商数据合同

- 状态： `ok`
- dataset_count: `8`
- field_mapping_path: `D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\adapters\vendor_field_mappings.json`

## 数据集

### kpi_samples.json

- 来源提示： OSS/NMS performance KPI platform
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`

集合 `baselines`

- record_count: `10`
- required_fields:
  - `backhaul_latency_ms`: `number`
  - `cell_id`: `string`
  - `cqi_avg`: `number`
  - `dl_throughput_mbps`: `number`
  - `drop_rate_pct`: `number`
  - `handover_success_rate_pct`: `number`
  - `packet_loss_pct`: `number`
  - `prb_utilization_pct`: `number`
  - `rrc_success_rate_pct`: `number`
  - `rsrp_avg_dbm`: `number`
  - `sinr_avg_db`: `number`
  - `ul_throughput_mbps`: `number`
  - `window`: `string`
  - optional_field_count: `3`

集合 `records`

- record_count: `37`
- required_fields:
  - `active_users`: `integer`
  - `backhaul_latency_ms`: `number`
  - `cell_id`: `string`
  - `cell_name`: `string`
  - `city`: `string`
  - `cqi_avg`: `number`
  - `district`: `string`
  - `dl_throughput_mbps`: `number`
  - `drop_rate_pct`: `number`
  - `handover_success_rate_pct`: `number`
  - `packet_loss_pct`: `number`
  - `prb_utilization_pct`: `number`
  - `rrc_success_rate_pct`: `number`
  - `rsrp_avg_dbm`: `number`
  - `sinr_avg_db`: `number`
  - `site_id`: `string`
  - ... 2 more fields
  - optional_field_count: `3`

### alarm_events.json

- 来源提示： 告警或事件管理平台
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`

集合 `correlation_rules`

- record_count: `6`
- required_fields:
  - `name`: `string`
  - `primary_alarm_names`: `array[string]`
  - `reason`: `string`
  - `rule_id`: `string`
  - `secondary_alarm_names`: `array[string]`
  - optional_field_count: `0`

集合 `records`

- record_count: `25`
- required_fields:
  - `alarm_id`: `string`
  - `alarm_name`: `string`
  - `cell_id`: `null, string`
  - `clear_time`: `null, string`
  - `description`: `string`
  - `domain`: `string`
  - `ne_id`: `string`
  - `probable_cause`: `string`
  - `severity`: `string`
  - `site_id`: `string`
  - `status`: `string`
  - `timestamp`: `string`
  - optional_field_count: `0`

### topology 拓扑.json

- 来源提示： CMDB、拓扑资源或网络资源系统
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`

集合 `links`

- record_count: `49`
- required_fields:
  - `source`: `string`
  - `status`: `string`
  - `target`: `string`
  - `type`: `string`
  - optional_field_count: `5`

集合 `nodes`

- record_count: `47`
- required_fields:
  - `id`: `string`
  - `name`: `string`
  - `type`: `string`
  - optional_field_count: `7`

集合 `service_chains`

- record_count: `11`
- required_fields:
  - `cell_id`: `string`
  - `path`: `array[string]`
  - `service`: `string`
  - `service_vlan`: `string`
  - optional_field_count: `0`

### config_snapshots.json

- 来源提示： 配置、变更或参数管理平台
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`

集合 `change_records`

- record_count: `7`
- required_fields:
  - `change_id`: `string`
  - `description`: `string`
  - `domain`: `string`
  - `expected_impact`: `string`
  - `ne_id`: `string`
  - `risk_level`: `string`
  - `status`: `string`
  - `timestamp`: `string`
  - `title`: `string`
  - optional_field_count: `0`

集合 `snapshots`

- record_count: `19`
- required_fields:
  - `cell_id`: `string`
  - `ne_id`: `string`
  - `parameters`: `object`
  - `snapshot_id`: `string`
  - `timestamp`: `string`
  - optional_field_count: `22`

### tickets.json

- 来源提示： 工单、投诉或客服平台
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`

集合 `records`

- record_count: `18`
- required_fields:
  - `city`: `string`
  - `created_at`: `string`
  - `description`: `string`
  - `district`: `string`
  - `service`: `string`
  - `status`: `string`
  - `ticket_id`: `string`
  - `type`: `string`
  - optional_field_count: `2`

### fault_cases.json

- 来源提示： 故障知识库或历史事件库
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`

集合 `records`

- record_count: `10`
- required_fields:
  - `case_id`: `string`
  - `lessons`: `array[string]`
  - `owner`: `string`
  - `playbook`: `array[string]`
  - `resolution`: `string`
  - `risk_notes`: `array[string]`
  - `rollback`: `string`
  - `root_cause`: `string`
  - `root_cause_category`: `string`
  - `symptoms`: `array[string]`
  - `tags`: `array[string]`
  - `title`: `string`
  - `verification`: `array[string]`
  - optional_field_count: `0`

### business_impact.json

- 来源提示： CRM、SLA、VIP 客户或业务影响平台
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`
- `root_cause_profiles`: `object`

集合 `cell_profiles`

- record_count: `10`
- required_fields:
  - `area_type`: `string`
  - `baseline_active_users`: `integer`
  - `busy_hour_multiplier`: `number`
  - `cell_id`: `string`
  - `city`: `string`
  - `customer_segment`: `string`
  - `district`: `string`
  - `enterprise_services`: `array, array[string]`
  - `sla_profile`: `string`
  - `vip_user_ratio`: `number`
  - optional_field_count: `0`

集合 `priority_policy`

- record_count: `3`
- required_fields:
  - `description`: `string`
  - `min_affected_users`: `integer`
  - `min_sla_risk`: `number`
  - `priority`: `string`
  - optional_field_count: `0`

### action_policy.json

- 来源提示： 变更策略、风险策略或自动化治理来源
- mapping_profile： `mock_vendor_envelope`

Object fields:
- `metadata`: `object`
- `root_cause_policies`: `object`

集合 `action_type_definitions`

- record_count: `4`
- required_fields:
  - `action_type`: `string`
  - `approval_required`: `boolean`
  - `automation_allowed`: `boolean`
  - `default_risk_level`: `string`
  - `description`: `string`
  - `label`: `string`
  - optional_field_count: `0`

集合 `maintenance_windows`

- record_count: `8`
- required_fields:
  - `allowed_action_types`: `array[string]`
  - `blocked_action_types`: `array[string]`
  - `end_time`: `string`
  - `mode`: `string`
  - `note`: `string`
  - `owner`: `string`
  - `scope`: `array[string]`
  - `start_time`: `string`
  - `window_id`: `string`
  - optional_field_count: `0`

## Redaction 要求

- 不得包含凭据、cookies、tokens、API keys 或类似密钥的字段值。
- 不得包含原始私有主机名、原始 URL、IPv4/IPv6 地址、MAC 地址、手机号、邮箱、IMSI、IMEI、ICCID、MSISDN 或客户标识符。
- 为小区、站点、工单、客户和作业单使用稳定的合成 ID。
- 保留诊断所需的时间戳、严重级别、拓扑关系和状态字段。

## 校验 Commands

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_data_contract_check.py --sample-dir D:\secure\samples\operator_payloads --mapping-profile mock_vendor_envelope --require-redaction
```

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_real_api_profile_check.py --sample-dir D:\secure\samples\operator_payloads --require-external-samples --fail-on-warnings
```

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_onboarding_bundle_check.py --bundle-dir D:\secure\operator_onboarding_bundle --check-env
```

## 验收 Criteria

- private samples 目录中已包含全部 required_sample_files。
- 样例通过 run_operator_data_contract_check.py，且无缺失文件或字段。
- 列出的每个必填字段都必须填写，或从运营商/厂商字段映射而来。
- 样例通过脱敏扫描，且无发现项。
- run_real_api_profile_check.py 在使用 --require-external-samples --fail-on-warnings 时通过。
- run_production_readiness_gate.py 在使用 --require-sample-dir、--require-endpoint-reachability、--require-receipt-sample 和 --require-expert-feedback 时通过。
