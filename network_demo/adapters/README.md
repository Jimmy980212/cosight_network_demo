# 网络 演示 数据适配层

`network_demo` 默认使用本地脱敏 JSON 数据集。为了让智能体更接近真实 NOC 场景，本目录提供统一 adapter 入口，让 MCP 工具不直接绑定模拟文件或厂商接口。

## 运行模式

- `NETWORK_DEMO_DATA_MODE=synthetic`：默认模式，读取 `network_demo/data/*.json`。
- `NETWORK_DEMO_DATA_MODE=real_api`：HTTP JSON 模式，优先从真实或仿真接口读取数据。

`real_api` 模式支持两种 endpoint 配置：

- `NETWORK_DEMO_REAL_API_BASE_URL=http://127.0.0.1:8000`，读取 `/datasets/<filename>`。
- `NETWORK_DEMO_KPI_SAMPLES_URL=http://127.0.0.1:8000/kpi_samples`，为某个数据集单独指定 endpoint。

HTTP 鉴权和分页环境变量：

- `NETWORK_DEMO_REAL_API_TOKEN`：设置后以 `Authorization: Bearer <token>` 发送。
- `NETWORK_DEMO_REAL_API_API_KEY`：设置后以 API Key header 发送。
- `NETWORK_DEMO_REAL_API_API_KEY_HEADER`：API Key header 名称，默认 `X-API-Key`。
- `NETWORK_DEMO_REAL_API_HEADERS_JSON`：JSON 对象形式的自定义 header，例如 `{"X-NOC-Tenant":"network-demo"}`。
- `NETWORK_DEMO_REAL_API_TIMEOUT_SECONDS`：HTTP 超时时间，默认 5 秒。
- `NETWORK_DEMO_REAL_API_MAX_PAGES`：分页最大页数，默认 20。
- `NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH`：厂商字段映射配置，默认读取 `network_demo/adapters/vendor_field_mappings.json`。
- `NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE`：字段映射 profile 配置，默认 `mock_vendor_envelope`。

`real_api` 响应可以直接返回数据对象，也可以返回 `{ "data": {...}, "next_page": "..." }`。适配器会识别 `next_page`、`next_url`、`next`、`pagination.next_page/next_url/next`、`links.next`，并把多页中的顶层列表合并为完整数据集。

如果真实接口返回厂商风格 envelope，例如 `{ "result": { "tables": {...}, "objects": {...} } }`，适配器会按字段映射配置规范化为当前 MCP 工具使用的 canonical 数据集。内置 `mock_vendor_envelope` profile 配置 已覆盖 KPI、告警、拓扑、配置、工单、知识库、业务影响、动作策略 8 类数据源，用于模拟真实 OSS/NMS/CMDB/工单接口的表名差异和关键字段改名。

当真实接口不可用时，默认会回退 synthetic 数据并在 `_adapter_metadata`、`source_system`、`source_mode`、`source_record_id` 中留下来源标记。可通过 `NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK=0` 禁止回退。

当前报告、scorecard 和 replay trace 已能汇总 8 类来源数据集：`action_policy`、`alarm_events`、`business_impact`、`config_snapshots`、`fault_cases`、`kpi_samples`、`tickets`、`topology`。

本地准真实验证入口：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_real_api_adapter_smoke.py --include-workflow --page-size 5
```

该命令会启动 `network_demo/adapters/mock_real_api_server.py`，禁用 合成回退，并通过 `page_size=5`、`format=vendor`、`X-API-Key` 和 `X-NOC-Tenant` header 验证 8 类数据集、字段映射、代表性 MCP 工具和完整诊断 workflow 均可通过 HTTP `real_api` 模式运行。`--page-size 0` 可关闭分页路径，`--no-vendor-format` 可关闭厂商 envelope 映射验证。

真实接口样例 onboarding 检查：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_real_api_profile_check.py
```

