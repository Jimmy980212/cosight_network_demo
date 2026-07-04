# NetSight-CoPilot 通信网络智能诊断报告

## 1. 诊断对象

- 场景编号：`CASE-5G-SPEED-DROP-001`
- 区域：`南京鼓楼区`
- 小区：`NJ-GL-001-5G-01`
- 站点：`NJ-GL-001`
- 故障发生点：`2026-06-17 10:00:00`
- 时间窗口：`2026-06-17 09:30:00` 至 `2026-06-17 10:30:00`
- 业务：`5G eMBB`
- 数据模式：`synthetic`
- 数据来源系统：`network_demo_json`
- 数据集：`action_policy, alarm_events, business_impact, config_snapshots, fault_cases, kpi_samples, tickets, topology`
- 合成回退：`False`

## 2. 执行结论

首要根因：**传输汇聚链路拥塞，诱因为临时流量迁移/割接变更**，置信度 `0.8564`。

建议优先执行：优先回滚或重平衡 PTN-NJ-GL-AGG-01 上 VLAN 5101 的临时迁移流量，必要时切换保护路径或扩容。 完成后按验证指标复测，并保留回退证据。

## 3. 诊断 DAG

- `identify` 识别受影响对象与时间窗；依赖：无
- `kpi` KPI 与基线异常分析；依赖：identify
- `alarm` 告警时间线与关联分析；依赖：identify
- `topology` 拓扑服务链与劣化路径分析；依赖：identify
- `config` 配置变更与割接风险分析；依赖：identify
- `ticket` 投诉工单与维护单时间对齐；依赖：identify
- `knowledge` 历史案例与处置知识检索；依赖：kpi, alarm, topology, config, ticket
- `tcegr` T-CEGR 时序因果证据图推理与反事实消融；依赖：knowledge
- `active_probe` 主动取证（Active Evidence Probe） / EIG 主动取证推荐；依赖：tcegr, impact
- `rca` 多证据融合根因排序；依赖：kpi, alarm, topology, config, ticket, knowledge, tcegr
- `impact` 业务影响与 SLA 风险评估；依赖：rca
- `action` 生成处置、回退与验证方案；依赖：rca, impact, active_probe
- `governance` 动作治理与审批边界校验；依赖：action
- `decision_frontier` 决策前沿（Decision Frontier） 多目标动作排序；依赖：governance
- `handoff` 生成 NOC 工单、审批与验证交接包；依赖：decision_frontier
- `report` 生成闭环报告与演示看板；依赖：handoff

## 4. 多角色协同轨迹

- **NOC 规划者**：状态=`ok`；DAG=`identify`；tools=`internal`；tool_calls=`0`；生成通信网络诊断 DAG，并定义并行取证、RCA、治理、交接和报告节点。
- **证据 Collector**：状态=`ok`；DAG=`kpi, alarm, topology, config, ticket`；tools=`network_kpi_mcp, network_alarm_mcp, network_topology_mcp, network_config_mcp, network_ticket_mcp`；tool_calls=`17`；并行采集 KPI、告警、拓扑、配置、工单/投诉证据并保留来源元数据。
- **知识检索者**：状态=`ok`；DAG=`knowledge`；tools=`network_knowledge_mcp`；tool_calls=`5`；检索历史案例、处置剧本、诊断规则和下一步 取证项 建议。
- **T-CEGR 时序因果证据图推理器（时序因果证据图推理器（Temporal 因果证据图 Reasoner））**：状态=`ok`；DAG=`tcegr, rca`；tools=`network_causal_mcp`；tool_calls=`5`；构建类型化时序因果证据图，对 RCA 候选排序，运行反事实消融，并推荐下一步取证。
- **主动取证（Active Evidence Probe） / EIG 规划器**：状态=`ok`；DAG=`active_probe`；tools=`network_causal_mcp`；tool_calls=`5`；按期望信息增益（Expected Information Gain）、不确定性降低、业务风险和取证成本，对下一批 MCP 证据调用排序。
- **RCA 分析师**：状态=`ok`；DAG=`rca`；tools=`internal`；tool_calls=`0`；输出首要根因 `传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`，并给出候选排序、反证和置信度。
- **业务 影响 Analyst**：状态=`ok`；DAG=`impact`；tools=`network_impact_mcp`；tool_calls=`5`；量化影响用户、SLA 风险、业务优先级、MTTR 节省和客户沟通口径。
- **动作 Governor**：状态=`ok`；DAG=`action, governance`；tools=`network_policy_mcp`；tool_calls=`1`；校验动作风险、审批边界、维护窗口、回退前置条件和审计要求。
- **决策前沿（Decision Frontier） Optimizer**：状态=`ok`；DAG=`decision_frontier`；tools=`network_causal_mcp`；tool_calls=`5`；按置信度、SLA 风险、动作风险、可回滚性、审批成本、证据缺口和误派风险的 Pareto 目标，对受治理动作排序。
- **NOC 交接 Coordinator**：状态=`ok`；DAG=`handoff`；tools=`internal`；tool_calls=`0`；生成并提交工单草稿、审批请求、人工派单、客户说明、验证计划和审计包。
- **验证闭环协调者**：状态=`ok`；DAG=`handoff, report`；tools=`internal`；tool_calls=`0`；生成处置后复测任务、关单条件、owner 确认要求和审计回写摘要。
- **NOC 回执 Reconciler**：状态=`skipped`；DAG=`handoff, report`；tools=`internal`；tool_calls=`0`；接收或回放外部工单、审批、执行和复测回执，推进 closeout 状态。
- **报告 Writer**：状态=`ok`；DAG=`report`；tools=`internal`；tool_calls=`0`；汇总结构化 JSON、Markdown 报告、HTML 看板、trace 和 scorecard 所需指标。

