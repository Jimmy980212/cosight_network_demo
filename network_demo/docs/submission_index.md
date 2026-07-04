# NetSight-CoPilot 全国赛提交入口

本入口用于全国赛现场展示、评委自查和答辩 Q&A。当前最终口径固定为：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

测试数据是 synthetic/replay 数据，但按运营商 NOC 字段与流程建模；它不是真实生产数据。四项 blocker 未清零前，不得表述为生产上线或真实运营商生产可用。

## 首屏入口

1. [交互式比赛 Cockpit](competition_cockpit/index.html)  
   10 场景切换、总览卡片、Co-Sight DAG/MCP 调用链、T-CEGR 证据图、主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain）、决策前沿（Decision Frontier）、NOC 回执闭环、生产 blocker、商业价值和一键 3 分钟演示。

2. [产品说明书](product_manual_zh.md)  
   覆盖产品定位、用户角色、核心流程、系统架构、算法说明、数据说明、运行命令、演示脚本、安全边界、试点接入路径和 FAQ。

3. [最终验收 V2](final_competition_acceptance_v2.md)  
   给出四项评分满足情况、前端打开方式、数据完整性、算法创新证据、Co-Sight 能力使用证据、演示流程和未解决生产证据缺口。

4. [数据真实性审计](dataset_realism_audit.md)  
   10 场景网络域、故障类型、KPI/告警/拓扑/工单/回执字段完整度，以及 缺失证据、噪声证据、错误告警、低业务影响误报 等边界场景摘要。

5. [显式工作流配置说明](workflow_config_explainer.md)  
   对应机器可读配置 [network_diagnosis_workflow.json](../workflows/network_diagnosis_workflow.json)，证明入口事件、Actor、DAG、并发取证、分支、回溯、MCP 调用、NOC 交接、回执闭环、审计输出和生产门禁均已显式建模。

6. [最终评分满足矩阵](final_award_readiness_matrix.md)  
   按 `C:\Users\lenovo\Desktop\0.md` 逐条建立“要求 -> 当前证据 -> 脚本命令 -> 状态 -> 是否满足 -> 剩余风险”矩阵。

7. [基准测试 执行摘要](benchmark_executive_summary.md)  
   用评委能读懂的语言解释为什么比人工排障快、比普通 LLM 问答强、为什么 T-CEGR / 事件证据图（Incident Evidence Graph） / EIG / 决策前沿（Decision Frontier） 是创新点。

8. [最终提交包](final_submission_package.md)  
   说明现场应按什么顺序打开文件、每个文件证明什么，以及最后一键验收命令。

9. [Co-Sight 开发底座证明](cosight_development_base_proof.md)  
   说明本仓库 Co-Sight 源码、license、安装脚本、Actor/MCP 扩展点证据，并保守标注 Co-Sight 2.0+ 官方版本证明仍需额外 artifact。

## Cockpit 打开方式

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

## 核心证据

- [评分卡 JSON](scorecard.json)：10 场景、9 个 MCP server / 47 个工具、Top1/Top3、商业价值与 readiness 指标。
- [生产 readiness gate](production_readiness_gate.md)：`competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。
- [平台 demo entry trace](platform_demo_entry_trace.md)：自然语言问题进入 Co-Sight planner、TaskManager/DAG、NetworkDiagnosisActor、MCPEngine、MCP tool、actor_role_trace 和 network_demo 诊断闭环。
- [T-CEGR 基准测试](tcegr_algorithm_benchmark.md)：T-CEGR、反事实消融、下一步取证、主动取证（Active Evidence Probe）/EIG、决策前沿（Decision Frontier） 和 10 场景算法对比。
- [NOC receipt multi-scenario smoke](noc_receipt_multi_scenario_smoke.md)：10/10 场景本地回执 replay 通过，并保持生产边界。
- [Presentation artifacts smoke](presentation_artifacts_smoke.md)：评委材料完整性检查。
- [工作流 config](../workflows/network_diagnosis_workflow.json)：Co-Sight DAG、并发、分支、回溯、MCP 工具调用、NOC 闭环与生产门禁的显式配置。
- [最终 award readiness matrix](final_award_readiness_matrix.md)：逐项映射 0.md 评分与提交要求。
- [基准测试 executive summary](benchmark_executive_summary.md)：算法、效率、LLM 对比和创新点摘要。
- [最终 submission package](final_submission_package.md)：评委打开顺序和最终交付包说明。
- [Co-Sight development base proof](cosight_development_base_proof.md)：开发底座证据与版本证明边界。

## Co-Sight 与算法关键词

-`Co-Sight Actor + MCP`
-`Incident Evidence Graph`
-`incident_evidence_graph_smoke`
-`traceability`
- `T-CEGR`
- `Temporal Causal Evidence Graph Reasoner`
- `counterfactual ablation`
-`next probes`
- `Active Evidence Probe`
- `Expected Information Gain`
- `Decision Frontier`
- `recommend_action_frontier`

## 生产边界

必须保留的四项生产 blocker：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

这些 blocker 未满足前：

- 不能声称接入真实运营商生产系统。
- 不能声称自动执行高风险改网动作。
- 不能把本地 synthetic/replay 回执当成真实生产关单证据。
- 不能把 事件证据图（Incident Evidence Graph） 的 traceability 当成生产适用性证明。

## 推荐现场展示顺序

1. 打开 [交互式比赛 Cockpit](competition_cockpit/index.html)，说明最终口径。
2. 点击一键演示模式，按“痛点 -> Co-Sight 编排 -> 多 MCP 取证 -> T-CEGR 算法 -> 修复建议 -> NOC 闭环 -> 商业价值 -> 生产边界”讲解。
3. 切换 `CASE-RADIO-INTERFERENCE-002`、`CASE-ALARM-SUPPRESSED-008`、`CASE-FALSE-ALARM-009` 等场景，证明 10 场景覆盖和边界测试。
4. 打开 [最终评分满足矩阵](final_award_readiness_matrix.md)，按 0.md 逐条证明要求已映射到文件和命令。
5. 打开 [T-CEGR 基准测试](tcegr_algorithm_benchmark.md) 和 [基准测试 执行摘要](benchmark_executive_summary.md)，说明算法不是提示词堆叠，而是可复现模块与 benchmark。
6. 打开 [显式工作流配置说明](workflow_config_explainer.md)，说明工作流不是口头描述，而是可检查 JSON 配置。
7. 打开 [数据真实性审计](dataset_realism_audit.md)，说明 synthetic/replay 数据的字段完整度和边界。
8. 打开 [生产 readiness gate](production_readiness_gate.md)，主动说明四项 blocker 和试点接入路径。
9. Q&A 时使用 [产品说明书](product_manual_zh.md)、[最终提交包](final_submission_package.md) 和 [最终验收 V2](final_competition_acceptance_v2.md) 收口。

## 最终验收命令

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_demo_entry.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_actor_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
npm --prefix network_demo\docs\competition_cockpit test
```
