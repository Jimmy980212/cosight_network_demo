from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

_CELL_ID_RE = re.compile(r"\b[A-Z]{2,}-[A-Z0-9]{2,}-\d{3,}-[45]G-\d{2,}\b", re.IGNORECASE)
_NE_ID_RE = re.compile(r"\b(?:gNB|eNB|PTN|UPF|DU|CU|AMF|SMF)-[A-Z0-9-]+\b", re.IGNORECASE)
_TIME_RE = re.compile(
    r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})[T\s]+(\d{1,2}):(\d{2})(?::(\d{2}))?\b"
)

_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "incident_id": (
        "incidentid",
        "incident",
        "ticketid",
        "workorderid",
        "caseid",
        "故障单号",
        "事件编号",
        "工单号",
    ),
    "scenario_id": ("scenarioid", "scenario", "场景id", "场景编号"),
    "city": ("city", "城市", "地市"),
    "district": ("district", "area", "county", "区县", "区域"),
    "cell_id": (
        "cellid",
        "cell",
        "affectedobject",
        "affectedcell",
        "relatedcellid",
        "小区",
        "小区id",
        "故障小区",
        "影响对象",
    ),
    "site_id": ("siteid", "site", "基站", "站点", "站点id"),
    "ne_id": ("neid", "ne", "networkelement", "relatedneid", "网元", "网元id", "设备", "设备id"),
    "service": ("service", "service_type", "servicetype", "业务", "业务类型", "网络制式"),
    "incident_time": ("incidenttime", "alarmtime", "eventtime", "faulttime", "故障时间", "告警时间", "事件时间"),
    "start_time": ("starttime", "windowstart", "begintime", "开始时间", "起始时间", "窗口开始"),
    "end_time": ("endtime", "windowend", "finishtime", "结束时间", "窗口结束"),
}

_CONTEXT_FIELDS = {
    "incident_id",
    "scenario_id",
    "city",
    "district",
    "cell_id",
    "site_id",
    "ne_id",
    "service",
    "incident_time",
    "start_time",
    "end_time",
}


@dataclass
class ParsedNOCEvent:
    scenario: dict[str, Any]
    context_overrides: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


def validate_noc_event_for_pilot(parsed_event: ParsedNOCEvent) -> dict[str, Any]:
    """Return a blocking readiness report for operator-facing incident intake."""

    overrides = parsed_event.context_overrides
    metadata = parsed_event.metadata
    match_reason = str(metadata.get("match_reason") or "")
    errors: list[str] = []
    warnings = [str(item) for item in metadata.get("warnings", []) if item]

    if not overrides.get("incident_id"):
        errors.append("incident_id_missing")
    if not overrides.get("incident_time"):
        errors.append("incident_time_missing_or_unparsed")
    if not overrides.get("start_time") or not overrides.get("end_time"):
        errors.append("time_window_missing")
    if not any(overrides.get(field) for field in ("cell_id", "ne_id", "site_id")):
        errors.append("affected_network_object_missing")
    if not parsed_event.scenario.get("scenario_id"):
        errors.append("scenario_missing")
    if match_reason.startswith("fallback") or match_reason == "missing_catalog":
        errors.append(f"unsafe_scenario_match:{match_reason}")
    if any(str(item).endswith("_not_normalized") for item in warnings):
        errors.append("time_field_not_normalized")

    return {
        "schema": "noc_event_input_pilot_readiness_v1",
        "ready": not errors,
        "errors": errors,
        "warnings": warnings,
        "match_reason": match_reason,
        "matched_scenario_id": metadata.get("matched_scenario_id"),
        "required_fields": {
            "incident_id": bool(overrides.get("incident_id")),
            "incident_time": bool(overrides.get("incident_time")),
            "time_window": bool(overrides.get("start_time") and overrides.get("end_time")),
            "affected_network_object": any(overrides.get(field) for field in ("cell_id", "ne_id", "site_id")),
            "non_fallback_scenario_match": not (match_reason.startswith("fallback") or match_reason == "missing_catalog"),
        },
    }


def parse_noc_event_input(
    question: str | None,
    scenarios: list[dict[str, Any]],
    fallback_scenario: dict[str, Any] | None = None,
) -> ParsedNOCEvent:
    """Normalize NOC JSON, key-value text, or free text into IncidentContext fields."""

    text = question or ""
    field_sources: dict[str, str] = {}
    extracted: dict[str, Any] = {}
    warnings: list[str] = []

    payload = _extract_json_payload(text)
    if payload is not None:
        _merge_fields(extracted, field_sources, _fields_from_payload(payload), "json_payload")

    _merge_fields(extracted, field_sources, _fields_from_key_value_text(text), "key_value_text")
    _merge_fields(extracted, field_sources, _fields_from_free_text(text, scenarios), "free_text")

    scenario, match_reason = _match_scenario(extracted, text, scenarios, fallback_scenario)
    overrides = _context_overrides(extracted)
    _normalize_time_fields(overrides, warnings)
    _derive_missing_ids(overrides, scenario, match_reason, warnings)

    metadata = {
        "schema": "noc_event_input_v1",
        "input_mode": "json" if payload is not None else "text",
        "matched_scenario_id": scenario.get("scenario_id"),
        "match_reason": match_reason,
        "extracted_fields": sorted(overrides),
        "field_sources": {field: field_sources.get(field, "derived") for field in sorted(overrides)},
        "warnings": warnings,
    }
    return ParsedNOCEvent(scenario=scenario, context_overrides=overrides, metadata=metadata)


