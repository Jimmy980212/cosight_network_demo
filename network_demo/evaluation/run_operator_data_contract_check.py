from __future__ import annotations

import argparse
import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any


try:
    from network_demo.markdown_localization import localize_markdown
except ModuleNotFoundError:
    import sys as _localize_sys
    from pathlib import Path as _LocalizePath

    for _localize_parent in _LocalizePath(__file__).resolve().parents:
        if (_localize_parent / "network_demo" / "markdown_localization.py").is_file():
            _localize_sys.path.insert(0, str(_localize_parent))
            break
    from network_demo.markdown_localization import localize_markdown
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.adapters.field_mapping import DEFAULT_MAPPING_PATH
from network_demo.adapters.field_mapping import DEFAULT_PROFILE as DEFAULT_MAPPING_PROFILE
from network_demo.adapters.field_mapping import load_field_mapping_profile
from network_demo.adapters.field_mapping import mapping_source_paths
from network_demo.adapters.field_mapping import normalize_real_api_payload
from network_demo.evaluation.operator_onboarding_validation import scan_sample_redaction


DATA_DIR = REPO_ROOT / "network_demo" / "data"
DEFAULT_CONTRACT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_check.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_check.md"
_MISSING = object()


@contextmanager
def _temporary_mapping_env(mapping_profile: str | None, mapping_path: Path | None):
    updates: dict[str, str] = {}
    if mapping_profile:
        updates["NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE"] = mapping_profile
    if mapping_path:
        updates["NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH"] = str(mapping_path)

    previous = {key: os.environ.get(key) for key in updates}
    os.environ.update(updates)
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sample_candidates(sample_dir: Path, filename: str) -> list[Path]:
    stem = Path(filename).stem
    return [
        sample_dir / filename,
        sample_dir / f"{stem}.json",
        sample_dir / f"{stem}_response.json",
        sample_dir / f"{stem}.sample.json",
    ]


def _find_sample_path(sample_dir: Path, filename: str) -> Path | None:
    return next((candidate for candidate in _sample_candidates(sample_dir, filename) if candidate.is_file()), None)


def _top_level_collections(payload: Any) -> dict[str, list[Any]]:
    if isinstance(payload, list):
        return {"records": payload}
    if not isinstance(payload, dict):
        return {}
    return {key: value for key, value in payload.items() if isinstance(value, list)}


def _path_exists(value: Any, path: str) -> bool:
    if path in {"", "$"}:
        return value is not None
    return _parts_exist(value, path.split("."))


def _parts_exist(value: Any, parts: list[str]) -> bool:
    if not parts:
        return True

    head, rest = parts[0], parts[1:]
    if head.endswith("[]"):
        key = head[:-2]
        if not isinstance(value, dict) or key not in value or not isinstance(value[key], list):
            return False
        items = value[key]
        if not items:
            return False
        return any(_parts_exist(item, rest) for item in items)

    if isinstance(value, dict):
        if head not in value:
            return False
        return True if not rest else _parts_exist(value[head], rest)

    if isinstance(value, list):
        return any(_parts_exist(item, parts) for item in value)

    return False


def _type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _mapping_get_path(value: Any, path: str) -> Any:
    if path in {"", "$"}:
        return value
    current = value
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _mapping_get_first_present(value: Any, source_spec: Any) -> tuple[Any, str | None]:
    for path in mapping_source_paths(source_spec):
        item = _mapping_get_path(value, path)
        if item is not _MISSING:
            return item, path
    return _MISSING, None


def _pagination_keys(value: Any, prefix: str = "") -> list[str]:
    if not isinstance(value, dict):
        return []
    markers = {"cursor", "next", "next_page", "page", "page_info", "pagination"}
    keys: list[str] = []
    for key, item in value.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if str(key).lower() in markers:
            keys.append(path)
        if isinstance(item, dict):
            keys.extend(_pagination_keys(item, path))
    return keys


def _shape_summary(payload: Any) -> dict[str, Any]:
    if isinstance(payload, list):
        return {
            "root_type": "array",
            "top_level_keys": [],
            "top_level_collections": {"$": len(payload)},
            "pagination_keys": [],
        }
    if not isinstance(payload, dict):
        return {
            "root_type": _type_name(payload),
            "top_level_keys": [],
            "top_level_collections": {},
            "pagination_keys": [],
        }
    return {
        "root_type": "object",
        "top_level_keys": sorted(str(key) for key in payload.keys()),
        "top_level_collections": {
            str(key): len(value) for key, value in payload.items() if isinstance(value, list)
        },
        "pagination_keys": _pagination_keys(payload),
    }


