# 网络 诊断 工作流配置说明

`network_demo/workflows/network_diagnosis_workflow.json` 是 NetSight-CoPilot 竞赛提交的显式工作流程配置。它将存储库现有的 Co-Sight 电信演示映射到法官可读的 DAG 合约中。

## 它证明了什么

- **进入事件**：NOC 事件文本、场景目录 ID 或模拟真实 api 事件负载可以进入相同的工作流程。
- **参与者角色**：Co-Sight 规划者、`NetworkDiagnosisActor`、证据收集者、T-CEGR 推理者、主动取证（Active Evidence Probe）顾问、决策前沿（Decision Frontier）州长、NOC 移交所有者和准备审核员有明确的职责。
- **DAG 编排**：工作流程定义 `identify -> parallel evidence collection -> knowledge -> T-CEGR -> active_probe/RCA -> impact/action/governance -> Decision Frontier -> NOC handoff -> receipt -> report`。
- **并行性**：KPI、警报、拓扑、配置和票证证据在 `identify` 之后扇出并在 `knowledge` 之前加入。
- **分支**：传输、无线电、移动性、核心 UPF、警报抑制和 false 警报路径被建模为分支规则。
- **循环/回溯**：当不确定性存在时，主动取证（Active Evidence Probe）循环回 MCP 证据源； T-CEGR反事实消融删除证据域以测试排名稳定性；收货核实后即可重新开始后续工作。
- **MCP 工具调用**：每个证据节点列出存储库使用的实际 MCP 服务器/工具名称。
- **根原因排名**：T-CEGR 保持推理链深度超过四跳，并指向可重现的基准工件。
- **事件证据图（Incident Evidence Graph）**：工作流程将证据明确路由到事件证据图（Incident Evidence Graph）/临时证据证据图层，以便法官可以将每个 RCA 索赔追溯到 KPI、警报、拓扑、配置、票证、知识、业务、收据和护栏证据。
- **NOC 交接**：工作订单、审批请求、人工派单、客户更新、验证计划、收据重播和审核数据包仍然是本地/试运行工件。
- **生产门**：`production_applicable=false` 是工作流程合同的一部分，直到提供真实运营商资料、经过消毒的样品、外部 NOC 收据证据和 NOC 专家反馈。

## Why JSON

JSON 在 Windows 上保持最终奖励检查不依赖。新的最终检查脚本可以使用标准库解析此文件，并验证是否存在所需的节点、MCP 调用、生产阻止程序和验证命令。

## 真相来源

该配置与以下内容一致：

- `network_demo/docs/platform_demo_entry_trace.json` 用于说明 16 节点 DAG 和 33 次 MCP 调用。
- `network_demo/docs/tcegr_algorithm_benchmark.json` 用于 T-CEGR、EIG、鲁棒性和 决策前沿（Decision Frontier） 指标.
- `network_demo/docs/noc_receipt_multi_scenario_smoke.json` 用于本地回执回放。
- `network_demo/docs/production_readiness_gate.json` 用于记录剩余 4 个生产阻塞项。

## Judge Usage

当法官询问该项目是否有真正的工作流程文件而不仅仅是屏幕截图或报告时，在驾驶舱演示后打开工作流程配置。答案是：

> 工作流程是明确的、机器可读的，并且与可运行的工件相关联。它演示了 Co-Sight DAG 编排、并行 MCP 证据收集、分支和循环逻辑、根本原因排名、NOC 切换、收据收尾以及防止过度声明的生产门。
