# NetSight-CoPilot / 5G 网络 Operations 演示

`network_demo`是基于Co-Sight扩展主干构建的可运行5G智能操作包。它保持了最终竞赛交付的完整性，同时使提交树更易于检查、重新运行和审查。

当前 boundary:

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`

数据是根据操作员 NOC 字段和工作流程建模的合成/重播证据。在清除所有四个生产阻碍之前，不得将其描述为实时生产数据：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

## 优先打开

1. `README.md` - 开发人员输入并重新运行命令。
2. `docs/submission_index.md`——判断条目。
3. `docs/newcomer_full_run_manual.md` - 新人完整跑分、文件图、防御演示指南。
4. `docs/competition_cockpit/index.html` - 交互式10场景驾驶舱。
5. `docs/data_package_format.md` - 运行时控制台数据包合约。
6. `docs/frontend_runtime_gap_analysis.md` - 静态座舱间隙分析和本地运行时架构。
7. `docs/final_award_check.md` 和 `docs/final_award_check.json` - 汇总最终检查。
8. `docs/production_readiness_gate.md` 和 `docs/production_readiness_gate.json` - 生产边界和阻碍。

产品和提交条目：

-`docs/product_manual_zh.md`
-`docs/final_submission_package.md`
-`docs/final_award_readiness_matrix.md`
-`docs/final_competition_acceptance_v2.md`

## 目录映射

| 路径 | Role | 保留策略 |
| --- | --- | --- |
| `diagnosis/` |核心工作流程、评分、T-CEGR、EIG主动探测、决策前沿（Decision Frontier）、NOC交接、收尾、报告。 |核心运行时 |
| `mcp_servers/` | 9 个本地 MCP 服务器和 47 个工具。 |核心运行时 |
| `adapters/` |合成 JSON、real_api、NOC 切换、NOC 收据和集成配置文件适配器。 |核心运行时 |
| `data/`| 10 个场景目录、综合数据集、重播收据、边缘案例、专家反馈标签。 |核心运行时 |
| `workflows/`|用于 DAG/MCP/gate 审核的显式 JSON 工作流程配置。 |核心运行时 |
| `evaluation/`|可复制的烟雾、审计、基准、门控和最终奖励脚本。 |验证|
| `runtime_api/`| 本地 stdlib HTTP API，用于数据包上传、验证、空运行执行、事件和工件。 | 运行时控制台|
| `runtime_runs/`| 默认情况下，本地运行输出根用于上传的包、日志和工件。 |已生成，默认不提交 |
| `schemas/`| 数据集和聚合数据包 JSON 模式。 | 数据合同|
| `docs/`| 最终判断/产品报告和当前生成的证据。 | 提交 |
| `docs/competition_cockpit/` |交互式驾驶舱源代码、测试和本地依赖项。 | 提交/演示 |

## 保留核心能力

- 10 场景目录 和 回放覆盖.
- 9 MCP servers / 47 tools.
- Co-Sight `NetworkDiagnosisActor` + DAG + MCP 编排轨迹.
- T-CEGR 基准测试, 反事实消融, 下一步取证, 和 可解释性.
- 主动取证（Active Evidence Probe）/ 期望信息增益（Expected Information Gain）.
- 决策前沿（Decision Frontier） 动作排序.
- NOC 交接、回执回放、边界回执处理和闭环状态。
- `competition_cockpit` 交互式评审流程.
- `scorecard`、`dataset_realism_audit`、`production_readiness_gate` 和 `final_award_check`。
- 受控试点 证据包 和 生产阻塞项检查.

## 主要命令

运行竞赛演示:

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

列出场景：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --list-scenarios
```

运行单个场景:

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --scenario-id CASE-RADIO-INTERFERENCE-002
```

运行基准测试并刷新评分卡:

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
```

运行最终验证链:

```powershell
npm --prefix network_demo\docs\competition_cockpit test
.\.venv\Scripts\python.exe -X utf8 network_demo\runtime_api\serve.py --smoke
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
```

