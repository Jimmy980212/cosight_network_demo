from __future__ import annotations

import argparse
import json
import os
import sys
from contextlib import contextmanager
from datetime import datetime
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

from network_demo.adapters.field_mapping import build_mock_vendor_payload, normalize_real_api_payload
from network_demo.adapters.mock_real_api_server import DATASET_FILES


DATA_DIR = REPO_ROOT / "network_demo" / "data"
DEFAULT_JSON_OUTPUT = REPO_ROOT / "network_demo" / "docs" / "real_api_profile_check.json"
DEFAULT_MD_OUTPUT = REPO_ROOT / "network_demo" / "docs" / "real_api_profile_check.md"
DEFAULT_PROFILE = "mock_vendor_envelope"


REQUIRED_COLLECTION_KEYS: dict[str, dict[str, list[str]]] = {
    "kpi_samples": {
        "records": ["timestamp", "cell_id", "dl_throughput_mbps", "backhaul_latency_ms", "packet_loss_pct"],
        "baselines": ["cell_id", "dl_throughput_mbps", "backhaul_latency_ms"],
    },
    "alarm_events": {
        "records": ["alarm_id", "timestamp", "severity", "ne_id", "site_id", "alarm_name", "status"],
        "correlation_rules": ["rule_id", "primary_alarm_names", "secondary_alarm_names"],
    },
    "topology": {
        "nodes": ["id", "type", "name"],
        "links": ["source", "target", "type", "status"],
        "service_chains": ["cell_id", "service", "path"],
    },
    "config_snapshots": {
        "snapshots": ["snapshot_id", "timestamp", "ne_id", "cell_id", "parameters"],
        "change_records": ["change_id", "timestamp", "domain", "ne_id", "status"],
    },
    "tickets": {
        "records": ["ticket_id", "created_at", "type", "related_cell_id", "status"],
    },
    "fault_cases": {
        "records": ["case_id", "root_cause_category", "symptoms", "resolution"],
    },
    "business_impact": {
        "cell_profiles": ["cell_id", "baseline_active_users", "vip_user_ratio", "sla_profile"],
        "priority_policy": ["priority", "min_affected_users", "min_sla_risk"],
    },
    "action_policy": {
        "action_type_definitions": ["action_type", "automation_allowed", "approval_required"],
        "maintenance_windows": ["window_id", "start_time", "end_time", "allowed_action_types"],
    },
}

REQUIRED_OBJECT_KEYS: dict[str, dict[str, list[str]]] = {
    "business_impact": {
        "root_cause_profiles": ["transport_congestion", "radio_interference", "mobility_parameter"],
    },
    "action_policy": {
        "root_cause_policies": ["transport_congestion", "radio_interference", "mobility_parameter"],
    },
}

IDENTITY_KEYS: dict[tuple[str, str], list[str]] = {
    ("kpi_samples", "records"): ["timestamp", "cell_id"],
    ("kpi_samples", "baselines"): ["cell_id"],
    ("alarm_events", "records"): ["alarm_id"],
    ("alarm_events", "correlation_rules"): ["rule_id"],
    ("topology", "nodes"): ["id"],
    ("topology", "links"): ["source", "target", "type"],
    ("topology", "service_chains"): ["cell_id", "service"],
    ("config_snapshots", "snapshots"): ["snapshot_id"],
    ("config_snapshots", "change_records"): ["change_id"],
    ("tickets", "records"): ["ticket_id"],
    ("fault_cases", "records"): ["case_id"],
    ("business_impact", "cell_profiles"): ["cell_id"],
    ("business_impact", "priority_policy"): ["priority"],
    ("action_policy", "action_type_definitions"): ["action_type"],
    ("action_policy", "maintenance_windows"): ["window_id"],
}

TIMESTAMP_ORDER: dict[tuple[str, str], tuple[str, list[str]]] = {
    ("kpi_samples", "records"): ("timestamp", ["cell_id"]),
    ("alarm_events", "records"): ("timestamp", ["ne_id"]),
    ("config_snapshots", "snapshots"): ("timestamp", ["ne_id"]),
    ("config_snapshots", "change_records"): ("timestamp", ["ne_id"]),
    ("tickets", "records"): ("created_at", ["related_cell_id"]),
    ("action_policy", "maintenance_windows"): ("start_time", []),
}

PASSTHROUGH_DIAGNOSTIC_KEYS = ("_page_conflicts",)


@contextmanager
def temporary_env(updates: dict[str, str]):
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


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object.")
    return payload


