# network_demo 技术方案

## 1. 业务场景分析

### 1.1 目标场景

`network_demo` 面向 5G/LTE 网络运营中心（NOC）的智能排障与受控闭环场景。系统围绕小区速率下降、无线干扰、切换参数异常、传输拥塞、UPF 时延、告警抑制、低影响误告警、企业 SLA 抖动等 10 类可回放场景，演示从告警/工单输入到多源取证、根因研判、处置建议、NOC 交接、回执复测和审计留痕的完整链路。

当前交付边界为：

- `competition_ready=true`
- `controlled_pilot_ready=true`
- `production_applicable=false`

现有数据为按运营商 NOC 字段与流程建模的 synthetic/replay 证据，可用于竞赛展示、方案评审和受控试点准备；在四项生产 blocker 清零前，不应表述为真实生产上线可用。

### 1.2 业务痛点

传统 NOC 排障常见痛点包括：

- 多系统证据割裂：KPI、告警、拓扑、配置、工单、投诉、知识库和回执分散在不同平台，人工串联成本高。
- 根因判断依赖经验：一线值班工程师需要在告警风暴、性能波动和变更记录之间做多跳关联，容易遗漏反证据。
- 派单和处置风险难量化：误派、越权自动化、缺少回退条件、缺少审批证据会放大网络变更风险。
- 复盘链条不完整：诊断依据、动作建议、审批、执行、复测和客户说明如果没有统一审计包，难以复核和沉淀。
- 大模型直接问答不可控：通用 LLM 缺少显式 DAG、工具证据、权限边界和可复现 benchmark，难以满足通信网络运维的安全要求。

### 1.3 用户画像

| 用户角色 | 主要诉求 | network_demo 提供的能力 |
| --- | --- | --- |
| NOC 值班工程师 | 快速定位故障范围、根因和下一步取证 | 多 MCP 并发取证、T-CEGR 根因排序、Active Evidence Probe |
| 专业域工程师 | 判断是否属于本专业域并减少误派 | 证据图、反证据、领域贡献、Decision Frontier 动作排序 |
| 运维主管/值班长 | 控制高风险动作和跨团队协同 | 动作治理、审批请求、人工接管、NOC 交接包 |
| 质量与安全审计人员 | 复盘诊断依据、处置链条和权限边界 | Incident Evidence Graph、审计包、生产门禁和回执链路 |
| 竞赛/评审专家 | 判断方案完整性、创新性和可复现性 | 10 场景 benchmark、DAG/MCP trace、T-CEGR 白皮书和 scorecard |

### 1.4 价值量化

基于当前 `network_demo/docs/scorecard.json`：

- 场景覆盖：10 个网络故障/边界场景。
- P1 场景：5 个。
- 影响用户总量：4771。
- 平均 SLA 风险：0.83。
- 预估 MTTR 节省：346 分钟。
- 诊断准确性：Top1 accuracy = 1.0，Top3 accuracy = 1.0。
- 平均工具调用：33.0 次/场景。
- 平均运行耗时：55.95 秒/场景。
- 安全策略违规：0。

业务价值可以概括为：把“人找证据、凭经验派单、事后补记录”的流程，转化为“智能体并发取证、证据图可解释排序、动作受控、回执复测、审计可追溯”的闭环。

## 2. 技术架构设计

### 2.1 总体架构

`network_demo` 采用 Co-Sight Actor + DAG + MCP 工具群的架构。`NetworkDiagnosisActor` 负责识别通信网络问题并进入 `DiagnosisWorkflow`；工作流通过 9 个本地 MCP server 和 47 个工具读取、关联和治理网络证据；T-CEGR 负责时序因果证据图推理；NOC 交接、回执复测和生产 readiness gate 负责闭环和安全边界。

核心模块分工：

- `network_demo/diagnosis/`：诊断工作流、评分、T-CEGR、EIG 主动探测、Decision Frontier、NOC 交接、回执收尾、guardrails 和事件证据图。
- `network_demo/mcp_servers/`：本地 MCP 工具服务器，封装 KPI、告警、拓扑、配置、工单、知识、影响、策略和因果推理能力。
- `network_demo/data/`：10 场景目录和 synthetic/replay 数据集。
- `network_demo/workflows/network_diagnosis_workflow.json`：显式 DAG、并发、分支、回溯、MCP 调用和生产门禁配置。
- `network_demo/evaluation/`：benchmark、生产门禁、最终验收、真实性审计和 smoke 脚本。
- `network_demo/docs/`：scorecard、白皮书、驾驶舱、提交材料和验证报告。

