# NetSight-CoPilot 多场景评测报告

- 总场景数：`10`
- Top1 根因命中数：`10`
- Top3 根因命中数：`10`
- 全部通过：`True`

## 场景结果

### CASE-5G-SPEED-DROP-001 5G 下行吞吐量劣化

- Top1 根因：`传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- 预期根因：`传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.8564`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`transport_congestion`，置信度=`0.8564`，不确定性=`0.1668`，top1_稳定性=`1.0`，Top3 重合率=`0.8333`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`630`，priority=`P1`，sla_risk=`1.0`，mttr_saved_minutes=`40`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`1`，automation_allowed=`3`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`1`，manual_dispatch=`1`，dry_run=`3`，verification_points=`9`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`20`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_manual_owner_execution`，verification_results=`9`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`4/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`77`，边=`152`，domains=`15`，counter_边=`28`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'observe': 3, 'manual_only': 1}`；风险分布：`{'low': 3, 'critical': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`55.69` 秒

### CASE-RADIO-INTERFERENCE-002 无线干扰与质量劣化

- Top1 根因：`无线干扰或无线质量劣化`
- 预期根因：`无线干扰或无线质量劣化`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.6518`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`radio_interference`，置信度=`0.6518`，不确定性=`0.2802`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`267`，priority=`P2`，sla_risk=`0.75`，mttr_saved_minutes=`26`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`2`，automation_allowed=`2`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`2`，manual_dispatch=`1`，dry_run=`2`，verification_points=`9`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`20`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_manual_owner_execution`，verification_results=`9`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`81`，边=`156`，domains=`15`，counter_边=`31`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'manual_only': 1, 'approval_required': 1, 'observe': 2}`；风险分布：`{'critical': 1, 'high': 1, 'low': 2}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`56.1` 秒

### CASE-MOBILITY-PARAM-003 参数变更后的移动性 KPI 劣化

- Top1 根因：`切换参数变更导致移动性指标劣化`
- 预期根因：`切换参数变更导致移动性指标劣化`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.6691`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`mobility_parameter`，置信度=`0.6691`，不确定性=`0.2551`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`280`，priority=`P2`，sla_risk=`0.89`，mttr_saved_minutes=`33`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`3`，automation_allowed=`1`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`3`，manual_dispatch=`0`，dry_run=`1`，verification_points=`9`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`19`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_noc_bridge_approval`，verification_results=`9`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`80`，边=`155`，domains=`15`，counter_边=`30`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'approval_required': 3, 'observe': 1}`；风险分布：`{'high': 3, 'low': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`54.88` 秒

### CASE-NEIGHBOR-MISSING-004 邻区关系变更导致边界移动性劣化

- Top1 根因：`切换参数变更导致移动性指标劣化`
- 预期根因：`切换参数变更导致移动性指标劣化`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.6786`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`mobility_parameter`，置信度=`0.6786`，不确定性=`0.2521`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`313`，priority=`P2`，sla_risk=`0.89`，mttr_saved_minutes=`33`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`3`，automation_allowed=`1`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`3`，manual_dispatch=`0`，dry_run=`1`，verification_points=`9`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`19`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_noc_bridge_approval`，verification_results=`9`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`80`，边=`155`，domains=`15`，counter_边=`30`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'approval_required': 3, 'observe': 1}`；风险分布：`{'high': 3, 'low': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`53.92` 秒

### CASE-RADIO-CAPACITY-005 事件高峰期无线质量和容量劣化

- Top1 根因：`无线干扰或无线质量劣化`
- 预期根因：`无线干扰或无线质量劣化`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.6745`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`radio_interference`，置信度=`0.6745`，不确定性=`0.2441`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`512`，priority=`P1`，sla_risk=`0.85`，mttr_saved_minutes=`26`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`2`，automation_allowed=`2`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`2`，manual_dispatch=`1`，dry_run=`2`，verification_points=`9`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`20`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_manual_owner_execution`，verification_results=`9`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`80`，边=`155`，domains=`15`，counter_边=`30`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'manual_only': 1, 'approval_required': 1, 'observe': 2}`；风险分布：`{'critical': 1, 'high': 1, 'low': 2}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`53.7` 秒

### CASE-TRANSPORT-MULTICELL-006 多小区传输汇聚拥塞

- Top1 根因：`传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- 预期根因：`传输汇聚链路拥塞，诱因为临时流量迁移/割接变更`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.8633`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`transport_congestion`，置信度=`0.8633`，不确定性=`0.1646`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`716`，priority=`P1`，sla_risk=`1.0`，mttr_saved_minutes=`40`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`1`，automation_allowed=`3`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`1`，manual_dispatch=`1`，dry_run=`3`，verification_points=`9`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`20`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_manual_owner_execution`，verification_results=`9`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`4/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`77`，边=`152`，domains=`15`，counter_边=`28`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'observe': 3, 'manual_only': 1}`；风险分布：`{'low': 3, 'critical': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`55.44` 秒

### CASE-UPF-LATENCY-007 核心网 UPF 用户面时延与 N6 拥塞

- Top1 根因：`核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- 预期根因：`核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.8267`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`core_upf_latency`，置信度=`0.8267`，不确定性=`0.1473`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`824`，priority=`P1`，sla_risk=`1.0`，mttr_saved_minutes=`48`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`1`，automation_allowed=`3`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`1`，manual_dispatch=`0`，dry_run=`3`，verification_points=`11`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`21`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_noc_bridge_approval`，verification_results=`11`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`82`，边=`161`，domains=`15`，counter_边=`32`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'observe': 3, 'approval_required': 1}`；风险分布：`{'low': 3, 'high': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`53.85` 秒

### CASE-ALARM-SUPPRESSED-008 告警抑制 profile 配置 掩盖小区退服

- Top1 根因：`告警抑制导致小区退服漏告警`
- 预期根因：`告警抑制导致小区退服漏告警`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.772`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`alarm_suppressed_outage`，置信度=`0.772`，不确定性=`0.1936`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`274`，priority=`P2`，sla_risk=`0.89`，mttr_saved_minutes=`42`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`1`，automation_allowed=`3`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`1`，manual_dispatch=`0`，dry_run=`3`，verification_points=`11`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`21`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_noc_bridge_approval`，verification_results=`11`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`78`，边=`157`，domains=`15`，counter_边=`28`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'observe': 3, 'approval_required': 1}`；风险分布：`{'low': 3, 'high': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`58.18` 秒

### CASE-FALSE-ALARM-009 无用户可感知影响的轻微 RAN 告警

- Top1 根因：`误告警或低业务影响，建议观察不升级`
- 预期根因：`误告警或低业务影响，建议观察不升级`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.7559`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`false_alarm_low_impact`，置信度=`0.7559`，不确定性=`0.1987`，top1_稳定性=`1.0`，Top3 重合率=`0.8889`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`12`，priority=`P3`，sla_risk=`0.07`，mttr_saved_minutes=`10`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`0`，automation_allowed=`3`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`0`，manual_dispatch=`0`，dry_run=`3`，verification_points=`11`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`20`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_post_action_observation`，verification_results=`11`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`True`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`3/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`80`，边=`159`，domains=`15`，counter_边=`31`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'observe': 3, 'recommend': 1}`；风险分布：`{'low': 3, 'medium': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'topology']`，fallback=`False`
- 耗时：`63.36` 秒

### CASE-ENTERPRISE-SLA-010 白金切片企业 SLA 时延抖动

- Top1 根因：`核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- 预期根因：`核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞`
- 关键词命中：`True`
- Top3 命中：`True`
- 置信度：`0.8274`
- MCP 工具：`9` 个 server / `47` 个工具
- 工具调用成功率：`1.0`，调用数 `33`
- T-CEGR：图=`True`，消融=`True`，Top1 类别=`core_upf_latency`，置信度=`0.8274`，不确定性=`0.1471`，top1_稳定性=`1.0`，Top3 重合率=`1.0`，baseline Top1 变化=`False`
- 根因候选数：`7`
- 闭环字段：rollback=`True`，verification_kpis=`True`
- 反证解释：counter_evidence=`True`，coverage=`1.0`，candidates=`7/7`
- 知识库字段：historical_case_count=`3`，playbook=`True`
- 业务影响：affected_users=`943`，priority=`P1`，sla_risk=`1.0`，mttr_saved_minutes=`48`
- 动作治理：governed=`True`，audit_chain=`True`，approval_required=`1`，automation_allowed=`3`，violations=`0`
- NOC交接：handoff=`True`，work_orders=`4`，approvals=`1`，manual_dispatch=`0`，dry_run=`3`，verification_points=`11`，customer_update=`True`，audit_packet=`True`
- 交接投递：submitted=`True`，mode=`local_json`，状态=`ok`，submitted_count=`21`，failed_count=`0`
- 复测关单：closeout=`True`，state=`pending_noc_bridge_approval`，verification_results=`11`，ticket_closeout=`4`，audit_update=`True`，auto_closure=`False`
- NOC运行护栏：present=`True`，状态=`ready_for_noc_review`，hard_stops=`5/8`，human_takeover=`True`，external_submission=`False`，auto_execution=`False`，ticket_closure=`False`
- 事故证据图：present=`True`，节点=`82`，边=`161`，domains=`15`，counter_边=`32`，closed_loop=`True`，rca_可解释性=`True`，receipt_reconciliation=`False`
- 动作分布：`{'observe': 3, 'approval_required': 1}`；风险分布：`{'low': 3, 'high': 1}`
- 数据来源：modes=`['synthetic']`，systems=`['network_demo_json']`，datasets=`['action_policy', 'alarm_events', 'business_impact', 'config_snapshots', 'fault_cases', 'kpi_samples', 'tickets', 'topology']`，fallback=`False`
- 耗时：`54.38` 秒
