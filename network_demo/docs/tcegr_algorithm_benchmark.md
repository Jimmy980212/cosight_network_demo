# T-CEGR 算法 基准测试

T-CEGR (时序因果证据图推理器（Temporal 因果证据图 Reasoner）) builds a typed temporal 因果证据图 from KPI, alarm, topology, config, ticket, knowledge, business-impact, governance, receipt, verification, 和 guardrail evidence.

Formula: `score = 0.36*baseline + 0.34*domain_support + 0.09*temporal_alignment + 0.08*topology_prior + 0.06*business_impact - 0.06*counter_evidence - 0.04*evidence_gap - 0.025*action_risk`.

T-CEGR+决策前沿（Decision Frontier）增加了可复现的多目标动作策略层。它不是提示词技巧：代码会围绕根因置信度、SLA 风险、动作风险、可回滚性、审批成本、证据缺口、误派风险和预期 MTTR 节省，对受治理动作做 Pareto/前沿目标排序。

主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） ranks the next MCP evidence calls by current RCA 不确定性, evidence gaps, business risk, 和 MCP collection 成本. It recommends evidence gathering only 和 keeps production_applicable=false.

- 状态： `ok`
- production_applicable: `False`
- workers: `3`
- cache hits/misses: `10` / `0`
- diagnosis cache hits/misses: `0` / `0`
- total_elapsed_seconds: `0.914`
- scenario_count: `10`
- Top1 accuracy: `1.0` (10/10)
- Top3 accuracy: `1.0` (10/10)
- 反证据覆盖: `1.0`
- ablation 稳定性: top1 `1.0`, top3_overlap `0.9722`
- 鲁棒性： 缺失-evidence top1 `1.0`, noise top1 `1.0`
- baseline 与 T-CEGR 对比：top1_changed `0`, top3_overlap `0.8333`
- avg 图： 节点 `58.0`, 边 `129.1`, support_边 `72.1`, counter_边 `16.0`
- 主动取证（Active Evidence Probe） 就绪: `1.0` (10/10), mean_eig_information_gain `0.2037`, mean_expected_uncertainty_reduction `0.1872`
- 决策前沿（Decision Frontier） 就绪: `1.0` (10/10), avg_pareto_actions `2.4`

## 动作 策略 Comparison

| 策略 | 平均 误派 risk | 平均 action risk | 平均 期望 MTTR saving | 人工审批命中率 |
| --- | ---: | ---: | ---: | ---: |
| baseline 动作策略 | `0.1253` | `0.462` | `27.038` | `0.7` |
| T-CEGR 动作策略 | `0.0864` | `0.15` | `27.857` | `1.0` |
| T-CEGR+决策前沿（Decision Frontier） | `0.1173` | `0.15` | `27.011` | `1.0` |

## 场景 结果

### CASE-5G-SPEED-DROP-001 5G 下行吞吐量劣化