## 5. 根因候选排序

### 传输汇聚链路拥塞，诱因为临时流量迁移/割接变更

- 置信度：`0.8564`
- 证据强度：`strong`
- 影响范围：`{"primary_ne": "PTN-NJ-GL-AGG-01", "service_vlan": "5101", "impacted_services": 2, "cell_id": "NJ-GL-001-5G-01"}`
- 处置建议：优先回滚或重平衡 PTN-NJ-GL-AGG-01 上 VLAN 5101 的临时迁移流量，必要时切换保护路径或扩容。
- 回退方案：若临时迁移策略仍在执行，按维护窗口回退相邻接入环流量；回退前保留当前链路负载、告警和丢包快照。
- 关键证据：
  - KPI 同窗出现 backhaul_latency_ms 与 packet_loss_pct 显著升高
  - 同窗口命中传输丢包与时延告警
  - 拓扑服务链存在 degraded/congested 传输链路
  - 配置/变更记录显示业务 VLAN 5101 存在临时迁移或路径调整
  - 受影响服务链经过 PTN-NJ-GL-AGG-01
  - 工单时间与故障窗口对齐
  - 历史案例 HIST-20260512-003 与当前症状相似，根因为 临时流量迁移使汇聚链路过载。，相似度 1.0
  - 历史案例 HIST-20260615-018 与当前症状相似，根因为 临时流量迁移使共享汇聚上联过载。，相似度 1.0
  - 知识库存在 transport_congestion 的标准处置剧本和回退方案
  - 知识库存在 transport_congestion 的标准处置剧本和回退方案
- 验证指标：
  - packet_loss_pct < 0.1
  - backhaul_latency_ms < 10
  - dl_throughput_mbps > 250

### 无线参数配置异常

- 置信度：`0.6471`
- 证据强度：`medium`
- 影响范围：`{"primary_ne": "gNB-NJ-GL-001", "cell_id": "NJ-GL-001-5G-01"}`
- 处置建议：当前不建议优先改无线参数；仅在传输侧恢复后仍异常时进入参数核查流程。
- 回退方案：所有无线参数调整必须基于快照回滚。
- 关键证据：
  - 故障窗口内存在变更记录
  - 变更内容涉及流量迁移或 VLAN 5101
  - 配置快照或变更记录显示切换/移动性参数调整
- 验证指标：
  - rrc_success_rate_pct > 98.5
  - handover_success_rate_pct > 97.5

### 无线干扰或无线质量劣化

- 置信度：`0.6211`
- 证据强度：`medium`
- 影响范围：`{"primary_ne": "gNB-NJ-GL-001", "cell_id": "NJ-GL-001-5G-01"}`
- 处置建议：传输侧恢复后复核无线侧；若 KPI 仍异常，再执行负载均衡、干扰排查和邻区参数核查。
- 回退方案：无线侧临时优化动作需保留参数快照，若吞吐和接入指标未改善，恢复原参数。
- 关键证据：
  - PRB 利用率异常升高
  - CQI/SINR 下滑，存在无线质量劣化信号
  - 存在 RAN 侧 PRB/CQI 告警
  - 用户投诉感知与无线小区对象匹配
  - 但传输链路证据更强，纯无线根因优先级下调
  - 历史案例 HIST-20260528-011 与当前症状相似，根因为 外部干扰在忙时影响目标扇区。，相似度 0.54
- 验证指标：
  - prb_utilization_pct < 75
  - sinr_avg_db > 15
  - cqi_avg > 9

### 切换参数变更导致移动性指标劣化

- 置信度：`0.6159`
- 证据强度：`strong`
- 影响范围：`{"primary_ne": "PTN-NJ-GL-AGG-01", "cell_id": "NJ-GL-001-5G-01"}`
- 处置建议：核查并回滚最近的切换参数调整，重点复核 handover_margin、time-to-trigger、A3 offset 与邻区关系。
- 回退方案：按变更单恢复故障前切换参数快照，回滚后连续两个采样周期观察切换成功率和掉线率。
- 关键证据：
  - 切换成功率相对基线显著下降
  - 掉线率在同一窗口显著升高
  - 故障前存在切换参数或 time-to-trigger 调整
  - 存在传输劣化证据，移动性根因优先级下调
- 验证指标：
  - handover_success_rate_pct > 97.5
  - drop_rate_pct < 0.4
  - rrc_success_rate_pct > 98.5

### 告警抑制导致小区退服漏告警

