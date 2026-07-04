# 网络 演示 数据契约

本目录定义 `network_demo/adapters/` 输出的数据契约。真实 OSS/NMS/CMDB/配置平台/工单系统接入时，先把外部字段映射成这些 JSON 结构，再交给 MCP 工具和诊断 workflow。

当前契约：

- `kpi_samples.schema.json`：KPI 时序与基线。
- `alarm_events.schema.json`：活动/历史告警与关联规则。
- `topology.schema.json`：网元、链路和业务链。
- `config_snapshots.schema.json`：配置快照和变更记录。
- `tickets.schema.json`：投诉、维护和派单相关工单。

每类记录允许附加 adapter 来源字段，例如 `source_system`、`source_mode`、`source_dataset`、`source_record_id`。这些字段会进入诊断报告和 replay trace，用于审计证据来源。