- Top1: `传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- 期望: `传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.8564` / `0.1668`
- support/counter: `0.6926` / `0.0`
- ablation: top1 `1.0`, top3_overlap `0.8333`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `0.6667`
- 图： 节点 `53`, 边 `124`, support_边 `72`, counter_边 `14`
- 动作策略风险： baseline `0.0` / T-CEGR `0.0331` / frontier `0.0724`
- 动作风险： baseline `0.15` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `36.24` / T-CEGR `34.26` / frontier `33.15` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `3`
- 关键证据路径: kpi:0.1716; config:0.1248; topology:0.1088
- 下一步取证项：采集同一业务 VLAN 在处置后的丢包、时延和吞吐指标。; 确认临时流量迁移或保护倒换是否仍处于活动状态。; 保留最近一次健康参数快照，用于回滚对比。
- EIG 主动取证项：`detect_kpi_anomaly` 增益=0.1785 成本=0.18; `detect_kpi_anomaly` 增益=0.1613 成本=0.18; `detect_kpi_anomaly` 增益=0.1613 成本=0.18

### CASE-RADIO-INTERFERENCE-002 无线干扰与质量劣化

- Top1: `无线干扰或无线质量劣化`
- 期望: `无线干扰或无线质量劣化`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.6518` / `0.2802`
- support/counter: `0.5042` / `0.17`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `1.0`
- 图： 节点 `62`, 边 `133`, support_边 `72`, counter_边 `17`
- 动作策略风险： baseline `0.3132` / T-CEGR `0.1512` / frontier `0.1716`
- 动作风险： baseline `1.0` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `14.8` / T-CEGR `18.99` / frontier `18.58` minutes
- 审批命中： baseline `0.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `2`
- 关键证据路径: kpi:0.2156; knowledge:0.088; alarm:0.0644
- 下一步取证项：如果传输恢复后 KPI 仍未恢复，采集干扰扫频和邻区负载。; 主动作执行后，将 SINR/CQI 恢复情况与用户投诉变化进行对比。; 估算受影响用户、SLA 风险、优先级和 MTTR 影响。
- EIG 主动取证项：`detect_kpi_anomaly` 增益=0.2339 成本=0.18; `correlate_changes_with_incident` 增益=0.2542 成本=0.28; `correlate_changes_with_incident` 增益=0.2364 成本=0.28

### CASE-MOBILITY-PARAM-003 参数变更后的移动性 KPI 劣化

- Top1: `切换参数变更导致移动性指标劣化`
- 期望: `切换参数变更导致移动性指标劣化`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.6691` / `0.2551`
- support/counter: `0.4414` / `0.0`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `0.6667`
- 图： 节点 `61`, 边 `132`, support_边 `72`, counter_边 `16`
- 动作策略风险： baseline `0.2522` / T-CEGR `0.1334` / frontier `0.156`
- 动作风险： baseline `0.86` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `21.79` / T-CEGR `25.07` / frontier `24.49` minutes
- 审批命中： baseline `0.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `1`
- 关键证据路径: kpi:0.1276; knowledge:0.0851; config:0.0624
- 下一步取证项：如果移动性 KPI 仍异常，复核邻区关系和切换参数快照。; 处置后至少连续两个采样窗口验证切换成功率。; 估算受影响用户、SLA 风险、优先级和 MTTR 影响。
- EIG 主动取证项：`detect_kpi_anomaly` 增益=0.2163 成本=0.18; `detect_kpi_anomaly` 增益=0.2095 成本=0.18; `detect_kpi_anomaly` 增益=0.2095 成本=0.18

### CASE-NEIGHBOR-MISSING-004 邻区关系变更导致边界移动性劣化

- Top1: `切换参数变更导致移动性指标劣化`
- 期望: `切换参数变更导致移动性指标劣化`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.6786` / `0.2521`
- support/counter: `0.463` / `0.0`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `0.6667`
- 图： 节点 `61`, 边 `132`, support_边 `72`, counter_边 `16`
- 动作策略风险： baseline `0.2522` / T-CEGR `0.1285` / frontier `0.1522`
- 动作风险： baseline `0.86` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `21.79` / T-CEGR `25.19` / frontier `24.59` minutes
- 审批命中： baseline `0.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `1`
- 关键证据路径: kpi:0.1276; knowledge:0.0851; config:0.0832
- 下一步取证项：如果移动性 KPI 仍异常，复核邻区关系和切换参数快照。; 处置后至少连续两个采样窗口验证切换成功率。; 估算受影响用户、SLA 风险、优先级和 MTTR 影响。
- EIG 主动取证项：`detect_kpi_anomaly` 增益=0.2177 成本=0.18; `detect_kpi_anomaly` 增益=0.2109 成本=0.18; `detect_kpi_anomaly` 增益=0.2109 成本=0.18

### CASE-RADIO-CAPACITY-005 事件高峰期无线质量和容量劣化

- Top1: `无线干扰或无线质量劣化`
- 期望: `无线干扰或无线质量劣化`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.6745` / `0.2441`
- support/counter: `0.5295` / `0.17`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `1.0`
- 图： 节点 `55`, 边 `126`, support_边 `72`, counter_边 `16`
- 动作策略风险： baseline `0.4132` / T-CEGR `0.1361` / frontier `0.1697`
- 动作风险： baseline `1.0` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `10.04` / T-CEGR `19.6` / frontier `18.99` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `2`
- 关键证据路径: kpi:0.2156; knowledge:0.088; alarm:0.0756
- 下一步取证项：如果传输恢复后 KPI 仍未恢复，采集干扰扫频和邻区负载。; 主动作执行后，将 SINR/CQI 恢复情况与用户投诉变化进行对比。; 如果移动性 KPI 仍异常，复核邻区关系和切换参数快照。
- EIG 主动取证项：`correlate_alarms` 增益=0.2527 成本=0.22; `correlate_alarms` 增益=0.2527 成本=0.22; `detect_kpi_anomaly` 增益=0.2097 成本=0.18

### CASE-TRANSPORT-MULTICELL-006 多小区传输汇聚拥塞

- Top1: `传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- 期望: `传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.8633` / `0.1646`
- support/counter: `0.6944` / `0.0`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `1.0`
- 图： 节点 `53`, 边 `124`, support_边 `72`, counter_边 `14`
- 动作策略风险： baseline `0.0` / T-CEGR `0.0296` / frontier `0.071`
- 动作风险： baseline `0.15` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `36.24` / T-CEGR `34.37` / frontier `33.2` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `3`
- 关键证据路径: kpi:0.1716; config:0.1248; topology:0.1088
- 下一步取证项：采集同一业务 VLAN 在处置后的丢包、时延和吞吐指标。; 确认临时流量迁移或保护倒换是否仍处于活动状态。; 保留最近一次健康参数快照，用于回滚对比。
- EIG 主动取证项：`detect_kpi_anomaly` 增益=0.1794 成本=0.18; `detect_kpi_anomaly` 增益=0.1577 成本=0.18; `detect_kpi_anomaly` 增益=0.1577 成本=0.18

### CASE-UPF-LATENCY-007 核心网 UPF 用户面时延与 N6 拥塞

- Top1: `核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- 期望: `核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.8267` / `0.1473`
- support/counter: `0.6476` / `0.0`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `1.0`
- 图： 节点 `57`, 边 `128`, support_边 `72`, counter_边 `18`
- 动作策略风险： baseline `0.0` / T-CEGR `0.0451` / frontier `0.0941`
- 动作风险： baseline `0.15` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `43.1` / T-CEGR `40.54` / frontier `38.98` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `3`
- 关键证据路径: kpi:0.1716; config:0.13; knowledge:0.088
- 下一步取证项：采集 UPF CPU、N6 队列、GTP-U 丢包和 PDU 会话成功率指标。; 确认 UPF 选择、N6 QoS 或用户面路由变更是否处于活动状态。; 保留最近一次健康参数快照，用于回滚对比。
- EIG 主动取证项：`correlate_alarms` 增益=0.2291 成本=0.22; `correlate_alarms` 增益=0.2291 成本=0.22; `correlate_changes_with_incident` 增益=0.208 成本=0.28

