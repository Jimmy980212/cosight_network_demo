from __future__ import annotations

import argparse
import json
import re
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

from network_demo.adapters.field_mapping import DEFAULT_MAPPING_PATH
from network_demo.adapters.field_mapping import DEFAULT_PROFILE
from network_demo.adapters.field_mapping import load_field_mapping_profile
from network_demo.adapters.field_mapping import mapping_source_paths
from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.create_operator_data_contract import build_contract
from network_demo.evaluation.run_operator_data_contract_check import _find_sample_path


DEFAULT_CONTRACT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract.json"
DEFAULT_SAMPLE_DIR = REPO_ROOT / "network_demo" / "data"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_mapping_profile_template.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_mapping_profile_template.md"
DEFAULT_OUTPUT_PROFILE = REPO_ROOT / "network_demo" / "docs" / "operator_mapping_profile.draft.json"

KEYWORD_ALIASES: dict[str, list[str]] = {
    "timestamp": ["timestamp", "time", "sampletime", "collecttime", "measurementtime", "eventtime", "raisedat", "occurtime"],
    "created_at": ["createdat", "createtime", "create_time", "timestamp"],
    "start_time": ["starttime", "begin", "windowstart"],
    "end_time": ["endtime", "finish", "windowend"],
    "clear_time": ["cleartime", "clearedat", "recovertime"],
    "cell_id": ["cellid", "cellobjectid", "nci", "eci", "nrci", "relatedcellid"],
    "related_cell_id": ["relatedcellid", "cellid", "cellobjectid", "nci"],
    "site_id": ["siteid", "siteobjectid", "sitecode", "enbid"],
    "ne_id": ["neid", "managedelementid", "nename", "resourceid", "objectid"],
    "id": ["id", "resourceid", "objectid", "nodeid"],
    "source": ["source", "sourceresourceid", "aendid", "sourcenode"],
    "target": ["target", "targetresourceid", "zendid", "targetnode"],
    "alarm_id": ["alarmid", "alarmobjectid", "alarmno", "eventid"],
    "rule_id": ["ruleid", "correlationruleid", "rulecode"],
    "snapshot_id": ["snapshotid", "snapshotobjectid"],
    "change_id": ["changeid", "changeorderid"],
    "ticket_id": ["ticketid", "workorderid", "orderid"],
    "case_id": ["caseid", "knowledgecaseid"],
    "priority": ["priority", "prioritycode"],
    "window_id": ["windowid", "maintenancewindowid"],
    "action_type": ["actiontype", "actioncode"],
}

TRANSFORM_HINTS: dict[str, str] = {
    "timestamp": "timestamp",
    "created_at": "timestamp",
    "start_time": "timestamp",
    "end_time": "timestamp",
    "clear_time": "timestamp",
    "dl_throughput_mbps": "mbps_from_kbps",
    "ul_throughput_mbps": "mbps_from_kbps",
    "packet_loss_pct": "percent_fraction_to_pct",
    "backhaul_latency_ms": "ms_from_us",
    "core_latency_ms": "ms_from_us",
}


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sample_candidates(sample_dir: Path, filename: str) -> list[Path]:
    stem = Path(filename).stem
    return list(
        dict.fromkeys(
            [
                sample_dir / filename,
                sample_dir / f"{stem}.json",
                sample_dir / f"{stem}_response.json",
                sample_dir / f"{stem}.sample.json",
            ]
        )
    )


def _unwrap_sample_payload(payload: Any) -> Any:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload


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


def _flatten_paths(value: Any, prefix: str = "") -> dict[str, dict[str, Any]]:
    paths: dict[str, dict[str, Any]] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            paths[path] = {"path": path, "type": _type_name(item), "sample_value": item}
            if isinstance(item, dict):
                paths.update(_flatten_paths(item, path))
            elif isinstance(item, list) and item and isinstance(item[0], dict):
                paths.update(_flatten_paths(item[0], f"{path}[]"))
    else:
        paths[prefix or "$"] = {"path": prefix or "$", "type": _type_name(value), "sample_value": value}
    return paths


def _get_path(value: Any, path: str) -> Any:
    if path in {"", "$"}:
        return value
    current = value
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _first_records(payload: Any, collection_path: str, limit: int = 25) -> list[dict[str, Any]]:
    value = _get_path(payload, collection_path)
    if not isinstance(value, list):
        return []
    return [item for item in value[:limit] if isinstance(item, dict)]


