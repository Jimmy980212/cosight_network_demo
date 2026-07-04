from __future__ import annotations

import argparse
import json
import sys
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


DATA_DIR = REPO_ROOT / "network_demo" / "data"
FIELD_MAPPING_PATH = REPO_ROOT / "network_demo" / "adapters" / "vendor_field_mappings.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract.md"

DATASET_SOURCE_HINTS = {
    "kpi_samples.json": "OSS/NMS performance KPI platform",
    "alarm_events.json": "alarm or event management platform",
    "topology.json": "CMDB, topology inventory, or network inventory",
    "config_snapshots.json": "configuration, change, or parameter management platform",
    "tickets.json": "ticket, complaint, or customer-care platform",
    "fault_cases.json": "fault knowledge base or historical incident repository",
    "business_impact.json": "CRM, SLA, VIP customer, or business-impact platform",
    "action_policy.json": "change policy, risk policy, or automation governance source",
}

REDACTION_REQUIREMENTS = [
    "No credentials, cookies, tokens, API keys, or secret-like field values.",
    "No raw private hostnames, raw URLs, IPv4/IPv6 addresses, MAC addresses, mobile numbers, emails, IMSI, IMEI, ICCID, MSISDN, or customer identifiers.",
    "Use stable synthetic IDs for cells, sites, tickets, customers, and work orders.",
    "Preserve timestamps, severity, topology relationships, and status fields needed for diagnosis.",
]


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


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
        if not value:
            return "array"
        return f"array[{_type_name(value[0])}]"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _flatten_paths(value: Any, prefix: str = "") -> dict[str, str]:
    if not isinstance(value, dict):
        return {prefix or "$": _type_name(value)}
    paths: dict[str, str] = {}
    for key, item in value.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        paths[path] = _type_name(item)
        if isinstance(item, dict):
            paths.update(_flatten_paths(item, path))
        elif isinstance(item, list) and item and isinstance(item[0], dict):
            paths.update(_flatten_paths(item[0], f"{path}[]"))
    return paths


def _top_level_collections(payload: Any) -> dict[str, list[dict[str, Any]]]:
    if isinstance(payload, list):
        return {"records": [item for item in payload if isinstance(item, dict)]}
    if not isinstance(payload, dict):
        return {}
    collections: dict[str, list[dict[str, Any]]] = {}
    for key, value in payload.items():
        if isinstance(value, list):
            dict_items = [item for item in value if isinstance(item, dict)]
            if dict_items:
                collections[key] = dict_items
    return collections


def _object_fields(payload: Any) -> list[dict[str, str]]:
    if not isinstance(payload, dict):
        return []
    fields = []
    for key, value in payload.items():
        if isinstance(value, list):
            continue
        fields.append({"path": key, "type": _type_name(value)})
    return fields


