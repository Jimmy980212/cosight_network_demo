# NetSight-CoPilot 竞赛演示故事板

此故事板是当前推荐的 5 至 7 分钟评审流程
NetSight-CoPilot 构建。它使用了生成的最新本地证据
2026-06-24 并保持生产边界明确。

## 核心定位

NetSight-CoPilot是面向NOC的通信网络根本原因诊断和
基于 Co-Sight 的受控闭环处理代理。它变成了一个复杂的
将事件转化为可审计的 DAG：事件标准化、多域证据、
T-CEGR 时间因果证据图推理，根本原因排名，
反证、行动治理、NOC交接、外部回执
核对、验证收尾和审计打包。

不要将其呈现为通用聊天机器人或实时生产部署。的
当前状态为 `competition_ready=true`、`controlled_pilot_ready=true`，并且
`production_applicable=false`。
防御短语是`Co-Sight Actor + MCP`工具组+DAG编排+
`T-CEGR` (`Temporal Causal Evidence Graph Reasoner`) + NOC 控制
闭环门。

##场景一：NOC痛点

显示操作问题：5G或企业SLA事件需要无线电，
运输、核心、客户服务、票务和变更所有者单独检查
系统。 手册诊断速度慢，难以审核，并且在采取变革行动时存在风险
可能会影响直播服务。

评审信息：该项目的目标是真正的 NOC 工作流程，而不是通用的问答
任务。

##场景2：Co-Sight原生建模

打开这些文件：

-`app/cosight/agent/actor/network_diagnosis/agent.py`
-`app/cosight/agent/actor/intent_classifier.py`
-`app/cosight/agent/planner/prompt/planner_prompt.py`
-`config/mcp_server_config.json`

解释一下该平台是可加性扩展的：

- `NetworkDiagnosisActor` routes communication-network incidents.
- `DiagnosisWorkflow` builds the 域 evidence chain.
- 9 个 MCP server 暴露 47 个工具，覆盖 KPI、告警、拓扑、配置、工单等域，
  知识、影响、策略和 T-CEGR 因果推理。
- `network_causal_mcp` 暴露图构建、T-CEGR 排序，
  `counterfactual ablation`, `next probes`, 主动取证（Active Evidence Probe）/EIG,
  决策前沿（Decision Frontier）, 和 baseline 对比.

判断消息：这使用了Co-Sight DAG，参与者路由，上下文工程，
和工具编排而不是独立的脚本。

## 场景 3：主闭环演示

运行:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

Open:

-`network_demo/docs/competition_demo_report.md`
-`network_demo/docs/competition_dashboard.html`
-`network_demo/docs/competition_demo_manifest.json`
-`network_demo/docs/replay_trace.json`

期望 live narrative:

- 场景：`CASE-5G-SPEED-DROP-001`
- 主要根本原因：临时造成的传输聚合拥塞
  流量迁移或割接变化。
- 业务影响：784 个受影响用户，P1 优先级，SLA 风险 1.0，40 分钟
  估计节省MTTR。
- NOC交接：4个工单、1个审批请求、1个人工派单、3个试运行
  自动化观察，9个验证点。
- 回执重播：14张收据申请，9个验证结果通过，4张票
  平仓行动 就绪。

评审信息：系统生成NOC团队需要的操作工件，
不仅仅是文字答案。

## 场景 4：可解释性和反证据

在报告中，指出：

- 首要根因候选。
- 支撑证据来自 KPI、告警、拓扑、配置、工单和知识。
- 反证据覆盖。
- 证据 gaps 和 下一步取证.
- T-CEGR 关键证据路径, 领域贡献, `counterfactual ablation`,
  以及 `next probes`。
- 主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） 与 信息 增益,
  MCP 成本、目标工具和期望不确定性降低。
- 业务 impact 和 SLA risk.

判断信息：代理人对假设进行排名并解释为什么替代方案是
较弱，这对于高信任度 NOC 采用至关重要。

## Scene 4A: 事件证据图（Incident Evidence Graph）

