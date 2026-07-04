# 基准测试执行摘要

本摘要面向评委解释：NetSight-CoPilot 为什么比人工串联系统更快、比普通 LLM 问答更稳，并且为什么 T-CEGR 是本作品的核心创新点。所有数字来自当前仓库 JSON 产物，不扩大解释为真实生产效果。

当前边界：`production_applicable=false`。数据为 synthetic/replay，但字段、流程、告警、KPI、拓扑、配置、工单、NOC 回执与 事件证据图（Incident Evidence Graph） 均按运营商 NOC 建模。

## 结果快照

| 指标 | 当前结果 | 来源 |
| --- | ---: | --- |
| benchmark 场景 | 10 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Top1 / Top3 | 1.0 / 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 反证据覆盖 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 反事实消融 Top1 稳定性 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 缺失证据鲁棒性 Top1 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 噪声证据鲁棒性 Top1 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 主动取证（Active Evidence Probe） 就绪 率 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Mean EIG 信息 增益 | 0.2037 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Mean 期望 不确定性 降低 | 0.1872 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 决策前沿（Decision Frontier） 就绪 率 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Baseline / T-CEGR 误派 risk | 0.1253 / 0.0864 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| T-CEGR 审批命中 率 | 1.0 | `network_demo/docs/tcegr_algorithm_benchmark.json` |

## 比传统人工排障快在哪里

传统 NOC 排障需要人工在 KPI、告警、拓扑、配置、工单、历史案例和业务影响系统之间来回查证。NetSight-CoPilot 把这些动作放入 Co-Sight DAG：

- `identify` 后并发拉取 KPI、alarm、topology、config、ticket 五类证据。
- 通过 MCP 工具将多系统证据结构化进入 事件证据图（Incident Evidence Graph）。
- T-CEGR 自动给出根因排序、反证和证据缺口。
- 主动取证（Active Evidence Probe）/EIG 直接给下一步取证建议，减少“继续查什么”的沟通时间。
- 决策前沿（Decision Frontier） 将动作、审批、风险和 MTTR 收益并列呈现，减少误派单和过度升级。

当前 `scorecard.json` 量化了 346 分钟预计 MTTR 节省、4771 累计影响用户、5 个 P1 场景。这是比赛 benchmark 口径，不是生产 KPI 承诺。

## 比普通 LLM 问答强在哪里

普通 LLM 问答容易把一次故障解释成一段不可审计文本。NetSight-CoPilot 的输出是可复跑、可审计、可回溯的工程链路：

- 证据来自 9 个 MCP server / 47 tools，而不是模型凭空猜测。
- 每条根因进入 T-CEGR 图结构，包含支持证据、反证、证据缺口和时间对齐。
- 反事实消融 会移除证据域，检查 Top1 是否稳定。
- 缺失/噪声证据鲁棒性 显示系统不是只适配 happy path。
- `production_readiness_gate.json` 主动保留 blocker，避免 LLM 式过度承诺。

## 多智能体与 MCP 的价值

Co-Sight 负责把任务拆成规划者、NetworkDiagnosisActor、证据采集者、T-CEGR 推理者、主动取证顾问、决策前沿（Decision Frontier）治理者、NOC 交接负责人和就绪度审计者。MCP 负责把每个角色需要的工具标准化暴露出来。

这让评委能看到三件事：

1. 不是单一 prompt，而是多角色协同。
2. 不是静态文档，而是 10 场景可复跑脚本。
3. 不是黑盒建议，而是有 事件证据图（Incident Evidence Graph）、NOC handoff、回执回放 和 readiness gate 的闭环系统。

## 为什么 T-CEGR 是创新点

T-CEGR 的创新不是“把图画出来”，而是把通信网络排障中的时序、因果、反证和动作治理放在一个可计算链路里：

- Temporal：按时间窗对齐 KPI、告警、配置变更、工单和回执。
- 因果：根因候选与多域证据建立支持、反证、缺口和拓扑路径关系。
- 证据 图：每个 RCA 结论都能追溯到证据节点和边。
- Reasoner：根因排序不是一次性输出，而是可通过 ablation、EIG 和 决策前沿（Decision Frontier） 继续验证。

因此，本作品更像“可审计网络故障诊断系统”，而不是“网络问答机器人”。
