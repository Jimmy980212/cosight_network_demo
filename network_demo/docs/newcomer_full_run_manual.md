# NetSight-CoPilot 新人完整运行使用手册

本文面向第一次接手 `network_demo` 的开发者、答辩同学、评审材料维护者和后续试点对接同学。读完这份手册后，你应该知道这个项目是什么、怎么运行、怎么验证、答辩时前端怎么讲、每个目录和每个项目自有文件分别承担什么作用。

本手册按当前 checkout 生成，文件级清单覆盖 `rg --files network_demo --glob '!docs/competition_cockpit/node_modules/**'` 能看到的项目自有文件。`docs/competition_cockpit/node_modules/` 只作为本地 npm 依赖缓存目录说明，不逐个展开依赖包内部文件。

## 1. 项目一句话定位

`network_demo` 是 NetSight-CoPilot / 5G 网络智能运维演示包：它在 Co-Sight 扩展骨架上实现一个面向 NOC 的 `NetworkDiagnosisActor`，用 10 个 synthetic/replay 网络故障场景、9 个本地 MCP server / 47 个 tools、T-CEGR 时序因果证据图、EIG 主动取证、决策前沿（Decision Frontier） 动作排序、NOC handoff 与回执闭环，完成可复跑的比赛答辩交付。

当前权威状态来自 `network_demo/docs/final_award_check.json` 和 `network_demo/docs/production_readiness_gate.json`：

-`competition_ready=true`
-`controlled_pilot_ready=true`
-`production_applicable=false`
-`scenario_count=10`
- `mcp_servers=9`
- `available_tool_count=47`
- `production_gate_status=warning`
-`production_gate_total_checks=46`
- `production_gate_passed=42`
- `production_gate_failed_errors=0`
- `production_gate_failed_warnings=4`

必须一直明确：本项目当前是比赛和受控试点就绪，不是生产直接可用。生产 blocker 必须保留，不能因为文档整理、演示顺滑或 cockpit 视觉完成而弱化：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

## 2. 推荐阅读顺序

1. `network_demo/README.md`：开发者入口、主命令、目录图、边界。
2. `network_demo/docs/submission_index.md`：评委入口，知道最终材料从哪里看。
3. `network_demo/docs/newcomer_full_run_manual.md`：本文，完整运行流程和文件级说明。
4. `network_demo/docs/competition_cockpit/index.html`：答辩前端入口，需要通过本地 server 打开。
5. `network_demo/docs/final_award_check.md` / `network_demo/docs/final_award_check.json`：最终验收聚合结果。
6. `network_demo/docs/production_readiness_gate.md` / `network_demo/docs/production_readiness_gate.json`：生产边界和四个 blocker。

## 3. 运行前提

默认在 PowerShell 中从仓库根目录运行：

```powershell
cd D:\tmp\Co-Sight-Co-Sight-Claw
```

Python 命令统一使用仓库内虚拟环境和 UTF-8：

```powershell
.\.venv\Scripts\python.exe -X utf8 <script>
```

前端 cockpit 使用 `network_demo\docs\competition_cockpit` 内的 npm 依赖。`docs/competition_cockpit/node_modules/` 是本地 npm 测试依赖缓存目录，用来保证 `npm --prefix network_demo\docs\competition_cockpit test` 可直接运行；新人不需要逐个阅读或手改里面的依赖包文件。如果依赖缺失，再运行：

```powershell
npm --prefix network_demo\docs\competition_cockpit install
```

## 4. 快速启动和复跑

列出 10 个场景：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --list-scenarios
```

运行单场景，例如无线干扰场景：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --scenario-id CASE-RADIO-INTERFERENCE-002
```

运行完整比赛闭环 replay，刷新 竞赛演示 报告和回执闭环证据：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

