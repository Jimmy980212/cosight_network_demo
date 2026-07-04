# NetSight-CoPilot 最终验收 V2

生成日期：2026-06-25

## 1. 最终结论

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

NetSight-CoPilot 已达到“全国赛交互展示与答辩闭环版”要求：有 10 场景可切换 cockpit、Co-Sight DAG/MCP 调用链、T-CEGR 证据图、主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain）、决策前沿（Decision Frontier）、NOC 回执闭环、数据真实性审计和生产门禁。

当前测试数据是合成/回放数据，但按运营商 NOC 字段与流程建模；它不是实时生产数据。四项真实生产 blocker 未清零前，不得声称生产上线或真实运营商生产可用。

本轮最终验收复跑结果：
- `run_platform_demo_entry.py`：通过
- `run_platform_actor_smoke.py`：通过
- `run_tcegr_algorithm_benchmark.py`：通过
- `run_benchmark.py`：通过
- `run_production_readiness_gate.py`：通过，且继续保留 4 项生产 blocker
- `run_presentation_artifacts_smoke.py`：通过
- `npm --prefix network_demo\docs\competition_cockpit test`：通过，2/2 前端 smoke 通过
- 前端渲染验证：通过，桌面 1280x720 与移动 390x844 均能渲染 cockpit；浏览器 DOM 检查确认 10 场景选择器、无控制台 error/warn、场景切换有效、算法阶段高亮有效
- `network_demo/workflows/network_diagnosis_workflow.json`：新增显式工作流配置，覆盖入口事件、Actor、并发 DAG、分支/回溯、MCP 调用、NOC 交接、回执闭环和生产门禁
- `network_demo/docs/final_award_readiness_matrix.md`：新增按 0.md 逐项映射的最终评分矩阵
- `network_demo/docs/final_submission_package.md`：新增评委打开顺序与最终提交包
- `network_demo/docs/benchmark_executive_summary.md`：新增 benchmark 与创新摘要
- `network_demo/docs/cosight_development_base_proof.md`：新增 Co-Sight 开发底座证明与 2.0+ 版本证据边界

## 2. 全国赛四项评分满足情况

| 评分项 | 权重 | 验收结论 | 证据 |
| --- | ---: | --- | --- |
| 创新性 | 30% | 满足比赛展示 | Co-Sight Actor + MCP 协同、事件证据图（Incident Evidence Graph）、T-CEGR、主动取证（Active Evidence Probe）/EIG、决策前沿（Decision Frontier）、NOC 受控闭环 |
| 技术深度 | 10% | 满足比赛展示 | 9 个 MCP server / 47 个工具、16 个 DAG 节点、33 次 MCP 调用、actor_role_trace、benchmark/gate 可复跑 |
| 完整度与实用性 | 20% | 满足比赛展示与受控试点准备 | 10 场景、报告、cockpit、scorecard、NOC handoff、10/10 回执 replay、presentation smoke |
| 商业与社会价值 | 40% | 满足比赛展示 | 4771 累计影响用户、346 分钟预计 MTTR 节省、P1 场景覆盖、工单/审批/复测/审计包 |

## 3. 交互前端

入口文件：

-`network_demo/docs/competition_cockpit/index.html`
-`network_demo/workflows/network_diagnosis_workflow.json`
-`network_demo/docs/workflow_config_explainer.md`

推荐打开方式：

```powershell
cd network_demo\docs\competition_cockpit
npm run serve
```

浏览器打开：

`http://127.0.0.1:5177/competition_cockpit/`

本轮前端 smoke 验证范围：

- 页面加载、title 与 `app-ready` 就绪状态。
- 所有源 JSON 可 fetch，核心指标与 `scorecard.json`、`production_readiness_gate.json`、`platform_demo_entry_trace.json`、`tcegr_algorithm_benchmark.json`、`dataset_realism_audit.json` 一致。
- 场景选择器包含 10 个选项，切换到第二个场景后 主动取证（Active Evidence Probe） 卡片跟随 benchmark 数据变化。
- 一键 3 分钟演示可进入“痛点”，手动切到“算法”后算法区被高亮。
- 移动端 390x844 下场景选择器、演示按钮、总览和生产 blocker 可见。

前端 cockpit 覆盖：

- 10 个场景选择器，不能只展示 `CASE-5G-SPEED-DROP-001`
- 总览卡片：场景数、MCP 工具数、Top1/Top3、EIG、NOC 回执、生产 blocker、业务价值、production flag
- Co-Sight DAG/MCP 调用链
- T-CEGR 证据图摘要与 领域贡献
- 主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain） 取证项 列表
- baseline 下一步取证、T-CEGR 下一步取证、EIG 主动取证项 对比
- 决策前沿（Decision Frontier） 动作排序
- NOC 回执闭环
- 生产门禁四大 blocker
- 商业价值指标与 `dataset_realism_audit`
- 评委模式（Judge Mode）：显式评委演示模式、评分四象限和“为什么能拿高分”答辩摘要卡
- 一键 3 分钟演示高亮：“痛点 -> Co-Sight 编排 -> 多 MCP 取证 -> T-CEGR 算法 -> 修复建议 -> NOC 闭环 -> 商业价值 -> 生产边界”

## 4. 测试数据完整性

数据审计产物：