### 2.2 智能体角色分工

当前 scorecard 显示平均 13 类诊断角色参与编排，覆盖输入归一化、证据收集、根因排序、反证据检查、主动取证、动作治理、NOC 交接、复测收尾和审计输出。角色分工如下：

| 角色 | 责任 |
| --- | --- |
| NetworkDiagnosisActor | 识别网络排障任务，触发通信网络诊断工作流 |
| Incident Intake | 标准化告警、工单、投诉、场景和时间窗口 |
| KPI Analyst | 查询 KPI、基线和异常指标 |
| Alarm Correlator | 构建告警时间线并做告警关联 |
| Topology Reasoner | 分析小区、链路、网元依赖和影响路径 |
| Config Change Analyst | 比较配置快照和故障窗口内变更 |
| Ticket/Complaint Analyst | 关联投诉、工单和维护记录 |
| Knowledge Retriever | 检索历史案例、处置剧本和诊断规则 |
| Business Impact Analyst | 量化影响用户、SLA 风险和优先级 |
| T-CEGR Reasoner | 构建时序因果证据图并重排根因 |
| Active Probe Planner | 基于 Expected Information Gain 选择下一步取证 |
| Decision Frontier Planner | 对动作做多目标排序和 Pareto 筛选 |
| NOC Handoff & Audit | 生成工作单、审批、复测、客户说明和审计包 |

### 2.3 DAG 流程图

```mermaid
flowchart TD
    A["告警/工单/投诉/场景输入"] --> B["NetworkDiagnosisActor"]
    B --> C["Incident Intake 标准化"]
    C --> D{"并发多源取证"}
    D --> E["KPI MCP"]
    D --> F["Alarm MCP"]
    D --> G["Topology MCP"]
    D --> H["Config MCP"]
    D --> I["Ticket MCP"]
    D --> J["Knowledge MCP"]
    D --> K["Impact MCP"]
    E --> L["证据归一化与候选根因生成"]
    F --> L
    G --> L
    H --> L
    I --> L
    J --> L
    K --> L
    L --> M["T-CEGR 时序因果证据图排名"]
    M --> N["反事实消融与反证据检查"]
    N --> O["Active Evidence Probe / Expected Information Gain"]
    O --> P["Decision Frontier 动作排序"]
    P --> Q["Network Policy MCP 权限与风险校验"]
    Q --> R{"是否允许自动执行"}
    R -->|否，当前默认| S["NOC 交接包/审批/人工接管"]
    R -->|仅观察或 dry-run| T["受控观察/自动化试运行"]
    S --> U["回执 replay / 复测 / 关单条件"]
    T --> U
    U --> V["Incident Evidence Graph 审计包"]
    V --> W["Production Readiness Gate"]
    W --> X["competition_ready / controlled_pilot_ready / production_applicable=false"]
```

### 2.4 工具集成方案

当前 `config/mcp_server_config.json` 配置 9 个 MCP server，scorecard 统计可用工具数为 47：

| MCP server | 工具定位 |
| --- | --- |
| `network_kpi_mcp` | KPI 查询、基线对比、异常检测、劣化小区排序 |
| `network_alarm_mcp` | 活动/历史告警查询、告警时间线和告警关联 |
| `network_topology_mcp` | 小区拓扑、业务链路、网元依赖、影响范围和劣化路径 |
| `network_config_mcp` | 配置快照、配置差异、变更记录和风险变更关联 |
| `network_ticket_mcp` | 投诉/维护工单、派单动作和恢复验证建议 |
| `network_knowledge_mcp` | 历史案例、处置剧本、诊断规则和下一步取证建议 |
| `network_impact_mcp` | 影响用户、SLA 风险、业务优先级、MTTR 节省和客户说明 |
| `network_policy_mcp` | 动作风险、审批边界、维护窗口、回退前置条件和审计要求 |
| `network_causal_mcp` | T-CEGR 图构建、根因重排、反事实消融、next probes、baseline 对比和 Decision Frontier |

