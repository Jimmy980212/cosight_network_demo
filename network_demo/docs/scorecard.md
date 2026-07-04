# NetSight-CoPilot 评分项 评分卡

- 评测场景数：`10`
- Top1 准确率：`1.0` (10/10)
- Top3 准确率：`1.0` (10/10)
- 反证解释覆盖率：`1.0` (10/10)
- 平均候选反证覆盖率：`1.0`
- 平均工具成功率：`1.0`
- MCP 能力：`9` 个 server / `47` 个工具
- 智能体编排就绪率：`1.0` (10/10)
- 平均角色数：`13.0`；平均 ok 角色数：`12.0`
- 事故证据图就绪率：`1.0` (10/10)
- 证据图闭环链路就绪率：`1.0`；RCA 可解释就绪率：`1.0`；回执对账就绪率：`0.0`
- 证据图平均规模：节点 `79.7`，边 `156.3`，domains `15.0`，counter-evidence 边 `30.0`
- T-CEGR 算法就绪率：`1.0` (10/10)
- T-CEGR 因果图/消融/可解释性：graph `1.0`，ablation `1.0`，可解释性 `1.0`
- T-CEGR 平均 Top1 置信度/不确定性：`0.76` / `0.2`
- T-CEGR 消融稳定：top1 `1.0`，top3_overlap `0.97`，baseline_top1_changed `0`
- T-CEGR 平均图规模：节点 `58.0`，边 `129.1`，next_probes `6.0`，production_applicable_false `10`
- 闭环完成率：`1.0`
- 动作治理通过率：`1.0`
- 审计链通过率：`1.0`
- 安全策略违规：`0`
- NOC 交接包通过率：`1.0`
- NOC 交接投递通过率：`1.0`，提交记录 `201`，失败 `0`
- 复测关单通过率：`1.0`，复测任务 `98`，关单动作 `40`
- 审计回写就绪率：`1.0`
- 工单草稿总数：`40`，审批请求：`15`，人工派单：`4`
- 自动观察 dry-run：`24`，验证计划点：`98`
- NOC运行护栏覆盖率：`1.0` (10/10)
- NOC运行护栏 hard stop：triggered `46` / total `80`
- 人工接管场景：`10`；外部提交允许场景：`0`；自动执行允许场景：`0`；可关单场景：`0`
- 商业价值字段完整率：`1.0`
- 累计影响用户估算：`4771`
- 累计预计 MTTR 节省：`346` 分钟
- 数据适配层：`True`，modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`
- 数据回退场景数：`0`

## 评分项映射

### innovation_30

- 当前证据：Co-Sight Actor + MCP 协同 工具群 + DAG 编排 + T-CEGR 时序因果证据图 + 反事实消融 + NOC 受控闭环门禁。
- 下一步重点：继续接入真实运营商 profile 配置、脱敏样例、外部 NOC 回执样例和专家复核，生产门禁通过前保持 production_applicable=false。

### technical_depth_10

- 当前证据：9 个 MCP server、47 个工具、结构化 agent_role_trace、incident evidence graph、T-CEGR 排序/ablation、主动取证（Active Evidence Probe）/EIG、baseline scoring、动作治理和 benchmark。
- 下一步重点：继续补充真实接口失败降级、多角色 DAG 前端展示和生产 profile 配置 验收。

### completeness_practicality_20

- 当前证据：一键 demo、多场景 benchmark、Markdown/JSON/HTML/trace 产物、NOC 交接投递和复测关单计划。
- 下一步重点：将 scorecard 与 Co-Sight 前端演示入口打通，并支持真实工单状态回放。

### business_social_value_40

- 当前证据：影响用户、SLA 风险、优先级、MTTR 节省、工单草稿、审批请求、客户说明、验证计划、关单条件和审计回写摘要。
- 下一步重点：接入 OSS/NMS/CMDB/工单真实样例或准真实接口，并把工单回执、审批回执和复测结果回传到闭环评分。
