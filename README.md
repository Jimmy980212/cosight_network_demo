# Co-Sight / NetSight-CoPilot

本仓库包含 Co-Sight 基础系统和 `network_demo` 5G 网络智能运维演示系统。
本文档是从环境准备到启动、检测、查看结果的统一入口，适用于 Windows PowerShell。

## 1. 系统边界

`network_demo` 当前用于竞赛展示、受控演示和本地验证：

- `competition_ready=true`
- `controlled_pilot_ready=true`
- `production_applicable=false`

演示数据为脱敏的 synthetic/replay 数据，不代表实时生产数据。生产使用前仍需完成真实运营商数据接入、字段映射、NOC 回执契约和专家反馈等外部证据闭环。

## 2. 环境准备

要求：

- Windows 10/11
- Python 3.11 或更高版本
- Node.js 和 npm（用于驾驶舱测试；静态服务本身也可以使用 Python）

从仓库根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

如果仓库中已经存在 `.venv`，直接激活并使用即可。PowerShell 执行策略阻止激活脚本时，可以不激活环境，直接使用 `.\.venv\Scripts\python.exe`。

## 3. 启动 Co-Sight 主系统（可选）

根系统用于通用 Co-Sight 服务，不是 `network_demo` 驾驶舱的必要条件。配置模型或搜索服务后启动：

```powershell
python cosight_server\deep_research\main.py
```

浏览器访问：

```text
http://127.0.0.1:7788/cosight/
```

## 4. 启动 network_demo 驾驶舱

`network_demo` 驾驶舱由静态前端和本地 Python Runtime API 组成。建议打开两个 PowerShell 窗口。

### 窗口 A：启动驾驶舱前端

在仓库根目录执行：

```powershell
python -m http.server 5177 --bind 127.0.0.1 --directory network_demo\docs
```

也可以使用项目脚本：

```powershell
cd network_demo\docs\competition_cockpit
npm run serve
```

打开：

```text
http://127.0.0.1:5177/competition_cockpit/
```

### 窗口 B：启动本地运行 API

保持窗口 A 运行，再从仓库根目录执行：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\runtime_api\serve.py
```

如果没有 `.venv`，可使用当前 Python：

```powershell
python -X utf8 network_demo\runtime_api\serve.py
```

API 默认地址为：

```text
http://127.0.0.1:8765
```

浏览器访问 `http://127.0.0.1:8765/health`，返回正常 JSON 后刷新驾驶舱。右上角应显示“API 已连接 · 本地运行台可用”。如果 API 未启动，页面会回退到静态展示模式。

## 5. 进行动态检测

1. 启动上面的驾驶舱和 Runtime API。
2. 打开 `http://127.0.0.1:5177/competition_cockpit/`。
3. 在页面的“运行台 / Run Console”中点击“加载完整 demo package”，或选择一个 `.zip` 数据包上传。
4. 等待数据包校验和场景检测完成，确认验证结果为成功。
5. 选择单场景或全场景范围。
6. 设置基准、门限和最终检查选项。
7. 点击“启动运行”。
8. 查看实时事件日志、当前阶段、进度和工件列表。
9. 运行结束后点击“加载本次运行结果到 cockpit”，查看本次运行摘要。

上传包的格式说明见 [`network_demo/docs/data_package_format.md`](network_demo/docs/data_package_format.md)。最小数据包通常需要在根目录直接包含 `manifest.json`、`scenario_catalog.json`、`data/` 和 `workflows/` 等约定内容。

## 6. 检测数据位置

### 基础数据

仓库内置的 synthetic/replay 检测数据位于：

```text
network_demo/data/
```

主要文件包括：

- `kpi_samples.json`：KPI 时序和基线
- `alarm_events.json`：无线、传输和关联告警
- `topology.json`：小区、gNB、DU、PTN、UPF 和业务路径
- `config_snapshots.json`：配置快照和变更记录
- `tickets.json`：投诉和维护工单
- `scenario_catalog.json`：可复用场景目录
- `noc_receipt_cases/`：NOC 回执边界案例

### 动态上传包和运行结果

Runtime API 运行时会在本地生成：

```text
network_demo/runtime_runs/
```

其中包括：

```text
runtime_runs/_packages/       # 上传并标准化后的数据包
runtime_runs/{run_id}/input/     # 本次运行输入
runtime_runs/{run_id}/logs/      # 本次运行日志和事件
runtime_runs/{run_id}/artifacts/ # 本次运行工件和 run_summary.json
```

`runtime_runs/` 已被 `.gitignore` 排除，属于本机运行产物，不会自动上传到 GitHub。仓库提交的是可复现的基础数据、代码、模式和文档。

## 7. 直接运行检测脚本

运行竞赛演示：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --closed-loop-replay
```

列出可用场景：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --list-scenarios
```

运行指定场景：

```powershell
.\.venv\Scripts\python.exe -X utf8 network_demo\run_competition_demo.py --scenario-id CASE-RADIO-INTERFERENCE-002
```

## 8. 验证安装和运行结果

推荐按以下顺序执行：

```powershell
python -X utf8 network_demo\runtime_api\serve.py --smoke
python -X utf8 -m pytest network_demo\tests -q
npm --prefix network_demo\docs\competition_cockpit test
python -X utf8 network_demo\evaluation\run_presentation_artifacts_smoke.py
python -X utf8 network_demo\evaluation\run_dataset_realism_audit.py
python -X utf8 network_demo\evaluation\run_production_readiness_gate.py
python -X utf8 network_demo\evaluation\run_final_award_check.py
```

重点结果文件位于：

```text
network_demo/docs/scorecard.json
network_demo/docs/dataset_realism_audit.json
network_demo/docs/production_readiness_gate.json
network_demo/docs/final_award_check.json
```

## 9. 常见问题

### 页面显示“静态展示模式 · 本地运行 API 未启动”

确认 Runtime API 窗口仍在运行，并访问 `http://127.0.0.1:8765/health`。确认 API 正常后刷新 `http://127.0.0.1:5177/competition_cockpit/`。

### 上传按钮不可用

页面只有在 API 已连接且没有其他运行任务时才允许上传。先启动 API，再刷新页面。

### 找不到动态上传包

优先查看 `network_demo/runtime_runs/_packages/`。如果需要重新生成完整演示包，使用运行台中的“加载完整 demo package”，不要把本地 `runtime_runs/` 当作 GitHub 交付目录。

### 端口被占用

检查 `5177` 和 `8765` 是否已被其他进程占用；关闭旧的 Python 服务后重新启动。

## 10. 相关文档

- [`network_demo/README.md`](network_demo/README.md)：network_demo 专项说明
- [`network_demo/docs/newcomer_full_run_manual.md`](network_demo/docs/newcomer_full_run_manual.md)：新人完整运行手册
- [`network_demo/docs/data_package_format.md`](network_demo/docs/data_package_format.md)：数据包格式
- [`network_demo/docs/submission_index.md`](network_demo/docs/submission_index.md)：提交和评审入口
- [`GITHUB_UPLOAD.md`](GITHUB_UPLOAD.md)：上传前检查和 Git 操作说明

## 11. GitHub 分支

本项目目标分支为 `Dev`：

```text
https://github.com/Jimmy980212/cosight_network_demo/tree/Dev
```

提交时只应包含代码、基础数据、文档和必要的配置模板，不应提交 `.env`、`.venv/`、缓存或 `network_demo/runtime_runs/` 运行产物。