def _load_mapping_profile(mapping_profile: str, mapping_path: Path | None) -> tuple[str, Path, dict[str, Any], list[str]]:
    return load_field_mapping_profile(mapping_profile, mapping_path or DEFAULT_MAPPING_PATH)


def _required_target_roots(dataset_contract: dict[str, Any], collection_name: str) -> set[str]:
    for collection in dataset_contract.get("collections", []):
        if collection.get("name") != collection_name:
            continue
        return {
            str(field.get("path", "")).split(".", 1)[0]
            for field in collection.get("required_fields", [])
            if field.get("path")
        }
    return set()


def _record_roots(records: list[Any], limit: int = 20) -> set[str]:
    roots: set[str] = set()
    for record in records[:limit]:
        if isinstance(record, dict):
            roots.update(str(key) for key in record.keys())
    return roots


def _mapping_diagnostics(
    filename: str,
    dataset_contract: dict[str, Any],
    raw_payload: Any,
    mapping_profile: str | None,
    mapping_path: Path | None,
) -> dict[str, Any]:
    applied = bool(mapping_profile or mapping_path)
    dataset = Path(filename).stem
    raw_unwrapped = _unwrap_sample_payload(raw_payload)
    summary = _shape_summary(raw_unwrapped)
    result: dict[str, Any] = {
        "applied": applied,
        "profile": mapping_profile or DEFAULT_MAPPING_PROFILE,
        "mapping_path": str(mapping_path or DEFAULT_MAPPING_PATH) if applied else None,
        "dataset": dataset,
        "payload_shape": "unknown",
        "sample_shape": summary,
        "missing_vendor_paths": [],
        "matched_vendor_paths": [],
        "alias_resolution": [],
        "envelope_type_mismatches": [],
        "missing_required_target_mappings": [],
        "unmapped_vendor_fields": [],
        "pagination_keys": summary.get("pagination_keys", []),
        "errors": [],
        "warnings": [],
    }

    if not applied:
        result["payload_shape"] = "canonical_or_unmapped"
        return result
    if not isinstance(raw_unwrapped, dict):
        result["errors"].append("payload_root_not_object")
        return result

    canonical_keys = {
        str(collection.get("name"))
        for collection in dataset_contract.get("collections", [])
        if collection.get("name")
    }
    canonical_keys.update(str(item.get("path")) for item in dataset_contract.get("object_fields", []) if item.get("path"))
    if canonical_keys.intersection(raw_unwrapped.keys()):
        result["payload_shape"] = "canonical"
        return result

    profile_name = mapping_profile or DEFAULT_MAPPING_PROFILE
    _, resolved_path, profile, profile_errors = _load_mapping_profile(profile_name, mapping_path)
    result["mapping_path"] = str(resolved_path)
    if profile_errors:
        result["errors"].extend(profile_errors)
        return result

    dataset_config = profile.get("datasets", {}).get(dataset)
    if not isinstance(dataset_config, dict):
        result["errors"].append("mapping_dataset_missing")
        return result

    result["payload_shape"] = "vendor_envelope"
    for target, spec in dataset_config.get("objects", {}).items():
        path_spec = spec.get("path", target)
        value, matched_path = _mapping_get_first_present(raw_unwrapped, path_spec)
        if value is _MISSING:
            result["missing_vendor_paths"].append(
                {"kind": "object", "target": target, "paths": mapping_source_paths(path_spec)}
            )
        else:
            result["matched_vendor_paths"].append(
                {"kind": "object", "target": target, "path": matched_path}
            )

    for target, spec in dataset_config.get("collections", {}).items():
        path_spec = spec.get("path", target)
        value, matched_path = _mapping_get_first_present(raw_unwrapped, path_spec)
        if value is _MISSING:
            result["missing_vendor_paths"].append(
                {"kind": "collection", "target": target, "paths": mapping_source_paths(path_spec)}
            )
            continue
        result["matched_vendor_paths"].append(
            {"kind": "collection", "target": target, "path": matched_path}
        )
        if not isinstance(value, list):
            result["envelope_type_mismatches"].append(
                {"target": target, "path": matched_path, "actual_type": _type_name(value), "expected_type": "array"}
            )
            continue

        records = [item for item in value if isinstance(item, dict)]
        record_roots = _record_roots(records)
        field_map = spec.get("field_map", {}) if isinstance(spec, dict) else {}
        mapped_targets = {str(key) for key in field_map.keys()}
        mapped_source_roots: set[str] = set()
        for canonical_target, source_spec in field_map.items():
            source_paths = mapping_source_paths(source_spec)
            mapped_source_roots.update(path.split(".", 1)[0] for path in source_paths)
            source_present = next(
                (path for path in source_paths if any(_mapping_get_path(record, path) is not _MISSING for record in records[:20])),
                None,
            )
            if source_present:
                result["alias_resolution"].append(
                    {
                        "collection": target,
                        "target": canonical_target,
                        "matched_path": source_present,
                        "candidate_paths": source_paths,
                    }
                )
        required_targets = _required_target_roots(dataset_contract, str(target))
        missing_required = sorted(
            field for field in required_targets if field not in mapped_targets and field not in record_roots
        )
        if missing_required:
            result["missing_required_target_mappings"].append(
                {"collection": target, "missing_targets": missing_required}
            )

        unmapped_roots = sorted(record_roots - mapped_source_roots - mapped_targets)
        if unmapped_roots:
            result["unmapped_vendor_fields"].append(
                {
                    "collection": target,
                    "fields": unmapped_roots[:20],
                    "truncated": max(0, len(unmapped_roots) - 20),
                    "copy_unmapped": bool(spec.get("copy_unmapped", True)),
                }
            )

    if result["missing_vendor_paths"]:
        result["errors"].append("vendor_envelope_path_missing")
    if result["envelope_type_mismatches"]:
        result["errors"].append("vendor_envelope_type_mismatch")
    if result["missing_required_target_mappings"]:
        result["errors"].append("required_target_field_unmapped")
    if result["unmapped_vendor_fields"]:
        result["warnings"].append("unmapped_vendor_fields_present")
    if result["pagination_keys"] and result["missing_vendor_paths"]:
        result["warnings"].append("pagination_shape_mismatch_candidate")
    return result


