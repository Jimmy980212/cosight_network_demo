# 最终 提交 包

本文件给评委一个最短打开顺序：先看可交互体验，再看机器可验证证据，最后看生产边界。当前最终口径：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

测试数据为 synthetic/replay 数据；事件证据图（Incident Evidence Graph）、NOC 回执回放 和 scorecard 证明比赛展示与受控试点准备，不证明真实生产上线。

## 推荐打开顺序

| 顺序 | 文件 | 证明什么 |
| ---: | --- | --- |
| 1 | `network_demo/docs/submission_index.md` | 唯一入口，统一最终口径、演示路线、核心证据和验收命令 |
| 2 | `network_demo/docs/competition_cockpit/index.html` | 10 场景切换、评委模式（Judge Mode）、DAG/MCP、T-CEGR、EIG、决策前沿（Decision Frontier）、NOC 闭环、商业价值、生产 blocker |
| 3 | `network_demo/docs/final_award_readiness_matrix.md` | 逐条映射 `0.md` 要求到仓库证据、脚本命令、状态、满足度和风险 |
| 4 | `network_demo/docs/product_manual_zh.md` | 产品定位、用户角色、核心流程、系统架构、数据、安全、部署、FAQ、答辩话术 |
| 5 | `network_demo/workflows/network_diagnosis_workflow.json` | 显式 workflow config，证明 DAG 并发、分支、循环/回溯、MCP、NOC handoff、receipt 和生产门禁 |
| 6 | `network_demo/docs/workflow_config_explainer.md` | 用评委可读语言解释 workflow config |
| 7 | `network_demo/docs/tcegr_algorithm_benchmark.md` | 算法指标、Top1/Top3、鲁棒性、EIG、决策前沿（Decision Frontier） |
| 8 | `network_demo/docs/benchmark_executive_summary.md` | 为什么比人工排障快、比普通 LLM 问答强、为什么 T-CEGR 是创新 |
| 9 | `network_demo/docs/business_value_scorecard.md` | MTTR、影响用户、误派风险、专家负担降低和市场化路径 |
| 10 | `network_demo/docs/dataset_realism_audit.md` | 数据字段完整度、真实感、负例/噪声/缺失/低影响场景边界 |
| 11 | `network_demo/docs/production_readiness_gate.md` | 主动说明 `production_applicable=false` 与四项 blocker |
| 12 | `network_demo/docs/cosight_development_base_proof.md` | Co-Sight 代码底座证据和“2.0+ 版本证明”剩余风险 |
| 13 | `network_demo/docs/final_award_check.md` | 最终聚合验收脚本输出 |

## 现场三分钟路线

1. 痛点：NOC 跨无线、承载、核心网、配置、工单和客服排障慢，证据难审计。
2. Co-Sight 编排：展示 workflow config 与 cockpit 中 DAG/MCP 调用链。
3. 多 MCP 取证：展示 9 server / 47 tools 覆盖 KPI、告警、拓扑、配置、工单、知识、业务、策略、因果。
4. T-CEGR 算法：展示 事件证据图（Incident Evidence Graph）、反证、ablation、主动取证（Active Evidence Probe）/EIG。
5. 修复建议：展示 决策前沿（Decision Frontier） 的风险、审批、MTTR 和动作排序。
6. NOC 闭环：展示工单、审批、复测、回执 replay 和审计包。
7. 商业价值：展示 4771 影响用户、346 分钟 MTTR 节省、5 个 P1。
8. 生产边界：展示四项 blocker，明确当前不能声称生产上线。

## 一键验收

```powershell
npm --prefix network_demo\docs\competition_cockpit test
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
```

## 提交边界

不可越界表述：

- 不能说已接入真实运营商生产 OSS/NMS/工单系统。
- 不能说可以自动执行高风险改网动作。
- 不能把本地回执 replay 当成外部 NOC 生产回执。
- 不能把 Co-Sight base version 说成 2.0+ 已证明，除非另附官方 tag/commit/package 证据。
