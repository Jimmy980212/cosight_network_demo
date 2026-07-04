# T-CEGR 算法 白皮书

## 定位

`T-CEGR` 表示 `Temporal Causal Evidence Graph Reasoner`。它被命名为
NetSight-CoPilot 内部的算法，不是独立脚本，也不是通用脚本
聊天机器人提示。竞赛创新是`Co-Sight Actor + MCP`工具
组 + DAG 编排 + T-CEGR 时间因果证据图 + NOC
受控闭环门。

该算法的实现是：

-`network_demo/diagnosis/temporal_causal_evidence.py`
-`network_demo/diagnosis/decision_frontier.py`
-`network_demo/mcp_servers/network_causal_mcp.py`
-`network_demo/diagnosis/workflow.py`
- `config/mcp_server_config.json`

## 输入

T-CEGR 使用现有的 `DiagnosisWorkflow` 证据包：

- KPI 异常和基线证据。
- 警报时间线和警报相关性证据。
- 拓扑、服务链和降级路径证据。
- 配置更改和切换证据。
- 票证、投诉和维修证据。
- 历史案例、剧本和规则知识。
- 业务影响、SLA 风险和受影响的用户证据。
- 动作治理、护栏、NOC交接、收据和验证
  收尾证据。
- 来自 `network_demo/diagnosis/scoring.py` 的基线候选根本原因。

## 因果 证据 图

T-CEGR 使用类型化节点和类型化边构建 `Incident Evidence Graph`。
节点类型包括事件、候选、KPI、警报、拓扑、配置、票证、
知识、业务影响、行动治理、接收、验证、
护栏、反证据和证据差距节点。

边类型包括支持、矛盾、时间对齐、拓扑优先、
业务影响、行动风险、接收确认、验证确认和
缺失证据。该图用于排名、解释、审核和
反事实消融。

## 评分公式

对于每个候选根本原因，T-CEGR 计算：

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

输出包括置信度、不确定性、支持分数、反分数、
证据差距惩罚、行动风险惩罚、顶级证据路径、领域
贡献、基线与 T-CEGR 排名增量和 `next probes`。

## 反事实消融

T-CEGR 通过删除每个主要证据域来运行 `counterfactual ablation`
一次一个：KPI、警报、拓扑、配置、票证、知识、
业务影响、行动治理、接收、验证和护栏。对于
每次消融，它都会重新计算 Top1、Top3、排名增量和重叠。基准
报告 Top1 稳定性和 Top3 重叠，以便评委可以查看结果是否正确
强有力或过度依赖一个证据来源。

## 基线比较

原来的 `scoring.py` 仍然是基线。 T-CEGR不删除也不隐藏
那个得分手；它与它进行比较。输出记录Top1是否发生变化，
Top3 有多少重叠，以及哪些候选人被提升或降级
时间对齐、拓扑路径先验、反证据或证据差距。

## 决策前沿（Decision Frontier）

`T-CEGR+Decision Frontier`是在root-cause之后添加的action-decision层
推理和行动治理。它是作为确定性 Python 实现的
`network_demo/diagnosis/decision_frontier.py`中的逻辑，而不是措辞技巧
在提示内。

对于每个受控动作，该模块计算一个多目标向量：

- 最大限度地提高根本原因的信心。
- 最大化 SLA 风险覆盖范围。
- 最大化预期的 MTTR 节省。
- 最大化可逆性。
- 最小化行动风险。
- 最小化审批成本。
- 最小化证据差距分数。
- 最大限度地降低 false 调度风险。

然后，该模块分配帕累托等级，标记非支配边界，并
仅使用可重复的加权分数作为每个 Pareto 内的决胜局
前面。顶级操作和完整排名列表将写入诊断
报告、`agent_role_trace`、MCP 跟踪和基准测试工件。算法
保持`production_applicable=false`；它建议并打包决策
受控焦点回顾，而不是现场自主执行。

## MCP 工具

`network_causal_mcp.py` 将算法公开为 Co-Sight 本机功能：

-`build_temporal_causal_graph`
-`rank_root_causes_tcegr`
-`run_counterfactual_ablation`
-`recommend_next_probes`
- `compare_with_baseline_scoring`
- `recommend_action_frontier`

这使得 T-CEGR 对 Co-Sight Actor 和规划者 DAG 可用，而不是
使其成为仅限离线使用的实用程序。

## Evaluation

基准测试命令是：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
```

It writes:

- `network_demo/docs/tcegr_algorithm_benchmark.json`
- `network_demo/docs/tcegr_algorithm_benchmark.md`

该基准测试涵盖至少 10 个现有场景并报告 Top1/Top3，
反证据覆盖率、消融稳定性、缺失证据稳健性、
噪声鲁棒性、基线与 T-CEGR 排名差异和操作策略
基线行动政策、T-CEGR 行动政策和
T-CEGR+决策前沿（Decision Frontier）。行动政策部分比较了误派风险，
行动风险、预期 MTTR 节省以及人工机器人命中率。

## 生产 边界

T-CEGR 证据是本地重播和演示证据，除非是真实的运营商证据
已提供。系统必须保持`production_applicable=false`，直到所有
以下通过严格的门：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

T-CEGR可以让全国竞赛的提交更加有力、更加丰富
可以解释，但它本身不能授权实时生产部署。
