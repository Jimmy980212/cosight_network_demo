# NetSight-CoPilot 全国赛评分映射

本文把当前 `network_demo` 的真实工程证据映射到全国赛评分项。核心定位建议保持为：

**面向运营商 NOC 的通信网络故障根因诊断与受控闭环处置智能体。**

当前状态不要表述为生产已上线。最新门禁证明：

- `production_readiness_gate.status=warning`
- `production_readiness_gate.competition_ready=true`
- `production_readiness_gate.controlled_pilot_ready=true`
- `production_readiness_gate.production_applicable=false`
- 未满足项：`real_operator_profile`、`operator_sample_mapping`、`noc_receipt_contract_check`、`noc_expert_feedback_production`

## 1. 创新性，30%

推荐答辩主张：

NetSight-CoPilot 不是通用问答助手，而是把通信网络 NOC 的多跳故障处置建模成一条可审计的证据链：故障对象识别、多域取证、T-CEGR 时序因果证据图推理、根因候选排序、反证检查、动作治理、NOC 交接、外部回执、复测关单和审计回写。推荐口径是 `Co-Sight Actor + MCP` 工具群 + DAG 编排 + `T-CEGR` (`Temporal Causal Evidence Graph Reasoner`) + NOC 受控闭环门禁。

当前代码证据：

- `network_demo/data/scenario_catalog.json`：10 个通信网络故障场景。
- `network_demo/mcp_servers/`：KPI、告警、拓扑、配置、工单、知识库、业务影响、动作策略、T-CEGR 9 类 MCP server。
- `network_demo/mcp_servers/network_causal_mcp.py`：暴露 构建图、T-CEGR 排序、`counterfactual ablation`、`next probes` 和 baseline 对比。
- `network_demo/diagnosis/workflow.py`：多角色诊断工作流。
- `network_demo/diagnosis/scoring.py`：根因评分、证据融合和反证支持。
- `network_demo/diagnosis/temporal_causal_evidence.py`：T-CEGR 创新算法模块，输出 关键证据路径、领域贡献、ablation 稳定性 和 下一步取证。
- `network_demo/diagnosis/active_evidence_probe.py`：主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain），按根因不确定性、证据缺口、业务风险和 MCP 取证成本推荐下一步工具调用。
- `network_demo/diagnosis/decision_frontier.py`：决策前沿（Decision Frontier） 多目标动作排序，并通过 `recommend_action_frontier` 暴露。
- `network_demo/diagnosis/action_governance.py`：动作风险、审批边界、回退条件和审计要求。
- `network_demo/diagnosis/verification_closeout.py`：复测关单与审计回写。

当前运行证据：

-`network_demo/docs/competition_demo_report.md`
-`network_demo/docs/competition_dashboard.html`
-`network_demo/docs/replay_trace.json`
-`network_demo/docs/scorecard.json`
- `network_demo/docs/incident_evidence_graph_smoke.json`
- `network_demo/docs/tcegr_algorithm_benchmark.json`
- `network_demo/docs/algorithm_whitepaper.md`

最新指标：

- 场景数：10
- Top1 准确率：1.0
- Top3 准确率：1.0
- 反证覆盖通过率：1.0
- 事件证据图 就绪 率：1.0
- 平均事件证据图节点数：79.7
- 平均事件证据图边数：156.3
- T-CEGR 基准测试：Top1/Top3、反证据覆盖、`counterfactual ablation` 稳定性、缺失证据/噪声鲁棒性、baseline-vs-T-CEGR 排序差异
- 主动取证（Active Evidence Probe）/EIG：就绪率 1.0，平均信息增益 0.2037，平均期望不确定性降低 0.1872

事件证据图的创新点：

- 把一次 NOC 事件建模成可审计图，而不是一段线性诊断文本。
- 把 KPI、告警、拓扑、配置、工单、知识库、业务影响、处置动作、外部回执、复测关单和 guardrail 连成同一条证据链。
- 同时记录支持证据、反证和缺失证据，便于评委和 NOC 专家复核 Top1 为什么成立、其他候选为什么被压低。
- 明确声明事件证据图证明 traceability，不替代真实运营商生产证据。