- 置信度：`0.5624`
- 证据强度：`medium`
- 影响范围：`{"primary_ne": "PTN-NJ-GL-AGG-01", "cell_id": "NJ-GL-001-5G-01", "impacted_services": 2}`
- 处置建议：优先恢复标准告警升级和心跳告警策略，保留抑制配置、KPI、拓扑和投诉证据，并派无线维护 owner 复核小区服务状态。
- 回退方案：按审批恢复告警抑制前的 alarm_escalation_profile 与 heartbeat_alarm_enabled 配置；退服处理或基站重启动作只生成派单，不自动执行。
- 关键证据：
  - 下行吞吐、RRC 接入或掉线指标出现硬劣化，符合小区退服/准退服症状
  - 拓扑服务链显示 RAN 小区状态异常或退服链路
  - 客户投诉证明该事件已有用户感知影响，不能按低影响告警处理
  - 未发现告警抑制、心跳告警关闭或维护抑制配置证据
- 验证指标：
  - rrc_success_rate_pct > 98
  - dl_throughput_mbps > 220
  - cell_oper_state == enabled
  - 没有被抑制且影响业务的告警

### 核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞

- 置信度：`0.4591`
- 证据强度：`weak`
- 影响范围：`{"primary_ne": "UPF-NJ-MEC-01", "service_vlan": "5101", "impacted_services": 2, "cell_id": "NJ-GL-001-5G-01"}`
- 处置建议：优先核查 UPF-NJ-MEC-01 的用户面 CPU、N6/GTP-U 队列、PDU 会话成功率和 UPF 到数据网路径，必要时执行容量泄载或策略回退审批。
- 回退方案：如故障前存在 N6 QoS、UPF 选择或用户面路由策略变更，先保留会话、CPU、N6 队列和 GTP-U 丢包快照，再按审批回退到上一个健康策略。
- 关键证据：
  - 拓扑服务链存在 N6/GTP-U 或 UPF 用户面 degraded/congested 链路
  - 受影响业务链经过 UPF-NJ-MEC-01，具备跨小区用户面影响风险
  - 工单或投诉时间窗与核心网用户面异常一致
- 验证指标：
  - core_latency_ms < 15
  - upf_cpu_utilization_pct < 75
  - pdu_session_success_rate_pct > 98.5
  - dl_throughput_mbps > 220

### 误告警或低业务影响，建议观察不升级

- 置信度：`0.1628`
- 证据强度：`weak`
- 影响范围：`{"primary_ne": "PTN-NJ-GL-AGG-01", "cell_id": "NJ-GL-001-5G-01", "impacted_services": 2}`
- 处置建议：暂不升级为故障工单或改网处置，保留告警、KPI、拓扑和工单快照，观察 15 分钟并等待复现或用户投诉。
- 回退方案：不执行配置回滚、路由调整或现场派单；若后续出现 KPI 劣化、major/critical 告警或投诉，再按对应根因重新进入闭环。
- 关键证据：
  - 存在实质性劣化、变更、投诉或高等级告警时不得判为误告警
- 验证指标：
  - 15 分钟内无 critical_or_major_alarm
  - dl_throughput_mbps within 10% of baseline
  - packet_loss_pct < 0.1
  - complaint_count == 0

## 6. 冲突消解

- RAN 告警和 PRB/CQI 异常存在，但传输告警、传输 KPI、拓扑链路状态、变更记录在时间和对象上同时命中。
- 因此将传输汇聚链路拥塞排在无线质量、移动性或参数问题之前。
- 无线侧作为次级候选保留，用于传输恢复后的二次复核。
- T-CEGR 结合时序对齐、拓扑路径先验、反证据、证据缺口、业务影响和动作风险因素，对候选根因重新排序。

## 6.1 Counter-证据 Review

### 传输汇聚链路拥塞，诱因为临时流量迁移/割接变更

- 类别：`transport_congestion`
- 可解释性：10个支持信号，1个反证项，2个后续探究。
- 反证：
  - KPI、报警、拓扑、配置、工单、知识融合后未发现任何实质性反证。
- 证据差距/下一步调查：
  - 收集同一服务 VLAN 修复后的数据包丢失、延迟和吞吐量。
  - 确认临时流量迁移或保护倒换是否仍然有效。

### 无线参数配置异常

- 类别：`radio_configuration`
- 可解释性：3个支持信号、1个反证项、2个后续探究。
- 反证：
  - 无线电配置证据弱于 KPI、警报、拓扑和票证相关性。
- 证据差距/下一步调查：
  - 保留最后一次已知良好的参数快照可用于回滚比较。
  - 仅在较高级别的根本原因被驳回后才进入无线电参数修复。

### 无线干扰或无线质量劣化

- 类别：`radio_interference`
- 可解释性：6个支持信号、2个反证项、2个后续探测。
- 反证：
  - 存在传输路径退化，因此纯无线电干扰被降低。
  - 移动性参数的变化为切换/掉落症状提供了更直接的解释。
- 证据差距/下一步调查：
  - 如果传输恢复不能恢复 KPI，则收集干扰扫描和相邻小区负载。
  - 将主要操作后的 SINR/CQI 恢复情况与用户投诉进行比较。

### 切换参数变更导致移动性指标劣化

- 类别：`mobility_parameter`
- 可解释性：4个支持信号、2个反证项、2个后续探测。
- 反证：
  - 事件窗口中没有关联切换或无线电链路故障警报。
  - 传输证据更强大，可以一起解释吞吐量、数据包丢失和延迟。