这些工具通过 DAG 编排进入同一个 incident evidence graph，避免智能体只给结论而无法追溯证据来源。

## 3. 核心算法说明

### 3.1 任务分解策略

系统把 NOC 排障任务拆成“输入理解 -> 多源证据获取 -> 候选根因生成 -> 时序因果排序 -> 主动补证 -> 动作治理 -> 交接闭环 -> 审计门禁”八个阶段：

1. 输入理解：识别故障时间、位置、业务、告警、投诉和工单上下文。
2. 并发取证：调用 KPI、告警、拓扑、配置、工单、知识库和业务影响工具。
3. 候选生成：基于 baseline scoring 生成候选根因和 Top3。
4. T-CEGR 重排：构建类型化时间因果证据图，融合支持证据、反证据、时间对齐和拓扑先验。
5. 反事实消融：逐个移除证据域，检验 Top1 稳定性和 Top3 重叠。
6. EIG 主动取证：按信息增益、成本、业务风险和不确定性选择下一步取证。
7. Decision Frontier：对候选处置动作做风险、收益、审批和可逆性多目标排序。
8. 闭环审计：生成 NOC 交接、复测计划、客户说明、审计包和 readiness gate。

### 3.2 智能体协作机制

智能体协作不是单轮提示词问答，而是显式 DAG + 工具调用 + 证据产物的协作机制：

- 规划层决定网络问题应由 `NetworkDiagnosisActor` 处理，而不是通用任务 Actor。
- 工作流层将多源取证分发到 MCP 工具，形成可复现 trace。
- 推理层把工具结果写入证据结构，供 T-CEGR、EIG 和 Decision Frontier 使用。
- 治理层对动作建议进行权限、审批、维护窗口、回退条件和人工接管检查。
- 审计层生成 incident evidence graph、NOC outbox、回执、复测和 scorecard 证据。

`network_demo/docs/platform_demo_entry_trace.json` 当前显示平台入口检查通过：网络 Actor 被选中、DAG 存在、MCP 工具调用存在、Decision Frontier 被调用、actor role trace 存在，且 `production_applicable=false` 保持为真。

### 3.3 T-CEGR 根因排序

T-CEGR（Temporal Causal Evidence Graph Reasoner）使用类型化节点和边构建时序因果证据图。节点覆盖事件、候选根因、KPI、告警、拓扑、配置、工单、知识、业务影响、动作治理、回执、验证、guardrails、反证据和证据差距；边覆盖支持、矛盾、时间对齐、拓扑先验、业务影响、行动风险、回执确认和验证确认。

核心评分思想为：

```text
score =
  0.36 * baseline_score
  + 0.34 * domain_support
  + 0.09 * temporal_alignment
  + 0.08 * topology_path_prior
  + 0.06 * business_impact
  - 0.06 * counter_evidence
  - 0.04 * evidence_gap
  - 0.025 * action_risk
```

当前 T-CEGR benchmark 指标：

- `algorithm=T-CEGR`
- `algorithm_name=Temporal Causal Evidence Graph Reasoner`
- 场景数：10。
- Top1 accuracy：1.0。
- Top3 accuracy：1.0。
- counter evidence coverage：1.0。
- ablation Top1 stability：1.0。
- ablation Top3 overlap：0.9722。
- 平均图节点数：58.0。
- 平均图边数：129.1。
- 平均 next probes：6.0。

### 3.4 Active Evidence Probe / Expected Information Gain

Active Evidence Probe 用 Expected Information Gain 对下一步取证排序，目标是在最小成本下减少根因不确定性。排序考虑：

- 当前候选根因不确定性。
- 证据缺口大小。
- 业务风险。
- 排名熵。
- 取证成本。
- 可调用 MCP 工具。

当前 benchmark 显示：

- `active_probe_algorithm=Active Evidence Probe / Expected Information Gain`
- active probe ready rate：1.0。
- mean EIG information gain：0.2037。
- mean expected uncertainty reduction：0.1872。

### 3.5 Decision Frontier 优化算法

Decision Frontier 在根因排序之后对动作建议做多目标优化。它不是直接授权执行，而是为 NOC 审核提供可解释排序。优化目标包括：

