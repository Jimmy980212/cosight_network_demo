# NetSight-CoPilot 产品说明书

版本日期：2026-07-01

## 1. 产品定位

NetSight-CoPilot 是面向运营商 NOC 的通信网络故障根因诊断与受控闭环处置智能体。它把一次 5G、承载、核心网或企业 SLA 事件，从告警/KPI/拓扑/配置/工单等多源证据，编排成可审计的 Co-Sight DAG，并输出根因排序、反证、下一步取证建议、动作治理、NOC 交接、回执闭环和审计材料。

本版本定位为“全国赛交互展示与答辩闭环版”：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

当前测试数据是合成/回放数据，但按运营商 NOC 字段与流程建模；它不是真实生产数据，也不能替代真实运营商 profile 配置、脱敏样例、外部 NOC 回执和运营商专家反馈。

## 2. 用户角色

- NOC 一线值班：录入事件、查看多域证据、确认建议取证和处置边界。
- 专业域工程师：复核无线、承载、核心网、配置、工单和历史案例证据。
- NOC 值班长/审批人：检查 决策前沿（Decision Frontier） 动作排序、审批要求、回退条件和 hard stop。
- 试点交付负责人：准备真实 profile 配置、脱敏样例、回执契约、专家反馈和受控试点材料。
- 评委/答辩专家：通过 cockpit、scorecard、benchmark、gate 和审计文档验证作品完整度。

## 3. 核心流程

1. 事件归一化：从场景 catalog 或 NOC 事件文本提取小区、网元、时间窗、业务和告警上下文。
2. Co-Sight 编排：`NetworkDiagnosisActor` 承接通信网络任务，`DiagnosisWorkflow` 生成 DAG 式证据链。
3. MCP 多域取证：9 个 MCP server / 47 个工具覆盖 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略治理和因果推理。
4. 根因推理：T-CEGR 构建 事件证据图（Incident Evidence Graph） / Temporal 因果 证据 图，执行排序、反证和 反事实消融。
5. 主动取证：主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） 根据不确定性、证据缺口、业务风险和 MCP 成本推荐 下一步取证。
6. 动作治理：决策前沿（Decision Frontier） 通过 `recommend_action_frontier` 对处置动作做多目标排序，保留审批、回退和人工接管边界。
7. NOC 闭环：生成工单草稿、审批请求、人工派单、dry-run 观察、客户说明、复测计划和审计包。
8. 回执与关单：本地 replay 可验证 10 场景 NOC 回执闭环，但真实生产关单仍需外部 NOC 回执契约与证据。

## 4. 系统架构

核心文件与入口：

- `app/cosight/agent/actor/network_diagnosis/agent.py`：平台侧通信网络 Actor。
- `config/mcp_server_config.json`：通信网络 MCP server 注册面。
- `network_demo/diagnosis/workflow.py`：诊断 DAG、证据链、T-CEGR、EIG、决策前沿（Decision Frontier） 和闭环汇总。
- `network_demo/workflows/network_diagnosis_workflow.json`：显式工作流配置，覆盖入口事件、Actor、DAG 节点、并发取证、分支、回溯、MCP 调用、NOC 交接、回执和生产门禁。
- `network_demo/docs/workflow_config_explainer.md`：工作流配置说明，供评委核查。
- `network_demo/mcp_servers/network_causal_mcp.py`：暴露 T-CEGR、主动取证（Active Evidence Probe）/EIG 和 决策前沿（Decision Frontier） 工具。
- `network_demo/evaluation/run_platform_demo_entry.py`：自然语言进入 Co-Sight 平台的演示入口。
- `network_demo/docs/competition_cockpit/index.html`：交互式比赛 cockpit。
- `network_demo/docs/final_award_readiness_matrix.md`：按全国赛 0.md 要求逐条映射证据、脚本、状态与风险。
- `network_demo/docs/benchmark_executive_summary.md`：面向评委的 benchmark 与创新摘要。
- `network_demo/docs/final_submission_package.md`：评委打开顺序与最终交付包说明。
- `network_demo/docs/cosight_development_base_proof.md`：Co-Sight 开发底座证据与版本证明边界。

架构链路：

`用户事件 -> Co-Sight Planner -> TaskManager/DAG -> NetworkDiagnosisActor -> MCPEngine -> MCP tools -> Incident Evidence Graph -> T-CEGR/EIG/Decision Frontier -> NOC handoff -> receipt replay -> readiness gate`