def _field_missing_summary(records: list[dict[str, Any]], field_path: str) -> dict[str, Any] | None:
    missing_indexes = [
        index for index, record in enumerate(records) if not _path_exists(record, field_path)
    ]
    if not missing_indexes:
        return None
    return {
        "path": field_path,
        "missing_count": len(missing_indexes),
        "sample_record_indexes": missing_indexes[:10],
    }


def _validate_collection(
    collection_contract: dict[str, Any],
    collections: dict[str, list[Any]],
) -> dict[str, Any]:
    name = str(collection_contract.get("name", ""))
    expected_records = int(collection_contract.get("record_count") or 0)
    raw_records = collections.get(name)
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(raw_records, list):
        errors.append("collection_missing_or_not_list")
        return {
            "name": name,
            "status": "failed",
            "present": False,
            "record_count": 0,
            "expected_min_records": 1 if expected_records > 0 else 0,
            "non_object_record_count": 0,
            "required_field_count": len(collection_contract.get("required_fields", [])),
            "missing_required_fields": [],
            "errors": errors,
            "warnings": warnings,
        }

    object_records = [item for item in raw_records if isinstance(item, dict)]
    non_object_count = len(raw_records) - len(object_records)
    if expected_records > 0 and not object_records:
        errors.append("collection_has_no_object_records")
    if non_object_count:
        errors.append("collection_contains_non_object_records")

    missing_required_fields = []
    for field in collection_contract.get("required_fields", []):
        field_path = str(field.get("path", ""))
        missing = _field_missing_summary(object_records, field_path)
        if missing:
            missing["types"] = field.get("types", [])
            missing_required_fields.append(missing)

    if missing_required_fields:
        errors.append("required_fields_missing")

    return {
        "name": name,
        "status": "ok" if not errors else "failed",
        "present": True,
        "record_count": len(object_records),
        "expected_min_records": 1 if expected_records > 0 else 0,
        "non_object_record_count": non_object_count,
        "required_field_count": len(collection_contract.get("required_fields", [])),
        "missing_required_fields": missing_required_fields,
        "errors": errors,
        "warnings": warnings,
    }