def top_level_list_counts(payload: dict[str, Any]) -> dict[str, int]:
    return {key: len(value) for key, value in payload.items() if isinstance(value, list)}


def sample_candidates(sample_dir: Path, filename: str) -> list[Path]:
    stem = Path(filename).stem
    return [
        sample_dir / filename,
        sample_dir / f"{stem}.json",
        sample_dir / f"{stem}_response.json",
        sample_dir / f"{stem}.sample.json",
    ]


def load_source_payload(filename: str, sample_dir: Path | None) -> tuple[dict[str, Any], str]:
    canonical = load_json(DATA_DIR / filename)
    dataset = Path(filename).stem
    if not sample_dir:
        return build_mock_vendor_payload(dataset, canonical), "generated_mock_vendor"

    for candidate in sample_candidates(sample_dir, filename):
        if candidate.is_file():
            return load_json(candidate), str(candidate)
    raise FileNotFoundError(f"No sample payload found for {filename} in {sample_dir}.")


def sample_coverage(sample_dir: Path | None) -> dict[str, Any]:
    expected = list(DATASET_FILES)
    if not sample_dir:
        return {
            "sample_dir": None,
            "external_samples_required": False,
            "expected_files": expected,
            "found_files": [],
            "missing_files": [],
        }
    found: list[str] = []
    missing: list[str] = []
    for filename in expected:
        candidates = sample_candidates(sample_dir, filename)
        match = next((candidate for candidate in candidates if candidate.is_file()), None)
        if match:
            found.append(str(match))
        else:
            missing.append(filename)
    return {
        "sample_dir": str(sample_dir),
        "external_samples_required": True,
        "expected_files": expected,
        "found_files": found,
        "missing_files": missing,
    }


def unwrap_sample_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload


def _parse_timestamp(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _stringify_key(values: list[Any]) -> str:
    return "|".join("" if value is None else str(value) for value in values)


def _page_conflict_count(value: Any) -> int:
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict):
        return len(value)
    return 1 if value else 0


def _extract_page_conflicts(*payloads: dict[str, Any]) -> list[Any]:
    conflicts: list[Any] = []
    seen: set[str] = set()
    for payload in payloads:
        value = payload.get("_page_conflicts") if isinstance(payload, dict) else None
        values = value if isinstance(value, list) else ([value] if value else [])
        for item in values:
            marker = json.dumps(item, ensure_ascii=False, sort_keys=True, default=str)
            if marker in seen:
                continue
            seen.add(marker)
            conflicts.append(item)
    return conflicts


def diagnose_collection_quality(
    dataset: str,
    collection: str,
    value: Any,
    warnings: list[str],
) -> dict[str, Any]:
    diagnostics: dict[str, Any] = {
        "record_count": len(value) if isinstance(value, list) else None,
        "non_object_records": 0,
        "duplicate_key": None,
        "duplicate_records": [],
        "timestamp_order": {"checked": False},
    }
    if not isinstance(value, list):
        return diagnostics

    dict_items = [item for item in value if isinstance(item, dict)]
    non_object_count = len(value) - len(dict_items)
    diagnostics["non_object_records"] = non_object_count
    if non_object_count:
        warnings.append(f"{collection} contains {non_object_count} non-object records.")

    identity_keys = IDENTITY_KEYS.get((dataset, collection), [])
    if identity_keys:
        seen: dict[str, int] = {}
        duplicates: list[dict[str, Any]] = []
        for index, item in enumerate(dict_items):
            if any(key not in item for key in identity_keys):
                continue
            key_value = _stringify_key([item.get(key) for key in identity_keys])
            if key_value in seen:
                duplicates.append(
                    {
                        "key": key_value,
                        "first_index": seen[key_value],
                        "duplicate_index": index,
                    }
                )
            else:
                seen[key_value] = index
        if duplicates:
            diagnostics["duplicate_key"] = identity_keys
            diagnostics["duplicate_records"] = duplicates[:10]
            warnings.append(
                f"{collection} has duplicate records by {identity_keys}: {len(duplicates)}."
            )

    order_config = TIMESTAMP_ORDER.get((dataset, collection))
    if order_config:
        timestamp_field, group_fields = order_config
        groups: dict[str, tuple[datetime, int]] = {}
        out_of_order: list[dict[str, Any]] = []
        invalid_timestamps = 0
        checked_records = 0
        for index, item in enumerate(dict_items):
            if timestamp_field not in item:
                continue
            parsed = _parse_timestamp(item.get(timestamp_field))
            if parsed is None:
                invalid_timestamps += 1
                continue
            checked_records += 1
            group_key = _stringify_key([item.get(field) for field in group_fields]) if group_fields else "__all__"
            previous = groups.get(group_key)
            if previous and parsed < previous[0]:
                out_of_order.append(
                    {
                        "group": group_key,
                        "previous_index": previous[1],
                        "current_index": index,
                        "previous_time": previous[0].isoformat(),
                        "current_time": parsed.isoformat(),
                    }
                )
            groups[group_key] = (parsed, index)
        diagnostics["timestamp_order"] = {
            "checked": checked_records > 0,
            "timestamp_field": timestamp_field,
            "group_fields": group_fields,
            "checked_records": checked_records,
            "invalid_timestamps": invalid_timestamps,
            "out_of_order_count": len(out_of_order),
            "examples": out_of_order[:10],
        }
        if invalid_timestamps:
            warnings.append(f"{collection} has invalid {timestamp_field} values: {invalid_timestamps}.")
        if out_of_order:
            warnings.append(
                f"{collection} has out-of-order {timestamp_field} values: {len(out_of_order)}."
            )

    return diagnostics


