# 前端运行能力差距分析

## 当前 cockpit capability

`network_demo/docs/competition_cockpit/src/main.js` 是一个静态的、数据驱动的驾驶舱。其 `SOURCE_FILES` 映射指向 `network_demo/docs` 下的固定同级 JSON 文件，包括 `competition_demo_report.json`、`scorecard.json`、`platform_demo_entry_trace.json`、`tcegr_algorithm_benchmark.json`、`production_readiness_gate.json`、`noc_receipt_multi_scenario_smoke.json` 和 `dataset_realism_audit.json`。

浏览器使用 `fetch("../<file>.json", { cache: "no-store" })` 加载每个文件，通过 `scenario_id` 连接基准、收据和数据集审核行，并从那些已生成的工件中呈现法官驾驶舱。支持场景切换、评委模式（Judge Mode）、3 分钟演示轨、DAG/MCP 展示、T-CEGR/EIG 证据、决策前沿（Decision Frontier）、NOC 回执回放、商业价值、`production_applicable=false` 拦截部分。

## 当前 gaps

在运行时控制台工作之前，驾驶舱不接受上传的数据包、检查包结构、选择运行时选项、启动诊断或基准测试运行、流日志、列出生成的工件或加载特定于运行的结果包。它也没有针对本地运行时服务的运行状况检查，因此 缺失 后端看起来与纯静态页面相同。

## 什么必须保持后端执行

浏览器不得重新实现 Co-Sight、Python 诊断、T-CEGR、MCP 服务器、NOC 接收逻辑、基准评分、生产就绪门或最终奖励检查。这些流程取决于现有的 Python 模块、文件系统工件和本地执行状态。前端应通过本地运行 API 编排它们，显示进度并显示工件。

因此，新的本地 API 默认将写入保留在 `network_demo/runtime_runs/{run_id}` 下。它仅在显式使用 `--promote-to-docs` 启动时刷新规范的 `network_demo/docs/*.json` 证据。

## 推荐 architecture

使用“前端操作+本地后端执行”：

- 前端：上传 zip 包、显示验证、公开场景/配置控件、启动运行、轮询事件、列出工件以及将运行摘要加载到主控室视图中。
- 路径：验证 zip 或目录包，将运行输入复制到 `network_demo/runtime_runs/{run_id}/input`，将日志和工件写入同一运行目录，并重用 Python 适配器进行诊断、基准测试、门控和最终检查。
- 边界：每个状态有效负载和工件都会保留 `production_applicable=false`，除非提供真正的运营商证据并且有意在默认演示路径之外运行更严格的门。

这使面向法官的静态路径保持完整，同时为本地演示和包排练添加了实用的一站式运行控制台。