def _dataset_categories(
    errors: list[str],
    collection_results: list[dict[str, Any]],
    mapping_diagnostics: dict[str, Any],
) -> tuple[list[str], list[str]]:
    failure_categories: list[str] = []
    warning_categories: list[str] = []
    if "sample_file_missing" in errors:
        failure_categories.append("missing_file")
    if any(str(error).startswith("sample_file_unreadable") for error in errors):
        failure_categories.append("sample_unreadable")
    if "mapping_diagnostics_failed" in errors:
        failure_categories.append("envelope_mismatch")

    for collection in collection_results:
        collection_errors = set(collection.get("errors", []))
        if "collection_missing_or_not_list" in collection_errors:
            failure_categories.append("collection_missing")
        if "required_fields_missing" in collection_errors:
            failure_categories.append("missing_required_field")
        if int(collection.get("non_object_record_count") or 0) > 0:
            failure_categories.append("non_object_record")

    mapping_errors = set(mapping_diagnostics.get("errors", []))
    if {"vendor_envelope_path_missing", "vendor_envelope_type_mismatch"} & mapping_errors:
        failure_categories.append("envelope_mismatch")
    if "required_target_field_unmapped" in mapping_errors:
        failure_categories.append("unmapped_required_field")
    if mapping_diagnostics.get("pagination_keys") and {"vendor_envelope_path_missing"} & mapping_errors:
        failure_categories.append("pagination_shape_mismatch")
    if mapping_diagnostics.get("unmapped_vendor_fields"):
        warning_categories.append("unmapped_vendor_field")

    return (
        list(dict.fromkeys(failure_categories)),
        list(dict.fromkeys(warning_categories)),
    )


def _unwrap_sample_payload(payload: Any) -> Any:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload


def _normalize_if_requested(
    filename: str,
    payload: Any,
    mapping_profile: str | None,
    mapping_path: Path | None,
) -> tuple[Any, dict[str, Any]]:
    if not mapping_profile and not mapping_path:
        return payload, {"applied": False}
    if not isinstance(payload, dict):
        return payload, {
            "applied": False,
            "profile": mapping_profile or DEFAULT_MAPPING_PROFILE,
            "error": "payload_root_not_object",
        }

    dataset = Path(filename).stem
    profile = mapping_profile or DEFAULT_MAPPING_PROFILE
    with _temporary_mapping_env(profile, mapping_path):
        normalized = normalize_real_api_payload(dataset, _unwrap_sample_payload(payload))
    metadata = normalized.get("_normalization_metadata", {}) if isinstance(normalized, dict) else {}
    return normalized, {
        "applied": True,
        "profile": profile,
        "mapping_path": str(mapping_path) if mapping_path else None,
        "metadata": metadata,
    }


def _validate_dataset(
    dataset_contract: dict[str, Any],
    sample_dir: Path,
    mapping_profile: str | None,
    mapping_path: Path | None,
) -> dict[str, Any]:
    filename = str(dataset_contract.get("file"))
    sample_path = _find_sample_path(sample_dir, filename)
    errors: list[str] = []
    warnings: list[str] = []

    if not sample_path:
        return {
            "file": filename,
            "status": "failed",
            "sample_path": str(sample_dir / filename),
            "sample_candidates": [str(path) for path in _sample_candidates(sample_dir, filename)],
            "collections": [],
            "mapping_diagnostics": {
                "applied": bool(mapping_profile or mapping_path),
                "profile": mapping_profile or DEFAULT_MAPPING_PROFILE,
                "errors": [],
                "warnings": [],
            },
            "failure_categories": ["missing_file"],
            "warning_categories": [],
            "errors": ["sample_file_missing"],
            "warnings": warnings,
        }

    try:
        payload = _load_json(sample_path)
    except Exception as exc:
        return {
            "file": filename,
            "status": "failed",
            "sample_path": str(sample_path),
            "sample_candidates": [str(path) for path in _sample_candidates(sample_dir, filename)],
            "collections": [],
            "mapping_diagnostics": {
                "applied": bool(mapping_profile or mapping_path),
                "profile": mapping_profile or DEFAULT_MAPPING_PROFILE,
                "errors": [],
                "warnings": [],
            },
            "failure_categories": ["sample_unreadable"],
            "warning_categories": [],
            "errors": [f"sample_file_unreadable: {exc}"],
            "warnings": warnings,
        }

    mapping_diagnostics = _mapping_diagnostics(
        filename,
        dataset_contract,
        payload,
        mapping_profile,
        mapping_path,
    )
    if mapping_diagnostics.get("errors"):
        errors.append("mapping_diagnostics_failed")
    warnings.extend(str(item) for item in mapping_diagnostics.get("warnings", []))

    payload, normalization = _normalize_if_requested(filename, payload, mapping_profile, mapping_path)
    collections = _top_level_collections(payload)
    collection_results = [
        _validate_collection(collection, collections)
        for collection in dataset_contract.get("collections", [])
    ]
    if any(item.get("status") != "ok" for item in collection_results):
        errors.append("dataset_contract_mismatch")
    failure_categories, warning_categories = _dataset_categories(errors, collection_results, mapping_diagnostics)

    return {
        "file": filename,
        "status": "ok" if not errors else "failed",
        "sample_path": str(sample_path),
        "sample_candidates": [str(path) for path in _sample_candidates(sample_dir, filename)],
        "normalization": normalization,
        "mapping_diagnostics": mapping_diagnostics,
        "collection_count": len(collection_results),
        "collections": collection_results,
        "failure_categories": failure_categories,
        "warning_categories": warning_categories,
        "errors": errors,
        "warnings": warnings,
    }