刷新 T-CEGR 基准测试 和 scorecard：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
```

运行最终五条验收命令：

```powershell
npm --prefix network_demo\docs\competition_cockpit test
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
```

## 5. 答辩演示前端步骤

1. 从仓库根目录启动 cockpit 静态服务：

```powershell
cd D:\tmp\Co-Sight-Co-Sight-Claw
npm --prefix network_demo\docs\competition_cockpit run serve
```

2. 浏览器打开：

```text
http://127.0.0.1:5177/competition_cockpit/
```

3. 演示讲解顺序建议：

- 打开首页后先确认 `Judge Mode`，让界面进入评审叙事口径。
- 用场景选择器切换 10 个场景，强调这不是单例 demo，而是覆盖 RAN、Core、Transport、Enterprise SLA、告警抑制、误告警等多类故障。
- 在每个场景中按“告警、工单、KPI、拓扑、配置、知识、业务影响”说明 9 MCP server / 47 tools 如何提供证据。
- 展示 T-CEGR 区域：解释 时序因果证据图推理器（时序因果证据图推理器（Temporal 因果证据图 Reasoner）） 如何把时序证据、支持证据、反证和反事实消融连起来。
- 展示 EIG / 主动取证（Active Evidence Probe）：说明系统不是静态打分，会主动选择下一条最有信息增益的取证查询。
- 展示 决策前沿（Decision Frontier）：说明动作不是直接自动执行，而是在风险、MTTR 收益、审批命中和误派风险之间排序。
- 展示 NOC handoff / receipt：说明工单、审批、人工派单、验证计划、审计包、回执回放 如何形成闭环。
- 最后展示 production boundary：明确 `production_applicable=false`，四个 blocker 仍未清除，当前只能说 竞赛就绪 和 受控试点 就绪。

4. 如果前端数据不刷新，优先检查这些 JSON 是否存在于 `network_demo/docs/`：

-`competition_demo_report.json`
-`scorecard.json`
-`platform_demo_entry_trace.json`
-`tcegr_algorithm_benchmark.json`
- `noc_receipt_multi_scenario_smoke.json`
- `production_readiness_gate.json`
- `dataset_realism_audit.json`

### 5.1 运行台 / 运行台（Run Console） 数据包流程

运行台（Run Console） 是前端一站式操作加本地后端执行，不是纯浏览器离线计算。浏览器负责上传数据包、显示校验结果、选择场景和运行选项、展示日志与 artifact；核心诊断、T-CEGR、MCP、NOC 回执、benchmark、production gate 和 最终获奖检查 仍由本地 Python runtime/API adapter 执行。

1. 从仓库根目录启动本地运行 API：

```powershell
cd D:\tmp\Co-Sight-Co-Sight-Claw
.\.venv\Scripts\python.exe -X utf8 network_demo\runtime_api\serve.py
```

2. 另开一个 PowerShell 启动 cockpit 静态服务：

```powershell
npm --prefix network_demo\docs\competition_cockpit run serve
```

3. 浏览器打开：

```text
http://127.0.0.1:5177/competition_cockpit/
```

4. 在页面顶部的 运行台（Run Console） 中选择或拖入 zip 数据包。数据包格式见 `network_demo/docs/data_package_format.md`，最小可运行包必须包含 `manifest.json`、`scenario_catalog.json`、KPI、告警、拓扑、配置、工单和业务影响文件。

5. 校验通过后选择单场景或全场景，按需勾选 `benchmark`、`gate`、`final check`，然后点击启动运行。运行输出默认写入：

```text
network_demo/runtime_runs/{run_id}/input
network_demo/runtime_runs/{run_id}/logs
network_demo/runtime_runs/{run_id}/artifacts
```

6. 在页面中查看实时日志、进度和 artifact 列表；需要把本次运行摘要带回 cockpit 时，点击“加载本次运行结果到 cockpit”。这只加载运行摘要展示，不会默认覆盖 `network_demo/docs/*.json`。

7. 如果要恢复静态评委展示模式，停止本地运行 API 或不启动它即可。cockpit 会显示“静态展示模式”，继续读取现有 `network_demo/docs/*.json`，保留 评委模式（Judge Mode）、3 分钟演示路线、T-CEGR、NOC 回执和 blocker 展示。

8. 只有显式使用 `--promote-to-docs` 启动 API 时，才允许把运行结果提升到 canonical docs 路径；默认不要在答辩前使用这个参数，除非你准备随后重跑完整验收链。

## 6. 目录总览

| 目录 | 作用 | 新人怎么用 |
| --- | --- | --- |
| `network_demo/` | demo 包根目录，放入口脚本、README 和各功能目录。 | 先读 `README.md`，再按命令复跑。 |
| `network_demo/adapters/` | 数据接入层，包含本地 JSON、mock real API、NOC handoff、NOC receipt、字段映射和 profile 配置。 | 真实 API 或运营商样本对接时重点看。 |
| `network_demo/adapters/profiles/` | 运营商 profile 配置 示例和 onboarding manifest 示例。 | 准备 `real_operator_profile` 前参考，不可当生产证据。 |
| `network_demo/data/` | 10 场景 synthetic/replay 数据、NOC 回执、专家反馈、动作策略。 | 场景或数据字段不懂时看。 |
| `network_demo/data/noc_receipt_cases/` | 回执异常和边界样例。 | 测 NOC receipt edge case 时看。 |
| `network_demo/diagnosis/` | 核心 Actor、workflow、算法、闭环和报告代码。 | 想理解系统怎么跑时看。 |
| `network_demo/mcp_servers/` | 9 个 MCP server 和公共工具，共 47 tools 的封装来源。 | 想解释工具能力或调试数据查询时看。 |
| `network_demo/schemas/` | synthetic/replay 数据的 JSON schema。 | 对接真实样本或校验字段时看。 |
| `network_demo/workflows/` | 显式 DAG/workflow JSON。 | 评委问 DAG、parallel、loop、gate 时看。 |
| `network_demo/evaluation/` | 所有可复跑 smoke、audit、benchmark、gate、final check 脚本。 | 刷新证据和验收时用。 |
| `network_demo/runtime_api/` | 本地运行 API，支持数据包校验、上传、dry-run、事件和 artifact 查询。 | 运行台（Run Console） 数据包流程和 API smoke 时用。 |
| `network_demo/runtime_runs/` | 本地运行 API 默认输出目录，保存每次运行的 input、logs、artifacts。 | 运行后看结果；默认不提交、不当 canonical docs。 |
| `network_demo/schemas/` | 数据集和数据包 JSON schema。 | 对接数据包或校验字段时看。 |
| `network_demo/docs/` | 当前评审材料、产品材料、JSON 证据、HTML 报告。 | 答辩和提交主要看这里。 |
| `network_demo/docs/competition_cockpit/` | 前端 cockpit 源码、测试和 npm 配置。 | 答辩前端和 Playwright 测试入口。 |
| `network_demo/docs/noc_handoff_outbox/` | 每个 incident 的 NOC handoff payload 输出。 | 展示闭环工单、审批、验证、审计链时看。 |
| `network_demo/docs/noc_pilot_rehearsal_bundle/` | 受控试点彩排包。 | 交付彩排材料时看，不能当生产证据。 |
| `network_demo/docs/operator_evidence_request_packet/` | 面向不同运营商 owner 的证据请求文件。 | 真试点前向运营商要材料时用。 |
| `network_demo/docs/operator_onboarding_bundle_template/` | 运营商 onboarding 模板。 | 真实接入前复制并填充。 |
| `network_demo/docs/platform_actor_smoke/` | 平台 Actor smoke 输出。 | 证明 Co-Sight 选择并运行 `network_diagnosis` 智能体（actor）。 |
| `network_demo/docs/platform_demo_entry/` | 平台 demo entry 输出。 | 证明平台入口到 DAG/MCP trace 可复跑。 |

## 7. 常见任务手册

### 7.1 刷新 scorecard

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_benchmark.py
```

刷新后重点看：

-`network_demo/docs/tcegr_algorithm_benchmark.json`
-`network_demo/docs/tcegr_algorithm_benchmark.md`
-`network_demo/docs/scorecard.json`
-`network_demo/docs/scorecard.md`

### 7.2 跑 dataset realism audit

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
```

看 `network_demo/docs/dataset_realism_audit.md` 和 `network_demo/docs/dataset_realism_audit.json`。结论应继续说明数据是 synthetic/replay，不能写成生产真实数据。

### 7.3 跑生产准备门

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
```

预期状态是 warning，而不是 production 就绪，因为四个 blocker 应继续存在：

-`real_operator_profile`
-`operator_sample_mapping`
-`noc_receipt_contract_check`
-`noc_expert_feedback_production`

### 7.4 跑 最终获奖检查

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_final_award_check.py
```

看 `network_demo/docs/final_award_check.md` 和 `network_demo/docs/final_award_check.json`。它是最终聚合入口。允许同时出现 `competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。

### 7.5 重新生成 cockpit 相关证据

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_tcegr_algorithm_benchmark.py
.\.venv\Scripts\python.exe -X utf8 network_demo\evaluation\run_production_readiness_gate.py
npm --prefix network_demo\docs\competition_cockpit test
```

cockpit 通过静态服务读取 `network_demo/docs/*.json`，所以不要随意移动这些 JSON；如果必须移动，需要同步改 `network_demo/docs/competition_cockpit/src/main.js` 并重跑 Playwright。

## 8. 答辩 Q&A 口径

**Q: 你们是不是只做了一个漂亮 dashboard？**

A: 不是。dashboard 只是评审入口。核心是 `NetworkDiagnosisActor` + DAG/workflow + 9 MCP server / 47 tools + T-CEGR + EIG 主动取证 + 决策前沿（Decision Frontier） + NOC handoff/receipt 闭环。前端读取的是复跑脚本生成的 JSON 证据。

**Q: 数据是真的吗？**

A: 当前是 synthetic/replay 数据，字段结构和 NOC 流程按运营商场景建模，已经通过 dataset realism audit；但没有真实运营商 profile 配置、真实脱敏样本、外部回执样本和生产专家反馈，所以 `production_applicable=false`。

**Q: 为什么 production gate 是 warning？**

A: 这是刻意保留的安全边界。四个 warning 对应 `real_operator_profile`、`operator_sample_mapping`、`noc_receipt_contract_check`、`noc_expert_feedback_production`。清除这些之前不能宣称生产可用。

**Q: T-CEGR 的创新点怎么讲？**

A: 讲三个层次：第一，时序因果证据图把 KPI、告警、拓扑、配置、ticket 和知识连接成证据链；第二，反事实消融和 counter-evidence 防止单一告警误派；第三，EIG 主动取证和 决策前沿（Decision Frontier） 把“诊断”推进到“下一步最值得查什么”和“哪个动作风险收益最合适”。

**Q: NOC 回执闭环是不是自动改网？**

A: 不是。当前动作治理默认保守：外部提交、自动执行和 ticket closure 都受人审、回执和 production blockers 约束。demo 可以 replay 回执闭环，但真实生产必须有运营商授权、执行和验证回执。

## 9. 文件级清单

说明：下表覆盖当前项目自有文件，并额外包含本文档自身。每一行都说明文件作用、使用时机、新人是否需要打开，以及是否可再生成或如何维护。

| 路径 | 文件作用 | 使用方法 / 使用时机 | 新人是否需要打开 | 是否可再生成 / 改动建议 |
| --- | --- | --- | --- | --- |
| `network_demo\__init__.py` | network_demo Python 包标记文件。 | 只有调试 import 或打包时需要关注。 | 通常不用 | 源码文件，不再生成。 |
| `network_demo\adapters\__init__.py` | adapters 包初始化文件。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\base.py` | adapter 抽象基类和公共数据读取接口。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\fallback_json_adapter.py` | 本地 synthetic/replay JSON 数据读取 adapter。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\field_mapping.py` | 运营商字段映射与内部标准字段归一化逻辑。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\integration_profile.py` | 集成 profile 配置 加载、校验和环境变量覆盖逻辑。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\mock_real_api_server.py` | 本地 mock real API server，用于模拟 OSS、NMS、CMDB、ticket 数据接口。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\mock_receipt_system_server.py` | 本地 mock receipt server，用于模拟外部 NOC 回执系统。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\mock_ticket_system_server.py` | 本地 mock ticket/handoff server，用于接收 work order 和 审批 payload。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\noc_handoff_adapter.py` | NOC handoff adapter，负责生成或提交工单、审批、人工派发、审计包等 payload。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\noc_integration_profile.template.json` | NOC 集成 profile 配置 模板，真实试点前复制并填实际 endpoint 和凭据策略。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\noc_receipt_adapter.py` | NOC receipt adapter，负责消费回执并驱动 closeout 状态。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\profiles\operator_noc_profile.env.example.json` | 运营商 profile 配置/onboarding 示例模板 `operator_noc_profile.env.example.json`，用于说明真实接入需要填写的字段。 | 复制为真实 profile 配置 前参考字段结构；示例本身不能作为生产证据。 | 按需打开 | 示例文件保留；真实接入时另存并填入运营商材料。 |
| `network_demo\adapters\profiles\operator_noc_profile.example.json` | 运营商 profile 配置/onboarding 示例模板 `operator_noc_profile.example.json`，用于说明真实接入需要填写的字段。 | 复制为真实 profile 配置 前参考字段结构；示例本身不能作为生产证据。 | 按需打开 | 示例文件保留；真实接入时另存并填入运营商材料。 |
| `network_demo\adapters\profiles\operator_onboarding_manifest.example.json` | 运营商 profile 配置/onboarding 示例模板 `operator_onboarding_manifest.example.json`，用于说明真实接入需要填写的字段。 | 复制为真实 profile 配置 前参考字段结构；示例本身不能作为生产证据。 | 按需打开 | 示例文件保留；真实接入时另存并填入运营商材料。 |
| `network_demo\adapters\profiles\README.md` | 真实或试点运营商 profile 配置 样例目录说明。 | 准备 real_operator_profile 或 sample mapping 前阅读。 | 按需打开 | 手工维护。 |
| `network_demo\adapters\README.md` | adapter 层说明，解释 fallback JSON、real_api、NOC handoff 和 NOC receipt 的边界。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\real_api_adapter.py` | real_api 模式 adapter，支持分页、重试、vendor envelope 与字段映射。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\adapters\vendor_field_mappings.json` | vendor 字段到内部标准字段的映射配置。 | 调试真实 API 接入、字段映射、NOC handoff 或 NOC receipt 时使用。 | 按需打开 | 源码或配置文件，不自动生成；模板可复制。 |
| `network_demo\data\action_policy.json` | 动作治理策略，定义哪些动作需要人工审批、禁止自动执行或只允许 dry-run。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\alarm_events.json` | 告警事件样本，供 alarm MCP 与 T-CEGR 证据图使用。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\business_impact.json` | 业务影响样本，记录受影响用户、SLA、P1/P2 等业务价值字段。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\config_snapshots.json` | 配置快照样本，供 config MCP 和因果证据比对使用。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\fault_cases.json` | 10 场景的故障真值、标签和候选根因数据。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\kpi_samples.json` | KPI 时序样本，供 KPI MCP、T-CEGR 和主动取证使用。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\noc_expert_feedback.json` | 彩排用专家反馈样本；不等于生产专家反馈。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\noc_receipt_cases\approval_rejected.json` | NOC 回执边界样例 `approval_rejected`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipt_cases\execution_missing_after_approval.json` | NOC 回执边界样例 `execution_missing_after_approval`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipt_cases\needs_evidence.json` | NOC 回执边界样例 `needs_evidence`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipt_cases\partial_execution.json` | NOC 回执边界样例 `partial_execution`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipt_cases\verification_delayed.json` | NOC 回执边界样例 `verification_delayed`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipt_cases\verification_failed.json` | NOC 回执边界样例 `verification_failed`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipt_cases\work_order_timeout.json` | NOC 回执边界样例 `work_order_timeout`，用于测试拒绝、延迟、缺证据、超时或部分执行。 | 运行 NOC receipt edge-case smoke 时读取。 | 通常不用 | 样本数据，手工维护。 |
| `network_demo\data\noc_receipts.json` | 彩排用 NOC 回执样本，驱动 closed-loop replay。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\README.md` | 数据目录说明，解释 synthetic/replay 数据用途和非生产边界。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\scenario_catalog.json` | 10 个比赛场景 catalog，所有 demo、benchmark、scorecard 的场景来源。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\tickets.json` | 工单、投诉和告警 ticket 样本，供 ticket MCP 和 RCA 上下文使用。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\data\topology.json` | 网络拓扑样本，供 topology MCP、影响范围和证据图使用。 | 运行 demo、benchmark、audit 和 MCP 工具时读取。 | 按需打开 | 样本数据，手工维护；报告脚本会读取它。 |
| `network_demo\diagnosis\__init__.py` | diagnosis 包初始化文件。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\action_governance.py` | 动作治理逻辑，限制自动执行并保留人工审批和回执要求。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\active_evidence_probe.py` | EIG 主动取证模块，选择下一步最有信息增益的证据查询。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\decision_frontier.py` | 决策前沿（Decision Frontier） 模块，对可执行动作做风险、收益、审批命中和误派风险排序。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\incident_evidence_graph.py` | 事件证据图（Incident Evidence Graph） 构建模块，连接告警、KPI、拓扑、工单、根因、动作和回执。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\noc_event_parser.py` | NOC 事件解析模块，把外部 incident 或事件输入转换为内部上下文。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\noc_handoff.py` | NOC handoff 和闭环交接逻辑，生成工单、审批、人工派发、审计包和客户更新。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\operational_guardrails.py` | 运营护栏，确保外部提交、自动执行、票据关闭都受生产 blocker 约束。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\reporting.py` | 报告生成模块，输出 Markdown、JSON 和 HTML 证据。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\scenario_loader.py` | 场景加载器，读取 scenario_catalog 和数据文件并装配运行上下文。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\scoring.py` | 比赛评分和业务价值指标汇总逻辑。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\temporal_causal_evidence.py` | T-CEGR 核心算法，做时序因果证据图、反事实消融、TopK 根因排序和 下一步取证。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\verification_closeout.py` | 回执后验证与 closeout 状态判定逻辑。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\diagnosis\workflow.py` | NetworkDiagnosisActor/DAG workflow 编排核心，串联 MCP、T-CEGR、EIG、前沿、handoff 和 report。 | 阅读核心算法和闭环逻辑时使用；新人先看 README 和本手册，再看这里。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\docs\algorithm_whitepaper.md` | T-CEGR、主动取证和 决策前沿（Decision Frontier） 的算法白皮书，用于解释技术创新点。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\benchmark_executive_summary.md` | 算法与业务效果的管理层摘要，答辩时用来快速说明指标价值。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\benchmark_report.json` | 基准测试输出，记录场景级 RCA、闭环和算法评估结果。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\benchmark_report.md` | 基准测试输出，记录场景级 RCA、闭环和算法评估结果。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\business_value_scorecard.md` | 业务价值评分卡，量化影响用户、MTTR 节省、P1 覆盖和商业价值。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\competition_cockpit\index.html` | cockpit 单页应用入口 HTML。 | 答辩前端、Playwright 测试或 JSON fetch 路径排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\competition_cockpit\package-lock.json` | npm 锁文件，保证本地测试依赖版本可复现。 | 答辩前端、Playwright 测试或 JSON fetch 路径排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\competition_cockpit\package.json` | competition_cockpit 的 npm 脚本和 Playwright 依赖声明。 | 答辩前端、Playwright 测试或 JSON fetch 路径排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\competition_cockpit\playwright.config.js` | Playwright 测试配置，定义静态服务和浏览器 smoke 流程。 | 答辩前端、Playwright 测试或 JSON fetch 路径排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\competition_cockpit\src\main.js` | cockpit 主逻辑，加载 docs/*.json、渲染 评委模式（Judge Mode）、场景切换、运行台（Run Console）、证据和边界。 | 答辩前端、Playwright 测试或 JSON fetch / 运行 API 路径排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\competition_cockpit\src\styles.css` | cockpit 主样式，控制答辩界面、运行台（Run Console） 和响应式显示。 | 答辩前端、Playwright 测试或布局排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\competition_cockpit\tests\cockpit.smoke.spec.js` | Playwright cockpit smoke 测试，验证加载、评委模式（Judge Mode）、10 场景切换、运行台（Run Console）、API-down 静态模式和移动端。 | 答辩前端、Playwright 测试或 JSON/API 路径排查时使用。 | 按需打开 | 源码或配置保留；node_modules 可由 npm install 再生成。 |
| `network_demo\docs\data_package_format.md` | 运行台（Run Console） 数据包格式说明，覆盖最小包、完整评审包、字段和默认输出边界。 | 准备上传包或解释一站式运行台时使用。 | 必看 | 手工维护；与 runtime_api 校验逻辑一起更新。 |
| `network_demo\docs\frontend_runtime_gap_analysis.md` | 前端运行能力差距分析，说明静态 cockpit、缺口、后端执行边界和推荐架构。 | 评审问为什么不是纯浏览器计算、为什么要本地 API 时打开。 | 必看 | 手工维护；前端/运行架构变化时更新。 |
| `network_demo\docs\competition_dashboard.html` | 旧版静态演示面板，保留为 competition_cockpit 之外的可追溯展示页。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\competition_demo_manifest.json` | 比赛演示运行清单，记录闭环 replay 的场景、输出和回执状态。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\competition_demo_report.json` | 比赛演示报告，汇总 10 场景、MCP 调用、闭环状态和报告路径。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\competition_demo_report.md` | 比赛演示报告，汇总 10 场景、MCP 调用、闭环状态和报告路径。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\competition_storyboard.md` | 三分钟答辩叙事脚本，按痛点、Co-Sight 编排、算法、闭环和边界组织。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_acceptance.json` | 受控试点验收材料，说明从比赛演示到试点仍需要运营商证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_acceptance.md` | 受控试点验收材料，说明从比赛演示到试点仍需要运营商证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_acceptance_smoke.json` | 受控试点验收 smoke 证据，验证默认仍等待运营商证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_acceptance_smoke.md` | 受控试点验收 smoke 证据，验证默认仍等待运营商证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_preflight.json` | 受控试点预检材料，列出运行前硬停条件和 go/no-go 边界。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_preflight.md` | 受控试点预检材料，列出运行前硬停条件和 go/no-go 边界。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_preflight_smoke.json` | 受控试点预检 smoke 证据，验证预检不会提交外部系统。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\controlled_pilot_preflight_smoke.md` | 受控试点预检 smoke 证据，验证预检不会提交外部系统。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\cosight_development_base_proof.md` | Co-Sight 二次开发基座证明，说明 Actor、DAG、MCP 和平台接入依据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\dataset_realism_audit.json` | 数据真实性审计，证明样本是 synthetic/replay，字段覆盖足够但不是生产数据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\dataset_realism_audit.md` | 数据真实性审计，证明样本是 synthetic/replay，字段覆盖足够但不是生产数据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\demo_script_3min.md` | 答辩三分钟口播脚本，适合演示前彩排。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\final_award_check.json` | 最终奖项验收入口，聚合 cockpit、presentation、audit、gate、scorecard 等检查。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\final_award_check.md` | 最终奖项验收入口，聚合 cockpit、presentation、audit、gate、scorecard 等检查。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\final_award_readiness_matrix.md` | 评分矩阵入口，把交付物映射到比赛评分点。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\final_competition_acceptance_v2.md` | 最终比赛验收说明 v2，面向评委确认交付能力和边界。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\final_submission_package.md` | 最终提交包说明，串联评委阅读路径和核心证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_evidence_graph_smoke.json` | 事件证据图（Incident Evidence Graph） smoke 证据，验证证据图节点、边、闭环和可解释性。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_evidence_graph_smoke.md` | 事件证据图（Incident Evidence Graph） smoke 证据，验证证据图节点、边、闭环和可解释性。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_input_demo_smoke.json` | 从外部 incident 输入进入 demo 的 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_input_demo_smoke.md` | 从外部 incident 输入进入 demo 的 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_input_real_api_full_loop\incident_input_real_api_full_loop_manifest.json` | 事件输入 real_api 全链路 的输入或 manifest 证据文件。 | 复跑 mock real_api 全链路 时使用。 | 按需打开 | 可由对应 evaluation smoke 重新生成。 |
| `network_demo\docs\incident_input_real_api_full_loop\noc_incident_real_api_input.json` | 事件输入 real_api 全链路 的输入或 manifest 证据文件。 | 复跑 mock real_api 全链路 时使用。 | 按需打开 | 可由对应 evaluation smoke 重新生成。 |
| `network_demo\docs\incident_input_real_api_full_loop_smoke.json` | 使用 mock real API 完整闭环的 incident 输入 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_input_real_api_full_loop_smoke.md` | 使用 mock real API 完整闭环的 incident 输入 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\incident_input_smoke\incident_input_demo_manifest.json` | incident input demo 的输入或 manifest 证据文件。 | 复跑 incident 输入 smoke 或排查输入字段时使用。 | 按需打开 | 可由对应 evaluation smoke 重新生成。 |
| `network_demo\docs\incident_input_smoke\noc_incident_input.json` | incident input demo 的输入或 manifest 证据文件。 | 复跑 incident 输入 smoke 或排查输入字段时使用。 | 按需打开 | 可由对应 evaluation smoke 重新生成。 |
| `network_demo\docs\integration_profile_check.json` | 集成 profile 配置 检查证据，确认真实 API 配置仍需 profile 配置 才可生产化。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\integration_profile_check.md` | 集成 profile 配置 检查证据，确认真实 API 配置仍需 profile 配置 才可生产化。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\integration_profile_smoke.json` | 集成 profile 配置 smoke 证据，验证 mock real_api、handoff、receipt 通路。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\integration_profile_smoke.md` | 集成 profile 配置 smoke 证据，验证 mock real_api、handoff、receipt 通路。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\integration_reachability_smoke.json` | 集成端点 reachability smoke 证据，区分本地可达和生产不可达。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\integration_reachability_smoke.md` | 集成端点 reachability smoke 证据，区分本地可达和生产不可达。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\judge_walkthrough.md` | 评委演示 walkthrough，按前端和证据路径引导评审。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\judging_rubric_mapping.md` | 评分细则映射，说明每项评分点由哪些文件和脚本证明。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\llm_platform_trace_smoke.json` | LLM 平台选择 `network_diagnosis` 智能体（actor）的轨迹冒烟（trace smoke）证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\llm_platform_trace_smoke.md` | LLM 平台选择 `network_diagnosis` 智能体（actor）的轨迹冒烟（trace smoke）证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\network_actor_input_context_smoke.json` | 网络 Actor 输入上下文 smoke 证据，验证上下文字段和生产边界。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\network_actor_input_context_smoke.md` | 网络 Actor 输入上下文 smoke 证据，验证上下文字段和生产边界。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\newcomer_full_run_manual.md` | 新人完整运行使用手册，即本文档，覆盖运行流程、文件作用和答辩步骤。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_event_parser_smoke.json` | NOC 事件解析 smoke 证据，验证事件字段归一化和异常处理。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_event_parser_smoke.md` | NOC 事件解析 smoke 证据，验证事件字段归一化和异常处理。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_expert_feedback_audit.json` | NOC 专家反馈审计，说明专家反馈是生产 blocker 之一。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_expert_feedback_audit.md` | NOC 专家反馈审计，说明专家反馈是生产 blocker 之一。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_expert_feedback_audit_smoke.json` | NOC 专家反馈审计 smoke 证据，验证没有生产反馈时仍 blocked。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_expert_feedback_audit_smoke.md` | NOC 专家反馈审计 smoke 证据，验证没有生产反馈时仍 blocked。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_handoff_adapter_smoke.json` | NOC handoff adapter smoke 证据，验证工单、审批、人工派发、审计包等 payload。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_handoff_adapter_smoke.md` | NOC handoff adapter smoke 证据，验证工单、审批、人工派发、审计包等 payload。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\approval_requests.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\audit_packet.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\automation_dry_run.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\customer_update.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\manual_dispatches.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\submission_summary.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\verification_plan.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-5G-SPEED-DROP-001\work_orders.json` | INC-CASE-5G-SPEED-DROP-001 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\approval_requests.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\audit_packet.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\automation_dry_run.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\customer_update.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\manual_dispatches.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\submission_summary.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\verification_plan.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ALARM-SUPPRESSED-008\work_orders.json` | INC-CASE-ALARM-SUPPRESSED-008 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\approval_requests.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\audit_packet.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\automation_dry_run.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\customer_update.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\manual_dispatches.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\submission_summary.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\verification_plan.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-ENTERPRISE-SLA-010\work_orders.json` | INC-CASE-ENTERPRISE-SLA-010 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\approval_requests.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\audit_packet.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\automation_dry_run.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\customer_update.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\manual_dispatches.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\submission_summary.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\verification_plan.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-FALSE-ALARM-009\work_orders.json` | INC-CASE-FALSE-ALARM-009 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\approval_requests.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\audit_packet.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\automation_dry_run.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\customer_update.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\manual_dispatches.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\submission_summary.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\verification_plan.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-MOBILITY-PARAM-003\work_orders.json` | INC-CASE-MOBILITY-PARAM-003 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\approval_requests.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\audit_packet.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\automation_dry_run.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\customer_update.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\manual_dispatches.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\submission_summary.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\verification_plan.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-NEIGHBOR-MISSING-004\work_orders.json` | INC-CASE-NEIGHBOR-MISSING-004 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\approval_requests.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\audit_packet.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\automation_dry_run.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\customer_update.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\manual_dispatches.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\submission_summary.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\verification_plan.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-CAPACITY-005\work_orders.json` | INC-CASE-RADIO-CAPACITY-005 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\approval_requests.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\audit_packet.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\automation_dry_run.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\customer_update.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\manual_dispatches.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\submission_summary.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\verification_plan.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-RADIO-INTERFERENCE-002\work_orders.json` | INC-CASE-RADIO-INTERFERENCE-002 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\approval_requests.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\audit_packet.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\automation_dry_run.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\customer_update.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\manual_dispatches.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\submission_summary.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\verification_plan.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-TRANSPORT-MULTICELL-006\work_orders.json` | INC-CASE-TRANSPORT-MULTICELL-006 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\approval_requests.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\audit_packet.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\automation_dry_run.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\customer_update.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\manual_dispatches.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\submission_summary.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\verification_plan.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-CASE-UPF-LATENCY-007\work_orders.json` | INC-CASE-UPF-LATENCY-007 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\approval_requests.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：人工审批请求 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\audit_packet.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：审计包 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\automation_dry_run.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：自动化 dry-run payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\customer_update.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：客户更新 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\manual_dispatches.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：人工派发 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\submission_summary.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：提交摘要 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\verification_plan.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：验证计划 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_handoff_outbox\INC-NOC-20260623-DEMO-001\work_orders.json` | INC-NOC-20260623-DEMO-001 的 NOC handoff outbox：工单 payload。 | 复盘闭环交接、NOC 回执和审计链时使用。 | 按需打开 | 运行 demo 或 handoff smoke 可重新生成。 |
| `network_demo\docs\noc_pilot_evidence_archive.json` | NOC 试点证据归档索引，汇总受控试点相关材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_archive.md` | NOC 试点证据归档索引，汇总受控试点相关材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_archive_smoke.json` | NOC 试点证据归档 smoke 证据，验证证据包索引完整。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_archive_smoke.md` | NOC 试点证据归档 smoke 证据，验证证据包索引完整。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_pack.json` | NOC 试点证据包，供运营商交接前查看缺口和材料清单。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_pack.md` | NOC 试点证据包，供运营商交接前查看缺口和材料清单。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_pack_smoke.json` | NOC 试点证据包 smoke 证据，验证缺少运营商证据时不进入生产。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_evidence_pack_smoke.md` | NOC 试点证据包 smoke 证据，验证缺少运营商证据时不进入生产。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_handoff_checklist.json` | NOC 试点交接 checklist，列出运营商需要提供和确认的材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_handoff_checklist.md` | NOC 试点交接 checklist，列出运营商需要提供和确认的材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_handoff_checklist_smoke.json` | NOC 试点交接 checklist smoke 证据，验证四个 production blocker 被保留。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_handoff_checklist_smoke.md` | NOC 试点交接 checklist smoke 证据，验证四个 production blocker 被保留。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle.json` | NOC 试点彩排包说明，使用本地 synthetic/replay 样本做演示。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle.md` | NOC 试点彩排包说明，使用本地 synthetic/replay 样本做演示。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\operator_noc_profile.env.json` | 彩排用 profile 配置/env 示例，不是生产 profile 配置。 | 彩排 受控试点 流程时使用。 | 按需打开 | 生成文件，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\operator_onboarding_manifest.json` | 彩排用 onboarding manifest。 | 彩排 受控试点 流程时使用。 | 按需打开 | 生成文件，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\pilot_authorization.json` | 彩排用授权样例，不等于运营商正式授权。 | 彩排 受控试点 流程时使用。 | 按需打开 | 生成文件，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\README.md` | NOC 试点彩排包说明。 | 彩排 受控试点 流程时使用。 | 按需打开 | 生成文件，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\receipts\noc_receipts.json` | NOC 试点彩排包中的回执样本副本。 | 演示回执闭环和 closeout 时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\action_policy.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\alarm_events.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\business_impact.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\config_snapshots.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\fault_cases.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\kpi_samples.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\tickets.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle\samples\topology.json` | NOC 试点彩排包中的 synthetic/replay 样本副本。 | 离线交付彩排包或向评委展示可复跑数据时使用。 | 按需打开 | 生成副本，可由 create_noc_pilot_rehearsal_bundle.py 刷新。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle_smoke.json` | NOC 试点彩排包 smoke 证据，验证彩排包不是生产证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_rehearsal_bundle_smoke.md` | NOC 试点彩排包 smoke 证据，验证彩排包不是生产证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_runbook.json` | NOC 试点 runbook，按阶段说明预检、运行、回执和复盘流程。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_runbook.md` | NOC 试点 runbook，按阶段说明预检、运行、回执和复盘流程。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_runbook_smoke.json` | NOC 试点 runbook smoke 证据，验证硬停和证据要求存在。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_pilot_runbook_smoke.md` | NOC 试点 runbook smoke 证据，验证硬停和证据要求存在。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_contract.json` | NOC 回执契约，定义 审批、execution、verification 回执字段。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_contract.md` | NOC 回执契约，定义 审批、execution、verification 回执字段。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_contract_check.json` | NOC 回执契约检查，四个生产 blocker 之一。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_contract_check.md` | NOC 回执契约检查，四个生产 blocker 之一。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_contract_check_smoke.json` | NOC 回执契约 smoke 证据，验证缺少外部回执样本时不生产可用。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_contract_check_smoke.md` | NOC 回执契约 smoke 证据，验证缺少外部回执样本时不生产可用。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_edge_case_real_api_smoke.json` | NOC 回执 edge case 经 mock real API 的 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_edge_case_real_api_smoke.md` | NOC 回执 edge case 经 mock real API 的 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_edge_case_smoke.json` | NOC 回执 edge case smoke 证据，覆盖拒绝、延迟、缺证据和部分执行。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_edge_case_smoke.md` | NOC 回执 edge case smoke 证据，覆盖拒绝、延迟、缺证据和部分执行。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_multi_scenario_receipts.json` | 多场景回执 replay 的回执集合。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_multi_scenario_receipts_one.json` | 单场景回执 replay 的回执子集。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_multi_scenario_smoke.json` | 多场景 NOC 回执 replay smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_multi_scenario_smoke.md` | 多场景 NOC 回执 replay smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_multi_scenario_smoke_one.json` | 单场景 NOC 回执 replay smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_multi_scenario_smoke_one.md` | 单场景 NOC 回执 replay smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_real_api_smoke.json` | NOC 回执 mock real API smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_real_api_smoke.md` | NOC 回执 mock real API smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_replay_smoke.json` | NOC 回执闭环 replay smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\noc_receipt_replay_smoke.md` | NOC 回执闭环 replay smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operational_guardrails_smoke.json` | 运营护栏 smoke 证据，验证自动执行、外部提交和票据关闭受控。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operational_guardrails_smoke.md` | 运营护栏 smoke 证据，验证自动执行、外部提交和票据关闭受控。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract.json` | 运营商数据契约，列出 OSS、NMS、CMDB、ticket 等输入字段要求。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract.md` | 运营商数据契约，列出 OSS、NMS、CMDB、ticket 等输入字段要求。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract_check.json` | 运营商数据契约检查，验证样本映射和字段完整性。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract_check.md` | 运营商数据契约检查，验证样本映射和字段完整性。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract_check_smoke.json` | 运营商数据契约检查 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract_check_smoke.md` | 运营商数据契约检查 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract_smoke.json` | 运营商数据契约生成 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_data_contract_smoke.md` | 运营商数据契约生成 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_delivery_status.json` | 运营商交付状态，说明当前等待哪些外部证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_delivery_status.md` | 运营商交付状态，说明当前等待哪些外部证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_delivery_status_smoke.json` | 运营商交付状态 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_delivery_status_smoke.md` | 运营商交付状态 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_intake_audit.json` | 运营商证据接收审计，判断真实 profile 配置、样本、回执和专家反馈是否齐备。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_intake_audit.md` | 运营商证据接收审计，判断真实 profile 配置、样本、回执和专家反馈是否齐备。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_intake_audit_smoke.json` | 运营商证据接收审计 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_intake_audit_smoke.md` | 运营商证据接收审计 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_request_packet.json` | 运营商证据请求包总览，拆分给不同 owner 的请求材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_request_packet.md` | 运营商证据请求包总览，拆分给不同 owner 的请求材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_request_packet\01_operator_pilot_owner_and_security_reviewer.md` | 运营商证据请求包中的 owner/action 文件 `01_operator_pilot_owner_and_security_reviewer.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\02_operator_oss_nms_integration_owner.md` | 运营商证据请求包中的 owner/action 文件 `02_operator_oss_nms_integration_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\03_operator_api_gateway_or_integration_owner.md` | 运营商证据请求包中的 owner/action 文件 `03_operator_api_gateway_or_integration_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\04_source_system_data_owner.md` | 运营商证据请求包中的 owner/action 文件 `04_source_system_data_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\05_security_reviewer_or_data_desensitization_owner.md` | 运营商证据请求包中的 owner/action 文件 `05_security_reviewer_or_data_desensitization_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\06_noc_ticket_approval_verification_system_owner.md` | 运营商证据请求包中的 owner/action 文件 `06_noc_ticket_approval_verification_system_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\07_noc_change_manager_or_pilot_approver.md` | 运营商证据请求包中的 owner/action 文件 `07_noc_change_manager_or_pilot_approver.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\07_noc_rca_lead_or_pilot_expert_reviewer.md` | 运营商证据请求包中的 owner/action 文件 `07_noc_rca_lead_or_pilot_expert_reviewer.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\08_joint_operator_and_co_sight_pilot_owner.md` | 运营商证据请求包中的 owner/action 文件 `08_joint_operator_and_co_sight_pilot_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\08_noc_change_manager_or_pilot_approver.md` | 运营商证据请求包中的 owner/action 文件 `08_noc_change_manager_or_pilot_approver.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet\09_joint_operator_and_co_sight_pilot_owner.md` | 运营商证据请求包中的 owner/action 文件 `09_joint_operator_and_co_sight_pilot_owner.md`。 | 向运营商不同负责人索取真实 profile 配置、样本、回执或专家反馈时使用。 | 按需打开 | 生成文件，可由 create_operator_evidence_request_packet.py 刷新。 |
| `network_demo\docs\operator_evidence_request_packet_smoke.json` | 运营商证据请求包 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_evidence_request_packet_smoke.md` | 运营商证据请求包 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_mapping_profile_template_smoke.json` | 运营商映射 profile 配置 模板 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_mapping_profile_template_smoke.md` | 运营商映射 profile 配置 模板 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_check.json` | 运营商 onboarding bundle 检查证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_check.md` | 运营商 onboarding bundle 检查证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_edge_case_smoke.json` | 运营商 onboarding bundle 边界场景 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_edge_case_smoke.md` | 运营商 onboarding bundle 边界场景 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_smoke.json` | 运营商 onboarding bundle smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_smoke.md` | 运营商 onboarding bundle smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_template.json` | 运营商 onboarding bundle 模板，供真实试点前填充。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_template.md` | 运营商 onboarding bundle 模板，供真实试点前填充。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_bundle_template\expert_feedback\README.md` | operator onboarding 模板中的专家反馈占位说明。 | 真实试点准备 NOC 专家反馈时阅读。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_bundle_template\operator_noc_profile.env.json` | 运营商 NOC profile 配置 环境模板，不包含生产凭据。 | 真实或受控试点准备材料时使用。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_bundle_template\operator_onboarding_manifest.json` | 运营商 onboarding manifest 模板。 | 真实或受控试点准备材料时使用。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_bundle_template\pilot_authorization.json` | 试点授权模板，外部提交前必须由运营商确认。 | 真实或受控试点准备材料时使用。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_bundle_template\README.md` | operator onboarding bundle 模板说明。 | 真实或受控试点准备材料时使用。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_bundle_template\receipts\README.md` | operator onboarding 模板中的回执样本占位说明。 | 真实试点准备外部回执样本时阅读。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_bundle_template\samples\README.md` | operator onboarding 模板中的样本数据占位说明。 | 真实试点准备 OSS、NMS、CMDB、ticket 样本时阅读。 | 按需打开 | 模板文件，可复制填充。 |
| `network_demo\docs\operator_onboarding_template_smoke.json` | 运营商 onboarding 模板 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_onboarding_template_smoke.md` | 运营商 onboarding 模板 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_sample_quality_matrix.json` | 运营商样本质量矩阵，说明样本字段、脱敏和映射质量要求。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_sample_quality_matrix.md` | 运营商样本质量矩阵，说明样本字段、脱敏和映射质量要求。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_sample_quality_matrix_smoke.json` | 运营商样本质量矩阵 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\operator_sample_quality_matrix_smoke.md` | 运营商样本质量矩阵 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\pilot_authorization_check.json` | 试点授权检查，确认外部提交必须有授权文件。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\pilot_authorization_check.md` | 试点授权检查，确认外部提交必须有授权文件。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\pilot_authorization_check_smoke.json` | 试点授权检查 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\pilot_authorization_check_smoke.md` | 试点授权检查 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\actor_runtime_real_api\mock_noc_actor_runtime_full_loop.json` | platform actor smoke 中 mock real_api runtime profile 配置/loop 证据。 | 排查 Co-Sight actor 通过 real_api、handoff、receipt 的全链路时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_dashboard.html` | platform actor smoke 生成的 HTML dashboard。 | 需要打开可视化复盘 actor smoke 时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_replay_trace.json` | 平台 actor smoke 生成的报告、JSON 或回放轨迹（replay trace）。 | 证明 Co-Sight 的 `network_diagnosis` 智能体（actor）可被平台选择和执行时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_report.json` | 平台 actor smoke 生成的报告、JSON 或回放轨迹（replay trace）。 | 证明 Co-Sight 的 `network_diagnosis` 智能体（actor）可被平台选择和执行时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\network_diagnosis_report.md` | 平台 actor smoke 生成的报告、JSON 或回放轨迹（replay trace）。 | 证明 Co-Sight 的 `network_diagnosis` 智能体（actor）可被平台选择和执行时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\platform_actor_smoke_summary.json` | 平台 actor smoke 生成的报告、JSON 或回放轨迹（replay trace）。 | 证明 Co-Sight 的 `network_diagnosis` 智能体（actor）可被平台选择和执行时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_actor_smoke\network_diagnosis\network_actor_smoke\platform_actor_smoke_summary.md` | 平台 actor smoke 生成的报告、JSON 或回放轨迹（replay trace）。 | 证明 Co-Sight 的 `network_diagnosis` 智能体（actor）可被平台选择和执行时使用。 | 按需打开 | 可由 run_platform_actor_smoke.py 重新生成。 |
| `network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_dashboard.html` | 平台演示入口（platform_demo_entry）生成的 HTML 看板（dashboard）。 | 需要打开平台入口演示可视化时使用。 | 按需打开 | 可由 run_platform_demo_entry.py 重新生成。 |
| `network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_replay_trace.json` | 平台演示入口（platform_demo_entry）生成的报告、JSON 或回放轨迹（replay trace）。 | 证明平台入口到 `network_diagnosis` 智能体（actor）的 DAG/MCP 轨迹（trace）时使用。 | 按需打开 | 可由 run_platform_demo_entry.py 重新生成。 |
| `network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_report.json` | 平台演示入口（platform_demo_entry）生成的报告、JSON 或回放轨迹（replay trace）。 | 证明平台入口到 `network_diagnosis` 智能体（actor）的 DAG/MCP 轨迹（trace）时使用。 | 按需打开 | 可由 run_platform_demo_entry.py 重新生成。 |
| `network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\network_diagnosis_report.md` | 平台演示入口（platform_demo_entry）生成的报告、JSON 或回放轨迹（replay trace）。 | 证明平台入口到 `network_diagnosis` 智能体（actor）的 DAG/MCP 轨迹（trace）时使用。 | 按需打开 | 可由 run_platform_demo_entry.py 重新生成。 |
| `network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\platform_actor_smoke_summary.json` | 平台演示入口（platform_demo_entry）生成的报告、JSON 或回放轨迹（replay trace）。 | 证明平台入口到 `network_diagnosis` 智能体（actor）的 DAG/MCP 轨迹（trace）时使用。 | 按需打开 | 可由 run_platform_demo_entry.py 重新生成。 |
| `network_demo\docs\platform_demo_entry\network_diagnosis\platform_demo_entry\platform_actor_smoke_summary.md` | 平台演示入口（platform_demo_entry）生成的报告、JSON 或回放轨迹（replay trace）。 | 证明平台入口到 `network_diagnosis` 智能体（actor）的 DAG/MCP 轨迹（trace）时使用。 | 按需打开 | 可由 run_platform_demo_entry.py 重新生成。 |
| `network_demo\docs\platform_demo_entry_trace.json` | 平台 demo entry trace，证明 Co-Sight Actor、DAG、MCP 路由可复跑。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\platform_demo_entry_trace.md` | 平台 demo entry trace，证明 Co-Sight Actor、DAG、MCP 路由可复跑。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\presentation_artifacts_smoke.json` | 演示材料 smoke 证据，检查答辩材料和关键术语齐备。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\presentation_artifacts_smoke.md` | 演示材料 smoke 证据，检查答辩材料和关键术语齐备。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\product_manual_zh.md` | 中文产品手册，面向产品、业务和评委解释使用方式与价值。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\production_readiness_gate.json` | 生产可用性 gate，权威说明当前 production_applicable=false 和四个 blocker。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\production_readiness_gate.md` | 生产可用性 gate，权威说明当前 production_applicable=false 和四个 blocker。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\production_readiness_receipt_edge_case_smoke.json` | 生产 readiness 中回执边界场景 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\production_readiness_receipt_edge_case_smoke.md` | 生产 readiness 中回执边界场景 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_adapter_smoke.json` | real_api adapter smoke 证据，验证 mock real API 的字段映射、分页和重试。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_profile_check.json` | real API profile 配置 检查，验证示例 profile 配置 仍不是生产 profile 配置。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_profile_check.md` | real API profile 配置 检查，验证示例 profile 配置 仍不是生产 profile 配置。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_sample_edge_case_smoke.json` | real API 样本边界场景 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_sample_edge_case_smoke.md` | real API 样本边界场景 smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_sample_onboarding_smoke.json` | real API 样本 onboarding smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\real_api_sample_onboarding_smoke.md` | real API 样本 onboarding smoke 证据。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\replay_trace.json` | demo replay trace，记录一次闭环运行的步骤级轨迹。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\safety_and_governance.md` | 安全与治理说明，强调人审、回执和生产边界。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\scorecard.json` | 比赛 scorecard，汇总 10 场景、9 MCP server、47 tools 和业务指标。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\scorecard.md` | 比赛 scorecard，汇总 10 场景、9 MCP server、47 tools 和业务指标。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\submission_index.md` | 评委入口索引，推荐从这里打开最终提交材料。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 必看 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\tcegr_algorithm_benchmark.json` | T-CEGR 算法 benchmark，证明 Top1/Top3、反事实、EIG 和 前沿 指标。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\tcegr_algorithm_benchmark.md` | T-CEGR 算法 benchmark，证明 Top1/Top3、反事实、EIG 和 前沿 指标。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\work_submission_readme.md` | 工作提交说明，补充比赛提交口径和打开方式。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\docs\workflow_config_explainer.md` | workflow config 解释文档，解释 DAG、MCP、gate 和主动取证循环。 | 答辩、验收、复跑验证或生产边界说明时使用。 | 按需打开 | JSON/报告多可由 evaluation 或 demo 刷新；最终入口文档需手工审阅。 |
| `network_demo\evaluation\__init__.py` | evaluation 包初始化文件，让脚本可按包引用公共逻辑。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_noc_pilot_evidence_archive.py` | 生成 `noc_pilot_evidence_archive` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_noc_pilot_handoff_checklist.py` | 生成 `noc_pilot_handoff_checklist` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_noc_pilot_rehearsal_bundle.py` | 生成 `noc_pilot_rehearsal_bundle` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_noc_pilot_runbook.py` | 生成 `noc_pilot_runbook` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_noc_receipt_contract.py` | 生成 `noc_receipt_contract` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_operator_data_contract.py` | 生成 `operator_data_contract` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_operator_delivery_status.py` | 生成 `operator_delivery_status` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_operator_evidence_request_packet.py` | 生成 `operator_evidence_request_packet` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_operator_mapping_profile_template.py` | 生成 `operator_mapping_profile_template` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\create_operator_onboarding_bundle_template.py` | 生成 `operator_onboarding_bundle_template` 相关文档、模板或证据包的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\operator_onboarding_validation.py` | evaluation 辅助脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_benchmark.py` | 执行 `benchmark` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_controlled_pilot_acceptance.py` | 执行 `controlled_pilot_acceptance` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_controlled_pilot_acceptance_smoke.py` | 执行 `controlled_pilot_acceptance_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_controlled_pilot_preflight.py` | 执行 `controlled_pilot_preflight` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_controlled_pilot_preflight_smoke.py` | 执行 `controlled_pilot_preflight_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_dataset_realism_audit.py` | 执行 `dataset_realism_audit` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_final_award_check.py` | 执行 `final_award_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_incident_evidence_graph_smoke.py` | 执行 `incident_evidence_graph_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_incident_input_demo_smoke.py` | 执行 `incident_input_demo_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_incident_input_real_api_full_loop_smoke.py` | 执行 `incident_input_real_api_full_loop_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_integration_profile_check.py` | 执行 `integration_profile_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_integration_profile_smoke.py` | 执行 `integration_profile_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_integration_reachability_check.py` | 执行 `integration_reachability_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_integration_reachability_smoke.py` | 执行 `integration_reachability_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_llm_platform_trace_smoke.py` | 执行 `llm_platform_trace_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_network_actor_input_context_smoke.py` | 执行 `network_actor_input_context_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_event_parser_smoke.py` | 执行 `noc_event_parser_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_expert_feedback_audit.py` | 执行 `noc_expert_feedback_audit` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_expert_feedback_audit_smoke.py` | 执行 `noc_expert_feedback_audit_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_handoff_adapter_smoke.py` | 执行 `noc_handoff_adapter_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_pilot_evidence_archive_smoke.py` | 执行 `noc_pilot_evidence_archive_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_pilot_evidence_pack.py` | 执行 `noc_pilot_evidence_pack` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_pilot_evidence_pack_smoke.py` | 执行 `noc_pilot_evidence_pack_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_pilot_handoff_checklist_smoke.py` | 执行 `noc_pilot_handoff_checklist_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_pilot_rehearsal_bundle_smoke.py` | 执行 `noc_pilot_rehearsal_bundle_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_pilot_runbook_smoke.py` | 执行 `noc_pilot_runbook_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_contract_check.py` | 执行 `noc_receipt_contract_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_contract_check_smoke.py` | 执行 `noc_receipt_contract_check_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_edge_case_real_api_smoke.py` | 执行 `noc_receipt_edge_case_real_api_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_edge_case_smoke.py` | 执行 `noc_receipt_edge_case_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_multi_scenario_smoke.py` | 执行 `noc_receipt_multi_scenario_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_real_api_smoke.py` | 执行 `noc_receipt_real_api_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_noc_receipt_replay_smoke.py` | 执行 `noc_receipt_replay_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operational_guardrails_smoke.py` | 执行 `operational_guardrails_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_data_contract_check.py` | 执行 `operator_data_contract_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_data_contract_check_smoke.py` | 执行 `operator_data_contract_check_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_data_contract_smoke.py` | 执行 `operator_data_contract_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_delivery_status_smoke.py` | 执行 `operator_delivery_status_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_evidence_intake_audit.py` | 执行 `operator_evidence_intake_audit` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_evidence_intake_audit_smoke.py` | 执行 `operator_evidence_intake_audit_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_evidence_request_packet_smoke.py` | 执行 `operator_evidence_request_packet_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_mapping_profile_template_smoke.py` | 执行 `operator_mapping_profile_template_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_onboarding_bundle_check.py` | 执行 `operator_onboarding_bundle_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_onboarding_bundle_edge_case_smoke.py` | 执行 `operator_onboarding_bundle_edge_case_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_onboarding_bundle_smoke.py` | 执行 `operator_onboarding_bundle_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_onboarding_template_smoke.py` | 执行 `operator_onboarding_template_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_sample_quality_matrix.py` | 执行 `operator_sample_quality_matrix` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_operator_sample_quality_matrix_smoke.py` | 执行 `operator_sample_quality_matrix_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_pilot_authorization_check.py` | 执行 `pilot_authorization_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_pilot_authorization_check_smoke.py` | 执行 `pilot_authorization_check_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_platform_actor_smoke.py` | 执行 `platform_actor_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_platform_demo_entry.py` | 执行 `platform_demo_entry` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_presentation_artifacts_smoke.py` | 执行 `presentation_artifacts_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_production_readiness_gate.py` | 执行 `production_readiness_gate` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_production_readiness_receipt_edge_case_smoke.py` | 执行 `production_readiness_receipt_edge_case_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_real_api_adapter_smoke.py` | 执行 `real_api_adapter_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_real_api_profile_check.py` | 执行 `real_api_profile_check` 检查、审计或 gate 的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_real_api_sample_edge_case_smoke.py` | 执行 `real_api_sample_edge_case_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_real_api_sample_onboarding_smoke.py` | 执行 `real_api_sample_onboarding_smoke` smoke 验证的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\evaluation\run_tcegr_algorithm_benchmark.py` | 执行 `tcegr_algorithm_benchmark` 可复跑评估的脚本。 | 运行验证、刷新证据或定位某项 gate/smoke 失败时使用。 | 按需打开 | 脚本源文件，不再生成；会生成 docs 下证据。 |
| `network_demo\mcp_servers\__init__.py` | mcp_servers 包初始化文件。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\common.py` | MCP server 公共工具函数和数据加载辅助。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_alarm_mcp.py` | Alarm MCP server，提供告警事件查询相关工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_causal_mcp.py` | 因果 MCP server，封装 T-CEGR、因果证据和 决策前沿（Decision Frontier） 相关工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_config_mcp.py` | 配置 MCP server，提供配置快照和变更查询工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_impact_mcp.py` | 影响 MCP server，提供业务影响、SLA 和受影响用户查询工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_knowledge_mcp.py` | Knowledge MCP server，提供知识库、故障模式和处置建议查询工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_kpi_mcp.py` | KPI MCP server，提供时序 KPI 查询和异常窗口工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_policy_mcp.py` | 策略 MCP server，提供动作治理和策略检查工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_ticket_mcp.py` | Ticket MCP server，提供工单、投诉和历史 ticket 查询工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\mcp_servers\network_topology_mcp.py` | Topology MCP server，提供小区、链路、邻区和影响范围查询工具。 | 调试 9 MCP server / 47 tools 覆盖时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\README.md` | 开发者入口，列出边界、推荐打开顺序、目录图和主命令。 | 新人第一步阅读；答辩前也用它确认入口和命令。 | 必看 | 手工维护，不由脚本覆盖。 |
| `network_demo\runtime_api\__init__.py` | runtime_api Python 包标记文件。 | 运行台（Run Console） API import 或单元测试时使用。 | 通常不用 | 源码文件，不再生成。 |
| `network_demo\runtime_api\manager.py` | 本地运行 API 的包上传、校验、run 目录、事件、artifact 管理器。 | 调试 运行台（Run Console） 上传、运行状态、artifact 或不覆盖 docs 边界时打开。 | 按需打开 | 源码文件，不再生成；默认写入 runtime_runs。 |
| `network_demo\runtime_api\package_format.py` | 数据包目录/zip 校验逻辑，定义 required/optional 文件和 scenario 字段检查。 | 数据包校验失败或扩展数据包格式时打开。 | 按需打开 | 源码文件，不再生成；同步更新 schema 和格式文档。 |
| `network_demo\runtime_api\serve.py` | 本地 stdlib HTTP server，提供 `/health`、package、run、events、artifacts API 和 `--smoke`。 | 启动 运行台（Run Console） 后端或运行 API smoke 时使用。 | 必看 | 源码文件，不再生成。 |
| `network_demo\run_competition_demo.py` | 比赛 demo 主入口，支持列场景、跑单场景和 closed-loop replay。 | 快速演示、刷新 competition_demo_report 或回执闭环证据时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\run_end_to_end_demo.py` | 端到端 demo 入口，保留用于完整链路回放和历史兼容。 | 需要复盘旧 E2E 路径或生成历史端到端报告时使用。 | 按需打开 | 源码文件，不再生成。 |
| `network_demo\schemas\alarm_events.schema.json` | alarm_events.json 的 JSON schema。 | 校验 synthetic/replay 数据字段或对接运营商样本时参考。 | 按需打开 | 手工维护；schema 校验会读取它。 |
| `network_demo\schemas\config_snapshots.schema.json` | config_snapshots.json 的 JSON schema。 | 校验 synthetic/replay 数据字段或对接运营商样本时参考。 | 按需打开 | 手工维护；schema 校验会读取它。 |
| `network_demo\schemas\kpi_samples.schema.json` | kpi_samples.json 的 JSON schema。 | 校验 synthetic/replay 数据字段或对接运营商样本时参考。 | 按需打开 | 手工维护；schema 校验会读取它。 |
| `network_demo\schemas\netsight_data_package.schema.json` | 运行台（Run Console） 聚合数据包 JSON schema，记录 manifest、scenario、KPI、告警、拓扑、配置、工单和业务影响契约。 | 准备上传包或解释数据包格式时使用。 | 必看 | 手工维护；与 `runtime_api\package_format.py` 保持一致。 |
| `network_demo\schemas\README.md` | schema 目录说明，解释各数据契约文件。 | 校验 synthetic/replay 数据字段或对接运营商样本时参考。 | 按需打开 | 手工维护；schema 校验会读取它。 |
| `network_demo\schemas\tickets.schema.json` | tickets.json 的 JSON schema。 | 校验 synthetic/replay 数据字段或对接运营商样本时参考。 | 按需打开 | 手工维护；schema 校验会读取它。 |
| `network_demo\schemas\topology.schema.json` | topology.json 的 JSON schema。 | 校验 synthetic/replay 数据字段或对接运营商样本时参考。 | 按需打开 | 手工维护；schema 校验会读取它。 |
| `network_demo\tests\test_runtime_api.py` | runtime_api 单元测试，覆盖 health、数据包校验、上传、dry-run、events、artifacts 和默认不覆盖 docs。 | 修改本地 API 或数据包契约后运行。 | 按需打开 | 测试文件，不再生成。 |
| `network_demo\workflows\network_diagnosis_workflow.json` | 显式 DAG/workflow 配置，定义节点、MCP 工具、主动取证 loop 和 production blockers。 | 评委问 DAG、parallel、loop、gate 或流程配置时打开。 | 必看 | 配置文件，手工维护。 |

## 10. 最后检查清单

答辩前按这个顺序打开和确认：

1. `network_demo/README.md`
2. `network_demo/docs/submission_index.md`
3. `network_demo/docs/newcomer_full_run_manual.md`
4. `network_demo/docs/competition_cockpit/index.html`，通过 `npm --prefix network_demo\docs\competition_cockpit run serve` 打开 URL
5. `network_demo/docs/final_award_check.md` / `network_demo/docs/final_award_check.json`
6. `network_demo/docs/production_readiness_gate.md` / `network_demo/docs/production_readiness_gate.json`

最终对外口径保持：`competition_ready=true`、`controlled_pilot_ready=true`、`production_applicable=false`。只要四个 blocker 还在，就不能把本项目说成生产直接可用。
