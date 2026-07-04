# 数据集真实感审计

本审计检查 10 个竞赛场景是否由参照运营商 NOC 字段和流程建模的合成测试数据覆盖。它不构成真实生产数据证据。

- 状态： `ok`
- scenario_count: `10`
- production_applicable: `False`
- average_field_coverage_rate: `1.0`
- network_domain_count: `6`
- fault_type_count: `5`
- boundary_condition_count: `8`

## 生产阻塞项 Preserved

- `real_operator_profile`
- `operator_sample_mapping`
- `noc_receipt_contract_check`
- `noc_expert_feedback_production`

## 场景 Coverage

| 场景 | Domain | Fault 类型 | 字段 coverage | 边界 conditions |
| --- | --- | --- | ---: | --- |
| CASE-5G-SPEED-DROP-001 | transport | transport_congestion | `1.0` | missing_evidence, missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass |
| CASE-RADIO-INTERFERENCE-002 | ran_radio | radio_quality_interference | `1.0` | missing_evidence_benchmark_pass, noisy_evidence, noisy_evidence_benchmark_pass |
| CASE-MOBILITY-PARAM-003 | mobility_config | mobility_parameter_change | `1.0` | missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass |
| CASE-NEIGHBOR-MISSING-004 | mobility_config | mobility_parameter_change | `1.0` | missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass |
| CASE-RADIO-CAPACITY-005 | ran_radio | radio_quality_interference | `1.0` | missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass |
| CASE-TRANSPORT-MULTICELL-006 | transport | transport_congestion | `1.0` | missing_evidence_benchmark_pass, noisy_evidence, noisy_evidence_benchmark_pass |
| CASE-UPF-LATENCY-007 | core_upf | transport_congestion | `1.0` | missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass |
| CASE-ALARM-SUPPRESSED-008 | alarm_suppression | alarm_suppression_outage | `1.0` | missing_evidence, missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass, wrong_or_suppressed_alarm |
| CASE-FALSE-ALARM-009 | false_alarm_low_impact | false_alarm_low_impact | `1.0` | low_business_impact_false_positive, missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass, wrong_alarm |
| CASE-ENTERPRISE-SLA-010 | core_upf | transport_congestion | `1.0` | high_business_impact_sla_edge, missing_evidence_benchmark_pass, noisy_evidence_benchmark_pass |

## 边界场景摘要

- missing_evidence: 已由缺失证据 T-CEGR 扰动和显式场景标签覆盖。
- noisy_evidence: 已由噪声证据 benchmark 扰动和多小区/无线场景覆盖。
- wrong_alarm：已由告警抑制和误告警场景覆盖。
- low_business_impact_false_positive: covered by CASE-FALSE-ALARM-009.

## 数据 边界

全部数据都是参照 NOC 风格 KPI、告警、拓扑、配置、工单、回执和验证字段建模的 synthetic/replay 测试数据。只有补齐真实运营商 profile 配置、已脱敏运营商样例、外部 NOC 回执合同/证据和运营商专家反馈后，生产门禁才可解除阻塞。