## 2. 技术深度，10%

推荐答辩主张：

技术深度集中在 Co-Sight 原生能力的组合使用，而不是单个脚本：Actor 承接意图分流，DAG 管理多步任务，MCP 负责工具扩展，诊断 workflow 负责证据对象和角色 trace，readiness gate 负责真实试点边界。

当前代码证据：

- `app/cosight/agent/actor/network_diagnosis/agent.py`：Co-Sight 平台侧 `NetworkDiagnosisActor`。
- `config/mcp_server_config.json`：9 个通信网络 MCP server 注册。
- `network_demo/evaluation/run_platform_actor_smoke.py`：平台 Actor、意图分类、mock real_api runtime 的集成 smoke。
- `network_demo/adapters/real_api_adapter.py`：真实/准真实 OSS、NMS、工单系统接口适配。
- `network_demo/adapters/field_mapping.py` 与 `network_demo/adapters/vendor_field_mappings.json`：厂商字段 envelope 和字段映射。
- `network_demo/evaluation/run_production_readiness_gate.py`：聚合生产门禁。

当前运行证据：

-`network_demo/docs/platform_actor_smoke/network_diagnosis/network_actor_smoke/platform_actor_smoke_summary.json`
-`network_demo/docs/production_readiness_gate.json`
-`network_demo/docs/controlled_pilot_preflight.json`
-`network_demo/docs/incident_evidence_graph_smoke.json`

最新指标：

- MCP server 数：9
- MCP tool：47
- 平均 trace 调用数：28.0
- 平均角色数：10.0
- 平均 trace 成功率：1.0
- 证据图覆盖域：15

技术深度补充说明：

- `incident_evidence_graph` 把多角色推理结果从 report 转为结构化图，为后续可视化、审计、专家复核和 case replay 提供统一数据结构。
- readiness gate 会检查证据图是否存在，同时保留 `production_applicable=false`，避免把本地 traceability 误报成真实生产验证。
- T-CEGR 会对 KPI、告警、拓扑、配置、工单、知识库等域做逐域消融，证明 Top1/Top3 排名不是单一证据源偶然触发。

## 3. 完整度与实用性，20%

推荐答辩主张：

系统已经能从故障输入跑到结构化报告、HTML 看板、NOC 工单交接、回执回放、复测关单和试点交付材料；同时保留严格生产边界，避免把演练材料误报成生产可用。

当前代码证据：

- `network_demo/run_competition_demo.py`：比赛主 demo。
- `network_demo/evaluation/run_benchmark.py`：多场景评测。
- `network_demo/evaluation/run_noc_receipt_multi_scenario_smoke.py`：10 场景本地回执闭环 replay。
- `network_demo/evaluation/run_controlled_pilot_preflight.py`：受控试点执行前只读预检。
- `network_demo/evaluation/create_operator_delivery_status.py`：运营商交付状态总览。
- `network_demo/evaluation/create_noc_pilot_evidence_archive.py`：NOC 试点证据归档。
- `network_demo/evaluation/run_noc_pilot_evidence_pack.py`：试点证据包。

当前运行证据：

-`network_demo/docs/controlled_pilot_preflight.md`
-`network_demo/docs/operator_delivery_status.md`
-`network_demo/docs/noc_pilot_evidence_archive.md`
-`network_demo/docs/noc_pilot_evidence_pack.md`
- `network_demo/docs/noc_receipt_multi_scenario_smoke.md`

最新状态：

- `controlled_pilot_preflight.status=waiting_for_operator_evidence`
- `controlled_pilot_preflight.safe_to_run_external_submission=false`
- `noc_pilot_evidence_archive.status=ready_for_operator_handoff_archive`
- `noc_pilot_evidence_archive.artifact_count=33`
- `noc_pilot_evidence_archive.external_submission_allowed=false`
- `noc_receipt_multi_scenario_smoke.status=ok`
- `noc_receipt_multi_scenario_smoke.scenario_count=10`
- `noc_receipt_multi_scenario_smoke.receipt_reconciliation_ready_rate=1.0`
- `noc_receipt_multi_scenario_smoke.ticket_closure_ready_rate=1.0`
- 本地 replay 已覆盖 251 条回执、98 个复测结果、40 个关单动作，并保持 `production_applicable=false`。