默认会用本地数据生成 `mock_vendor_envelope` 样例并验证 8 类字段映射。拿到真实 OSS/NMS/CMDB/工单响应样例后，可放入一个目录，文件名使用 `<dataset>.json`、`<dataset>_response.json` 或 `<dataset>.sample.json`，再运行：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_real_api_profile_check.py --sample-dir <真实样例目录> --profile <厂商profile>
```

检查结果会写入 `network_demo/docs/real_api_profile_check.json` 和 `network_demo/docs/real_api_profile_check.md`，用于判断字段映射是否满足诊断 workflow 的最低字段要求。

## NOC 交接出站适配

诊断 workflow 生成 `noc_handoff` 后，会通过 `network_demo/adapters/noc_handoff_adapter.py` 提交交接包。默认模式不会调用外部系统，而是写入本地 outbox：

- `NETWORK_DEMO_HANDOFF_MODE=local_json`：默认模式，写入 `network_demo/docs/noc_handoff_outbox/<incident_id>/`。
- `NETWORK_DEMO_HANDOFF_MODE=real_api`：HTTP POST 模式，提交到工单/审批/验证/审计 API。
- `NETWORK_DEMO_HANDOFF_MODE=disabled`：跳过出站提交，只保留报告中的交接包。

`real_api` 出站模式支持统一 base URL：

- `NETWORK_DEMO_HANDOFF_BASE_URL=http://127.0.0.1:8010`

也支持为每类资源单独指定 endpoint：

-`NETWORK_DEMO_HANDOFF_WORK_ORDER_URL`
-`NETWORK_DEMO_HANDOFF_APPROVAL_URL`
-`NETWORK_DEMO_HANDOFF_MANUAL_DISPATCH_URL`
-`NETWORK_DEMO_HANDOFF_AUTOMATION_DRY_RUN_URL`
- `NETWORK_DEMO_HANDOFF_CUSTOMER_UPDATE_URL`
- `NETWORK_DEMO_HANDOFF_VERIFICATION_PLAN_URL`
- `NETWORK_DEMO_HANDOFF_AUDIT_PACKET_URL`

出站鉴权和超时环境变量：

- `NETWORK_DEMO_HANDOFF_TOKEN`
- `NETWORK_DEMO_HANDOFF_API_KEY`
- `NETWORK_DEMO_HANDOFF_API_KEY_HEADER`，默认 `X-API-Key`
- `NETWORK_DEMO_HANDOFF_HEADERS_JSON`
- `NETWORK_DEMO_HANDOFF_TIMEOUT_SECONDS`，默认 5 秒

准真实工单系统验证入口：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_noc_handoff_adapter_smoke.py
```

该命令会启动 `network_demo/adapters/mock_ticket_system_server.py`，校验自定义 Header，并验证完整诊断 workflow 可提交工单、审批、人工派单、自动观察 dry-run、客户说明、验证计划和审计包。结果写入 `network_demo/docs/noc_handoff_adapter_smoke.json` 和 `network_demo/docs/noc_handoff_adapter_smoke.md`。

## NOC 回执回放/接入

诊断 workflow 生成 `verification_closeout` 后，会通过 `network_demo/adapters/noc_receipt_adapter.py` 尝试接收外部工单、审批、执行和复测回执。默认关闭回执接入，避免主 demo 假装高风险改网动作已经完成。

- `NETWORK_DEMO_RECEIPT_MODE=disabled`：默认模式，跳过外部回执，报告保留待人工执行/待复测状态。
- `NETWORK_DEMO_RECEIPT_MODE=replay_json`：从本地 JSON 文件读取回执，用于演示和离线验收。
- `NETWORK_DEMO_RECEIPT_MODE=real_api`：通过 HTTP GET 从工单/审批/监控系统读取回执。

本地回放配置：

- `NETWORK_DEMO_RECEIPT_PATH`：回执 JSON 路径，默认 `network_demo/data/noc_receipts.json`。
- `network_demo/data/noc_receipt_cases/`：回执异常/灰态样例目录，当前覆盖审批驳回、审批补证、复测失败、外部工单超时、部分执行、审批通过但执行回执缺失、复测延迟 7 类非 happy path。

HTTP 接入配置：

- `NETWORK_DEMO_RECEIPT_BASE_URL=http://127.0.0.1:8020`：读取 `/incident-receipts/<incident_id>`。
- `NETWORK_DEMO_RECEIPT_URL=http://127.0.0.1:8020/incident-receipts/{incident_id}`：完整 URL，支持 `{incident_id}` 占位符。
- `NETWORK_DEMO_RECEIPT_TOKEN`：设置后以 `Authorization: Bearer <token>` 发送。
- `NETWORK_DEMO_RECEIPT_API_KEY`：设置后以 API Key header 发送。
- `NETWORK_DEMO_RECEIPT_API_KEY_HEADER`：API Key header 名称，默认 `X-API-Key`。
- `NETWORK_DEMO_RECEIPT_HEADERS_JSON`：JSON 对象形式的自定义 header，例如 `{"X-NOC-Tenant":"network-demo"}`。
- `NETWORK_DEMO_RECEIPT_TIMEOUT_SECONDS`：HTTP 超时时间，默认 5 秒。