def _merge_fields(
    target: dict[str, Any],
    field_sources: dict[str, str],
    fields: dict[str, Any],
    source: str,
) -> None:
    for key, value in fields.items():
        if key not in _CONTEXT_FIELDS or _is_blank(value) or key in target:
            continue
        target[key] = value
        field_sources[key] = source


def _extract_json_payload(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    candidates = [stripped]
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.IGNORECASE | re.DOTALL)
    candidates.extend(fenced)
    decoder = json.JSONDecoder()
    for candidate in candidates:
        if not candidate:
            continue
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            return payload

    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            payload, _end = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return None


def _fields_from_payload(payload: dict[str, Any]) -> dict[str, Any]:
    flattened = _flatten_payload(payload)
    fields: dict[str, Any] = {}
    for key, value in flattened:
        canonical = _canonical_field(key)
        if not canonical or canonical in fields or _is_blank(value):
            continue
        fields[canonical] = _scalar_value(value)
    return fields


def _flatten_payload(payload: Any, prefix: str = "") -> list[tuple[str, Any]]:
    flattened: list[tuple[str, Any]] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            key_text = str(key)
            path = f"{prefix}.{key_text}" if prefix else key_text
            if isinstance(value, dict):
                flattened.extend(_flatten_payload(value, path))
            else:
                flattened.append((key_text, value))
                flattened.append((path, value))
    return flattened


def _fields_from_key_value_text(text: str) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    alias_to_field = {
        alias: field
        for field, aliases in _FIELD_ALIASES.items()
        for alias in (field, *aliases)
    }
    aliases = sorted(alias_to_field, key=len, reverse=True)
    for alias in aliases:
        pattern = re.compile(rf"(?<!\w){re.escape(alias)}\s*[:：=]\s*([^,，;；\n\r]+)", re.IGNORECASE)
        for match in pattern.finditer(text):
            field_name = alias_to_field[alias]
            if field_name not in fields:
                fields[field_name] = _clean_value(match.group(1))
    return fields


