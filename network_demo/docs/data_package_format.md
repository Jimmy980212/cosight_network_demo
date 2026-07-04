# NetSight 数据包格式

运行时控制台接受 zip 文件或解压目录。 zip 根目录应直接包含以下文件；本地 API 也接受并标准化单个顶级文件夹。

## 最小可运行包

```text
minimal_package/
  manifest.json
  scenario_catalog.json
  data/
    kpi_samples.json
    alarm_events.json
    topology.json
    config_snapshots.json
    tickets.json
    business_impact.json
```

## 完整 review package

```text
review_package/
  manifest.json
  scenario_catalog.json
  data/
    kpi_samples.json
    alarm_events.json
    topology.json
    config_snapshots.json
    tickets.json
    business_impact.json
    noc_receipts.json
    noc_expert_feedback.json
    expert_labels.json
    action_policy.json
  workflows/
    network_diagnosis_workflow.json
```

## 必需 fields

`manifest.json` 标识软件包并且必须包括：

- `schema_version`：`netsight.data_package.v1`
- `package_id`：稳定的包标识符
- `name`：人类可读的包名称
- `created_at`：时间戳或版本日期
- `data_boundary`：`synthetic_or_sanitized_replay`、`synthetic` 或 `sanitized_replay`
- `production_applicable`：默认竞赛/运行时控制台路径始终为 `false`

`scenario_catalog.json` 必须包含 `scenarios`，每个场景应包括 `scenario_id`、`name`、`affected_object`、位置和网络 ID、时间窗口、`diagnosis_pattern`、`expected_root_cause` 和 `expected_root_cause_keywords`。

所需的数据文件镜像现有的 `network_demo/data` 结构：

- KPI 示例：NOC 样式的 KPI 行，包含时间、位置、小区/站点、吞吐量、利用率、延迟和丢失字段。
- 告警样本：告警ID、时间、严重程度、域、网元、站点、告警名称、原因、状态。
- 拓扑：具有单元、服务、VLAN 和路径的服务链。
- 配置快照和配置更改：基线参数加上最近的更改以及风险和预期影响。
- 票证：包含创建时间、服务、描述和状态的事件或投诉记录。
- 业务影响：受影响的用户、优先级、SLA 风险和 MTTR 节省估算。

任选文件添加 NOC 收据重播证据、专家标签 (`expert_labels.json`) 或专家反馈 (`noc_expert_feedback.json`)、操作策略行和工作流覆盖。他们提高了审查深度，但没有将包变成生产证据。

## 校验 behavior

本地 API 验证文件存在、JSON 可解析性、场景覆盖范围和 `production_applicable=false` 清单边界。上传和运行输出写在`network_demo/runtime_runs`下面；除非 API 以 `--promote-to-docs` 启动，否则规范文档不会被覆盖。

机器可读的聚合模式是`network_demo/schemas/netsight_data_package.schema.json`。