def check_collection_keys(
    dataset: str,
    normalized: dict[str, Any],
    errors: list[str],
    warnings: list[str],
) -> dict[str, dict[str, Any]]:
    checks: dict[str, dict[str, Any]] = {}
    for collection, required_keys in REQUIRED_COLLECTION_KEYS.get(dataset, {}).items():
        value = normalized.get(collection)
        if not isinstance(value, list):
            errors.append(f"{collection} is missing or not a list.")
            checks[collection] = {
                "present": False,
                "missing_keys": required_keys,
                "quality": diagnose_collection_quality(dataset, collection, value, warnings),
            }
            continue
        if not value:
            errors.append(f"{collection} is empty.")
            checks[collection] = {
                "present": True,
                "count": 0,
                "missing_keys": required_keys,
                "quality": diagnose_collection_quality(dataset, collection, value, warnings),
            }
            continue
        dict_items = [item for item in value if isinstance(item, dict)]
        if not dict_items:
            warnings.append(f"{collection} has no object records to inspect.")
            checks[collection] = {
                "present": True,
                "count": len(value),
                "missing_keys": [],
                "quality": diagnose_collection_quality(dataset, collection, value, warnings),
            }
            continue
        observed_keys = set().union(*(item.keys() for item in dict_items))
        missing = [key for key in required_keys if key not in observed_keys]
        if missing:
            errors.append(f"{collection} missing required keys: {missing}.")
        checks[collection] = {
            "present": True,
            "count": len(value),
            "required_keys": required_keys,
            "missing_keys": missing,
            "quality": diagnose_collection_quality(dataset, collection, value, warnings),
        }
    return checks