def _path_presence(records: list[dict[str, Any]], path: str) -> int:
    return sum(1 for record in records if _get_path(record, path) is not None)


def _normalize_name(value: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "", value).lower()
    return text


def _path_tail(path: str) -> str:
    return path.split(".")[-1].removesuffix("[]")


def _score_candidate(canonical: str, source_path: str) -> int:
    canonical_key = _normalize_name(canonical)
    source_key = _normalize_name(_path_tail(source_path))
    source_all = _normalize_name(source_path)
    score = 0
    if canonical_key == source_key:
        score += 100
    if canonical_key and canonical_key in source_key:
        score += 80
    if canonical_key and canonical_key in source_all:
        score += 60
    for alias in KEYWORD_ALIASES.get(canonical, []):
        alias_key = _normalize_name(alias)
        if alias_key == source_key:
            score += 95
        elif alias_key and alias_key in source_key:
            score += 70
        elif alias_key and alias_key in source_all:
            score += 45
    return score


def _candidate_paths_for_field(
    canonical: str,
    records: list[dict[str, Any]],
    existing_spec: Any,
) -> list[dict[str, Any]]:
    observed: dict[str, dict[str, Any]] = {}
    for record in records:
        for path, item in _flatten_paths(record).items():
            if "[]" in path:
                continue
            entry = observed.setdefault(
                path,
                {
                    "path": path,
                    "type": item.get("type"),
                    "presence": 0,
                    "score": _score_candidate(canonical, path),
                },
            )
            entry["presence"] += 1

    for path in mapping_source_paths(existing_spec):
        presence = _path_presence(records, path)
        if presence:
            entry = observed.setdefault(
                path,
                {
                    "path": path,
                    "type": "unknown",
                    "presence": 0,
                    "score": 0,
                },
            )
            entry["presence"] = max(int(entry.get("presence") or 0), presence)
            entry["score"] = max(int(entry.get("score") or 0), 120)
            entry["from_base_profile"] = True

    candidates = [
        item
        for item in observed.values()
        if int(item.get("presence") or 0) > 0 and int(item.get("score") or 0) > 0
    ]
    return sorted(candidates, key=lambda item: (-int(item.get("score") or 0), -int(item.get("presence") or 0), str(item.get("path"))))[:6]


def _source_spec_from_candidates(canonical: str, candidates: list[dict[str, Any]]) -> Any:
    paths = [str(item.get("path")) for item in candidates if item.get("path")]
    if not paths:
        return None
    transform = TRANSFORM_HINTS.get(canonical)
    if len(paths) == 1:
        if transform and _transform_looks_needed(canonical, paths[0]):
            return {"path": paths[0], "transform": transform}
        return paths[0]
    sources: list[Any] = []
    for path in paths:
        if transform and _transform_looks_needed(canonical, path):
            sources.append({"path": path, "transform": transform})
        else:
            sources.append(path)
    return {"sources": sources}


def _transform_looks_needed(canonical: str, source_path: str) -> bool:
    source = _normalize_name(source_path)
    if canonical in {"timestamp", "created_at", "start_time", "end_time", "clear_time"}:
        return True
    if canonical.endswith("_mbps"):
        return "kbps" in source
    if canonical.endswith("_pct"):
        return "ratio" in source or "fraction" in source
    if canonical.endswith("_ms"):
        return source.endswith("us") or "micro" in source
    return False


def _contract_by_file(contract: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("file")): item
        for item in contract.get("datasets", [])
        if isinstance(item, dict) and item.get("file")
    }


def _collection_contracts(dataset_contract: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("name")): item
        for item in dataset_contract.get("collections", [])
        if isinstance(item, dict) and item.get("name")
    }


def _required_roots(collection_contract: dict[str, Any]) -> list[str]:
    roots: list[str] = []
    seen: set[str] = set()
    for field in collection_contract.get("required_fields", []):
        path = str(field.get("path") or "")
        if not path:
            continue
        root = path.split(".", 1)[0]
        if root in seen:
            continue
        roots.append(root)
        seen.add(root)
    return roots