- 证据差距/下一步调查：
  - 如果移动性 KPI 仍然异常，请检查邻居关系和切换参数快照。
  - 修复后至少在两个采样窗口内验证切换成功率。

### 告警抑制导致小区退服漏告警

- 类别：`alarm_suppressed_outage`
- 可解释性：4个支持信号、1个反证项、2个后续探究。
- 反证：
  - 未发现警报抑制配置文件、心跳禁用或抑制事件。
- 证据差距/下一步调查：
  - 保留证据后恢复或验证标准警报升级配置文件。
  - 确认小区运行状态、心跳报警状态、RRC成功率、重复投诉情况。

### 核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞

- 类别：`core_upf_latency`
- 可解释性：3个支持信号、3个反证项、2个后续调查。
- 反证：
  - 未观察到核心延迟、UPF CPU 或 PDU 会话 KPI 异常。
  - 事件窗口中没有关联 Core/UPF/N6/​​GTP-U 警报。
  - 传输数据包丢失或回程延迟证据比核心用户平面证据更强。
- 证据差距/下一步调查：
  - 收集 UPF CPU、N6 队列、GTP-U 数据包丢失和 PDU 会话成功指标。
  - 确认 UPF 选择、N6 QoS 或用户平面路由更改是否处于活动状态。

### 误告警或低业务影响，建议观察不升级

- 类别：`false_alarm_low_impact`
- 可解释性：1个支持信号，4个反证据项，2个后续调查。
- 反证：
  - 材料 KPI 存在降解，因此不应将其作为低影响警报处理。
  - 高严重性或多域警报与事件窗口相关。
  - 存在降级的服务链路径或相关变更记录。
  - 客户投诉或匹配的事件通知单表明用户可见的影响。
- 证据差距/下一步调查：
  - 在创建所有者工单之前继续进行短窗口 KPI 和警报观察。
  - 仅当出现 KPI 降级、主要/关键警报、降级路径或投诉时升级。


## 6.2 T-CEGR 时序因果证据图推理器（时序因果证据图推理器（Temporal 因果证据图 Reasoner））

- 算法：`T-CEGR` / `Temporal Causal Evidence Graph Reasoner`
- 公式：`score = 0.36*baseline + 0.34*domain_support + 0.09*temporal_alignment + 0.08*topology_prior + 0.06*business_impact - 0.06*counter_evidence - 0.04*evidence_gap - 0.025*action_risk`
- 因果图：节点=`53`，边=`124`，support_边=`72`，counter_边=`14`
- 前1名：`传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`；类别=`transport_congestion`；置信度=`0.8564`；不确定性=`0.1668`
- 支撑位/反位/缺口：`0.6926` / `0.0` / `0.08`
- 反事实消融：top1_稳定性=`1.0`，Top3 重合率=`0.8333`
- 基线比较：top1_changed=`False`，Top3 重合率=`0.6667`
- 主要证据路径：
  - 域=`kpi`，贡献=`0.1716`，类型=`supports`，原因=匹配的KPI指标：backhaul_latency_ms，dl_throughput_mbps，packet_loss_pct
  - 域=`config`，贡献=`0.1248`，类型=`supports`，原因=配置/变更文本相似度已评分
  - 域=`topology`，贡献=`0.1088`，类型=`supports`，原因=degraded_links=2，category_path_hits=2
  - 域=`knowledge`，贡献=`0.088`，类型=`supports`，原因=matched_cases=2，剧本=2
  - 域=`alarm`，贡献=`0.084`，类型=`supports`，原因=警报域={'RAN'：2，'传输'：2}
- 领域贡献：
  - `kpi`：`0.1716`
  - `config`：`0.1248`
  - `topology`：`0.1088`
  - `knowledge`：`0.088`
  - `alarm`: `0.084`
  - `ticket`：`0.0476`
  - `business_impact`：`0.0287`
  - `guardrails`: `0.0148`
  - `verification`：`0.0132`
  - `action_governance`: `0.0102`
  - `receipt`：`0.0009`
- 下一个探测器：
  - `transport_congestion`：收集同一服务 VLAN 修复后的丢包、延迟和吞吐量。 （在 NOC 行动之前减少证据差距惩罚或解决反证据。）
  - `transport_congestion`：确认临时流量迁移或保护倒换是否仍然有效。 （在 NOC 行动之前减少证据差距惩罚或解决反证据。）
  - `radio_configuration`：保留最后一次已知良好的参数快照可用于回滚比较。 （在 NOC 行动之前减少证据差距惩罚或解决反证据。）
  - `radio_configuration`：仅在较高级别的根本原因被驳回后才进入无线电参数修复。 （在 NOC 行动之前减少证据差距惩罚或解决反证据。）
  - `radio_configuration`：检索相似的历史病例、剧本和诊断规则。 （在 NOC 行动之前减少证据差距惩罚或解决反证据。）
- `radio_interference`：如果传输恢复未恢复 KPI，则收集干扰扫描和相邻小区负载。 （在 NOC 行动之前减少证据差距惩罚或解决反证据。）
- production_applicable：`False`

## 6.3 T-CEGR+决策前沿（Decision Frontier） 动作 Ranking

