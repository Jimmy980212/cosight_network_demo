# NOC 专家反馈审计 冒烟检查

- 状态：`ok`
- case_count：`4`

## 检查项

- default_rehearsal_feedback_passes：`True`
- missing_scenario_feedback_blocks：`True`
- expert_disagreement_blocks：`True`
- production_requirement_blocks_rehearsal_feedback: `True`
- default_audit_artifacts_written：`True`

## Cases

- `default_rehearsal_feedback_passes`：状态=`ok`，root_cause_rate=`1.0`，production_feedback=`False`
- `missing_scenario_feedback_blocks`：状态=`failed`，root_cause_rate=`None`，production_feedback=`None`
- `expert_disagreement_blocks`：状态=`failed`，root_cause_rate=`None`，production_feedback=`None`
- `production_requirement_blocks_rehearsal_feedback`：状态=`failed`，root_cause_rate=`None`，production_feedback=`False`