## Cockpit

本地提供驾驶舱服务：

```powershell
cd network_demo\docs\competition_cockpit
npm run serve
```

Open:

```text
http://127.0.0.1:5177/competition_cockpit/
```

驾驶舱从 `network_demo/docs/*.json` 获取 JSON，因此将最终的 JSON 工件保留在驾驶​​舱目录旁边，除非更新和测试 `src/main.js`。

## 运行台（Run Console）

驾驶舱现在还包括一个运行台（Run Console），用于一站式本地操作。这是前端操作加上本地后端执行，而不是纯粹的浏览器离线计算。浏览器处理上传、验证显示、运行选项、进度、日志、工件以及加载运行摘要；本地 Python API 保持诊断、T-CEGR、MCP、NOC 收据、基准、门控和最终检查工作由 Python 支持。

从仓库根目录启动本地运行 API：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\runtime_api\serve.py
```

然后打开 cockpit 地址 `http://127.0.0.1:5177/competition_cockpit/`. 在 运行台（Run Console）:

1. 选择`docs/data_package_format.md`后面的zip数据包。
2. 确认包验证和场景检测。
3. 选择单场景或全场景范围，然后选择基准、门限和最终检查选项。
4. 单击运行按钮并查看实时事件日志和工件列表。
5. 将 `run_summary.json` 加载回驾驶舱以获得特定于运行的横幅。

默认输出保持在 `network_demo/runtime_runs/{run_id}/input`、`network_demo/runtime_runs/{run_id}/logs` 和 `network_demo/runtime_runs/{run_id}/artifacts` 以下。 API 不会覆盖规范的 `network_demo/docs/*.json`，除非它显式地以 `--promote-to-docs` 启动。

要恢复静态评委展示路径，请停止 运行 API 或保持其离线。 `network_demo/docs/competition_cockpit/index.html` 仍会从现有 `network_demo/docs/*.json` 文件渲染，并且 运行台（Run Console） 会报告静态展示模式而不是崩溃。

## 最终 证据

| 证据 | 路径 |
| --- | --- |
| 评委入口 | `docs/submission_index.md` |
| 产品手册 | `docs/product_manual_zh.md` |
| 最终 package | `docs/final_submission_package.md` |
| 获奖 matrix | `docs/final_award_readiness_matrix.md` |
| 验收 v2 | `docs/final_competition_acceptance_v2.md` |
| 业务 scorecard | `docs/business_value_scorecard.md` |
| 工作流 explainer | `docs/workflow_config_explainer.md` |
| Co-Sight base proof | `docs/cosight_development_base_proof.md` |
| 数据集 realism audit | `docs/dataset_realism_audit.md`, `docs/dataset_realism_audit.json` |
| 生产 readiness gate | `docs/production_readiness_gate.md`, `docs/production_readiness_gate.json` |
| 评分卡 | `docs/scorecard.md`, `docs/scorecard.json` |
| T-CEGR 基准测试 | `docs/tcegr_algorithm_benchmark.md`, `docs/tcegr_algorithm_benchmark.json` |
| 最终 award check | `docs/final_award_check.md`, `docs/final_award_check.json` |

## 生成输出策略

历史计划、被取代的报告、旧的运行快照、缓存目录和先前的清理审核记录不属于主要判断路径的一部分。将活跃的提交界面集中在当前的 README、产品手册、提交索引、驾驶舱、记分卡、就绪门和最终奖励检查上。

不要移动这些复杂的生成目录，除非您还更新每个引用并重新运行验证链：

-`docs/noc_handoff_outbox/`
-`docs/platform_actor_smoke/`
-`docs/platform_demo_entry/`
-`docs/operator_evidence_request_packet/`
- `docs/operator_onboarding_bundle_template/`
- `docs/noc_pilot_rehearsal_bundle/`

它们可以通过 evaluation/demo scripts 重新生成，但当前的一些报告和门仍然使用它们现有的路径作为证据。
