# 业务 价值 评分卡

本文件把 NetSight-CoPilot 的工程结果映射到全国赛最高权重的“商业与社会价值”。当前口径仍为：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

数据为 synthetic/replay 数据，按运营商 NOC 字段与流程建模；事件证据图（Incident Evidence Graph）、回执 replay 与 benchmark 只能证明比赛展示和受控试点准备，不能替代真实运营商生产证据。

## 量化证据

| 价值指标 | 当前值 | 说明 |
| --- | ---: | --- |
| 覆盖场景 | 10 | 5G 无线、承载、核心网、告警抑制、企业 SLA、低影响误告警等 |
| P1 场景 | 5 | 高优先级故障覆盖 |
| 累计影响用户 | 4771 | 来自 `scorecard.json` 的业务影响估算 |
| 预计 MTTR 节省 | 346 分钟 | 来自 `scorecard.json`，按比赛 benchmark 估算 |
| NOC handoff | 201 submitted / 0 失败 | 工单、审批、人工派单、dry-run、验证计划、客户说明、审计包 |
| 复测与关单动作 | 98 验证任务 / 40 闭环动作 | 证明闭环流程完整 |
| baseline -> T-CEGR 误派风险 | 0.1253 -> 0.0864 | 来自 `tcegr_algorithm_benchmark.json` |
| T-CEGR 审批命中率 | 1.0 | 动作治理与 人工审批 口径 |
| 安全策略违规 | 0 | `scorecard.json` 中 action governance 结果 |

## 业务痛点到价值

| NOC 痛点 | NetSight-CoPilot 价值 |
| --- | --- |
| 多专业系统割裂，人工查证慢 | Co-Sight DAG 并发收集 KPI、告警、拓扑、配置、工单和知识库证据 |
| 根因口径难统一 | T-CEGR 用 事件证据图（Incident Evidence Graph） 汇总支持证据、反证、证据缺口和时序对齐 |
| 不知道下一步该查什么 | 主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） 推荐最高信息增益的 MCP 取证 |
| 容易误派单或过度升级 | 决策前沿（Decision Frontier） 比较误派风险、动作风险、审批要求和 MTTR 收益 |
| 处置后材料散落 | NOC handoff 生成工单、审批、验证计划、客户说明、回执和审计包 |
| 评审担心过度承诺 | `production_applicable=false` 与四项 blocker 写入 gate、cockpit 和最终文档 |

## 可复制场景

NetSight-CoPilot 的工作流不绑定单个小区或单类故障，可复制到：

- 政企专线：SLA 抖动、专线丢包、城域承载拥塞。
- 园区专网：局部覆盖、切换参数、业务切片体验。
- 核心网：UPF/N6/GTP-U 时延、PDU session 成功率下降。
- 无线网：干扰、邻区漏配、移动性参数异常、告警抑制。
- 传输网：汇聚链路拥塞、割接后路径劣化、多小区联动故障。

## 降低专家负担

本项目不试图替代 NOC 专家，而是把专家最耗时的“证据收集和初步归因”结构化：

1. 自动整理跨域证据，减少人工来回截图和查表。
2. 对根因排序给出反证，降低只看单一告警的误判。
3. 对下一步取证给出信息增益排序，减少无效排查。
4. 对动作给出审批、回退和 hard stop，降低高风险动作压力。
5. 输出可审计材料，帮助值班长和复盘人员快速复核。

## 市场化落地路线

| 阶段 | 目标 | production_applicable |
| --- | --- | --- |
| 比赛 demo | 用 synthetic/replay 数据展示 Co-Sight DAG、MCP、T-CEGR、EIG、决策前沿（Decision Frontier） 和 NOC 闭环 | false |
| 受控试点 | 运营商提供 profile 配置、脱敏样例、字段映射、回执契约和专家复核 | false |
| 只读辅助 | 接入真实 OSS/NMS/PM/alarm/ticket 只读接口，验证 Top1/Top3 与专家一致性 | false 或待 gate 评估 |
| 人审半自动 | 允许生成工单草稿、审批请求和验证计划，但高风险动作必须人工确认 | false 或受限 |
| 合规生产接入 | 完成安全评审、权限控制、审计、真实回执、专家验收和生产门禁复跑 | 重新评估 |

## 仍需真实证据

四项 blocker 未清零前，不能声称真实生产上线：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

这些 blocker 是商业化落地路线的一部分，不是文档措辞问题。它们对应真实 endpoint、脱敏样例、外部 NOC 回执契约和专家反馈。