本地回放 smoke：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_noc_receipt_replay_smoke.py
```

准真实 HTTP 回执 smoke：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_noc_receipt_real_api_smoke.py
```

这两个 smoke 会验证主场景的 4 条工单回执、1 条审批回执和 9 条复测回执可映射回 `verification_closeout`，并将关单状态推进到 `close_ready`。`real_api` smoke 会启动 `network_demo/adapters/mock_receipt_system_server.py` 并校验 API Key 与租户 Header。

异常状态回执 smoke：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_noc_receipt_edge_case_smoke.py
```

该 smoke 会回放 `network_demo/data/noc_receipt_cases/` 下的 7 类样例：审批驳回进入 `approval_rejected`，审批要求补证进入 `needs_evidence`，复测失败进入 `verification_failed`，外部工单超时进入 `external_work_order_timeout`，部分执行进入 `execution_partial`，审批通过但执行回执缺失进入 `execution_missing`，复测延迟进入 `verification_pending`。这些状态都会保持 `ready_for_ticket_closure=false`，避免异常闭环被误关单。

异常状态 HTTP 回执 smoke：

```powershell
.venv\Scripts\python.exe network_demo\evaluation\run_noc_receipt_edge_case_real_api_smoke.py
```

该 smoke 会为 7 类异常/灰态样例分别启动 `mock_receipt_system_server.py`，通过 `NETWORK_DEMO_RECEIPT_MODE=real_api`、API Key 和租户 Header 拉取回执，验证准真实 HTTP 接入路径与本地 replay 的 closeout 状态一致；同时会增加 `api_auth_failure` 用例，验证 401 鉴权失败会显式返回 `status=failed`，不会释放 payload 或生成任何可关单状态。

常用单数据集 endpoint 环境变量：

-`NETWORK_DEMO_KPI_SAMPLES_URL`
-`NETWORK_DEMO_ALARM_EVENTS_URL`
-`NETWORK_DEMO_TOPOLOGY_URL`
-`NETWORK_DEMO_CONFIG_SNAPSHOTS_URL`
- `NETWORK_DEMO_TICKETS_URL`
- `NETWORK_DEMO_FAULT_CASES_URL`
- `NETWORK_DEMO_BUSINESS_IMPACT_URL`
-`NETWORK_DEMO_ACTION_POLICY_URL`

## 下一步接入建议

- OSS/NMS KPI：优先映射到 `kpi_samples.json` 的 `records` 和 `baselines`。
- 告警平台：映射到 `alarm_events.json` 的 `records` 和 `correlation_rules`。
- CMDB/拓扑：映射到 `topology.json` 的 `nodes`、`links`、`service_chains`。
- 配置平台：映射到 `config_snapshots.json` 的 `snapshots`、`change_records`。
- 工单系统：映射到 `tickets.json` 的 `records`。
- 知识库/案例库：映射到 `fault_cases.json` 的 `records`。
- 业务影响模型：映射到 `business_impact.json` 的 `cell_profiles`、`root_cause_profiles`、`priority_policy`。
- 动作治理策略：映射到 `action_policy.json` 的动作类型、根因策略、维护窗口和审计要求。