## 5. 算法说明

### T-CEGR

T-CEGR 全称 时序因果证据图推理器（时序因果证据图推理器（Temporal 因果证据图 Reasoner））。它将 KPI、告警、拓扑、配置、工单、知识库、业务影响、动作治理、回执、复测和 guardrail 证据组织成 typed temporal 因果证据图，并计算：

- 支持证据强度
- 反证惩罚
- 证据缺口惩罚
- 时间对齐
- 拓扑路径先验
- 业务影响
- 动作风险

benchmark 结果显示 10 场景 Top1=1.0、Top3=1.0，反事实消融 Top1 稳定率=1.0。事件证据图（Incident Evidence Graph） 证明 traceability，不证明生产可用。

### 主动取证（Active Evidence Probe） / EIG

主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） 是本版本新增的可复现主动取证算法。它根据当前根因不确定性、T-CEGR evidence gap、业务风险、排名熵和 MCP 工具取证成本，为下一步 evidence collection 推荐最高价值的 MCP 调用。

输出字段包括：

-`information_gain`
-`cost`
-`mcp_server`
-`mcp_tool`
- `expected_uncertainty_reduction`
- `business_risk_score`
- `evidence_gap_score`

当前 benchmark：Active 取证 就绪 率=1.0，mean_eig_information_gain=0.2037，mean_expected_uncertainty_reduction=0.1872。该算法只推荐取证，不授权生产执行。

### 决策前沿（Decision Frontier）

决策前沿（Decision Frontier） 是 T-CEGR 之后的动作治理层，通过 `recommend_action_frontier` 对候选动作做 Pareto/多目标排序，指标包括根因置信度、SLA 风险、动作风险、可逆性、审批成本、证据缺口、误派风险和预期 MTTR 节省。当前 benchmark 中 就绪 率=1.0，审批命中率=1.0。

## 6. 数据说明

当前使用的数据模式：

- `data_modes=["synthetic"]`
- `source_systems=["network_demo_json"]`
- 数据集覆盖 `action_policy`、`alarm_events`、`business_impact`、`config_snapshots`、`fault_cases`、`kpi_samples`、`tickets`、`topology`
- `source_fallback_used_count=0`

`dataset_realism_audit.json/md` 证明 10 个场景覆盖 6 类网络域、5 类故障类型，KPI/告警/拓扑/配置/工单/回执字段完整度为 1.0，并覆盖 缺失证据、噪声证据、错误告警、低业务影响误报 等边界场景。

重要边界：这些数据是合成/回放测试数据，按运营商 NOC 字段与流程建模，不是真实运营商生产数据。

## 7. 运行命令

后端与评测：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_demo_entry.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_actor_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
```

交互 cockpit：

```powershell
cd network_demo\docs\competition_cockpit
npm run serve
```

打开：

`http://127.0.0.1:5177/competition_cockpit/`

前端 smoke：

```powershell
npm --prefix network_demo\docs\competition_cockpit test
```

