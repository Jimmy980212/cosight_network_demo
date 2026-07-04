from __future__ import annotations

import json
import os
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from network_demo.adapters.integration_profile import profile_file_path, profile_value


DEFAULT_MAPPING_PATH = Path(__file__).with_name("vendor_field_mappings.json")
DEFAULT_PROFILE = "mock_vendor_envelope"
_MISSING = object()
_SOURCE_KEYS = {"path", "paths", "source", "sources"}


def load_field_mapping_profile(
    profile_name: str | None = None,
    mapping_path: Path | None = None,
) -> tuple[str, Path, dict[str, Any], list[str]]:
    """Load and resolve a field-mapping profile, including optional profile inheritance."""
    resolved_path = mapping_path or _configured_mapping_path()
    resolved_profile = (profile_name or _configured_profile_name()).strip() or DEFAULT_PROFILE
    if not resolved_path.is_file():
        return resolved_profile, resolved_path, {}, ["mapping_path_missing"]

    try:
        config = json.loads(resolved_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return resolved_profile, resolved_path, {}, [f"mapping_path_unreadable: {exc}"]

    profiles = config.get("profiles", {}) if isinstance(config, dict) else {}
    if not isinstance(profiles, dict):
        return resolved_profile, resolved_path, {}, ["mapping_profiles_missing"]

    try:
        profile = _resolve_profile(profiles, resolved_profile)
    except ValueError as exc:
        return resolved_profile, resolved_path, {}, [str(exc)]
    return resolved_profile, resolved_path, profile, []


def mapping_source_paths(source_spec: Any) -> list[str]:
    """Return every candidate source path from a field mapping spec."""
    return [
        str(candidate.get("path"))
        for candidate in _source_candidates(source_spec)
        if candidate.get("path") not in (None, "")
    ]


def normalize_real_api_payload(dataset: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize a vendor-style real_api payload back to the demo dataset contract."""
    profile_name, profile = _load_profile()
    dataset_config = profile.get("datasets", {}).get(dataset)
    if not isinstance(dataset_config, dict):
        return payload

    canonical_keys = set(dataset_config.get("objects", {})) | set(dataset_config.get("collections", {}))
    if canonical_keys.intersection(payload):
        return payload

    normalized: dict[str, Any] = {}
    for target, spec in dataset_config.get("objects", {}).items():
        value, candidate = _get_first_present(payload, spec.get("path", target))
        if value is _MISSING:
            if "default" in spec:
                normalized[target] = deepcopy(spec["default"])
            continue
        normalized[target] = _normalize_object(_apply_transforms(value, candidate), spec)

    for target, spec in dataset_config.get("collections", {}).items():
        value, candidate = _get_first_present(payload, spec.get("path", target))
        if value is _MISSING:
            continue
        normalized[target] = _normalize_collection(_apply_transforms(value, candidate), spec)

    if normalized:
        for passthrough_key in ("_page_conflicts",):
            if passthrough_key in payload:
                normalized[passthrough_key] = deepcopy(payload[passthrough_key])
        normalized.setdefault(
            "_normalization_metadata",
            {
                "profile": profile_name,
                "source_payload": "vendor_envelope",
            },
        )
        return normalized
    return payload


def build_mock_vendor_payload(dataset: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Build a vendor-style envelope from canonical data for local adapter smoke tests."""
    profile_name, profile = _load_profile()
    dataset_config = profile.get("datasets", {}).get(dataset)
    if not isinstance(dataset_config, dict):
        return payload

    vendor_payload: dict[str, Any] = {
        "vendor_meta": {
            "profile": profile_name,
            "dataset": dataset,
        },
        "result": {
            "tables": {},
            "objects": {},
        },
    }
    for target, spec in dataset_config.get("objects", {}).items():
        if target in payload:
            _set_path(vendor_payload, _first_source_path(spec.get("path", target)), payload[target])

    for target, spec in dataset_config.get("collections", {}).items():
        if target not in payload:
            continue
        value = payload[target]
        if isinstance(value, list):
            vendor_value = [_to_vendor_record(item, spec) for item in value]
        else:
            vendor_value = deepcopy(value)
        _set_path(vendor_payload, _first_source_path(spec.get("path", target)), vendor_value)

    return vendor_payload


def _load_profile() -> tuple[str, dict[str, Any]]:
    profile_name, _, profile, errors = load_field_mapping_profile()
    return profile_name, {} if errors else profile


def _configured_mapping_path() -> Path:
    configured_mapping = os.getenv("NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH", "").strip()
    if configured_mapping:
        return Path(configured_mapping)
    return profile_file_path("data_sources", "field_mapping_path") or DEFAULT_MAPPING_PATH


def _configured_profile_name() -> str:
    configured_profile = os.getenv("NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE", "").strip()
    return configured_profile or str(profile_value("data_sources", "field_mapping_profile", DEFAULT_PROFILE)).strip() or DEFAULT_PROFILE


def _resolve_profile(profiles: dict[str, Any], profile_name: str, seen: set[str] | None = None) -> dict[str, Any]:
    seen = seen or set()
    if profile_name in seen:
        raise ValueError(f"mapping_profile_cycle: {profile_name}")
    raw_profile = profiles.get(profile_name)
    if not isinstance(raw_profile, dict) or not raw_profile:
        raise ValueError("mapping_profile_missing")
    parent_name = str(raw_profile.get("extends") or "").strip()
    if not parent_name:
        return deepcopy({key: value for key, value in raw_profile.items() if key != "extends"})
    parent = _resolve_profile(profiles, parent_name, seen | {profile_name})
    child = {key: value for key, value in raw_profile.items() if key != "extends"}
    return _deep_merge(parent, child)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def _normalize_collection(value: Any, spec: dict[str, Any]) -> Any:
    if not isinstance(value, list):
        return deepcopy(value)
    return [_normalize_record(item, spec) if isinstance(item, dict) else deepcopy(item) for item in value]


def _normalize_object(value: Any, spec: dict[str, Any]) -> Any:
    if isinstance(value, dict) and spec.get("field_map"):
        return _normalize_record(value, spec)
    return deepcopy(value)


def _normalize_record(record: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    field_map = spec.get("field_map", {})
    normalized: dict[str, Any] = {}
    mapped_source_roots = set()

    for target, source in field_map.items():
        value, candidate = _get_first_present(record, source)
        if value is _MISSING:
            if isinstance(source, dict) and "default" in source:
                normalized[str(target)] = deepcopy(source["default"])
                mapped_source_roots.update(_source_roots(source))
            continue
        normalized[str(target)] = _apply_transforms(value, candidate)
        mapped_source_roots.update(_source_roots(source))

    if spec.get("copy_unmapped", True):
        for key, value in record.items():
            if key not in mapped_source_roots and key not in normalized:
                normalized[key] = deepcopy(value)
    return normalized


def _to_vendor_record(item: Any, spec: dict[str, Any]) -> Any:
    if not isinstance(item, dict):
        return deepcopy(item)

    field_map = spec.get("field_map", {})
    vendor_record: dict[str, Any] = {}
    mapped_targets = set()
    for target, source in field_map.items():
        if target not in item:
            continue
        _set_path(vendor_record, _first_source_path(source), item[target])
        mapped_targets.add(str(target))

    if spec.get("copy_unmapped", True):
        for key, value in item.items():
            if key not in mapped_targets:
                vendor_record[key] = deepcopy(value)
    return vendor_record


def _get_path(value: Any, path: str) -> Any:
    if path in {"", "$"}:
        return value
    current = value
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _set_path(root: dict[str, Any], path: str, value: Any) -> None:
    current = root
    parts = path.split(".")
    for part in parts[:-1]:
        child = current.setdefault(part, {})
        if not isinstance(child, dict):
            raise ValueError(f"Cannot set nested path {path!r}; {part!r} is not an object.")
        current = child
    current[parts[-1]] = deepcopy(value)


def _source_candidates(source_spec: Any, inherited: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    inherited = inherited or {}
    if isinstance(source_spec, str):
        return [{**deepcopy(inherited), "path": source_spec}]
    if isinstance(source_spec, list):
        candidates: list[dict[str, Any]] = []
        for item in source_spec:
            candidates.extend(_source_candidates(item, inherited))
        return candidates
    if isinstance(source_spec, dict):
        shared = {
            **deepcopy(inherited),
            **{key: value for key, value in source_spec.items() if key not in _SOURCE_KEYS},
        }
        if "sources" in source_spec:
            return _source_candidates(source_spec["sources"], shared)
        if "paths" in source_spec:
            return _source_candidates(source_spec["paths"], shared)
        if "source" in source_spec:
            return _source_candidates(source_spec["source"], shared)
        if "path" in source_spec:
            path_value = source_spec["path"]
            if isinstance(path_value, list):
                return _source_candidates(path_value, shared)
            return [{**shared, "path": str(path_value)}]
    if source_spec is None:
        return []
    return [{**deepcopy(inherited), "path": str(source_spec)}]


def _source_roots(source_spec: Any) -> set[str]:
    return {path.split(".", 1)[0] for path in mapping_source_paths(source_spec)}


def _first_source_path(source_spec: Any) -> str:
    paths = mapping_source_paths(source_spec)
    return paths[0] if paths else str(source_spec)


def _get_first_present(value: Any, source_spec: Any) -> tuple[Any, dict[str, Any]]:
    for candidate in _source_candidates(source_spec):
        path = str(candidate.get("path", ""))
        item = _get_path(value, path)
        if item is not _MISSING:
            return item, candidate
    return _MISSING, {}


def _apply_transforms(value: Any, candidate: dict[str, Any]) -> Any:
    current = deepcopy(value)
    current = _apply_enum(current, candidate)
    transforms = candidate.get("transforms", candidate.get("transform"))
    if transforms is None:
        return current
    if isinstance(transforms, str):
        transform_names = [transforms]
    elif isinstance(transforms, list):
        transform_names = [str(item) for item in transforms]
    else:
        transform_names = [str(transforms)]
    for transform in transform_names:
        current = _apply_transform(current, transform)
    return current


def _apply_enum(value: Any, candidate: dict[str, Any]) -> Any:
    value_map = candidate.get("enum") or candidate.get("value_map")
    if not isinstance(value_map, dict):
        return value
    if value in value_map:
        return deepcopy(value_map[value])
    text = str(value)
    for key, mapped in value_map.items():
        if str(key).lower() == text.lower():
            return deepcopy(mapped)
    return value


def _apply_transform(value: Any, transform: str) -> Any:
    name = transform.strip().lower()
    if name in {"", "identity", "none"}:
        return value
    if name == "strip":
        return value.strip() if isinstance(value, str) else value
    if name == "string":
        return "" if value is None else str(value)
    if name == "lower":
        return value.lower() if isinstance(value, str) else value
    if name == "upper":
        return value.upper() if isinstance(value, str) else value
    if name in {"number", "float"}:
        try:
            return float(value)
        except (TypeError, ValueError):
            return value
    if name in {"integer", "int"}:
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return value
    if name in {"boolean", "bool"}:
        if isinstance(value, bool):
            return value
        text = str(value).strip().lower()
        if text in {"1", "true", "yes", "y", "on"}:
            return True
        if text in {"0", "false", "no", "n", "off"}:
            return False
        return value
    if name in {"timestamp", "timestamp_local"}:
        return _normalize_timestamp(value)
    if name in {"percent_fraction_to_pct", "fraction_to_pct"}:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return value
        return number * 100 if abs(number) <= 1 else number
    if name == "mbps_from_kbps":
        try:
            return float(value) / 1000
        except (TypeError, ValueError):
            return value
    if name == "ms_from_us":
        try:
            return float(value) / 1000
        except (TypeError, ValueError):
            return value
    return value


def _normalize_timestamp(value: Any) -> Any:
    if value in (None, ""):
        return value
    text = str(value).strip()
    if not text:
        return value
    parse_text = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(parse_text)
    except ValueError:
        return text.replace("T", " ").replace("Z", "")
    return parsed.replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
