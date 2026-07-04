# 网络 Actor 输入上下文冒烟检查

- 状态： `ok`

## 检查项

- incident_id_preserved：`True`
- scenario_matched_from_cell：`True`
- cell_id_preserved：`True`
- ne_id_preserved: `True`
- time_window_derived：`True`
- input_metadata_recorded：`True`
- json_input_mode_recorded：`True`

## Context

```json
{
  "incident_id": "NOC-20260623-INPUT-001",
  "scenario_id": "CASE-ENTERPRISE-SLA-010",
  "question": "{\"incident_id\": \"NOC-20260623-INPUT-001\", \"city\": \"南京\", \"district\": \"建邺区\", \"cell_id\": \"NJ-JY-010-5G-01\", \"site_id\": \"NJ-JY-010\", \"ne_id\": \"UPF-NJ-MEC-03\", \"service\": \"5G enterprise private network\", \"incident_time\": \"2026-06-17 21:00:00\", \"description\": \"政企切片 SLA 抖动，N6/GTP-U 时延升高，需要根因定位和受控闭环处置。\"}",
  "city": "南京",
  "district": "建邺区",
  "cell_id": "NJ-JY-010-5G-01",
  "site_id": "NJ-JY-010",
  "ne_id": "UPF-NJ-MEC-03",
  "service": "5G enterprise private network",
  "incident_time": "2026-06-17 21:00:00",
  "start_time": "2026-06-17 20:30:00",
  "end_time": "2026-06-17 21:30:00",
  "input_metadata": {
    "schema": "noc_event_input_v1",
    "input_mode": "json",
    "matched_scenario_id": "CASE-ENTERPRISE-SLA-010",
    "match_reason": "cell_id",
    "extracted_fields": [
      "cell_id",
      "city",
      "district",
      "end_time",
      "incident_id",
      "incident_time",
      "ne_id",
      "service",
      "site_id",
      "start_time"
    ],
    "field_sources": {
      "cell_id": "json_payload",
      "city": "json_payload",
      "district": "json_payload",
      "end_time": "derived",
      "incident_id": "json_payload",
      "incident_time": "json_payload",
      "ne_id": "json_payload",
      "service": "json_payload",
      "site_id": "json_payload",
      "start_time": "derived"
    },
    "warnings": []
  }
}
```