- 算法：`T-CEGR+Decision Frontier`
- production_applicable：`False`
- pareto_frontier_count：`3`； top_action_step：`1`； top_action_score: `0.5434`
- 顶部false_dispatch_risk：`0.0724`；顶部 action_risk_score：`0.15`； expected_mttr_saving_minutes：`33.15`
- human_approval_hit_rate：`1.0`； avg_false_dispatch_risk：`0.1657`
- 帕累托前沿行动：
  - 步骤 `1` 观察/低：分数=`0.5434`，false_dispatch=`0.0724`，approval_required=`False`
  - 步骤 `3` 观察/低：分数=`0.5434`，false_dispatch=`0.0724`，approval_required=`False`
  - 步骤 `4` 观察/低：分数=`0.5434`，false_dispatch=`0.0724`，approval_required=`False`

## 7. 历史案例与处置知识

### 相似历史案例

- `HIST-20260512-003` 传输聚合拥塞导致5G吞吐量下降；尺寸`1.0`；所有者：传输团队
- `HIST-20260615-018`共享聚合流量迁移影响多个5G小区；相似度`1.0`；所有者：运输团队
- `HIST-20260528-011`无线电干扰导致CQI/SINR下降和用户吞吐量下降；相似度`0.54`；所有者：无线电优化团队

### 推荐处置剧本

- 责任专业：运输队
- 回退方案：对受影响的VLAN/业务链恢复变更前的传输路径或保护路由。
- 执行步骤：
  - 确认聚合路径上的数据包丢失、回程延迟和服务链降级。
  - 检查流量迁移、维护或保护倒换是否改变了VLAN路径。
  - 保留警报、KPI 和链路负载快照后回滚或重新平衡临时流量迁移。
  - 在结束事件之前至少观察两个采样周期的 KPI 恢复情况。
- 风险提示：
  - 避免在清除传输障碍之前更改无线电参数。
  - 保持维护/变更票据打开，直到 KPI 恢复和投诉稳定得到验证。

### 诊断规则解释

- 规则：传输聚合拥塞规则
- 正向证明：
  - 回程延迟和数据包丢失在同一时间窗口内增加。
  - 传输域警报或降级拓扑链路与受影响的服务链匹配。
  - 维护、迁移或 VLAN 路径更改接近事件时间。
- 反证条件：
  - 正常的传输延迟和数据包丢失削弱了这一根本原因。
  - 没有传输警报的纯 SINR/CQI 降级应路由至无线电质量检查。

## 8. 业务影响与价值评估

- 影响用户估算：`630`，其中 VIP 用户约 `50`。
- 受影响客户/业务：城区商务用户；政务办公接入、商用视频会议。
- SLA 风险：`1.0`，档位：`gold`。
- 风险驱动：
  - 传输汇聚故障可能扩展到多个小区；当业务链证据一致时，应优先处理该类根因。
  - SLA profile 配置 为 gold。
  - Affected users exceed 400.
  - 客户投诉已经可见。
- 业务优先级：`P1`；原因：需要立即进入 NOC bridge 并派发 owner 处理。
- MTTR 价值：人工估算 `55` 分钟，智能体辅助 `15` 分钟，节省 `40` 分钟。
- 客服口径：南京鼓楼区NJ-GL-001-5G-01 周边在 2026-06-17 10:00:00 出现业务质量波动，当前已按 P1 事件由 NOC 协同相关专业处理。初步方向为 transport_congestion，正在执行证据复核、处置和恢复验证。

## 9. 动作治理与安全边界

- 治理结论：仅允许观察类动作自动化；涉及回滚、重路由、参数变更、现场操作的动作必须走 owner 确认、审批或人工执行。
- 动作分级：{"observe": 3, "manual_only": 1}
- 风险分布：{"low": 3, "critical": 1}
- 需审批动作：`1`；人工动作：`1`；允许自动观察动作：`3`；策略阻断：`1`
- 命中维护/故障窗口：MW-20260617-GL-TRANSPORT
- 审计链完整：`True`
- 审计要求：
  - incident_context
  - evidence_snapshot
  - root_cause_ranking
  - policy_decision
  - owner_acknowledgement
  - rollback_plan
  - verification_result
  - customer_statement

## 9.1 NOC 运行安全护栏

- 状态：`ready_for_noc_review`
- 进行/不进行：诊断=`True`、operator_evidence=`False`、external_submission=`False`、auto_execution=`False`、ticket_closure=`False`
- human_takeover_required：`True`；原因：`manual_or_approval_action_pending, operator_evidence_missing, external_receipt_missing, ticket_closure_not_allowed`
- hard_stops：`4`/`8` 触发
- 所有者升级：主要=`传输专业`、noc_bridge_required=`True`、rollback_owner_required=`True`
- 自动化边界：observation_dry_run=`True`、network_change_execution=`False`、non_automatable_actions=`2`
- 验证验收：计划=`9`、通过=`0`、失败=`0`、ticket_closure_allowed=`False`
- 触发硬停止：
  - `operator_evidence_missing` 严重性 = `error` 所有者 = `operator-data-owner` 操作 = 提供真实的集成配置文件和经过清理的 OSS/NMS/CMDB/票据样本。
  - `external_receipt_missing` 严重性=`error` 所有者=`noc-ticket-owner` 操作=在关闭之前附加外部工作订单、批准、执行和验证收据。
  - `manual_or_approval_action_pending` 严重性 = `error` 所有者 = `noc-bridge` 操作 = 将风险、批准或手动操作路由到 NOC 桥和所有者接管。
  - `verification_failed_or_missing` 严重性 = `error` 所有者 = `verification-owner` 操作 = 保持票据打开状态，直到所有验证检查点通过并且收据得到核对。
