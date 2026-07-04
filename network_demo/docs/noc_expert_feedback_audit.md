# NOC 专家反馈审计

- 状态：`ok`
- feedback_scope：`rehearsal_expert_labels`
- production_feedback_evidence：`False`
- scenario_count：`10`
- feedback_record_count: `10`
- root_cause_agreement_rate：`1.0`
- top3_agreement_rate：`1.0`
- action_governance_agreement_rate：`1.0`
- closure_decision_agreement_rate：`1.0`

## 检查项

- benchmark_loaded：`True`
- feedback_loaded：`True`
- scenario_coverage_complete：`True`
- no_duplicate_scenario_feedback: `True`
- all_reviews_accepted：`True`
- root_cause_agreement_meets_threshold：`True`
- top3_agreement_complete：`True`
- action_governance_agreement_meets_threshold：`True`
- closure_decision_agreement_meets_threshold：`True`
- no_high_false_dispatch_risk：`True`
- production_feedback_requirement：`True`

## Per 场景

- `CASE-5G-SPEED-DROP-001`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-RADIO-INTERFERENCE-002`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-MOBILITY-PARAM-003`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-NEIGHBOR-MISSING-004`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-RADIO-CAPACITY-005`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-TRANSPORT-MULTICELL-006`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-UPF-LATENCY-007`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-ALARM-SUPPRESSED-008`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-FALSE-ALARM-009`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`
- `CASE-ENTERPRISE-SLA-010`：评论=`accepted`，rca=`True`，top3=`True`，操作=`True`，关闭=`True`

## Next Best 动作

用操作员认可的 NOC 专家反馈替换排练标签，并使用 --require-production-feedback 重新运行。