def _redaction_result(sample_dir: Path, scan: bool, require: bool) -> dict[str, Any]:
    if not scan and not require:
        return {
            "status": "skipped",
            "ready": True,
            "required": False,
            "finding_count": 0,
            "findings": [],
            "errors": [],
        }
    result = scan_sample_redaction(sample_dir, require_scan=require)
    result["required"] = bool(require)
    return result


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Data Contract Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- sample_dir: `{report.get('sample_dir')}`",
        f"- contract_status: `{report.get('contract_status')}`",
        f"- dataset_count: `{report.get('summary', {}).get('dataset_count')}`",
        f"- passed: `{report.get('summary', {}).get('passed')}`",
        f"- failed: `{report.get('summary', {}).get('failed')}`",
        f"- missing_files: `{report.get('missing_files')}`",
        f"- failure_categories: `{report.get('failure_category_counts')}`",
        f"- warning_categories: `{report.get('warning_category_counts')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        f"- redaction_status: `{report.get('redaction', {}).get('status')}`",
        "",
        "## Dataset Results",
        "",
    ]
    for dataset in report.get("datasets", []):
        lines.append(f"### {dataset.get('file')}")
        lines.append("")
        lines.append(f"- status: `{dataset.get('status')}`")
        lines.append(f"- failure_categories: `{dataset.get('failure_categories')}`")
        lines.append(f"- warning_categories: `{dataset.get('warning_categories')}`")
        lines.append(f"- errors: `{dataset.get('errors')}`")
        mapping = dataset.get("mapping_diagnostics", {})
        if mapping.get("applied"):
            lines.append(f"- payload_shape: `{mapping.get('payload_shape')}`")
            lines.append(f"- mapping_errors: `{mapping.get('errors')}`")
            lines.append(f"- mapping_warnings: `{mapping.get('warnings')}`")
            missing_paths = mapping.get("missing_vendor_paths", [])
            if missing_paths:
                lines.append(f"- missing_vendor_paths: `{missing_paths}`")
            missing_targets = mapping.get("missing_required_target_mappings", [])
            if missing_targets:
                lines.append(f"- missing_required_target_mappings: `{missing_targets}`")
        failed_collections = [
            item for item in dataset.get("collections", []) if item.get("status") != "ok"
        ]
        if failed_collections:
            lines.append("- failed_collections:")
            for collection in failed_collections:
                missing_paths = [
                    item.get("path") for item in collection.get("missing_required_fields", [])
                ]
                lines.append(
                    f"  - `{collection.get('name')}`: errors=`{collection.get('errors')}`, "
                    f"missing_paths=`{missing_paths}`"
                )
        lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def _count_categories(datasets: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for dataset in datasets:
        for category in dataset.get(key, []):
            counts[category] = counts.get(category, 0) + 1
    return counts


def _next_best_action(report: dict[str, Any]) -> str:
    categories = report.get("failure_category_counts", {})
    missing_files = report.get("missing_files", [])
    if missing_files:
        return "Add sanitized sample payload files for: " + ", ".join(missing_files[:8])
    if categories.get("sample_unreadable"):
        return "Fix unreadable JSON payloads before field mapping or redaction review."
    if categories.get("envelope_mismatch"):
        return "Align the operator/vendor response envelope with vendor_field_mappings.json collection paths."
    if categories.get("unmapped_required_field") or categories.get("missing_required_field"):
        return "Update vendor_field_mappings.json or source samples so every required canonical field is populated."
    if categories.get("redaction_leak"):
        return "Remove secrets, raw URLs, IPs, subscriber identifiers, and location-like values from sample payloads."
    if report.get("warning_category_counts", {}).get("unmapped_vendor_field"):
        return "Review unmapped vendor fields and either map them explicitly or confirm copy_unmapped is acceptable."
    return "Proceed to real_api profile check and controlled pilot acceptance."


def run_contract_check(
    sample_dir: Path = DATA_DIR,
    contract_json: Path = DEFAULT_CONTRACT_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    scan_redaction: bool = False,
    require_redaction: bool = False,
    mapping_profile: str | None = None,
    mapping_path: Path | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not sample_dir.is_dir():
        errors.append("sample_dir_missing")
        contract: dict[str, Any] = {}
    else:
        contract = {}

    if not contract_json.is_file():
        errors.append("contract_json_missing")
    else:
        try:
            contract_payload = _load_json(contract_json)
            contract = contract_payload if isinstance(contract_payload, dict) else {}
        except Exception as exc:
            errors.append(f"contract_json_unreadable: {exc}")
            contract = {}

    contract_status = contract.get("status")
    datasets = contract.get("datasets", []) if isinstance(contract.get("datasets"), list) else []
    required_files = list(contract.get("required_sample_files") or DATASET_FILES)
    dataset_contracts = {item.get("file"): item for item in datasets if isinstance(item, dict)}
    missing_files = [
        filename for filename in required_files if not _find_sample_path(sample_dir, filename)
    ] if sample_dir.is_dir() else required_files
    missing_contracts = [
        filename for filename in required_files if filename not in dataset_contracts
    ]

    if contract_status != "ok":
        errors.append("contract_status_not_ok")
    if missing_contracts:
        errors.append("contract_missing_required_dataset_entries")

    dataset_results = [
        _validate_dataset(dataset_contracts[filename], sample_dir, mapping_profile, mapping_path)
        for filename in required_files
        if filename in dataset_contracts
    ] if sample_dir.is_dir() else []

    redaction = _redaction_result(sample_dir, scan=scan_redaction, require=require_redaction)
    if require_redaction and redaction.get("ready") is not True:
        errors.append("redaction_scan_failed")
    elif scan_redaction and redaction.get("ready") is not True:
        warnings.append("redaction_scan_has_findings")

    failed_datasets = [item for item in dataset_results if item.get("status") != "ok"]
    failure_category_counts = _count_categories(dataset_results, "failure_categories")
    warning_category_counts = _count_categories(dataset_results, "warning_categories")
    if require_redaction and redaction.get("ready") is not True:
        failure_category_counts["redaction_leak"] = max(1, int(redaction.get("finding_count") or 0))
    elif scan_redaction and redaction.get("ready") is not True:
        warning_category_counts["redaction_leak"] = max(1, int(redaction.get("finding_count") or 0))
    status = "failed" if errors or missing_files or failed_datasets else "ok"
    report = {
        "status": status,
        "sample_dir": str(sample_dir),
        "contract_json": str(contract_json),
        "contract_status": contract_status,
        "sample_mode": "mapped_vendor_or_canonical" if mapping_profile or mapping_path else "canonical",
        "mapping_profile": mapping_profile,
        "mapping_path": str(mapping_path) if mapping_path else None,
        "missing_files": missing_files,
        "missing_contracts": missing_contracts,
        "summary": {
            "dataset_count": len(dataset_results),
            "passed": len(dataset_results) - len(failed_datasets),
            "failed": len(failed_datasets),
            "top_level_errors": len(errors),
            "warnings": len(warnings),
        },
        "failure_category_counts": failure_category_counts,
        "warning_category_counts": warning_category_counts,
        "datasets": dataset_results,
        "redaction": redaction,
        "errors": errors,
        "warnings": warnings,
    }
    report["next_best_action"] = _next_best_action(report)

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate canonical operator sample payloads against operator_data_contract.json."
    )
    parser.add_argument("--sample-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--contract-json", type=Path, default=DEFAULT_CONTRACT_JSON)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--scan-redaction", action="store_true")
    parser.add_argument("--require-redaction", action="store_true")
    parser.add_argument(
        "--mapping-profile",
        help="Normalize vendor-envelope samples with this field-mapping profile before contract validation.",
    )
    parser.add_argument("--mapping-path", type=Path)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_contract_check(
        sample_dir=args.sample_dir,
        contract_json=args.contract_json,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        scan_redaction=args.scan_redaction,
        require_redaction=args.require_redaction,
        mapping_profile=args.mapping_profile,
        mapping_path=args.mapping_path,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