def _summarize_collection(name: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    field_counts: dict[str, int] = {}
    field_types: dict[str, set[str]] = {}
    for record in records:
        for path, field_type in _flatten_paths(record).items():
            field_counts[path] = field_counts.get(path, 0) + 1
            field_types.setdefault(path, set()).add(field_type)

    required_fields = []
    optional_fields = []
    for path in sorted(field_counts):
        item = {
            "path": path,
            "types": sorted(field_types[path]),
            "presence": field_counts[path],
        }
        if field_counts[path] == len(records):
            required_fields.append(item)
        else:
            optional_fields.append(item)

    return {
        "name": name,
        "record_count": len(records),
        "required_fields": required_fields,
        "optional_fields": optional_fields,
    }


def _mapping_summary(dataset_name: str, mapping_payload: dict[str, Any]) -> dict[str, Any]:
    profile = mapping_payload.get("profiles", {}).get("mock_vendor_envelope", {})
    dataset = profile.get("datasets", {}).get(dataset_name, {})
    collections = {}
    for name, collection in dataset.get("collections", {}).items():
        collections[name] = {
            "path": collection.get("path"),
            "copy_unmapped": collection.get("copy_unmapped"),
            "field_map": collection.get("field_map", {}),
        }
    return {
        "profile": "mock_vendor_envelope",
        "objects": dataset.get("objects", {}),
        "collections": collections,
    }


def _summarize_dataset(filename: str, mapping_payload: dict[str, Any]) -> dict[str, Any]:
    dataset_path = DATA_DIR / filename
    payload = _load_json(dataset_path)
    collections = _top_level_collections(payload)
    collection_summaries = [
        _summarize_collection(name, records)
        for name, records in sorted(collections.items())
    ]
    return {
        "file": filename,
        "dataset": Path(filename).stem,
        "source_hint": DATASET_SOURCE_HINTS.get(filename, "operator source system"),
        "path": str(dataset_path),
        "object_fields": _object_fields(payload),
        "collections": collection_summaries,
        "mapping": _mapping_summary(Path(filename).stem, mapping_payload),
    }


def build_contract(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    mapping_payload = _load_json(FIELD_MAPPING_PATH)
    datasets = [_summarize_dataset(filename, mapping_payload) for filename in DATASET_FILES]
    datasets_with_records = [
        dataset for dataset in datasets if any(collection.get("record_count", 0) > 0 for collection in dataset["collections"])
    ]
    datasets_with_required_fields = [
        dataset
        for dataset in datasets
        if any(collection.get("required_fields") for collection in dataset["collections"])
    ]
    datasets_with_mapping = [
        dataset
        for dataset in datasets
        if dataset.get("mapping", {}).get("collections")
    ]
    report = {
        "status": (
            "ok"
            if len(datasets_with_records) == len(DATASET_FILES)
            and len(datasets_with_required_fields) == len(DATASET_FILES)
            and len(datasets_with_mapping) == len(DATASET_FILES)
            else "failed"
        ),
        "schema_version": "1.0",
        "dataset_count": len(datasets),
        "required_sample_files": list(DATASET_FILES),
        "data_dir": str(DATA_DIR),
        "field_mapping_path": str(FIELD_MAPPING_PATH),
        "datasets": datasets,
        "redaction_requirements": REDACTION_REQUIREMENTS,
        "validation_commands": [
            (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_data_contract_check.py "
                "--sample-dir D:\\secure\\samples\\operator_payloads "
                "--mapping-profile mock_vendor_envelope --require-redaction"
            ),
            (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_real_api_profile_check.py "
                "--sample-dir D:\\secure\\samples\\operator_payloads "
                "--require-external-samples --fail-on-warnings"
            ),
            (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_onboarding_bundle_check.py "
                "--bundle-dir D:\\secure\\operator_onboarding_bundle --check-env"
            ),
        ],
        "acceptance_criteria": [
            "All required_sample_files are present in the private samples directory.",
            "Samples pass run_operator_data_contract_check.py with zero missing files and fields.",
            "Every listed required field is populated or mapped from an operator/vendor field.",
            "Samples pass redaction scanning with zero findings.",
            "run_real_api_profile_check.py passes with --require-external-samples --fail-on-warnings.",
            "run_production_readiness_gate.py passes with --require-sample-dir, --require-endpoint-reachability, --require-receipt-sample, and --require-expert-feedback.",
        ],
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def _format_fields(fields: list[dict[str, Any]], limit: int = 16, indent: str = "") -> list[str]:
    lines = []
    for field in fields[:limit]:
        types = ", ".join(field.get("types", [])) or field.get("type", "unknown")
        lines.append(f"{indent}- `{field.get('path')}`: `{types}`")
    if len(fields) > limit:
        lines.append(f"{indent}- ... {len(fields) - limit} more fields")
    return lines


def _write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# Operator Data Contract",
        "",
        f"- status: `{report.get('status')}`",
        f"- dataset_count: `{report.get('dataset_count')}`",
        f"- field_mapping_path: `{report.get('field_mapping_path')}`",
        "",
        "## Datasets",
        "",
    ]
    for dataset in report.get("datasets", []):
        lines.extend(
            [
                f"### {dataset.get('file')}",
                "",
                f"- source_hint: {dataset.get('source_hint')}",
                f"- mapping_profile: `{dataset.get('mapping', {}).get('profile')}`",
                "",
            ]
        )
        object_fields = dataset.get("object_fields", [])
        if object_fields:
            lines.extend(["Object fields:"])
            lines.extend(_format_fields(object_fields, limit=8))
            lines.append("")
        for collection in dataset.get("collections", []):
            lines.extend(
                [
                    f"Collection `{collection.get('name')}`",
                    "",
                    f"- record_count: `{collection.get('record_count')}`",
                    "- required_fields:",
                ]
            )
            lines.extend(_format_fields(collection.get("required_fields", []), limit=16, indent="  "))
            optional_count = len(collection.get("optional_fields", []))
            lines.append(f"  - optional_field_count: `{optional_count}`")
            lines.append("")

    lines.extend(["## Redaction Requirements", ""])
    lines.extend(f"- {item}" for item in report.get("redaction_requirements", []))
    lines.extend(["", "## Validation Commands", ""])
    for command in report.get("validation_commands", []):
        lines.extend(["```powershell", str(command), "```", ""])
    lines.extend(["## Acceptance Criteria", ""])
    lines.extend(f"- {item}" for item in report.get("acceptance_criteria", []))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an operator-facing data contract from canonical samples.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = build_contract(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