- 所需的外部证据：
  - `real_operator_profile` 就绪=`False` 所有者=`operator-integration-owner`
  - `sanitized_operator_samples` 就绪=`False` 所有者=`operator-data-owner`
  - `external_noc_receipts` 就绪=`False` 所有者=`noc-ticket-owner`
  - `noc_expert_feedback` 就绪=`False` 所有者=`noc-domain-expert`
  - `pilot_authorization` 就绪=`False` 所有者=`pilot-sponsor`

## 9.2 事件证据图（Incident Evidence Graph）

- 架构：`incident_evidence_graph.v1`
- 状态：`ready`
- 图大小：节点=`77`，边=`152`，域=`15`
- 链对象：root_causes=`7`，操作=`4`，work_orders=`4`，验证=`9`
- 反证据边缘：`28`； receipt_applied: `False`
- 进行/不进行：multi_domain=`True`、rca_可解释性=`True`、closed_loop_chain=`True`、receipt_reconciliation=`False`
- 生产所需的运营商证据：`True`
- 域：`action_governance, alarm, business_impact, config, context, counter_evidence, guardrail, handoff, knowledge, kpi, rca, receipt, ticket, topology, verification_closeout`
- 边缘类型：`bounded_by, challenges, closed_by, gates_closeout, governs, has_evidence, has_hard_stop, has_root_cause_candidate, materialized_as, mitigated_by, needs_probe, prioritizes, reconciled_by, requires_approval, requires_manual_dispatch, supports, updates, verified_by`

## 10. NOC 工单/审批交接包

- 工单草稿：`4`；审批请求：`1`；人工派单：`1`；自动观察 dry-run：`3`；验证点：`9`
- 交接投递：mode=`local_json`；状态=`ok`；submitted=`20`；失败=`0`
- 本地 outbox：`D:\tmp\Co-Sight-Co-Sight-Claw\network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001`
- 客户说明状态：`ready`；优先级：`P1`
- 客户说明口径：南京鼓楼区NJ-GL-001-5G-01 周边在 2026-06-17 10:00:00 出现业务质量波动，当前已按 P1 事件由 NOC 协同相关专业处理。初步方向为 transport_congestion，正在执行证据复核、处置和恢复验证。
- 工单草稿：
  - `WO-CASE-5G-SPEED-DROP-001-01` [observation/queued_observation] owner=传输专业 target=PTN-NJ-GL-AGG-01 risk=low
  - `WO-CASE-5G-SPEED-DROP-001-02` [policy_review/blocked_for_manual_review] owner=传输专业 target=PTN-NJ-GL-AGG-01 risk=critical
  - `WO-CASE-5G-SPEED-DROP-001-03` [observation/queued_observation] owner=监控值班 target=NJ-GL-001-5G-01 risk=low
  - `WO-CASE-5G-SPEED-DROP-001-04` [observation/queued_observation] owner=无线优化 target=NJ-GL-001-5G-01 risk=low
- 审批请求：
  - `APR-CASE-5G-SPEED-DROP-001-02` -> `WO-CASE-5G-SPEED-DROP-001-02`；状态：blocked_for_manual_review；路线：NOC bridge, 传输专业, 值班长, 网络变更委员会
- 人工派单：
  - `DISP-CASE-5G-SPEED-DROP-001-02` owner=传输专业 target=PTN-NJ-GL-AGG-01；仅生成派单与审批材料，智能体不得自动执行该动作。
- 审计包：`AUD-CASE-5G-SPEED-DROP-001`；状态：`ready`

## 11. 复测关单与审计回写

- 关单状态：`pending_manual_owner_execution`；自动关单安全：`False`；审计回写就绪：`True`
- 复测结果任务：`9`；关单动作：`4`；人工/审批动作：`1`
- 复测状态分布：`{"ready_for_post_action_collection": 6, "waiting_manual_execution_result": 3}`
- 审计回写：packet=`AUD-CASE-5G-SPEED-DROP-001`；状态=`awaiting_verification_evidence`；submission=`ok`/local_json
- 复测任务预览：
  - `VR-CASE-5G-SPEED-DROP-001-01` checkpoint=`VERIFY-CASE-5G-SPEED-DROP-001-01` owner=监控值班 状态=ready_for_post_action_collection
  - `VR-CASE-5G-SPEED-DROP-001-02` checkpoint=`VERIFY-CASE-5G-SPEED-DROP-001-02` owner=监控值班 状态=ready_for_post_action_collection
  - `VR-CASE-5G-SPEED-DROP-001-03` checkpoint=`VERIFY-CASE-5G-SPEED-DROP-001-03` owner=监控值班 状态=waiting_manual_execution_result
  - `VR-CASE-5G-SPEED-DROP-001-04` checkpoint=`VERIFY-CASE-5G-SPEED-DROP-001-04` owner=监控值班 状态=waiting_manual_execution_result
  - `VR-CASE-5G-SPEED-DROP-001-05` checkpoint=`VERIFY-CASE-5G-SPEED-DROP-001-05` owner=监控值班 状态=waiting_manual_execution_result

