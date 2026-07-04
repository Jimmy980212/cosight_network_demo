# 安全 And 治理 边界

本文件总结了 NetSight-CoPilot 的操作安全边界。
它适用于法官、NOC 所有者和飞行员审批者。

## 当前 Go/No-Go State

最新基线：

-`production_readiness_gate.status=warning`
-`production_readiness_gate.competition_ready=true`
-`production_readiness_gate.controlled_pilot_ready=true`
-`production_readiness_gate.production_applicable=false`
- `failed_errors=0`
- `failed_warnings=4`

该系统为就绪，用于可重复排练和受控策略准备。
直到外部操作员才批准现场制作提交
提供并验证了以下证据。

## 必需 External 证据

当前的生产阻碍因素是：

- `real_operator_profile`：真实或经过净化的运营商集成配置文件
  端点、身份验证、超时、回退和操作控制。
- `operator_sample_mapping`：已清理的 OSS/NMS/CMDB/票据有效负载样本
  8 个必需的数据集及其字段映射。
- `noc_receipt_contract_check`：外部 NOC 收据样本证明批准，
  执行、验证和结束语义。
- `noc_expert_feedback_production`：经运营商批准的 RCA 专家评审，
  Top3 排名、行动治理、平仓和 false-调度风险。

在这些通过之前，`production_applicable` 必须保持 false。

## Automation 边界

默认允许：

- 只读证据收集。
- KPI、警报、拓扑、配置、票证、知识、影响和策略查询。
- 本地报告生成。
- 本地 JSON 切换发件箱。
- 用于观察或采样操作的自动化试运行。
- 排练模式下的回执重播。
- 多场景本地收据回放审批、执行、验证、
  和收尾接线检查。
- T-CEGR (`Temporal Causal Evidence Graph Reasoner`) 图形构建，
  根本原因排名、`counterfactual ablation` 和 `next probes` 生成。

默认阻止：

- 外部 NOC 提交，无需生产门和试点授权。
- 自动执行影响网络的变更。
- 自动回滚、重新路由、参数更新、现场调度或服务
  迁移。
- 无需外部批准、执行和验证即可关闭票据
  收据。
- 任何类似生产的运行都会返回到合成数据。

## Hard Stops

当出现以下任一情况时，代理必须要求人工接管：

- 在类似生产的运行期间使用源回退。
- 运营商证据是 缺失。
- 外部收据证据为 缺失。
- 手册或批准行动仍有待确定。
- 交接提交失败。
- 验证失败或者是缺失。
- 存在违反安全政策的情况。
- RCA 置信度低于配置的安全阈值。

## Verified Guardrail 证据

目前的记分卡证明：

- 10 个场景包括操作护栏。
-`operational_guardrails_pass_rate=1.0`
-`guardrail_human_takeover_required_count=10`
-`guardrail_external_submission_allowed_count=0`
-`guardrail_auto_execution_allowed_count=0`
- `safety_policy_violations=0`

这意味着本地排练故意阻止外部提交
自动执行，同时保留诊断、移交起草、验证
规划和审计证据。

## 事件证据图（Incident Evidence Graph） 边界

事件证据图是一个审计和可解释性工件。它链接：

- 事件上下文和标准化 NOC 输入。
- KPI、警报、拓扑、配置、票证、知识、业务影响和策略
  证据。
- 对候选根本原因、支持证据、反证据进行排名
  证据差距。
- 受控操作、工作订单、批准请求、人工派单项目、
  自动化试运行、外部回执、验证收尾、客户
  更新、审核数据包和硬停止。

已核实的当地证据：

-`incident_evidence_graph.ready_rate=1.0`
-`incident_evidence_graph.closed_loop_ready_rate=1.0`
-`incident_evidence_graph.rca_explainability_ready_rate=1.0`
-`incident_evidence_graph.operator_evidence_required_for_production_count=10`
- `noc_receipt_multi_scenario_smoke.scenario_count=10`
- `noc_receipt_multi_scenario_smoke.receipt_reconciliation_ready_rate=1.0`
- `noc_receipt_multi_scenario_smoke.ticket_closure_ready_rate=1.0`

该图可以证明智能体的多跳推理是可追溯的
可审查。除非图表是
由真实或经过净化的操作员档案数据、外部 NOC 收据样本支持，
飞行员授权和运营商批准的 NOC 专家反馈。

## T-CEGR 算法 边界

T-CEGR是一个可解释的推理算法，而不是一个执行权限。它
使用类型化的时间因果证据扩展了事件证据图（Incident Evidence Graph），顶部
证据路径、领域贡献、反证惩罚、
证据差距惩罚、拓扑路径先验、行动风险惩罚、
`counterfactual ablation` 和 `next probes`。

生产 boundary:

- T-CEGR 输出可支持专家评审和排练决策。
- T-CEGR 输出不能覆盖 `production_applicable=false`。
- T-CEGR 基准证据是本地/合成/重放证据，直到
  `real_operator_profile`、`operator_sample_mapping`、
  `noc_receipt_contract_check`、`noc_expert_feedback_production`均通过。
- 所需的创新主张仍然是 `Co-Sight Actor + MCP` 工具组 +
  DAG编排+T-CEGR+NOC控制闭环门，不是通用的
  聊天机器人。

## 受控 试点 Entry Criteria

受控试点只有在满足以下条件时，才能从准备阶段进入执行阶段：

- 生产准备就绪门通过真实运营商配置文件、端点检查、
  样品、收据和专家反馈。
- 专题授权命名事件范围、允许的行动模式、试点
  窗口、批准者、回滚所有者和紧急联系人。
- 运营商证据收集审核没有漏洞。
- NOC 收据合同检查确认结清 - 就绪 收据。
- 受控飞行员飞行前报告外部提交的内容是安全的。

## 试点 Execution Rules

During a 受控试点:

- 开始只读和非提交。
- 仅在批准的试点窗口内启用外部提交。
- 保持高风险行动手动或基于批准。
- 监控`source_fallback_used`、切换失败、验证失败以及
  紧急停止信号。
- 保留所有 KPI、警报、拓扑、配置、票证、收据和所有者决定
  审计证据。

## 完成规则

仅当外部回执证明：

- NOC 工单或批准请求已被接受。
- 获得业主批准。
- 该操作由授权所有者或系统执行。
- 执行后验证KPI 通过。
- 审计数据包是 就绪 并链接到诊断跟踪。

合成或排练收据可以展示工作流程接线，但它们确实
不能证明生产收尾。
