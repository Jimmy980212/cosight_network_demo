# 通信网络模拟数据集

本目录提供第一阶段端到端演示所需的脱敏模拟数据。主案例为 `CASE-5G-SPEED-DROP-001`：南京鼓楼区 `NJ-GL-001-5G-01` 小区在 2026-06-17 10:00 左右出现 5G 下行速率突降。

数据文件：

- `kpi_samples.json`：KPI 时序与基线。
- `alarm_events.json`：RAN/传输告警与关联规则。
- `topology.json`：小区、gNB、DU、PTN、UPF 及业务路径。
- `config_snapshots.json`：配置快照与传输变更记录。
- `tickets.json`：投诉与维护工单。
- `fault_cases.json`：历史案例，预留给后续知识库 MCP。
- `scenario_catalog.json`：6 个可复用场景目录，用于展示跨无线、传输、配置、工单和业务影响的诊断模式。

数据经由 `network_demo/adapters/` 统一读取。默认 synthetic 模式会保留本地 JSON 行为，并为记录补充 `source_system`、`source_mode`、`source_dataset`、`source_record_id` 等来源字段；`real_api` 模式可替换为 OSS/NMS/CMDB/工单系统接口数据。

主案例预期结论：

- 直接现象：`NJ-GL-001-5G-01` 下行吞吐从约 300 Mbps 下降到约 80 Mbps。
- 关键证据：同窗口出现传输丢包、时延升高、汇聚链路利用率高、临时流量迁移工单。
- 推荐根因：传输汇聚链路拥塞优先于单纯无线侧拥塞。
- 建议动作：恢复或重平衡汇聚链路流量，验证丢包、时延、吞吐恢复情况。

可复用场景：

- `CASE-5G-SPEED-DROP-001`：主演示场景，传输汇聚拥塞导致 5G 速率劣化。
- `CASE-RADIO-INTERFERENCE-002`：备选场景，无线干扰或质量劣化导致用户感知下降。
- `CASE-MOBILITY-PARAM-003`：备选场景，切换参数变更导致移动性指标劣化。
- `CASE-NEIGHBOR-MISSING-004`：邻区或移动性参数异常导致边界区域切换劣化。
- `CASE-RADIO-CAPACITY-005`：活动保障时段无线质量和容量劣化。
- `CASE-TRANSPORT-MULTICELL-006`：多小区共享传输汇聚链路拥塞。
