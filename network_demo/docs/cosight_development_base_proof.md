# Co-Sight开发基础证明

本文件补齐全国赛“使用 Co-Sight 开源版本作为开发底座”的证据，同时保守标注当前无法证明的部分。结论先行：

- 本仓库包含 Co-Sight 框架源码、README、安装脚本、MCP 配置、Actor 扩展点和 Apache-2.0 license。
- NetSight-CoPilot 的通信网络能力是 additive 扩展，主要落在 `network_demo/`、`network_demo/mcp_servers/`、`network_demo/diagnosis/`、`network_demo/evaluation/`、`app/cosight/agent/actor/network_diagnosis/`、`config/mcp_server_config.json`。
- 当前本地 `git status --short` 返回 `fatal: not a git repository`，`.git` 元数据不可用于证明 commit。
- `setup.py` 中包名为 `Core_Sight`、version=`1.0`；README Docker 下载链接指向 `v0.0.1`。因此不能诚实声称本地已证明“Co-Sight 2.0+ 官方版本”。该条需要补充官方 tag、commit、release 或包版本 artifact。

## 仓库内证据

| 证据 | 文件 | 说明 |
| --- | --- | --- |
| 开源来源 | `README.md`, `README-zh.md` | README 指向 `https://github.com/ZTE-AICloud/Co-Sight` 和 `https://github.com/Co-Sight-Series/Co-Sight-Lab`。 |
| 包信息 | `setup.py` | `name="Core_Sight"`，`version="1.0"`，Python requirement `>=3.10`，依赖含 `mcp==1.6.0`。 |
| License | `LICENSE` | Apache License, 版本 2.0。 |
| 安装/启动脚本 | `install.sh`, `install_cosight.sh`, `install_openclaw.sh`, `start_cosight.sh`, `restart_all.sh`, `requirements.txt`, `.env_template` | 证明仓库含部署与配置入口。 |
| Co-Sight Actor 扩展 | `app/cosight/agent/actor/network_diagnosis/agent.py` | 通信网络任务进入平台 Actor。 |
| MCP 注册 | `config/mcp_server_config.json` | 通信网络 MCP server 注册到 Co-Sight 工具面。 |
| 网络运维扩展代码 | `network_demo/diagnosis/*.py`, `network_demo/mcp_servers/*.py`, `network_demo/evaluation/*.py` | T-CEGR、事件证据图（Incident Evidence Graph）、主动取证（Active Evidence Probe）/EIG、决策前沿（Decision Frontier）、NOC 闭环与评测脚本。 |

## 二次开发边界

NetSight-CoPilot 没有重写 Co-Sight 核心框架，而是在现有框架上增加通信网络领域能力：

1. `NetworkDiagnosisActor` 负责通信网络任务选择和任务上下文注入。
2. `DiagnosisWorkflow` 负责 DAG 化证据收集、T-CEGR 推理、业务影响、动作治理和 NOC handoff。
3. 9 个 MCP server / 47 tools 负责 KPI、告警、拓扑、配置、工单、知识、业务影响、策略和因果推理。
4. `network_diagnosis_workflow.json` 将 workflow config 显式化，便于评委验证并发、分支、循环和生产门禁。
5. `production_applicable=false` 被写入 workflow、scorecard、gate、cockpit 和最终文档，避免把比赛展示误说成生产上线。

## 版本证明缺口

本地文件能证明“基于 Co-Sight 代码底座二次开发”，但不能单独证明“Co-Sight 2.0+ 官方版本”：

- `setup.py` 写的是 `version="1.0"`。
- README 中 Docker release 示例是 `v0.0.1`。
- 当前 checkout 的 `.git` 元数据不可用，无法读取 commit、tag 或远程 origin。

建议最终提交包补充以下任一项：

- 官方 Co-Sight 2.0+ release tag 截图或压缩包说明。
- 可复现的 `git rev-parse HEAD`、`git tag --contains HEAD`、`git remote -v` 输出。
- 官方 package version 或比赛方认可的 Co-Sight 版本声明。

在补齐前，答辩中应说：“本作品基于当前仓库内 Co-Sight 开源代码和 Actor/MCP/DAG 扩展点完成通信网络二次开发；本地版本号与 commit 证明仍需官方 2.0+ artifact 补齐。”