def check_object_keys(dataset: str, normalized: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    checks: dict[str, dict[str, Any]] = {}
    for object_name, required_keys in REQUIRED_OBJECT_KEYS.get(dataset, {}).items():
        value = normalized.get(object_name)
        if not isinstance(value, dict):
            errors.append(f"{object_name} is missing or not an object.")
            checks[object_name] = {"present": False, "missing_keys": required_keys}
            continue
        missing = [key for key in required_keys if key not in value]
        if missing:
            errors.append(f"{object_name} missing required keys: {missing}.")
        checks[object_name] = {
            "present": True,
            "required_keys": required_keys,
            "missing_keys": missing,
        }
    return checks


def validate_dataset(filename: str, sample_dir: Path | None) -> dict[str, Any]:
    dataset = Path(filename).stem
    canonical = load_json(DATA_DIR / filename)
    source_payload, source = load_source_payload(filename, sample_dir)
    unwrapped_payload = unwrap_sample_payload(source_payload)
    normalized = normalize_real_api_payload(dataset, unwrapped_payload)

    errors: list[str] = []
    warnings: list[str] = []
    expected_counts = top_level_list_counts(canonical)
    actual_counts = top_level_list_counts(normalized)
    if sample_dir is None:
        for collection, expected_count in expected_counts.items():
            actual_count = actual_counts.get(collection, 0)
            if actual_count != expected_count:
                errors.append(f"{collection} count {actual_count}, expected {expected_count}.")

    normalization = normalized.get("_normalization_metadata", {})
    if not normalization:
        errors.append("normalization metadata is missing; profile may not have matched this payload.")

    page_conflicts = _extract_page_conflicts(source_payload, unwrapped_payload, normalized)
    if page_conflicts:
        warnings.append(f"pagination conflicts detected: {_page_conflict_count(page_conflicts)}.")

    collection_checks = check_collection_keys(dataset, normalized, errors, warnings)
    object_checks = check_object_keys(dataset, normalized, errors)
    quality_summary = summarize_quality(collection_checks, page_conflicts)
    return {
        "dataset": dataset,
        "filename": filename,
        "source": source,
        "status": "ok" if not errors else "failed",
        "normalization": normalization,
        "mapping_profile_unmatched": not bool(normalization),
        "page_conflicts": page_conflicts[:10],
        "quality_summary": quality_summary,
        "expected_collection_counts": expected_counts if sample_dir is None else None,
        "actual_collection_counts": actual_counts,
        "collection_checks": collection_checks,
        "object_checks": object_checks,
        "errors": errors,
        "warnings": warnings,
    }


def summarize_quality(
    collection_checks: dict[str, dict[str, Any]],
    page_conflicts: list[Any],
) -> dict[str, Any]:
    duplicate_record_count = 0
    out_of_order_count = 0
    invalid_timestamp_count = 0
    non_object_record_count = 0
    duplicate_collections: list[str] = []
    out_of_order_collections: list[str] = []
    invalid_timestamp_collections: list[str] = []
    for collection, check in collection_checks.items():
        quality = check.get("quality", {}) if isinstance(check, dict) else {}
        duplicates = quality.get("duplicate_records", []) if isinstance(quality, dict) else []
        if duplicates:
            duplicate_collections.append(collection)
            duplicate_record_count += len(duplicates)
        non_object_record_count += int(quality.get("non_object_records") or 0)
        timestamp_order = quality.get("timestamp_order", {}) if isinstance(quality, dict) else {}
        current_out_of_order = int(timestamp_order.get("out_of_order_count") or 0)
        current_invalid = int(timestamp_order.get("invalid_timestamps") or 0)
        if current_out_of_order:
            out_of_order_collections.append(collection)
            out_of_order_count += current_out_of_order
        if current_invalid:
            invalid_timestamp_collections.append(collection)
            invalid_timestamp_count += current_invalid

    return {
        "page_conflict_count": _page_conflict_count(page_conflicts),
        "duplicate_record_count": duplicate_record_count,
        "duplicate_collections": duplicate_collections,
        "out_of_order_timestamp_count": out_of_order_count,
        "out_of_order_collections": out_of_order_collections,
        "invalid_timestamp_count": invalid_timestamp_count,
        "invalid_timestamp_collections": invalid_timestamp_collections,
        "non_object_record_count": non_object_record_count,
    }


def failed_dataset_result(filename: str, sample_dir: Path | None, exc: Exception) -> dict[str, Any]:
    dataset = Path(filename).stem
    return {
        "dataset": dataset,
        "filename": filename,
        "source": str(sample_dir) if sample_dir else "generated_mock_vendor",
        "status": "failed",
        "normalization": {},
        "mapping_profile_unmatched": True,
        "page_conflicts": [],
        "quality_summary": {},
        "expected_collection_counts": None,
        "actual_collection_counts": {},
        "collection_checks": {},
        "object_checks": {},
        "errors": [str(exc)],
        "warnings": [],
    }


def write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Real API 字段映射 Profile 检查",
        "",
        f"- 状态：`{report['status']}`",
        f"- Profile：`{report['profile']}`",
        f"- 样例模式：`{report['sample_mode']}`",
        f"- 外部样例验收：`{report.get('production_sample_ready')}`",
        f"- 数据集：`{report['dataset_count']}`",
        f"- 通过：`{report['summary']['passed']}`",
        f"- 失败：`{report['summary']['failed']}`",
        f"- 警告：`{report['summary']['warnings']}`",
        f"- 分页冲突：`{report['quality_summary']['page_conflicts']}`",
        f"- 重复记录：`{report['quality_summary']['duplicate_records']}`",
        f"- 时间乱序：`{report['quality_summary']['out_of_order_timestamps']}`",
        f"- 缺失样例：`{report.get('sample_coverage', {}).get('missing_files')}`",
        "",
        "## 数据集结果",
        "",
    ]
    for item in report["datasets"]:
        lines.append(f"### {item['dataset']}")
        lines.append("")
        lines.append(f"- 状态：`{item['status']}`")
        lines.append(f"- 来源：`{item['source']}`")
        lines.append(f"- 列表计数：`{item['actual_collection_counts']}`")
        if item["errors"]:
            lines.append(f"- 错误：`{item['errors']}`")
        if item["warnings"]:
            lines.append(f"- 警告：`{item['warnings']}`")
        lines.append(f"- 质量摘要：`{item.get('quality_summary', {})}`")
        lines.append("")
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_profile_check(
    sample_dir: Path | None = None,
    profile: str = DEFAULT_PROFILE,
    mapping_path: Path | None = None,
    json_output: Path | None = DEFAULT_JSON_OUTPUT,
    markdown_output: Path | None = DEFAULT_MD_OUTPUT,
    require_external_samples: bool = False,
    fail_on_warnings: bool = False,
) -> dict[str, Any]:
    env = {"NETWORK_DEMO_REAL_API_FIELD_MAPPING_PROFILE": profile}
    if mapping_path:
        env["NETWORK_DEMO_REAL_API_FIELD_MAPPING_PATH"] = str(mapping_path)

    precheck_errors: list[str] = []
    if require_external_samples and sample_dir is None:
        precheck_errors.append("--require-external-samples needs --sample-dir.")
    if sample_dir is not None and not sample_dir.is_dir():
        precheck_errors.append(f"sample_dir does not exist or is not a directory: {sample_dir}.")

    with temporary_env(env):
        dataset_results = []
        for filename in DATASET_FILES:
            try:
                dataset_results.append(validate_dataset(filename, sample_dir))
            except Exception as exc:
                dataset_results.append(failed_dataset_result(filename, sample_dir, exc))

    failed = [item for item in dataset_results if item["status"] != "ok"]
    warning_count = sum(len(item["warnings"]) for item in dataset_results)
    quality_summary = {
        "page_conflicts": sum(
            int(item.get("quality_summary", {}).get("page_conflict_count") or 0)
            for item in dataset_results
        ),
        "duplicate_records": sum(
            int(item.get("quality_summary", {}).get("duplicate_record_count") or 0)
            for item in dataset_results
        ),
        "out_of_order_timestamps": sum(
            int(item.get("quality_summary", {}).get("out_of_order_timestamp_count") or 0)
            for item in dataset_results
        ),
        "invalid_timestamps": sum(
            int(item.get("quality_summary", {}).get("invalid_timestamp_count") or 0)
            for item in dataset_results
        ),
        "non_object_records": sum(
            int(item.get("quality_summary", {}).get("non_object_record_count") or 0)
            for item in dataset_results
        ),
        "mapping_profile_unmatched": [
            item.get("dataset")
            for item in dataset_results
            if item.get("mapping_profile_unmatched") is True
        ],
    }
    coverage = sample_coverage(sample_dir)
    if require_external_samples and coverage["missing_files"]:
        precheck_errors.append(f"Missing external sample payloads: {coverage['missing_files']}.")
    status = "failed" if precheck_errors or failed or (fail_on_warnings and warning_count) else "ok"
    report = {
        "status": status,
        "production_sample_ready": bool(sample_dir) and status == "ok",
        "profile": profile,
        "mapping_path": str(mapping_path) if mapping_path else str(REPO_ROOT / "network_demo" / "adapters" / "vendor_field_mappings.json"),
        "sample_mode": "external_sample_dir" if sample_dir else "generated_mock_vendor",
        "sample_dir": str(sample_dir) if sample_dir else None,
        "sample_coverage": coverage,
        "dataset_count": len(dataset_results),
        "summary": {
            "passed": len(dataset_results) - len(failed),
            "failed": len(failed),
            "warnings": warning_count,
            "precheck_errors": len(precheck_errors),
        },
        "quality_summary": quality_summary,
        "datasets": dataset_results,
        "precheck_errors": precheck_errors,
    }
    if json_output:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if markdown_output:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        write_markdown(report, markdown_output)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate real_api field-mapping profiles against vendor samples.")
    parser.add_argument("--sample-dir", type=Path, help="Directory with <dataset>.json vendor API sample payloads.")
    parser.add_argument("--profile", default=DEFAULT_PROFILE)
    parser.add_argument("--mapping-path", type=Path)
    parser.add_argument("--output", type=Path, default=DEFAULT_JSON_OUTPUT)
    parser.add_argument("--markdown-output", type=Path, default=DEFAULT_MD_OUTPUT)
    parser.add_argument("--require-external-samples", action="store_true")
    parser.add_argument("--fail-on-warnings", action="store_true")
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_profile_check(
        sample_dir=args.sample_dir,
        profile=args.profile,
        mapping_path=args.mapping_path,
        json_output=None if args.no_output else args.output,
        markdown_output=None if args.no_output else args.markdown_output,
        require_external_samples=args.require_external_samples,
        fail_on_warnings=args.fail_on_warnings,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