- 最大化根因置信度和 SLA 风险覆盖。
- 最大化预期 MTTR 节省。
- 最大化动作可逆性。
- 最小化误派风险、行动风险、审批成本和证据缺口。
- 保持高风险动作人工审批或人工执行。

当前 benchmark 对比：

| 指标 | baseline action policy | T-CEGR action policy |
| --- | ---: | ---: |
| 平均误派风险 | 0.1253 | 0.0864 |
| 平均动作风险 | 0.462 | 0.15 |
| 平均预期 MTTR 节省/场景 | 27.038 分钟 | 27.857 分钟 |
| 人工审批命中率 | 0.7 | 1.0 |

这说明 T-CEGR + 动作治理在不提升自动执行权限的前提下，降低了误派和动作风险，并改善了审批命中。

## 4. 可信安全设计

### 4.1 数据保护措施

当前系统的数据保护策略是“合成/重播优先、真实接入前强门禁”：

- 演示数据来自 `network_demo/data/` 的 synthetic/replay 数据集，不包含真实生产凭据。
- real API 接入通过 profile、sample mapping、receipt sample 和 expert feedback 做显式验证。
- 默认不把本地 replay 回执当成真实 NOC 关单证据。
- 生产化前必须提供脱敏 OSS/NMS/CMDB/ticket 样例，并通过 schema、字段映射和合同检查。
- 运行输出默认写入 `network_demo/runtime_runs/`，不覆盖规范 `network_demo/docs/*.json`，除非显式 promote。

### 4.2 权限控制方案

系统采用动作分级和硬停止机制：

- 默认允许：只读证据收集、报告生成、本地 JSON 交接、自动化 dry-run、回执 replay。
- 默认阻止：外部 NOC 提交、自动执行高风险改网、自动回滚/重路由/参数更新、无外部回执关单。
- 高风险动作必须进入人工审批、维护窗口、回退条件和审计要求检查。
- 当前 scorecard 显示 `guardrail_external_submission_allowed_count=0`，`guardrail_auto_execution_allowed_count=0`，`safety_policy_violations=0`。

### 4.3 审计日志机制

审计机制以 Incident Evidence Graph 为核心，记录：

- incident 输入、时间窗口、业务影响和标准化上下文。
- KPI、告警、拓扑、配置、工单、知识库、影响和策略证据。
- 候选根因、支持证据、反证据、证据缺口和 T-CEGR 排名。
- 动作建议、风险等级、审批请求、人工派单、自动化 dry-run 和回退条件。
- NOC 交接、回执、复测结果、客户说明和审计包更新。

当前 scorecard 中 audit chain pass rate = 1.0，closed-loop governance 中 handoff submitted total = 201，handoff failed total = 0，说明本地演示链路的交接和审计产物是完整可回放的。

### 4.4 生产门禁与 blocker

当前 `network_demo/docs/production_readiness_gate.json` 状态：

- `status=warning`
- `production_applicable=false`
- `competition_ready=true`
- `controlled_pilot_ready=true`
- total checks：46。
- passed：42。
- failed errors：0。
- failed warnings：4。

四项 warning blocker 必须保留在任何上线叙述中：

- `real_operator_profile`：真实或脱敏运营商集成配置文件尚未提供。
- `operator_sample_mapping`：真实/脱敏 OSS、NMS、CMDB、ticket 样例和字段映射尚未验证。
- `noc_receipt_contract_check`：外部 NOC 回执样例尚未证明审批、执行、验证和关单语义。
- `noc_expert_feedback_production`：运营商专家尚未对 RCA、Top3、动作治理、关单和误派风险做生产级复核。

因此，当前系统可以表述为竞赛可演示、受控试点准备就绪，但不能表述为真实生产系统已上线可用。

## 5. 性能评估报告

### 5.1 测试环境配置

当前评估基于仓库内可复现脚本和本地证据文件：