最终一键验收：

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
```

## 8. 三分钟演示脚本

1. 痛点：NOC 跨无线、承载、核心网、客服、工单和配置系统排障慢，证据难审计，动作有风险。
2. Co-Sight 编排：展示 cockpit 中 DAG/MCP 调用链，说明自然语言问题进入 `NetworkDiagnosisActor`。
3. 多 MCP 取证：展示 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略和因果 MCP 的 9 server / 47 tools。
4. T-CEGR 算法：展示证据图、反事实消融、主动取证（Active Evidence Probe）/EIG 和 决策前沿（Decision Frontier）。
5. 修复建议：展示处置、回退、验证计划、审批要求和误派风险。
6. NOC 闭环：展示工单、审批、复测、回执 replay 和 10/10 场景 close-就绪。
7. 商业价值：展示影响用户、P1/P2 覆盖、MTTR 节省和可复制场景。
8. 生产边界：展示四个 blocker，并明确 `production_applicable=false`。

一键演示模式已在 cockpit 中按“痛点 -> Co-Sight 编排 -> 多 MCP 取证 -> T-CEGR 算法 -> 修复建议 -> NOC 闭环 -> 商业价值 -> 生产边界”高亮。

## 9. 安全边界

当前系统不允许把演示证据描述为真实生产上线。以下 blocker 未满足前，必须保持 `production_applicable=false`：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

高风险网络动作保持人工审批、dry-run 或 hard stop；默认不允许外部提交、自动改网或自动生产关单。

## 10. 试点接入路径

受控试点可按以下路径推进：

1. 运营商提供真实 profile 配置：OSS/NMS/CMDB/工单/审批/回执 endpoint、认证方式、字段契约和访问边界。
2. 提供脱敏样例：KPI、告警、拓扑、配置、工单、知识库、回执和复测结果，完成字段映射。
3. 运行 profile 配置 与样例检查：`run_integration_profile_check.py`、样例质量矩阵、回执契约检查。
4. 只读联调：先验证取证、根因排序、证据图和报告，不执行改网动作。
5. NOC 专家复核：对 Top1/Top3、反证、下一步取证、工单建议和回执闭环给出反馈。
6. 门禁复跑：只有四项 blocker 全部清零后，才可重新评估生产适用性。

## 11. FAQ

**Q: 现在能说生产上线了吗？**  
A: 不能。当前是比赛展示和受控试点准备状态，`production_applicable=false`。

**Q: 数据是真实运营商数据吗？**  
A: 不是。数据是 synthetic/replay 测试数据，但字段和流程按运营商 NOC 场景建模。

**Q: EIG 会自动执行取证或改网吗？**  
A: 不会。主动取证（Active Evidence Probe）/EIG 只推荐下一步 MCP evidence collection，不授权生产动作。

**Q: 为什么还需要外部 NOC 回执？**  
A: 本地 replay 能证明闭环逻辑，但真实生产关单必须由外部工单、审批、执行和复测回执支撑。

**Q: 评委应先看哪里？**  
A: 先看 `submission_index.md`，再打开 `competition_cockpit/index.html`、`final_award_readiness_matrix.md`、`final_submission_package.md`、`network_demo/workflows/network_diagnosis_workflow.json`、`scorecard.json` 和 `production_readiness_gate.json`。

**Q: Co-Sight 2.0+ 已完全证明了吗？**  
A: 还不能这么说。仓库能证明基于 Co-Sight 源码、Actor/MCP/DAG 扩展点完成二次开发，但 `setup.py` version=`1.0`、README release 示例为 `v0.0.1`，且本地 `.git` 元数据不可用；需要额外官方 tag/commit/package artifact 才能完整证明 2.0+。

## 12. 评委答辩话术

两分钟介绍：

NetSight-CoPilot 是面向运营商 NOC 的 5G 网络智能运维智能体。它基于 Co-Sight 多智能体协同和 DAG 编排，把一次网络故障从事件输入、KPI/告警/拓扑/配置/工单多域取证，到 T-CEGR 时序因果证据图、主动取证（Active Evidence Probe） 主动取证、决策前沿（Decision Frontier） 动作治理，再到 NOC 工单、审批、复测、回执和审计闭环串起来。当前仓库可复跑 10 个 synthetic/replay 场景，覆盖 9 个 MCP server、47 个工具、16 个 DAG 节点和 33 次 MCP 调用；benchmark 中 Top1/Top3 都为 1.0，累计影响用户 4771，预计 MTTR 节省 346 分钟。我们主动保持 `production_applicable=false`，因为真实 operator profile 配置、脱敏样例、外部 NOC 回执和专家反馈还没有补齐。也就是说，这不是在夸口生产上线，而是一个证据链完整、可演示、可复跑、可进入受控试点的全国赛作品。

为什么有一等奖竞争力：

它的竞争力来自四点。第一，创新性不是 UI 包装，而是 T-CEGR / 事件证据图（Incident Evidence Graph） / EIG / 决策前沿（Decision Frontier） 组成的可计算排障链路。第二，技术深度有 Co-Sight Actor、DAG、9 类 MCP 工具和多跳推理证据支撑。第三，完整度体现在 cockpit、workflow config、scorecard、benchmark、NOC handoff、回执回放、production gate 和 最终获奖检查 都能复跑。第四，商业价值直接对齐 NOC 的 MTTR、误派单、专家负担、客户影响和跨网络域复制场景，同时保留生产门禁，避免把比赛 demo 过度包装成真实上线。