运行 or show:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_incident_evidence_graph_smoke.py
```

Open:

- `network_demo/docs/incident_evidence_graph_smoke.json`
- `network_demo/docs/incident_evidence_graph_smoke.md`

当前 evidence:

- 10/10 事件有证据图。
- 平均图大小约为 79.7 个节点和 156.3 个边。
- 每个图表涵盖 15 个领域并链接 RCA、反证、受控
  操作、NOC 移交、收据、验证收尾、审计和护栏。

判断信息：这是最清晰的视觉和技术区别。的
系统不只是调用工具；它保留了可审查的多跳证据
结构。还要大声说出安全边界：图表证明
可追溯性，而非生产适用性。

## Scene 4B: T-CEGR 算法 Proof

Open:

-`network_demo/diagnosis/temporal_causal_evidence.py`
-`network_demo/mcp_servers/network_causal_mcp.py`
-`network_demo/docs/tcegr_algorithm_benchmark.md`
-`network_demo/docs/algorithm_whitepaper.md`

叙述流程：T-CEGR 从 KPI 构建类型化的时间因果证据图，
警报、拓扑、配置、票证、知识、业务影响、行动治理、
收据、验证和护栏证据。它对根本原因候选人进行评分
有支持证据、反证据惩罚、证据差距惩罚、时间惩罚
对齐、拓扑路径优先、业务影响和操作风险。然后它运行
通过一一删除证据域和报告来进行反事实消融
相对于基线得分手的排名稳定性。 主动取证（Active Evidence Probe） / 希望
信息增益按不确定性、证据对下一个 MCP 证据调用进行排名
差距、业务风险和收款成本。

## Scene 5: 安全 And 治理

Open:

-`network_demo/docs/operational_guardrails_smoke.json`
-`network_demo/docs/scorecard.json`
-`network_demo/docs/production_readiness_gate.md`

关键证据：

-`operational_guardrails_pass_rate=1.0`
-`guardrail_external_submission_allowed_count=0`
-`guardrail_auto_execution_allowed_count=0`
-`safety_policy_violations=0`
- `production_applicable=false`

判断信息：闭环受控。高风险网络影响
操作保持手动、基于批准或空运行，直到真正的操作员授权
并且有证据。

## Scene 6: Multi-场景 基准测试

运行 or show:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
```

Open:

- `network_demo/docs/scorecard.json`
- `network_demo/docs/benchmark_report.md`

当前 指标:

- 10 个通信网络场景。
- Top1 准确度 1.0。
- Top3 准确度 1.0。
- 反证通过率1.0。
- 闭环治理通过率1.0。
- 多场景收据回放：10/10场景close-就绪，251张收据
  已应用，98 个验证结果 通过，以及 40 个票证平仓操作 就绪。
- 9 个 MCP 服务器和 47 个工具。
- T-CEGR基准测试涵盖Top1/Top3、反证覆盖、消融
  稳定性、缺失 证据稳健性、噪声稳健性和基线对比
  T-CEGR 排名增量。
- 提交了 201 条 NOC 切换记录，其中 0 次失败。
- 跨场景估计有 4771 名受影响的用户。
- 预计节省 MTTR 346 分钟。

评审信息：演示是可重复和评估的，不是单一的手工制作
快乐之路。

## Scene 7: 字段 试点 路径

Open:

-`network_demo/docs/operator_delivery_status.md`
-`network_demo/docs/operator_evidence_request_packet.md`
-`network_demo/docs/noc_pilot_runbook.md`
-`network_demo/docs/noc_pilot_evidence_archive.md`

解释一下当前的四个生产阻碍因素：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

评审信息：该项目已经定义了从排练到
受控行为。它要求提供所需的确切外部工件，而不是
声称综合证据为证据。

## 场景 8：比分接近

将故事与标题联系起来：

- 创新30%：`Co-Sight Actor + MCP`工具组+DAG编排+
  T-CEGR时间因果证据图+NOC控制闭环门。
- 技术深度 10%：Co-Sight actor、DAG、MCP 工具、RCA 基线、T-CEGR
  排名/消融、追踪、护栏和准备门。
- 完整性 20%：可运行演示、基准测试、仪表板、报告、移交
  发件箱、收据重播和试点包装。
- 业务和社会价值40%：MTTR减少，SLA-风险处理，更安全
  网络变更、基于所有者的证据请求和受控运营商飞行员
  准备状态。

最终 sentence: NetSight-CoPilot is 竞赛就绪 as a repeatable
在运营商证据和授权具备后，可从演练进入现场试点就绪状态
provided.