### 外部回执回放

- 回执状态：`skipped`；模式：`disabled`；应用回执：`0`；回执后关单状态：`None`

## 12. MCP 取证摘要

- `network_kpi_mcp`：可用，工具数 `5`
- `network_alarm_mcp`：可用，工具数 `5`
- `network_topology_mcp`：可用，工具数 `5`
- `network_config_mcp`：可用，工具数 `5`
- `network_ticket_mcp`：可用，工具数 `5`
- `network_knowledge_mcp`：可用，工具数 `5`
- `network_impact_mcp`：可用，工具数 `5`
- `network_policy_mcp`：可用，工具数 `5`
- `network_causal_mcp`：可用，工具数 `7`

## 13. 闭环动作

1. [observe/low] 核查 PTN-NJ-GL-AGG-01 上相关业务 VLAN 的临时迁移流量、链路利用率、丢包和时延。
   - owner：传输专业；priority：P1；target：PTN-NJ-GL-AGG-01
   - 需审批：`False`；允许自动执行：`True`；策略阻断：`False`
   - 验证：确认故障对象与时间窗匹配, 确认首要证据链成立
   - 回退前置条件：
     - 确认当前临时迁移或保护倒换仍在生效。
     - 确认回退路径容量足够且无 主动 critical 告警。
     - 记录回退前后的 KPI 与告警快照。
   - 策略原因：
     - 动作类型 `observe`：非侵入式证据采集、监控和动作后观察。
     - 根因类别 `transport_congestion` 使用 owner `传输专业` 的策略。
     - 命中维护/故障窗口：MW-20260617-GL-TRANSPORT
2. [manual_only/critical] 优先回滚或重平衡 PTN-NJ-GL-AGG-01 上 VLAN 5101 的临时迁移流量，必要时切换保护路径或扩容。
   - owner：传输专业；priority：P1；target：PTN-NJ-GL-AGG-01
   - 需审批：`True`；允许自动执行：`False`；策略阻断：`True`
   - 验证：packet_loss_pct < 0.1, backhaul_latency_ms < 10, dl_throughput_mbps > 250
   - 回退前置条件：
     - 确认当前临时迁移或保护倒换仍在生效。
     - 确认回退路径容量足够且无 主动 critical 告警。
     - 记录回退前后的 KPI 与告警快照。
   - 策略原因：
     - 动作类型 `manual_only`：高风险现场或网络变更动作，在本演示中必须保持人工执行。
     - 根因类别 `transport_congestion` 使用 owner `传输专业` 的策略。
     - 命中维护/故障窗口：MW-20260617-GL-TRANSPORT
     - 当前窗口阻止该动作类型，必须改为派单或审批后人工执行。
     - 该动作不得由智能体自动执行，需要 owner 确认或 NOC bridge 审批。
3. [observe/low] 处置后观察 15 分钟，持续采集 KPI、告警、业务链状态。
   - owner：监控值班；priority：P1；target：NJ-GL-001-5G-01
   - 需审批：`False`；允许自动执行：`True`；策略阻断：`False`
   - 验证：无新增 critical 传输告警, 投诉量不再增加
   - 回退前置条件：
     - 确认当前临时迁移或保护倒换仍在生效。
     - 确认回退路径容量足够且无 主动 critical 告警。
     - 记录回退前后的 KPI 与告警快照。
   - 策略原因：
     - 动作类型 `observe`：非侵入式证据采集、监控和动作后观察。
     - 根因类别 `transport_congestion` 使用 owner `传输专业` 的策略。
     - 命中维护/故障窗口：MW-20260617-GL-TRANSPORT
4. [observe/low] 若传输恢复后无线 KPI 仍异常，进入无线干扰、容量和参数复核流程。
   - owner：无线优化；priority：P1；target：NJ-GL-001-5G-01
   - 需审批：`False`；允许自动执行：`True`；策略阻断：`False`
   - 验证：PRB/CQI/SINR 指标恢复, RRC/切换成功率恢复
   - 回退前置条件：
     - 确认当前临时迁移或保护倒换仍在生效。
     - 确认回退路径容量足够且无 主动 critical 告警。
     - 记录回退前后的 KPI 与告警快照。
   - 策略原因：
     - 动作类型 `observe`：非侵入式证据采集、监控和动作后观察。
     - 根因类别 `transport_congestion` 使用 owner `传输专业` 的策略。
     - 命中维护/故障窗口：MW-20260617-GL-TRANSPORT

## 13. 验收指标