- 运行目录：`D:\tmp\cosight_network_demo_publish`。
- Python 执行方式：`.venv\Scripts\python.exe -X utf8`。
- 场景数据：`network_demo/data/scenario_catalog.json` 和配套 synthetic/replay 数据。
- 主要评估脚本：
  - `network_demo/evaluation/run_tcegr_algorithm_benchmark.py`
  - `network_demo/evaluation/run_benchmark.py`
  - `network_demo/evaluation/run_production_readiness_gate.py`
  - `network_demo/evaluation/run_final_award_check.py`
  - `npm --prefix network_demo/docs/competition_cockpit test`
- 主要证据输出：
  - `network_demo/docs/scorecard.json`
  - `network_demo/docs/benchmark_report.json`
  - `network_demo/docs/tcegr_algorithm_benchmark.json`
  - `network_demo/docs/production_readiness_gate.json`

### 5.2 基准测试结果

| 维度 | 当前结果 |
| --- | ---: |
| 场景数 | 10 |
| Top1 accuracy | 1.0 |
| Top3 accuracy | 1.0 |
| MCP servers | 9 |
| 可用工具数 | 47 |
| 平均工具调用 | 33.0 次/场景 |
| 平均运行耗时 | 55.95 秒/场景 |
| 平均智能体角色数 | 13.0 |
| T-CEGR counter evidence coverage | 1.0 |
| T-CEGR ablation Top1 stability | 1.0 |
| T-CEGR ablation Top3 overlap | 0.9722 |
| Active Probe ready rate | 1.0 |
| Decision Frontier ready rate | 1.0 |
| 审计链通过率 | 1.0 |
| 安全策略违规数 | 0 |

### 5.3 场景覆盖

当前 10 个场景覆盖无线、传输、核心网、告警治理和企业 SLA 边界：

| 场景 ID | 场景名称 |
| --- | --- |
| `CASE-5G-SPEED-DROP-001` | 5G downlink throughput degradation |
| `CASE-RADIO-INTERFERENCE-002` | Radio interference and quality degradation |
| `CASE-MOBILITY-PARAM-003` | Mobility KPI degradation after parameter change |
| `CASE-NEIGHBOR-MISSING-004` | Neighbor relation change caused border mobility degradation |
| `CASE-RADIO-CAPACITY-005` | Event-hour radio quality and capacity degradation |
| `CASE-TRANSPORT-MULTICELL-006` | Multi-cell transport aggregation congestion |
| `CASE-UPF-LATENCY-007` | Core UPF user-plane latency and N6 congestion |
| `CASE-ALARM-SUPPRESSED-008` | Cell outage hidden by alarm suppression profile |
| `CASE-FALSE-ALARM-009` | Minor RAN alarm with no user-visible impact |
| `CASE-ENTERPRISE-SLA-010` | Enterprise SLA latency jitter on platinum slice |

### 5.4 对比分析

与人工排障相比，`network_demo` 的优势在于并发取证、统一证据图、可解释排序和审计闭环，能够把多系统查证压缩为约 55.95 秒/场景的可复现流程，并给出 NOC 可审核的交接包。

与普通 LLM 问答相比，`network_demo` 的优势在于：

- 使用显式 DAG 和 MCP 工具，不依赖不可追溯的自由生成。
- 使用 T-CEGR 对时序、因果、反证据、证据缺口和行动风险建模。
- 使用 EIG 主动选择下一步取证，而不是一次性给结论。
- 使用 Decision Frontier 将根因置信、业务收益、动作风险和审批成本统一排序。
- 使用 production readiness gate 防止竞赛/演示证据被误表述为生产上线证据。

与 baseline action policy 相比，T-CEGR action policy 将平均误派风险从 0.1253 降至 0.0864，将平均动作风险从 0.462 降至 0.15，并将人工审批命中率从 0.7 提升到 1.0。该改进的前提是保持人工审核和生产门禁，不扩大自动执行权限。

### 5.5 结论

`network_demo` 已形成面向 5G NOC 智能排障的完整技术闭环：Co-Sight Actor 负责入口和角色编排，DAG 负责流程可复现，MCP 工具群负责多源证据接入，T-CEGR/EIG/Decision Frontier 负责可信推理与动作优化，生产 readiness gate 负责安全边界。当前系统适合竞赛展示、方案评审和受控试点准备；生产部署仍依赖 `real_operator_profile`、`operator_sample_mapping`、`noc_receipt_contract_check`、`noc_expert_feedback_production` 四项外部证据闭环。
