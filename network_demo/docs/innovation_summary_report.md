# NetSight-CoPilot 创新总结报告

生成日期：2026-07-07

## 摘要

NetSight-CoPilot 是面向运营商 NOC 的通信网络故障根因诊断与受控闭环处置智能体。当前版本定位为“全国赛交互展示与答辩闭环版”，以 Co-Sight 多智能体协同、DAG 编排、MCP 工具体系、T-CEGR 时序因果证据图、主动取证和 NOC 闭环为核心能力。

当前证据来自仓库内 synthetic/replay 数据与可复跑评测产物。最新口径为：`competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。因此本报告可以说明比赛展示和受控试点准备完成，但不能表述为真实生产上线。

## 核心证据快照

| 指标 | 当前值 | 来源 |
| --- | ---: | --- |
| 覆盖场景 | 10 | `network_demo/docs/scorecard.json` |
| MCP server / 工具 | 9 / 47 | `network_demo/docs/scorecard.json` |
| Top1 / Top3 准确率 | 1 / 1 | `network_demo/docs/scorecard.json` |
| 反证据覆盖率 | 1 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 反事实消融 Top1 稳定率 | 1 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Active Evidence Probe 就绪率 | 1 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Mean EIG 信息增益 | 0.2037 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Decision Frontier 就绪率 | 1 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| baseline -> T-CEGR 误派风险 | 0.1253 -> 0.0864 | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| P1 场景 / 影响用户 / MTTR 节省 | 5 / 4771 / 346 分钟 | `network_demo/docs/scorecard.json` |
| 生产门禁 | warning, 42/46 通过, 4 warnings | `network_demo/docs/production_readiness_gate.json` |

## 1. 方案创新点提炼

1. Co-Sight Actor + DAG + MCP 协同：以 `NetworkDiagnosisActor` 承接 NOC 任务，通过 DAG 把 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略和因果 MCP 组织成可复跑链路。
2. T-CEGR 时序因果证据图：将根因候选、支持证据、反证、证据缺口、时间对齐和拓扑路径纳入同一张可审计图，而不是只输出一段诊断文本。
3. Active Evidence Probe / EIG 主动取证：根据不确定性、证据缺口、业务风险和工具成本推荐下一步取证，减少人工反复讨论“还要查什么”。
4. Decision Frontier 动作治理与 NOC 闭环：把动作风险、审批成本、可逆性、MTTR 收益、误派风险和回执复测放在同一决策面，支撑人审受控处置。
5. 显式生产边界与受控试点机制：把 `production_applicable=false` 和四项 blocker 写入 gate、cockpit 与报告，防止把比赛 synthetic/replay 证据误报为真实生产上线。

## 2. 技术难点与解决方案

| 技术难点 | 解决方案 | 当前证据 |
| --- | --- | --- |
| 多源证据分散，人工跨系统查证慢 | 以 Co-Sight DAG 并发编排 KPI、告警、拓扑、配置、工单、知识库、业务影响和策略治理 MCP 工具，统一进入诊断工作流 | 9 个 MCP server / 47 个工具，平均 trace 调用链写入 `scorecard.json` |
| 根因排序容易变成不可审计文本 | T-CEGR 把候选根因、支持证据、反证、缺口、时间对齐和拓扑路径建模为 Incident Evidence Graph | Top1=1、Top3=1，反证据覆盖率=1 |
| 模型容易过度依赖单一证据或 happy path | 对 KPI、告警、拓扑、配置、工单、知识和业务影响等证据域做 counterfactual ablation，并补充缺失/噪声证据鲁棒性测试 | 消融 Top1 稳定率=1，缺失证据 Top1=1，噪声证据 Top1=1 |
| 下一步排查依赖专家经验，沟通成本高 | Active Evidence Probe / EIG 按信息增益、期望不确定性降低、业务风险和 MCP 成本推荐下一步取证 | active_probe_ready_rate=1，mean_eig_information_gain=0.2037，expected_uncertainty_reduction=0.1872 |
| 高风险动作不能由智能体直接执行 | Decision Frontier 只做动作排序和风险解释，保留审批、回退、hard stop 和人工接管，不授权生产自动改网 | Decision Frontier 就绪率=1，审批命中率=1 |
| 演示闭环容易与真实生产混淆 | NOC handoff 和回执 replay 证明流程可复跑，同时 production readiness gate 固化四项生产 blocker | 门禁状态 `warning`，`production_applicable=false`，4 项 warning 未清零 |

## 3. 推广应用前景分析

NetSight-CoPilot 的价值不局限于单个 5G 小区或单个故障样例。它把 NOC 排障抽象为“事件归一化 -> 多域取证 -> 时序因果推理 -> 主动补证 -> 动作治理 -> 工单/审批/复测/回执 -> 审计材料”的可复用链路，因此具备跨网络域复制潜力。

可推广方向：

- 运营商 NOC：支撑跨无线、承载、核心网、工单和客户影响的统一根因诊断，减少跨专业拉通时间。
- 园区专网：用于局部覆盖、切片体验、切换参数、专网 SLA 抖动等场景的只读诊断与专家复核。
- 政企专线：围绕丢包、时延、城域承载拥塞和客户投诉，生成可审计工单草稿与验证计划。
- 核心网：扩展到 UPF/N6/GTP-U 时延、PDU session 成功率下降等核心网用户面问题。
- 无线网与传输网：覆盖干扰、邻区漏配、移动性参数异常、告警抑制、汇聚链路拥塞和割接后路径劣化。

商业化落地建议采用分阶段路线：

| 阶段 | 目标 | 边界 |
| --- | --- | --- |
| 比赛 demo | 用 synthetic/replay 数据展示 Co-Sight DAG、MCP、T-CEGR、EIG、Decision Frontier 和 NOC 闭环 | `production_applicable=false` |
| 受控试点 | 运营商提供 profile、脱敏样例、字段映射、回执契约和专家复核 | 仍为受控验证 |
| 只读辅助 | 接入真实 OSS/NMS/PM/alarm/ticket 只读接口，验证 Top1/Top3 与专家一致性 | 不自动改网 |
| 人审半自动 | 生成工单草稿、审批请求和验证计划，高风险动作必须人工确认 | 受限执行 |
| 合规生产接入 | 完成安全评审、权限控制、审计、真实回执、专家验收和门禁复跑 | 重新评估生产适用性 |

从当前 benchmark 看，系统已能在 10 个 synthetic/replay 场景中形成完整证据链，并量化 4771 累计影响用户、346 分钟预计 MTTR 节省、5 个 P1 场景覆盖。这些数字适合支撑比赛与试点价值假设，后续真实商业价值仍需运营商试点前后对照数据验证。

## 4. 团队协作经验分享

本项目的协作经验可以概括为“证据优先、低侵入迭代、门禁先行、不过度承诺”。

- 算法与诊断协作：T-CEGR、Active Evidence Probe 和 Decision Frontier 均以可复跑 Python 模块落地，并通过 JSON/Markdown benchmark 暴露指标，避免只停留在提示词或演示话术。
- MCP 与适配器协作：工具层围绕 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略和因果推理拆分职责，便于后续接入真实 OSS/NMS/CMDB/工单系统。
- 前端与材料协作：competition cockpit、submission index、product manual、benchmark summary 和 readiness matrix 共享同一批 JSON 证据，使现场演示、评委自查和答辩口径一致。
- 测试与验收协作：以 `scorecard.json`、`tcegr_algorithm_benchmark.json`、`production_readiness_gate.json`、`final_award_check.json` 作为收口证据，把“能跑、能讲、能验收、能说明边界”放在同一链路里。
- 安全边界协作：团队没有把 synthetic/replay 回执包装成真实生产证据，而是把 blocker 直接写入 gate、文档和 cockpit，让评审看到工程诚实性和受控试点路线。

这种协作方式的好处是：每个角色都有独立产物，但最终都汇入同一条证据链。算法负责解释性和鲁棒性，工具负责可取证，前端负责可展示，评测负责可复跑，文档负责可交付，门禁负责不越界。

## 5. 证据边界与后续工作

当前最终口径必须保持：

- `competition_ready=true`
- `controlled_pilot_ready=true`
- `production_applicable=false`

仍未清零的生产 blocker：

- `real_operator_profile`
- `operator_sample_mapping`
- `noc_receipt_contract_check`
- `noc_expert_feedback_production`

因此，本项目可以表述为“比赛展示与受控试点准备完成”，不能表述为“已接入真实运营商生产系统”“已自动执行高风险改网动作”或“本地回执 replay 等同于外部 NOC 生产关单”。后续若要进入生产或准生产，应补齐真实 operator profile、脱敏样例映射、外部 NOC 回执契约和专家复核，然后重新运行 production readiness gate 与最终验收链路。
