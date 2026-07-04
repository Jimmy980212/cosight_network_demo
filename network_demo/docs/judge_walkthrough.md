# 评委走查

使用此清单来证明 NetSight-CoPilot 是可运行的、可解释的、
和 就绪 连接到真实的 NOC 系统。

## 1. 展示 平台 集成

Open:

-`app/cosight/agent/actor/network_diagnosis/agent.py`
-`config/mcp_server_config.json`
-`app/cosight/agent/planner/prompt/planner_prompt.py`

解释通信网络能力是一个附加的 Co-Sight 参与者
加上 MCP 扩展，不是平台的替代品。

## 2. 运行 The Main 演示

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

预期结果：`status=ok`、主要根本原因、切换计数和结束
状态。

Open:

-`network_demo/docs/competition_demo_report.md`
-`network_demo/docs/competition_dashboard.html`
-`network_demo/docs/replay_trace.json`

## 2A。显示真实 NOC 输入标准化

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_event_parser_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_network_actor_input_context_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_incident_input_demo_smoke.py
```

Open:

-`network_demo/docs/noc_event_parser_smoke.json`
-`network_demo/docs/network_actor_input_context_smoke.json`
-`network_demo/docs/incident_input_demo_smoke.json`
-`network_demo/docs/incident_input_smoke/incident_input_demo_manifest.json`

说明 NOC 工程师可以粘贴 JSON、键值票据文本或普通文本
中文事件描述。参与者提取事件 ID、小区、NE、服务、
事件时间和诊断窗口记录输入元数据，然后
回退到 缺失 上下文的场景目录。同样归一化
事件还可以通过`--incident-json`驱动命令行演示，
生成 NOC 的报告、切换工件、重播跟踪和清单
切换。

## 2B。显示真实 API 上的事件输入完整循环

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_incident_input_real_api_full_loop_smoke.py
```

Open:

- `network_demo/docs/incident_input_real_api_full_loop_smoke.json`
- `network_demo/docs/incident_input_real_api_full_loop/incident_input_real_api_full_loop_manifest.json`

期望证据：NOC 事件 JSON 保留
`INC-CASE-5G-SPEED-DROP-001`, 通过 `real_api` 拉取 mock OSS/NMS 数据集
无合成回退，并向 mock ticket 提交 20 条交接记录
bridge, applies 14 外部回执 through `real_api`, 和 reaches
`close_ready`，并且 `ready_for_ticket_closure=true`。

## 3. Explain The 根 原因

Point to:

- 根-cause candidates.
- 支撑证据。
- 反证据复核。
- 证据 gaps.
- 业务 impact 和 SLA risk.

判断信息：系统不仅仅输出标签；它解释了为什么
一种假设比其他假设更强。

## 3A. 展示 事件证据图（Incident Evidence Graph）

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_incident_evidence_graph_smoke.py
```

Open:

- `network_demo/docs/incident_evidence_graph_smoke.json`
- `network_demo/docs/incident_evidence_graph_smoke.md`

期望的证据：所有 10 个基准事件都有一个图表，将
事件、证据领域、排名 RCA 候选者、反证据、证据
差距、受控行动、NOC 工作指令、外部回执、验证
收尾、审计数据包和操作护栏。

清晰解释边界：图证明可追溯性和多跳
推理质量。它本身并不是证据。 生产
适用性仍然需要真实的运营商资料、经过消毒的运营商
有效负载样本、外部 NOC 收据、飞行员授权和
操作员认可的 NOC 专家反馈。

## 3B. Show T-CEGR 算法 Innovation

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
```

Open:

-`network_demo/diagnosis/temporal_causal_evidence.py`
-`network_demo/mcp_servers/network_causal_mcp.py`
-`network_demo/docs/tcegr_algorithm_benchmark.md`
-`network_demo/docs/algorithm_whitepaper.md`

解释一下命名算法是`T-CEGR`：
`Temporal Causal Evidence Graph Reasoner`。这不是聊天提示。它构建了一个
键入时间因果证据图，用域对候选根本原因进行评分
支持、时间对齐、拓扑路径优先、业务影响、反作用
证据惩罚、证据差距惩罚和行动风险，然后运行
`counterfactual ablation` 通过一一删除证据域。

期望的证据：报告揭示了主要证据路径、领域贡献、
基线与 T-CEGR 排名增量、`next probes` 和保持
`production_applicable=false`。

评审信息：创新是`Co-Sight Actor + MCP`工具组+DAG
编排 + T-CEGR 时间因果证据图 + NOC 控制
闭环门。

## 4. 显示安全闭环处理

打开生成的发件箱：

- `network_demo/docs/noc_handoff_outbox/`

Highlight:

- 工单草稿。
- 批准请求。
- 手册调度。
- 自动化试运行。
- 客户更新。
- 验证计划。
- 审计包。

高风险操作是门控的，而不是自动执行的。

## 5. 运行 Multi-场景 基准测试

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
```

Open:

- `network_demo/docs/scorecard.json`
- `network_demo/docs/benchmark_report.md`

期望证据：10个场景，Top1/Top3通过，反证通过，已关闭
循环治理通行证，业务价值字段齐全，0安全策略
违规行为。

## 5A. 展示多场景回执闭环回放

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_noc_receipt_multi_scenario_smoke.py
```

Open:

- `network_demo/docs/noc_receipt_multi_scenario_smoke.json`
- `network_demo/docs/noc_receipt_multi_scenario_smoke.md`

期望的证据：所有 10 个场景重播 NOC 批准、执行和
验证收据成功。烟适用251当地收据，
协调所有 98 个验证结果，标记所有 40 个票据清零操作
就绪，并保留`production_applicable=false`。

评审信息：该项目具有可重复的闭环排练
场景集，同时在生产前仍需要真实的操作员收据
可以要求清仓。

## 6. Show Real 集成 就绪度

Open:

-`network_demo/adapters/noc_integration_profile.template.json`
-`network_demo/adapters/profiles/operator_noc_profile.example.json`
-`network_demo/adapters/vendor_field_mappings.json`

运行 a non-secret offline check:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_integration_profile_check.py --profile network_demo\adapters\noc_integration_profile.template.json
```

然后解释一下生产门：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_integration_profile_check.py --profile <private-profile> --production --check-env --fail-on-warnings
```

如果法官询问是什么仍然阻碍了真正的部署，请打开
`network_demo/docs/production_readiness_gate.md` 并指向这些当前
warnings：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

## 7. Show Near-生产 冒烟检查

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_integration_profile_smoke.py
```

期望 evidence: mock OSS/NMS data via `real_api`, no 合成回退,
交接已提交、回执已应用、闭环就绪。

## 8. Close With 业务 价值

Use `network_demo/docs/business_value_scorecard.md`:

- 在基准情景中估计有 6230 个受影响的用户。
- 预计节省 346 MTTR 分钟。
- 提交了 201 条 NOC 切换记录，其中 0 次失败。
- 0 起违反安全政策的行为。
- 可审核的工单、批准、验证和收尾推理。

最终消息：当前的工件是一个可重复的竞赛演示加上一个
真实 NOC 环境的现场试点集成路径。