def _fields_from_free_text(text: str, scenarios: list[dict[str, Any]]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    cell_match = _CELL_ID_RE.search(text)
    if cell_match:
        fields["cell_id"] = cell_match.group(0).upper()
    ne_match = _NE_ID_RE.search(text)
    if ne_match:
        fields["ne_id"] = _normalize_ne_id(ne_match.group(0))
    times = [_normalize_time_match(match) for match in _TIME_RE.finditer(text)]
    times = [item for item in times if item]
    if times:
        fields["incident_time"] = times[0]
    if len(times) >= 2:
        fields["start_time"] = times[0]
        fields["end_time"] = times[1]

    lowered = text.lower()
    if "volte" in lowered:
        fields["service"] = "VoLTE"
    elif "lte" in lowered and "5g" not in lowered:
        fields["service"] = "LTE"
    elif "切片" in text or "enterprise" in lowered or "专线" in text:
        fields["service"] = "5G enterprise slice"
    elif "5g" in lowered or "nr" in lowered:
        fields["service"] = "5G eMBB"

    for scenario in scenarios:
        city = str(scenario.get("city") or "")
        district = str(scenario.get("district") or "")
        if city and city in text:
            fields.setdefault("city", city)
        if district and district in text:
            fields.setdefault("district", district)
    return fields


def _canonical_field(key: str) -> str | None:
    normalized = _normalize_key(key)
    for field, aliases in _FIELD_ALIASES.items():
        if normalized == _normalize_key(field) or normalized in {_normalize_key(alias) for alias in aliases}:
            return field
    return None


def _match_scenario(
    fields: dict[str, Any],
    text: str,
    scenarios: list[dict[str, Any]],
    fallback_scenario: dict[str, Any] | None,
) -> tuple[dict[str, Any], str]:
    scenario_id = str(fields.get("scenario_id") or "").strip()
    if scenario_id:
        for scenario in scenarios:
            if str(scenario.get("scenario_id")) == scenario_id:
                return scenario, "explicit_scenario_id"

    cell_id = str(fields.get("cell_id") or "").strip().upper()
    if cell_id:
        for scenario in scenarios:
            if str(scenario.get("affected_object") or "").upper() == cell_id:
                return scenario, "cell_id"

    ne_id = str(fields.get("ne_id") or "").strip().upper()
    if ne_id:
        for scenario in scenarios:
            if str(scenario.get("ne_id") or "").upper() == ne_id:
                return scenario, "ne_id"

    lowered = text.lower()
    keyword_targets = (
        (("upf", "n6", "核心网", "时延"), "CASE-UPF-LATENCY-007"),
        (("告警抑制", "漏告警", "退服"), "CASE-ALARM-SUPPRESSED-008"),
        (("切换", "handover", "移动性", "掉线"), "CASE-MOBILITY-PARAM-003"),
        (("干扰", "sinr", "cqi", "无线质量"), "CASE-RADIO-INTERFERENCE-002"),
    )
    for keywords, target_id in keyword_targets:
        if any(keyword in lowered or keyword in text for keyword in keywords):
            for scenario in scenarios:
                if scenario.get("scenario_id") == target_id:
                    return scenario, "symptom_keyword"

    if fallback_scenario:
        return fallback_scenario, "fallback_actor_selection"
    if scenarios:
        return scenarios[0], "fallback_first_scenario"
    return {}, "missing_catalog"


def _context_overrides(fields: dict[str, Any]) -> dict[str, Any]:
    return {
        key: str(value).strip()
        for key, value in fields.items()
        if key in _CONTEXT_FIELDS and not _is_blank(value)
    }


def _normalize_time_fields(overrides: dict[str, Any], warnings: list[str]) -> None:
    for field_name in ("incident_time", "start_time", "end_time"):
        value = overrides.get(field_name)
        if value:
            normalized = _normalize_time_value(value)
            if normalized:
                overrides[field_name] = normalized
            else:
                warnings.append(f"{field_name}_not_normalized")

    incident_time = _parse_time(overrides.get("incident_time"))
    if incident_time and "start_time" not in overrides:
        overrides["start_time"] = (incident_time - timedelta(minutes=30)).strftime(TIME_FORMAT)
    if incident_time and "end_time" not in overrides:
        overrides["end_time"] = (incident_time + timedelta(minutes=30)).strftime(TIME_FORMAT)


def _derive_missing_ids(
    overrides: dict[str, Any],
    scenario: dict[str, Any],
    match_reason: str,
    warnings: list[str],
) -> None:
    cell_id = str(overrides.get("cell_id") or "").strip().upper()
    if cell_id:
        overrides["cell_id"] = cell_id
    ne_id = str(overrides.get("ne_id") or "").strip()
    if ne_id:
        overrides["ne_id"] = _normalize_ne_id(ne_id)

    if cell_id and "site_id" not in overrides:
        derived_site = re.sub(r"-[45]G-\d{2,}$", "", cell_id, flags=re.IGNORECASE)
        if derived_site and derived_site != cell_id:
            overrides["site_id"] = derived_site
            warnings.append("site_id_derived_from_cell_id")

    scenario_cell = str(scenario.get("affected_object") or "").strip().upper()
    if cell_id and "ne_id" not in overrides and (match_reason.startswith("fallback") or cell_id != scenario_cell):
        site_id = overrides.get("site_id")
        if site_id:
            overrides["ne_id"] = f"gNB-{site_id}"
            warnings.append("ne_id_derived_from_cell_id")


def _normalize_time_value(value: Any) -> str | None:
    if isinstance(value, (int, float)):
        return None
    text = _clean_value(str(value))
    match = _TIME_RE.search(text)
    if match:
        return _normalize_time_match(match)
    for fmt in ("%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M"):
        try:
            return datetime.strptime(text, fmt).strftime(TIME_FORMAT)
        except ValueError:
            pass
    return None


def _normalize_time_match(match: re.Match[str]) -> str | None:
    try:
        second = int(match.group(6) or 0)
        return datetime(
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(3)),
            int(match.group(4)),
            int(match.group(5)),
            second,
        ).strftime(TIME_FORMAT)
    except ValueError:
        return None


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(str(value), TIME_FORMAT)
    except ValueError:
        return None


def _normalize_key(key: str) -> str:
    return re.sub(r"[\s_.:\-/]+", "", str(key).strip().lower())


def _clean_value(value: Any) -> str:
    return str(value).strip().strip("\"'` ")


def _scalar_value(value: Any) -> Any:
    if isinstance(value, list) and value:
        return value[0]
    return value


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""


def _normalize_ne_id(value: str) -> str:
    text = value.strip()
    for prefix in ("gNB", "eNB", "PTN", "UPF", "DU", "CU", "AMF", "SMF"):
        if text.upper().startswith(prefix.upper() + "-"):
            return prefix + text[len(prefix) :]
    return text