### CASE-ALARM-SUPPRESSED-008 告警抑制 profile 掩盖小区退服

- Top1: `告警抑制导致小区退服漏告警`
- 期望: `告警抑制导致小区退服漏告警`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.772` / `0.1936`
- support/counter: `0.5793` / `0.0`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `0.6667`
- 图： 节点 `58`, 边 `130`, support_边 `73`, counter_边 `14`
- 动作策略风险： baseline `0.0` / T-CEGR `0.0768` / frontier `0.106`
- 动作风险： baseline `0.15` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `36.46` / T-CEGR `33.63` / frontier `32.79` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `3`
- 关键证据路径: kpi:0.1716; knowledge:0.088; config:0.0832
- 下一步取证项：保全证据后，恢复或核验标准告警升级 profile。; 确认小区运行状态、心跳告警状态、RRC 成功率和重复投诉情况。; 估算受影响用户、SLA 风险、优先级和 MTTR 影响。
- EIG 主动取证项：`detect_kpi_anomaly` 增益=0.2054 成本=0.18; `detect_kpi_anomaly` 增益=0.2054 成本=0.18; `retrieve_similar_fault_cases` 增益=0.1435 成本=0.16

### CASE-FALSE-ALARM-009 无用户可感知影响的轻微 RAN 告警

- Top1: `误告警或低业务影响，建议观察不升级`
- 期望: `误告警或低业务影响，建议观察不升级`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.7559` / `0.1987`
- support/counter: `0.6241` / `0.0`
- ablation: top1 `1.0`, top3_overlap `0.8889`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `0.6667`
- 图： 节点 `63`, 边 `134`, support_边 `72`, counter_边 `17`
- 动作策略风险： baseline `0.0223` / T-CEGR `0.0851` / frontier `0.0861`
- 动作风险： baseline `0.15` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `6.82` / T-CEGR `6.36` / frontier `6.35` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `3`
- 关键证据路径: kpi:0.187; topology:0.1312; alarm:0.105
- 下一步取证项：创建 owner 工单前，继续进行短窗口 KPI 和告警观察。; 仅在出现 KPI 劣化、major/critical 告警、路径退化或投诉时升级。; 估算受影响用户、SLA 风险、优先级和 MTTR 影响。
- EIG 主动取证项：`correlate_alarms` 增益=0.2252 成本=0.22; `correlate_alarms` 增益=0.2252 成本=0.22; `detect_kpi_anomaly` 增益=0.2009 成本=0.18

### CASE-ENTERPRISE-SLA-010 白金切片企业 SLA 时延抖动

- Top1: `核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- 期望: `核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- pass: top1 `True`, top3 `True`
- confidence/不确定性: `0.8274` / `0.1471`
- support/counter: `0.6424` / `0.0`
- ablation: top1 `1.0`, top3_overlap `1.0`
- 鲁棒性： missing_top1 `True`, noise_top1 `True`
- baseline_top1_changed: `False`, baseline_top3_overlap `1.0`
- 图： 节点 `57`, 边 `128`, support_边 `72`, counter_边 `18`
- 动作策略风险： baseline `0.0` / T-CEGR `0.0448` / frontier `0.0938`
- 动作风险： baseline `0.15` / T-CEGR `0.15` / frontier `0.15`
- 期望 MTTR saving: baseline `43.1` / T-CEGR `40.56` / frontier `38.99` minutes
- 审批命中： baseline `1.0` / T-CEGR `1.0` / frontier `1.0`; frontier_pareto_actions `3`
- 关键证据路径: kpi:0.1716; config:0.1248; knowledge:0.088
- 下一步取证项：采集 UPF CPU、N6 队列、GTP-U 丢包和 PDU 会话成功率指标。; 确认 UPF 选择、N6 QoS 或用户面路由变更是否处于活动状态。; 保留最近一次健康参数快照，用于回滚对比。
- EIG 主动取证项：`correlate_alarms` 增益=0.2285 成本=0.22; `correlate_alarms` 增益=0.2285 成本=0.22; `correlate_changes_with_incident` 增益=0.2075 成本=0.28