- `network_demo/docs/dataset_realism_audit.json`
- `network_demo/docs/dataset_realism_audit.md`

审计结果：

- 状态=`ok`
- scenario_count=`10`
- average_field_coverage_rate=`1.0`
- network 域=`6` 类：alarm_suppression、core_upf、false_alarm_low_impact、mobility_config、ran_radio、transport
- fault 类型=`5` 类：alarm_suppression_outage、false_alarm_low_impact、mobility_parameter_change、radio_quality_interference、transport_congestion
- 边界场景覆盖：missing_evidence、noisy_evidence、wrong_alarm、wrong_or_suppressed_alarm、low_business_impact_false_positive、high_business_impact_sla_edge

数据边界：

- 数据模式为 synthetic/replay。
- 字段和流程按运营商 NOC KPI、告警、拓扑、配置、工单、回执和复测流程建模。
- 不含真实运营商生产 profile 配置、脱敏生产样例或外部 NOC 回执证据。

## 5. 算法创新证据

T-CEGR基准：

- 状态=`ok`
- scenario_count=`10`
- 前1=`1.0`
- 前3=`1.0`
- 反事实消融Top1稳定率=`1.0`
- 缺失 证据稳健性 Top1=`1.0`
- 噪声证据稳健性 Top1=`1.0`

主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain）：

- active_probe_ready_rate=`1.0`
- active_probe_ready_count=`10`
- mean_eig_information_gain=`0.2037`
- mean_eig_expected_uncertainty_reduction=`0.1872`
- 每个取证项展示信息增益、成本、MCP server/tool 和期望不确定性降低

决策前沿（Decision Frontier）：

- decision_frontier_ready_rate=`1.0`
- 人工审批命中 率=`1.0`
- 与 baseline/T-CEGR 动作策略对比保留真实结果，不伪装生产效果

关键实现：

-`network_demo/diagnosis/temporal_causal_evidence.py`
-`network_demo/diagnosis/active_evidence_probe.py`
-`network_demo/diagnosis/decision_frontier.py`
-`network_demo/mcp_servers/network_causal_mcp.py`

## 6. Co-Sight 能力使用证据

平台演示 trace：

- `network_demo/docs/platform_demo_entry_trace.json`
- 状态=`ok`
- DAG 节点=`16`
- MCP calls=`33`
- MCP servers=`9`
- available tools=`47`
- actor_role_count=`13`
- `NetworkDiagnosisActor`、TaskManager/DAG、MCPEngine、MCP tools、actor_role_trace 均有结构化证据

评分卡：

-`network_demo/docs/scorecard.json`
- scenario_count=`10`
- 前1=`1.0`
- 前3=`1.0`
- avg_trace_success_rate=`1.0`
- business_value_complete_rate=`1.0`
- affected_users_total=`4771`
- mttr_saved_minutes_total=`346`

NOC 回执闭环：

-`network_demo/docs/noc_receipt_multi_scenario_smoke.json`
- 状态=`ok`
- scenario_count=`10`
- passed_count=`10`
- total_applied_receipts=`251`
- total_verification_passed=`98`
- total_ticket_closeout_actions=`40`
- production_applicable=`false`

## 7. 演示流程

1. 打开 `submission_index.md`，说明最终口径。
2. 打开 `competition_cockpit/index.html`，点击一键演示模式。
3. 在“痛点”阶段说明跨专业排障、证据分散和高风险动作问题。
4. 在“Co-Sight 编排”阶段展示 DAG/MCP 调用链和 9/47 工具覆盖。
5. 在“算法”阶段展示 T-CEGR、事件证据图（Incident Evidence Graph）、主动取证（Active Evidence Probe）/EIG 和 决策前沿（Decision Frontier）。
6. 在“修复建议”阶段展示 决策前沿（Decision Frontier） 的误派风险、动作风险、审批命中和 MTTR 节省。
7. 切换 2-3 个不同场景，证明不是单一 happy path。
8. 在“闭环”阶段展示 NOC 回执 replay、复测和关单动作。
9. 在“商业价值”阶段展示影响用户、P1/P2 覆盖、MTTR 节省和可复制落地路径。
10. 在“生产边界”阶段展示四项 blocker 和 `production_applicable=false`。
11. Q&A 时打开 `product_manual_zh.md`、`workflow_config_explainer.md`、`dataset_realism_audit.md`、`production_readiness_gate.md` 和 `tcegr_algorithm_benchmark.md`。
12. 追问评分逐项满足时打开 `final_award_readiness_matrix.md`；追问提交顺序时打开 `final_submission_package.md`；追问 Co-Sight 2.0+ 底座时打开 `cosight_development_base_proof.md` 并保守说明仍需官方版本 artifact。

## 8. 未解决的生产证据缺口

`production_readiness_gate.json` 当前状态：

- 状态=`warning`
- competition_ready=`true`
- controlled_pilot_ready=`true`
- production_applicable=`false`
- total_checks=`46`
- 通过=`42`
- failed_warnings=`4`

仍未清零的生产 blocker：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

这些 blocker 未满足前，系统只可表述为比赛展示与受控试点准备完成，不能表述为真实生产上线。

## 9. 验收命令

```powershell
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_demo_entry.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_platform_actor_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
npm --prefix network_demo\docs\competition_cockpit test
```

最终口径：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`