def _object_mapping_draft(
    raw_payload: Any,
    object_name: str,
    object_spec: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    path_candidates = mapping_source_paths(object_spec.get("path", object_name))
    matched = [path for path in path_candidates if _get_path(raw_payload, path) is not None]
    if matched:
        return {"path": matched[0]}, [{"path": matched[0], "from_base_profile": True}], []

    root_paths = _flatten_paths(raw_payload)
    scored = [
        {"path": path, "score": _score_candidate(object_name, path)}
        for path in root_paths
        if _score_candidate(object_name, path) > 0
    ]
    scored = sorted(scored, key=lambda item: (-item["score"], item["path"]))[:3]
    if not scored:
        return {"path": object_name}, [], ["object_path_unmatched"]
    return {"path": scored[0]["path"]}, scored, []


def _collection_mapping_draft(
    raw_payload: Any,
    collection_name: str,
    collection_spec: dict[str, Any],
    collection_contract: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    path_candidates = mapping_source_paths(collection_spec.get("path", collection_name))
    matched_path = next((path for path in path_candidates if isinstance(_get_path(raw_payload, path), list)), None)
    path_candidates_report = [{"path": path, "matched": path == matched_path} for path in path_candidates]

    if not matched_path:
        all_paths = _flatten_paths(raw_payload)
        list_paths = [
            path for path, item in all_paths.items()
            if str(item.get("type", "")).startswith("array[object]")
        ]
        scored = [
            {"path": path, "score": _score_candidate(collection_name, path)}
            for path in list_paths
        ]
        scored = sorted(scored, key=lambda item: (-item["score"], item["path"]))
        if scored:
            matched_path = scored[0]["path"]
            path_candidates_report = scored[:6]

    collection_path = matched_path or collection_name
    records = _first_records(raw_payload, collection_path)
    base_field_map = collection_spec.get("field_map", {}) if isinstance(collection_spec, dict) else {}
    draft_field_map: dict[str, Any] = {}
    field_reports: list[dict[str, Any]] = []
    unmapped_required: list[str] = []

    for canonical in _required_roots(collection_contract):
        candidates = _candidate_paths_for_field(canonical, records, base_field_map.get(canonical))
        source_spec = _source_spec_from_candidates(canonical, candidates)
        if source_spec is None:
            unmapped_required.append(canonical)
        else:
            draft_field_map[canonical] = source_spec
        field_reports.append(
            {
                "canonical_field": canonical,
                "status": "mapped" if source_spec is not None else "unmapped",
                "draft_source": source_spec,
                "candidates": candidates,
                "recommended_transform": TRANSFORM_HINTS.get(canonical),
            }
        )

    observed_roots = sorted(
        {
            path.split(".", 1)[0]
            for record in records
            for path in _flatten_paths(record)
            if "[]" not in path
        }
    )
    mapped_sources = {
        path.split(".", 1)[0]
        for spec in draft_field_map.values()
        for path in mapping_source_paths(spec)
    }
    draft = {
        "path": collection_path,
        "copy_unmapped": True,
        "field_map": draft_field_map,
    }
    diagnostics = {
        "collection": collection_name,
        "path": collection_path,
        "path_candidates": path_candidates_report,
        "record_count_inspected": len(records),
        "required_field_count": len(_required_roots(collection_contract)),
        "mapped_required_count": len(draft_field_map),
        "unmapped_required_fields": unmapped_required,
        "field_reports": field_reports,
        "observed_record_fields": observed_roots,
        "unmapped_observed_fields": sorted(set(observed_roots) - mapped_sources - set(draft_field_map)),
    }
    return draft, diagnostics


def _build_dataset_template(
    filename: str,
    dataset_contract: dict[str, Any],
    sample_dir: Path,
    base_profile: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    dataset = Path(filename).stem
    sample_path = _find_sample_path(sample_dir, filename)
    sample_candidates = [str(path) for path in _sample_candidates(sample_dir, filename)]
    diagnostics: dict[str, Any] = {
        "file": filename,
        "dataset": dataset,
        "sample_path": str(sample_path) if sample_path else None,
        "sample_candidates": sample_candidates,
        "status": "sample_missing",
        "collections": [],
        "objects": [],
        "open_items": [],
    }
    if not sample_path:
        diagnostics["open_items"].append("sample_file_missing")
        return {"objects": {}, "collections": {}}, diagnostics

    try:
        raw_payload = _unwrap_sample_payload(_load_json(sample_path))
    except Exception as exc:
        diagnostics["status"] = "sample_unreadable"
        diagnostics["open_items"].append(f"sample_unreadable: {exc}")
        return {"objects": {}, "collections": {}}, diagnostics

    base_dataset = base_profile.get("datasets", {}).get(dataset, {})
    objects: dict[str, Any] = {}
    collections: dict[str, Any] = {}
    collection_contract_map = _collection_contracts(dataset_contract)

    for object_name, object_spec in base_dataset.get("objects", {}).items():
        draft, candidates, open_items = _object_mapping_draft(raw_payload, object_name, object_spec)
        objects[object_name] = draft
        diagnostics["objects"].append(
            {
                "object": object_name,
                "draft": draft,
                "candidates": candidates,
                "open_items": open_items,
            }
        )

    for collection_name, collection_spec in base_dataset.get("collections", {}).items():
        contract = collection_contract_map.get(collection_name, {"required_fields": []})
        draft, collection_diagnostics = _collection_mapping_draft(
            raw_payload,
            collection_name,
            collection_spec,
            contract,
        )
        collections[collection_name] = draft
        diagnostics["collections"].append(collection_diagnostics)
        if collection_diagnostics.get("unmapped_required_fields"):
            diagnostics["open_items"].append(f"{collection_name}:unmapped_required_fields")
        if (
            int(collection_diagnostics.get("record_count_inspected") or 0) == 0
            and int(collection_diagnostics.get("required_field_count") or 0) > 0
        ):
            diagnostics["open_items"].append(f"{collection_name}:no_records_inspected")

    diagnostics["status"] = "needs_review" if diagnostics["open_items"] else "mapped"
    return {"objects": objects, "collections": collections}, diagnostics


def _draft_profile_name(profile_name: str | None, base_profile_name: str) -> str:
    return (profile_name or f"{base_profile_name}_operator_draft").strip()


def _profile_status(dataset_reports: list[dict[str, Any]]) -> str:
    if any(item.get("status") in {"sample_missing", "sample_unreadable"} for item in dataset_reports):
        return "needs_samples"
    if any(item.get("open_items") for item in dataset_reports):
        return "needs_mapping_review"
    return "ready_for_contract_check"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Mapping Profile Template",
        "",
        f"- status: `{report.get('status')}`",
        f"- sample_dir: `{report.get('sample_dir')}`",
        f"- draft_profile_name: `{report.get('draft_profile_name')}`",
        f"- base_profile: `{report.get('base_profile')}`",
        f"- mapped_datasets: `{report.get('summary', {}).get('mapped_datasets')}`",
        f"- datasets_needing_review: `{report.get('summary', {}).get('datasets_needing_review')}`",
        f"- missing_samples: `{report.get('summary', {}).get('missing_samples')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Dataset Mapping Review",
        "",
    ]
    for dataset in report.get("datasets", []):
        lines.extend(
            [
                f"### {dataset.get('file')}",
                "",
                f"- status: `{dataset.get('status')}`",
                f"- sample_path: `{dataset.get('sample_path')}`",
                f"- open_items: `{dataset.get('open_items')}`",
                "",
            ]
        )
        for collection in dataset.get("collections", []):
            lines.extend(
                [
                    f"Collection `{collection.get('collection')}`",
                    "",
                    f"- path: `{collection.get('path')}`",
                    f"- inspected_records: `{collection.get('record_count_inspected')}`",
                    f"- mapped_required: `{collection.get('mapped_required_count')}/{collection.get('required_field_count')}`",
                    f"- unmapped_required_fields: `{collection.get('unmapped_required_fields')}`",
                    "",
                    "| Canonical Field | Draft Source | Status | Candidate Paths |",
                    "| --- | --- | --- | --- |",
                ]
            )
            for field in collection.get("field_reports", []):
                candidates = [item.get("path") for item in field.get("candidates", [])]
                lines.append(
                    f"| `{field.get('canonical_field')}` | `{field.get('draft_source')}` | "
                    f"`{field.get('status')}` | `{candidates}` |"
                )
            lines.append("")

    lines.extend(["## Suggested Validation", ""])
    for command in report.get("validation_commands", []):
        lines.extend(["```powershell", command, "```", ""])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def build_mapping_profile_template(
    sample_dir: Path = DEFAULT_SAMPLE_DIR,
    contract_json: Path = DEFAULT_CONTRACT_JSON,
    base_profile_name: str = DEFAULT_PROFILE,
    mapping_path: Path | None = DEFAULT_MAPPING_PATH,
    draft_profile_name: str | None = None,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    output_profile: Path | None = DEFAULT_OUTPUT_PROFILE,
) -> dict[str, Any]:
    if not contract_json.is_file():
        build_contract(output_json=contract_json, output_md=None)
    contract = _load_json(contract_json)
    dataset_contracts = _contract_by_file(contract if isinstance(contract, dict) else {})
    resolved_base_profile, resolved_mapping_path, base_profile, profile_errors = load_field_mapping_profile(
        base_profile_name,
        mapping_path,
    )
    profile_name = _draft_profile_name(draft_profile_name, resolved_base_profile)
    datasets: dict[str, Any] = {}
    dataset_reports: list[dict[str, Any]] = []

    if profile_errors:
        report = {
            "status": "failed",
            "draft_profile_name": profile_name,
            "base_profile": resolved_base_profile,
            "mapping_path": str(resolved_mapping_path),
            "sample_dir": str(sample_dir),
            "errors": profile_errors,
            "summary": {},
            "datasets": [],
            "draft_profile": {},
        }
    else:
        for filename in DATASET_FILES:
            draft, diagnostics = _build_dataset_template(
                filename,
                dataset_contracts.get(filename, {}),
                sample_dir,
                base_profile,
            )
            datasets[Path(filename).stem] = draft
            dataset_reports.append(diagnostics)

        draft_profile = {
            "profiles": {
                resolved_base_profile: base_profile,
                profile_name: {
                    "extends": resolved_base_profile,
                    "description": (
                        "Draft operator field-mapping profile generated from sanitized samples. "
                        "Review paths, transforms, and redaction status before production use."
                    ),
                    "datasets": datasets,
                },
            }
        }
        status = _profile_status(dataset_reports)
        summary = {
            "dataset_count": len(dataset_reports),
            "mapped_datasets": sum(1 for item in dataset_reports if item.get("status") == "mapped"),
            "datasets_needing_review": sum(1 for item in dataset_reports if item.get("open_items")),
            "missing_samples": sum(1 for item in dataset_reports if item.get("status") == "sample_missing"),
            "unreadable_samples": sum(1 for item in dataset_reports if item.get("status") == "sample_unreadable"),
        }
        if summary["missing_samples"]:
            next_best_action = "Add missing sanitized operator sample payloads before finalizing the mapping profile."
        elif summary["datasets_needing_review"]:
            next_best_action = "Review unmapped required fields, then rerun the operator data contract check with the draft mapping path."
        else:
            next_best_action = "Run operator data contract check with --mapping-path pointing to the draft profile."
        report = {
            "status": status,
            "draft_profile_name": profile_name,
            "base_profile": resolved_base_profile,
            "mapping_path": str(resolved_mapping_path),
            "sample_dir": str(sample_dir),
            "contract_json": str(contract_json),
            "summary": summary,
            "next_best_action": next_best_action,
            "datasets": dataset_reports,
            "draft_profile": draft_profile,
            "validation_commands": [
                (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_operator_data_contract_check.py "
                    f"--sample-dir {sample_dir} --mapping-profile {profile_name} "
                    f"--mapping-path {output_profile or DEFAULT_OUTPUT_PROFILE} --require-redaction"
                ),
                (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_production_readiness_gate.py "
                    f"--sample-dir {sample_dir} --require-sample-dir --sample-profile {profile_name} "
                    f"--sample-mapping-path {output_profile or DEFAULT_OUTPUT_PROFILE}"
                ),
            ],
        }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    if output_profile and report.get("draft_profile"):
        output_profile.parent.mkdir(parents=True, exist_ok=True)
        output_profile.write_text(json.dumps(report["draft_profile"], ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a draft operator field-mapping profile from sanitized sample payloads."
    )
    parser.add_argument("--sample-dir", type=Path, default=DEFAULT_SAMPLE_DIR)
    parser.add_argument("--contract-json", type=Path, default=DEFAULT_CONTRACT_JSON)
    parser.add_argument("--base-profile", default=DEFAULT_PROFILE)
    parser.add_argument("--mapping-path", type=Path, default=DEFAULT_MAPPING_PATH)
    parser.add_argument("--draft-profile-name")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--output-profile", type=Path, default=DEFAULT_OUTPUT_PROFILE)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = build_mapping_profile_template(
        sample_dir=args.sample_dir,
        contract_json=args.contract_json,
        base_profile_name=args.base_profile,
        mapping_path=args.mapping_path,
        draft_profile_name=args.draft_profile_name,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        output_profile=None if args.no_output else args.output_profile,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
