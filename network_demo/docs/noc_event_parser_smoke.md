# NOC Event Parser 冒烟检查

- 状态： `ok`

## 检查项

- json_incident_id_extracted：`True`
- json_time_window_derived：`True`
- json_matches_enterprise_sla_case：`True`
- kv_cell_and_ne_extracted: `True`
- kv_incident_id_normalized_for_input：`True`
- free_text_keyword_match：`True`
- free_text_site_id_derived：`True`
- json_pilot_readiness_passes：`True`
- kv_pilot_readiness_passes：`True`
- free_text_without_incident_id_not_pilot_ready：`True`
- fallback_text_not_pilot_ready：`True`

## Cases

### json_payload

- scenario_id：`CASE-ENTERPRISE-SLA-010`
- 覆盖：`{"incident_id": "INC-NOC-20260623-001", "city": "南京", "district": "建邺区", "cell_id": "NJ-JY-010-5G-01", "site_id": "NJ-JY-010", "ne_id": "UPF-NJ-MEC-03", "service": "5G enterprise private network", "incident_time": "2026-06-17 21:00:00", "start_time": "2026-06-17 20:30:00", "end_time": "2026-06-17 21:30:00"}`
- 元数据：`{"schema": "noc_event_input_v1", "input_mode": "json", "matched_scenario_id": "CASE-ENTERPRISE-SLA-010", "match_reason": "cell_id", "extracted_fields": ["cell_id", "city", "district", "end_time", "incident_id", "incident_time", "ne_id", "service", "site_id", "start_time"], "field_sources": {"cell_id": "json_payload", "city": "json_payload", "district": "json_payload", "end_time": "derived", "incident_id": "json_payload", "incident_time": "json_payload", "ne_id": "json_payload", "service": "json_payload", "site_id": "json_payload", "start_time": "derived"}, "warnings": []}`
- pilot_readiness：`{"schema": "noc_event_input_pilot_readiness_v1", "ready": true, "errors": [], "warnings": [], "match_reason": "cell_id", "matched_scenario_id": "CASE-ENTERPRISE-SLA-010", "required_fields": {"incident_id": true, "incident_time": true, "time_window": true, "affected_network_object": true, "non_fallback_scenario_match": true}}`

### key_value_text

- scenario_id：`CASE-5G-SPEED-DROP-001`
- 覆盖：`{"incident_id": "NOC-20260623-002", "incident_time": "2026-06-17 10:00:00", "city": "南京", "district": "鼓楼区", "cell_id": "NJ-GL-001-5G-01", "ne_id": "PTN-NJ-GL-AGG-01", "service": "5G eMBB", "start_time": "2026-06-17 09:30:00", "end_time": "2026-06-17 10:30:00", "site_id": "NJ-GL-001"}`
- 元数据：`{"schema": "noc_event_input_v1", "input_mode": "text", "matched_scenario_id": "CASE-5G-SPEED-DROP-001", "match_reason": "cell_id", "extracted_fields": ["cell_id", "city", "district", "end_time", "incident_id", "incident_time", "ne_id", "service", "site_id", "start_time"], "field_sources": {"cell_id": "key_value_text", "city": "key_value_text", "district": "key_value_text", "end_time": "derived", "incident_id": "key_value_text", "incident_time": "key_value_text", "ne_id": "key_value_text", "service": "key_value_text", "site_id": "derived", "start_time": "derived"}, "warnings": ["site_id_derived_from_cell_id"]}`
- pilot_readiness：`{"schema": "noc_event_input_pilot_readiness_v1", "ready": true, "errors": [], "warnings": ["site_id_derived_from_cell_id"], "match_reason": "cell_id", "matched_scenario_id": "CASE-5G-SPEED-DROP-001", "required_fields": {"incident_id": true, "incident_time": true, "time_window": true, "affected_network_object": true, "non_fallback_scenario_match": true}}`

### free_text

- scenario_id：`CASE-ALARM-SUPPRESSED-008`
- 覆盖：`{"cell_id": "NJ-PK-008-5G-01", "incident_time": "2026-06-17 19:30:00", "service": "5G eMBB", "city": "南京", "district": "浦口区", "start_time": "2026-06-17 19:00:00", "end_time": "2026-06-17 20:00:00", "site_id": "NJ-PK-008"}`
- 元数据：`{"schema": "noc_event_input_v1", "input_mode": "text", "matched_scenario_id": "CASE-ALARM-SUPPRESSED-008", "match_reason": "cell_id", "extracted_fields": ["cell_id", "city", "district", "end_time", "incident_time", "service", "site_id", "start_time"], "field_sources": {"cell_id": "free_text", "city": "free_text", "district": "free_text", "end_time": "derived", "incident_time": "free_text", "service": "free_text", "site_id": "derived", "start_time": "derived"}, "warnings": ["site_id_derived_from_cell_id"]}`
- pilot_readiness：`{"schema": "noc_event_input_pilot_readiness_v1", "ready": false, "errors": ["incident_id_missing"], "warnings": ["site_id_derived_from_cell_id"], "match_reason": "cell_id", "matched_scenario_id": "CASE-ALARM-SUPPRESSED-008", "required_fields": {"incident_id": false, "incident_time": true, "time_window": true, "affected_network_object": true, "non_fallback_scenario_match": true}}`

### fallback_text

- scenario_id：`CASE-5G-SPEED-DROP-001`
- 覆盖：`{}`
- 元数据：`{"schema": "noc_event_input_v1", "input_mode": "text", "matched_scenario_id": "CASE-5G-SPEED-DROP-001", "match_reason": "fallback_first_scenario", "extracted_fields": [], "field_sources": {}, "warnings": []}`
- pilot_readiness：`{"schema": "noc_event_input_pilot_readiness_v1", "ready": false, "errors": ["incident_id_missing", "incident_time_missing_or_unparsed", "time_window_missing", "affected_network_object_missing", "unsafe_scenario_match:fallback_first_scenario"], "warnings": [], "match_reason": "fallback_first_scenario", "matched_scenario_id": "CASE-5G-SPEED-DROP-001", "required_fields": {"incident_id": false, "incident_time": false, "time_window": false, "affected_network_object": false, "non_fallback_scenario_match": false}}`
