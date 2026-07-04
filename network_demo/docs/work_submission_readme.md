# NetSight-CoPilot 全国赛作品说明

## 作品名称

NetSight-CoPilot：基于 Co-Sight Actor + MCP 协同 + DAG 的通信网络根因诊断与受控闭环助手。

当前提交口径：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

## 行业痛点

通信网络 NOC 在 5G 小区、传输、核心网、告警抑制和政企 SLA 场景中，常见问题不是“没有数据”，而是 KPI、告警、拓扑、配置、工单、投诉、历史案例和审批回执分散在不同系统。传统处理依赖人工串线，容易出现误派、漏证、闭环慢和复盘困难。

NetSight-CoPilot 的目标是把诊断过程做成可追踪、可复核、可演示的 Co-Sight 平台工作流：自然语言问题进入 planner，经过 actor 路由，调用 network_demo MCP 工具完成证据取回、根因排序、动作决策、NOC 交接、回执复核和报告输出。

## 创新点

- Co-Sight 平台复用：复用 `TaskManager`、planner prompt、`NetworkDiagnosisActor`、`MCPEngine`、MCP server、DAG 和 `actor_role_trace`，没有重构主框架。
- 多源证据闭环：统一 KPI、告警（alarm）、拓扑（topology）、配置（config）、工单（ticket）、知识（knowledge）、影响（impact）、策略（policy）、回执（receipt）、验证（verification）和护栏（guardrail）证据。
- T-CEGR 算法：`Temporal Causal Evidence Graph Reasoner` 构建 事件证据图（Incident Evidence Graph），用时序、拓扑、业务影响、反证、证据缺口和动作风险重新排序根因。
- 决策前沿（Decision Frontier）：通过 `recommend_action_frontier` MCP 工具，把根因置信度、SLA 风险、动作风险、可逆性、审批成本、证据缺口和误派风险做 Pareto 多目标排序。
- 生产边界清晰：所有演示证据均保持 `production_applicable=false`，只有真实运营商 profile 配置、脱敏样本、外部 NOC 回执契约和专家反馈全部通过 strict gate 后才能改变口径。

## 系统架构

```text
自然语言网络问题
  -> Co-Sight planner prompt
  -> TaskManager DAG
  -> IntentClassifier / NetworkDiagnosisActor
  -> MCPEngine
  -> network_demo MCP servers
  -> DiagnosisWorkflow
  -> T-CEGR + Decision Frontier
  -> NOC handoff / receipt replay / verification closeout
  -> JSON, Markdown, HTML dashboard, replay trace, scorecard, gate
```

关键入口和证据：

- 平台级演示入口：`network_demo/evaluation/run_platform_demo_entry.py`
- 平台 actor smoke：`network_demo/evaluation/run_platform_actor_smoke.py`
- LLM trace smoke：`network_demo/evaluation/run_llm_platform_trace_smoke.py`
- 就绪度 gate：`network_demo/evaluation/run_production_readiness_gate.py`
- Presentation smoke：`network_demo/evaluation/run_presentation_artifacts_smoke.py`

## Co-Sight 能力使用

- Planner prompt：通信网络任务会生成诊断 DAG，而不是普通研究计划。
- TaskManager/DAG：保存 plan、步骤状态、依赖关系和 actor 执行结果。
- NetworkDiagnosisActor：接收 Co-Sight 步骤，调用 `DiagnosisWorkflow`，把结果挂回 plan。
- MCPEngine：通过 `config/mcp_server_config.json` 注册并调用 9 类 network MCP server。
- MCP tools：覆盖 KPI、告警、拓扑、配置、工单、知识、影响、策略、因果推理与动作前沿。
- actor_role_trace：记录规划者（Planner）、证据采集者（Collector）、T-CEGR 推理者（Reasoner）、决策前沿（Decision Frontier）优化器（Optimizer）、NOC 交接协调者（Coordinator）和验证闭环协调者等角色分工。

## 算法说明

T-CEGR 不是提示词技巧，而是可复现算法：

- 代码路径：`network_demo/diagnosis/temporal_causal_evidence.py`
- MCP 暴露：`network_demo/mcp_servers/network_causal_mcp.py`
- 关键工具：`build_temporal_causal_graph`、`rank_root_causes_tcegr`、`run_counterfactual_ablation`、`recommend_next_probes`
- 评测：`network_demo/docs/tcegr_algorithm_benchmark.json`

决策前沿（Decision Frontier） 也不是提示词技巧，而是可复现动作排序算法：

- 代码路径：`network_demo/diagnosis/decision_frontier.py`
- MCP 工具：`recommend_action_frontier`
- 输出：Pareto 前沿（Pareto frontier）、多目标评分（score）、误派风险（risk）、动作风险（action risk）、预期 MTTR 节省（saving）和人工审批命中率
- 基准测试：baseline 动作策略、T-CEGR 动作策略、T-CEGR+决策前沿（Decision Frontier） 三策略对比

事件证据图（Incident Evidence Graph） 提供 traceability：每个根因、动作、回执、复测和生产缺口都能回到证据节点与工具调用。

## 运行方式

建议在仓库根目录运行：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_llm_platform_trace_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_demo_entry.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_actor_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
```

如果未配置 LLM API key，`run_llm_platform_trace_smoke.py` 会生成 `skipped_no_key` 证据，不影响基础演示。配置 key 时会记录模型名、阶段、真实 API 调用状态、fallback 状态、token 和耗时摘要，但不会写出密钥。

## 演示路线

1. 打开 `submission_index.md`，确认评委入口和全部证据链接。
2. 查看 `platform_demo_entry_trace.md`，展示自然语言问题如何进入 Co-Sight planner、actor、DAG、MCP 和 network_demo 诊断闭环。
3. 打开 `competition_dashboard.html`，展示场景、根因、证据路径、T-CEGR、决策前沿（Decision Frontier） 和闭环产物。
4. 查看 `tcegr_algorithm_benchmark.md`，展示 10 个场景算法指标和三种动作策略对比。
5. 查看 `production_readiness_gate.md`，强调 `competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。

## 评分项映射

- 创新性：T-CEGR、决策前沿（Decision Frontier）、事件证据图（Incident Evidence Graph）、MCP tool 化能力。
- 技术完整性：Co-Sight planner/actor/DAG/MCPEngine/MCP/actor_role_trace 全链路复用。
- 业务价值：面向 NOC 的误派风险降低、MTTR 节省、SLA 风险识别和交接包标准化。
- 演示效果：平台级入口、HTML 看板、scorecard、benchmark、smoke、gate 和 完结报告。
- 可落地边界：严格保留真实运营商证据缺口，不声称生产上线。

## 商业与社会价值

NetSight-CoPilot 适合运营商 NOC、政企专线保障、重大活动保障和跨专业故障会商。它把“个人经验驱动”转成“证据链驱动”，有助于缩短定位时间、减少误派、沉淀专家规则、提升 SLA 沟通质量。

社会价值在于网络故障响应更透明：系统不会绕过人工审批，不会自动执行高风险变更，而是输出可审计、可回滚、可复核的建议和交接包。

## 生产边界

本作品是全国赛强展示版和受控试点候选，不是生产上线声明。以下缺口未补齐前，必须保持 `production_applicable=false`：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

当前交付可用于比赛展示、受控试点方案评审、模拟 NOC 演练和下一步运营商联调准备。
