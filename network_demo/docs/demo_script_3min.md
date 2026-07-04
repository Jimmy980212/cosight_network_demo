# NetSight-CoPilot 3-Minute 演示 脚本

## 0:00-0:25 NOC 痛点

直面真实运营问题：5G 用户体验经常下降
需要无线电、运输、核心、客户服务和现场团队进行检查
独立的系统。 当 SLA 或 SLA 时，手册分类缓慢、难以审核且存在风险
企业客户参与其中。

## 0:25-0:50 Co-Sight 建模

将工作定位为 Co-Sight 本机代理，而不是独立脚本：

- `NetworkDiagnosisActor` handles communication-network tasks.
- `DiagnosisWorkflow` 会把事件转换为类似 DAG 的证据链。
- 9 个本地 MCP server 暴露 KPI、告警、拓扑、配置、工单、知识等能力，
  影响、动作策略和 T-CEGR 因果推理工具。
- `T-CEGR`（时序因果证据图推理器（Temporal 因果证据图 Reasoner））是具名算法：
  它会构建类型化时序因果证据图，对支撑证据和
  反证据，运行 `counterfactual ablation`，并推荐 `next probes`。
- 主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） recommends the next MCP
  证据调用按信息增益、成本、业务风险和不确定性排序
  降低.
- 决策前沿（Decision Frontier） ranks governed actions through `recommend_action_frontier`.
- 把创新点定位为 `Co-Sight Actor + MCP` 工具组 + DAG
  编排 + T-CEGR + EIG 主动取证 + 受控 NOC 门禁，而不是
  generic chatbot.

## 0:50-1:30 Main 场景

运行主演示:

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

叙述流程：

1. 识别受影响的小区、时间窗、服务和网元。
2. 拉取KPI、告警、拓扑、配置、工单、历史案例、业务影响、
   和行动政策证据。
3. 运行 T-CEGR 来构建因果证据图并对候选根本原因进行排名。
4. 解释为什么最佳候选人获胜以及为什么其他候选人较弱。
5.生成NOC交接、审批、人工派单、试运行、客户更新、
   验证计划和审核包。

## 1:30-2:05 Explainability 和 安全

显示 `network_demo/docs/competition_demo_report.md` 或 HTML 仪表板。
强调：

- 最根本原因和信心。
- `Incident Evidence Graph` 加上 T-CEGR 顶部证据路径。
- T-CEGR 域贡献、`counterfactual ablation` 和 `next probes`。
- 正面证据和反证据。
- 明显的差距和下一步的探索。
- 高风险操作不会自动执行。
- 闭环回放达到`close_ready`，默认不回放
  路径仍保持清仓待定状态，直到外部所有者执行或收到
  证明康复。
- 在问答过程中保持确切的短语 `production_applicable=false` 可见。

## 2:05-2:35 Multi-场景 基准测试

运行或查看最新评分卡：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
```

`network_demo/docs/scorecard.json` 提供的关键数据：

- 10 个场景。
- Top1 准确度：1.0。
- Top3 准确度：1.0。
- 反证通过率：1.0。
- 9 个 MCP 服务器和 47 个工具。
- T-CEGR基准：Top1/Top3、反证覆盖率、消融稳定性、
  缺失证据稳健性、噪声稳健性、基线与 T-CEGR 增量，以及
  主动取证（Active Evidence Probe）/EIG。
- 闭环治理通过率：1.0。
- 多场景本地收据回放：10/10场景close-就绪，251
  收据已应用，98 个验证结果 通过，40 个票据清零操作
  就绪。
- NOC操作护栏合格率：1.0。
- 默认允许外部提交：0 个场景。
- 默认允许自动执行：0 个场景。
- 估计受影响的用户：4771。
- 预计节省 MTTR：在基准场景中节省 346 分钟。

## 2:35-3:00 Real NOC 集成 Story

显示集成配置文件路径：

-`network_demo/adapters/noc_integration_profile.template.json`
-`network_demo/adapters/profiles/operator_noc_profile.example.json`
-`network_demo/evaluation/run_integration_profile_check.py`
-`network_demo/evaluation/run_integration_profile_smoke.py`

以部署消息结束：系统可以保留合成演示
可重复判断，但适配器/配置文件层是 就绪 指向
当提供真实端点和机密时，清理 OSS/NMS/CMDB/ticket API。
当前的门是排练-就绪，不适用于生产，直到真正的
运营商资料、经过消毒的运营商样本、外部 NOC 收据，以及
提供经操作员认可的专家反馈。
目前的生产阻碍因素仍然是`real_operator_profile`，
`operator_sample_mapping`、`noc_receipt_contract_check` 和
`noc_expert_feedback_production`。