## 4. 商业与社会价值，40%

推荐答辩主张：

作品瞄准运营商 NOC 的真实高频痛点：跨专业排障慢、证据分散、根因争议大、改网动作风险高、工单与复测闭环割裂。系统把这些动作沉淀成可量化、可审计、可交付的流程，适合先做受控试点，再进入生产系统集成。

当前代码证据：

- `network_demo/diagnosis/noc_handoff.py`：工单草稿、审批请求、人工派单、自动观察 dry-run、客户说明、验证计划、审计包。
- `network_demo/adapters/noc_handoff_adapter.py`：NOC 交接投递适配。
- `network_demo/adapters/noc_receipt_adapter.py`：外部回执接入。
- `network_demo/evaluation/create_operator_evidence_request_packet.py`：按 owner 拆分的运营商证据请求包。
- `network_demo/evaluation/run_operator_evidence_intake_audit.py`：运营商证据缺口审计。
- `network_demo/evaluation/run_noc_receipt_contract_check.py`：外部回执契约检查。

当前运行证据：

-`network_demo/docs/business_value_scorecard.md`
-`network_demo/docs/operator_evidence_request_packet.md`
-`network_demo/docs/operator_evidence_intake_audit.md`
-`network_demo/docs/noc_receipt_contract_check.md`
- `network_demo/docs/operator_delivery_status.md`

最新指标：

- P1 场景：5
- 影响用户总数：4771
- 平均 SLA 风险：0.84
- 预计 MTTR 节省：346 分钟
- NOC 交接投递总数：201
- 交接失败总数：0
- 工单草稿：40
- 审批请求：15
- 自动观察 dry-run：24
- 复测点：98
- 本地回执闭环 replay：10/10 场景 close-就绪
- 安全策略违规：0

## 5. 建议演示顺序

1. 运行主 demo，展示一个 5G 速率突降从多域证据到根因排序的闭环。
2. 打开 HTML dashboard，展示根因、业务影响、动作治理和 NOC 交接。
3. 展示 scorecard，说明 10 个场景、9 个 MCP server、47 个工具和闭环指标。
4. 展示 `tcegr_algorithm_benchmark.md`，说明 时序因果证据图推理器（时序因果证据图推理器（Temporal 因果证据图 Reasoner）） 的 Top1/Top3、反证覆盖、消融稳定、主动取证（Active Evidence Probe）/EIG 和下一步取证推荐。
5. 展示 `production_readiness_gate.md`，强调系统不会把模拟证据当成生产证据。
6. 展示 `controlled_pilot_preflight.md`，说明真实 NOC 试点前还需要哪些运营商材料。
7. 展示 `operator_delivery_status.md` 和 `operator_evidence_request_packet.md`，说明系统已经把落地缺口拆给具体 owner。
8. 最后回到商业价值：降低 MTTR、减少跨专业拉通成本、提升高风险动作审计与复测关单质量。

## 6. 推荐验证命令

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_actor_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_multi_scenario_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_controlled_pilot_preflight_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_operator_delivery_status_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_pilot_evidence_archive_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
```

## 7. 当前边界

可以诚实表述为：

- 全国赛演示闭环已具备。
- Co-Sight 平台 Actor 和通信网络 MCP 工具体系已接通。
- NOC 试点交付包、受控预检和 owner 行动队列已具备。
- 当前是 `competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。

不能表述为：

- 已经接入真实运营商生产系统。
- 已经自动执行高风险改网动作。
- 没有真实外部回执时已经完成生产关单。
- 演练 bundle 可以替代真实运营商 profile 配置、脱敏样例和授权文件。