- `mcp_servers`：9
- `available_tool_count`：47
- `agent_role_count`：13
- `agent_role_ok_count`：12
- `agent_role_skipped_count`：1
- `agent_orchestration_ready`：True
- `evidence_domains`：KPI/告警/拓扑/配置/工单/知识库/业务影响/动作治理/回执/复测/guardrails/T-CEGR
- `has_tcegr_analysis`：True
- `tcegr_causal_graph_ready`：True
- `tcegr_counterfactual_ablation_ready`：True
- `tcegr_explainability_ready`：True
- `tcegr_production_applicable`：False
- `tcegr_top1_category`：transport_congestion
- `tcegr_top1_confidence`：0.8564
- `tcegr_top1_uncertainty`：0.1668
- `tcegr_top1_support_score`：0.6926
- `tcegr_top1_counter_score`：0.0
- `tcegr_score_gap_top1_top2`：0.1952
- `tcegr_ablation_top1_stability_rate`：1.0
- `tcegr_ablation_avg_top3_overlap_rate`：0.8333
- `tcegr_ablation_stable`：False
- `tcegr_baseline_top1_changed`：False
- `tcegr_baseline_top3_overlap_rate`：0.6667
- `tcegr_graph_node_count`：53
- `tcegr_graph_edge_count`：124
- `tcegr_graph_support_edge_count`：72
- `tcegr_graph_counter_evidence_edge_count`：14
- `tcegr_next_probe_count`：6
- `has_active_evidence_probe`：True
- `active_probe_ready`：True
- `active_probe_expected_information_gain_ready`：True
- `active_probe_count`：6
- `active_probe_top_probe_id`：EIG-4-kpi-09
- `active_probe_top_mcp_tool`：`detect_kpi_anomaly`
- `active_probe_top_information_gain`：0.1785
- `active_probe_avg_information_gain`：0.1797
- `active_probe_avg_expected_uncertainty_reduction`：0.165
- `active_probe_production_applicable`：False
- `has_decision_frontier`：True
- `decision_frontier_ready`：True
- `decision_frontier_pareto_action_count`：3
- `decision_frontier_top_action_step`：1
- `decision_frontier_top_action_score`：0.5434
- `decision_frontier_false_dispatch_risk`：0.0724
- `decision_frontier_action_risk_score`：0.15
- `decision_frontier_expected_mttr_saving_minutes`：33.15
- `decision_frontier_human_approval_hit_rate`：1.0
- `decision_frontier_production_applicable`：False
- `root_cause_candidates`：7
- `has_rollback`：True
- `has_verification_kpis`：True
- `has_counter_evidence`：True
- `counter_evidence_candidate_count`：7
- `counter_evidence_total_candidates`：7
- `counter_evidence_coverage_rate`：1.0
- `historical_case_count`：3
- `has_knowledge_cases`：True
- `has_fault_playbook`：True
- `affected_users`：630
- `business_priority`：P1
- `sla_risk`：1.0
- `mttr_saved_minutes`：40
- `has_business_impact`：True
- `has_action_governance`：True
- `governed_action_count`：4
- `approval_required_actions`：1
- `manual_only_actions`：1
- `automation_allowed_actions`：3
- `blocked_by_policy_actions`：1
- `audit_chain_complete`：正确
- `safety_policy_violations`：0
- `has_noc_handoff`：正确
- `handoff_work_order_count`：4
- `approval_request_count`：1
- `manual_dispatch_count`：1
- `automation_dry_run_count`：3
- `customer_update_ready`：正确
- `verification_plan_count`：9
- `audit_packet_ready`：正确
- `has_handoff_submission`：正确
- `handoff_submission_mode`：local_json
- `handoff_submission_status`：ok
- `handoff_submitted_count`：20
- `handoff_failed_count`：0
- `has_verification_closeout`：正确
- `verification_result_count`：9
- `ticket_closeout_action_count`：4
- `audit_packet_update_ready`：正确
- `closeout_state`：pending_manual_owner_execution
- `ready_for_auto_closure`：假
- `has_noc_receipt_replay`：假
- `noc_receipt_replay_mode`：禁用
- `noc_receipt_replay_status`：跳过
- `noc_receipt_applied_count`：0
- `post_receipt_closeout_state`：无
- `post_receipt_ready_for_ticket_closure`：假
- `post_receipt_verification_pass_count`：0
- `post_receipt_verification_fail_count`：0
- `post_receipt_ticket_close_ready_count`：0
- `has_operational_guardrails`：正确
- `guardrail_status`：ready_for_noc_review
- `guardrail_hard_stop_count`：8
- `guardrail_triggered_hard_stop_count`：4
- `guardrail_human_takeover_required`：正确
- `guardrail_diagnosis_ready`：正确
- `guardrail_operator_evidence_ready`：假
- `guardrail_external_submission_allowed`：假
- `guardrail_automated_observation_allowed`：正确
- `guardrail_auto_execution_allowed`：假
- `guardrail_ticket_closure_allowed`：假
- `has_incident_evidence_graph`：正确
- `evidence_graph_node_count`：77
- `evidence_graph_edge_count`：152
- `evidence_graph_domain_count`：15
- `evidence_graph_root_cause_count`：7
- `evidence_graph_action_count`：4
- `evidence_graph_work_order_count`：4
- `evidence_graph_verification_count`：9
- `evidence_graph_counter_evidence_edge_count`：28
- `evidence_graph_closed_loop_ready`：正确
- `evidence_graph_rca_explainability_ready`：正确
- `evidence_graph_receipt_reconciliation_ready`：假
- `evidence_graph_operator_evidence_required_for_production`：正确
- `data_modes`：['合成']
- `source_systems`：['network_demo_json']
- `source_datasets`：['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', '门票', '拓扑']
- `source_fallback_used`：假
- `elapsed_seconds`：27.25
- `platform_actor_runtime_uses_actor_env`：假
- `platform_actor_runtime_override_count`：0