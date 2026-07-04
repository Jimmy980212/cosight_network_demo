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
from network_demo.evaluation.run_operator_data_contract_check import (
    run_contract_check,
)
from network_demo.evaluation.run_real_api_profile_check import (
    DEFAULT_PROFILE,
    sample_candidates,
    run_profile_check,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_sample_quality_matrix.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_sample_quality_matrix.md"


def _present_sample(sample_dir: Path | None, filename: str) -> tuple[bool, str | None]:
    if not sample_dir:
        return False, None
    match = next((candidate for candidate in sample_candidates(sample_dir, filename) if candidate.is_file()), None)
    return bool(match), str(match) if match else None


def _profile_dataset(profile_report: dict[str, Any], dataset: str) -> dict[str, Any]:
    for item in profile_report.get("datasets", []):
        if isinstance(item, dict) and item.get("dataset") == dataset:
            return item
    return {}


def _contract_dataset(contract_report: dict[str, Any], filename: str) -> dict[str, Any]:
    for item in contract_report.get("datasets", []):
        if isinstance(item, dict) and item.get("file") == filename:
            return item
    return {}


def _profile_failure_categories(item: dict[str, Any]) -> list[str]:
    categories: list[str] = []
    if item.get("mapping_profile_unmatched"):
        categories.append("mapping_profile_unmatched")
    quality = item.get("quality_summary", {}) if isinstance(item.get("quality_summary"), dict) else {}
    if int(quality.get("page_conflict_count") or 0) > 0:
        categories.append("page_conflict")
    if int(quality.get("duplicate_record_count") or 0) > 0:
        categories.append("duplicate_record")
    if int(quality.get("out_of_order_timestamp_count") or 0) > 0:
        categories.append("out_of_order_timestamp")
    if int(quality.get("invalid_timestamp_count") or 0) > 0:
        categories.append("invalid_timestamp")
    if int(quality.get("non_object_record_count") or 0) > 0:
        categories.append("non_object_record")
    return categories


def _quality_open_items(
    *,
    sample_present: bool,
    profile_item: dict[str, Any],
    contract_item: dict[str, Any],
    redaction_ready: bool,
) -> list[str]:
    items: list[str] = []
    if not sample_present:
        items.append("sample_file_missing")
    if profile_item.get("status") not in {"ok", None}:
        items.append("profile_mapping_failed")
    if profile_item.get("warnings"):
        items.append("profile_quality_warnings")
    if contract_item.get("status") not in {"ok", None}:
        items.append("contract_check_failed")
    if contract_item.get("failure_categories"):
        items.append("contract_failure_categories")
    if not redaction_ready:
        items.append("redaction_scan_failed")
    items.extend(_profile_failure_categories(profile_item))
    return list(dict.fromkeys(items))


def _next_action(open_items: list[str]) -> str:
    if "sample_file_missing" in open_items:
        return "Add the sanitized operator sample file for this dataset."
    if "redaction_scan_failed" in open_items:
        return "Remove secrets, raw URLs, IPs, subscriber identifiers, and location-like values from samples."
    if "profile_mapping_failed" in open_items or "mapping_profile_unmatched" in open_items:
        return "Update vendor_field_mappings.json so the operator envelope maps to canonical fields."
    if "contract_check_failed" in open_items or "contract_failure_categories" in open_items:
        return "Fix missing required fields or collection shapes in the operator sample payload."
    if "profile_quality_warnings" in open_items:
        return "Fix duplicate records, out-of-order timestamps, invalid timestamps, or pagination conflicts."
    if "contract_warning_categories" in open_items:
        return "Review unmapped vendor fields and confirm whether they should be mapped or ignored."
    return "Dataset can proceed to strict production gate with matching profile and receipt evidence."


def _count_categories(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        for category in row.get(key, []):
            counts[category] = counts.get(category, 0) + 1
    return counts


def _redaction_by_file(redaction: dict[str, Any], filename: str) -> dict[str, Any]:
    findings = [
        item
        for item in redaction.get("findings", [])
        if isinstance(item, dict) and str(item.get("path", "")).startswith(filename)
    ]
    errors = [
        item for item in redaction.get("errors", []) if str(item).startswith(f"{filename}:")
    ]
    return {
        "status": "ok" if not findings and not errors and redaction.get("ready") is True else "failed",
        "ready": not findings and not errors and redaction.get("ready") is True,
        "finding_count": len(findings),
        "error_count": len(errors),
        "findings": findings[:10],
        "errors": errors[:10],
    }


def build_matrix(
    sample_dir: Path | None = None,
    mapping_profile: str = DEFAULT_PROFILE,
    mapping_path: Path | None = None,
    require_redaction: bool = True,
) -> dict[str, Any]:
    profile_report = run_profile_check(
        sample_dir=sample_dir,
        profile=mapping_profile,
        mapping_path=mapping_path,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    contract_report = run_contract_check(
        sample_dir=sample_dir or (REPO_ROOT / "network_demo" / "data"),
        output_json=None,
        output_md=None,
        scan_redaction=require_redaction,
        require_redaction=require_redaction,
        mapping_profile=mapping_profile,
        mapping_path=mapping_path,
    )
    redaction = contract_report.get("redaction", {})
    redaction_ready = redaction.get("ready") is True

    rows: list[dict[str, Any]] = []
    for filename in DATASET_FILES:
        dataset = Path(filename).stem
        present, sample_path = _present_sample(sample_dir, filename)
        profile_item = _profile_dataset(profile_report, dataset)
        contract_item = _contract_dataset(contract_report, filename)
        redaction_item = _redaction_by_file(redaction, filename)
        open_items = _quality_open_items(
            sample_present=present,
            profile_item=profile_item,
            contract_item=contract_item,
            redaction_ready=redaction_item.get("ready") is True,
        )
        failure_categories = list(
            dict.fromkeys(
                [
                    *contract_item.get("failure_categories", []),
                    *_profile_failure_categories(profile_item),
                    *(["redaction_leak"] if redaction_item.get("ready") is not True else []),
                    *(["missing_file"] if not present else []),
                ]
            )
        )
        warning_categories = list(
            dict.fromkeys(
                [
                    *contract_item.get("warning_categories", []),
                    *(["profile_quality_warning"] if profile_item.get("warnings") else []),
                ]
            )
        )
        ready = bool(present) and not open_items and profile_item.get("status") == "ok" and contract_item.get("status") == "ok"
        rows.append(
            {
                "dataset": dataset,
                "file": filename,
                "sample_present": present,
                "sample_path": sample_path,
                "profile_status": profile_item.get("status", "missing"),
                "contract_status": contract_item.get("status", "missing"),
                "redaction_status": redaction_item.get("status"),
                "quality_summary": profile_item.get("quality_summary", {}),
                "quality_open_items": open_items,
                "failure_categories": failure_categories,
                "warning_categories": warning_categories,
                "ready": ready,
                "next_action": _next_action(open_items),
            }
        )

    coverage = profile_report.get("sample_coverage", {})
    present_count = sum(1 for row in rows if row.get("sample_present"))
    ready_count = sum(1 for row in rows if row.get("ready"))
    missing_count = len(rows) - present_count
    blocked_count = len(rows) - ready_count
    profile_ready = profile_report.get("production_sample_ready") is True
    contract_ready = contract_report.get("status") == "ok"
    quality_ready = all(not row.get("quality_open_items") for row in rows)
    production_sample_ready = bool(sample_dir) and profile_ready and contract_ready and redaction_ready and quality_ready
    if not sample_dir or missing_count:
        status = "waiting_for_operator_samples"
    else:
        status = "ready" if production_sample_ready else "blocked"

    go_no_go = {
        "sample_coverage_ready": bool(sample_dir) and missing_count == 0,
        "field_mapping_ready": profile_ready,
        "contract_ready": contract_ready,
        "redaction_ready": redaction_ready,
        "quality_ready": quality_ready,
        "production_sample_ready": production_sample_ready,
    }
    next_best_action = "Proceed to strict production readiness gate with profile and NOC receipt evidence."
    if not go_no_go["sample_coverage_ready"]:
        next_best_action = "Collect all required sanitized operator sample files before pilot go/no-go."
    elif not go_no_go["redaction_ready"]:
        next_best_action = "Fix sample redaction findings before field mapping can support production evidence."
    elif not go_no_go["field_mapping_ready"]:
        next_best_action = "Fix operator field mapping profile and sample quality warnings."
    elif not go_no_go["contract_ready"]:
        next_best_action = "Fix operator data contract mismatches for failed datasets."
    elif not go_no_go["quality_ready"]:
        next_best_action = "Fix open sample quality items before controlled pilot acceptance."

    return {
        "schema_version": "operator_sample_quality_matrix.v1",
        "status": status,
        "production_sample_ready": production_sample_ready,
        "sample_dir": str(sample_dir) if sample_dir else None,
        "mapping_profile": mapping_profile,
        "mapping_path": str(mapping_path) if mapping_path else profile_report.get("mapping_path"),
        "require_redaction": require_redaction,
        "summary": {
            "dataset_count": len(rows),
            "present_count": present_count,
            "missing_count": missing_count,
            "ready_count": ready_count,
            "blocked_count": blocked_count,
            "failure_categories": _count_categories(rows, "failure_categories"),
            "warning_categories": _count_categories(rows, "warning_categories"),
            "profile_warnings": profile_report.get("summary", {}).get("warnings"),
            "contract_warnings": contract_report.get("summary", {}).get("warnings"),
            "redaction_findings": redaction.get("finding_count"),
        },
        "go_no_go": go_no_go,
        "sample_coverage": coverage,
        "profile_check": {
            "status": profile_report.get("status"),
            "production_sample_ready": profile_report.get("production_sample_ready"),
            "summary": profile_report.get("summary", {}),
            "quality_summary": profile_report.get("quality_summary", {}),
            "precheck_errors": profile_report.get("precheck_errors", []),
        },
        "contract_check": {
            "status": contract_report.get("status"),
            "summary": contract_report.get("summary", {}),
            "missing_files": contract_report.get("missing_files", []),
            "failure_category_counts": contract_report.get("failure_category_counts", {}),
            "warning_category_counts": contract_report.get("warning_category_counts", {}),
            "next_best_action": contract_report.get("next_best_action"),
        },
        "redaction": redaction,
        "dataset_matrix": rows,
        "next_best_action": next_best_action,
        "evidence_boundary_note": (
            "This matrix proves sanitized operator sample readiness only when all rows are ready. "
            "It does not make the system production applicable without a real operator profile, "
            "endpoint reachability, NOC receipt evidence, and pilot authorization."
        ),
    }


def write_markdown(report: dict[str, Any], output_path: Path) -> None:
    go_no_go = report.get("go_no_go", {})
    summary = report.get("summary", {})
    lines = [
        "# Operator Sample Quality Matrix",
        "",
        f"- status: `{report.get('status')}`",
        f"- production_sample_ready: `{report.get('production_sample_ready')}`",
        f"- sample_dir: `{report.get('sample_dir')}`",
        f"- mapping_profile: `{report.get('mapping_profile')}`",
        f"- dataset_count: `{summary.get('dataset_count')}`",
        f"- present_count: `{summary.get('present_count')}`",
        f"- missing_count: `{summary.get('missing_count')}`",
        f"- ready_count: `{summary.get('ready_count')}`",
        f"- blocked_count: `{summary.get('blocked_count')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Go/No-Go",
        "",
    ]
    for key, value in go_no_go.items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(
        [
            "",
            "## Required Files",
            "",
        ]
    )
    coverage = report.get("sample_coverage", {})
    for filename in coverage.get("expected_files", DATASET_FILES):
        missing = filename in set(coverage.get("missing_files", []))
        lines.append(f"- `{filename}`: `{'missing' if missing else 'present'}`")
    lines.extend(
        [
            "",
            "## Dataset Matrix",
            "",
            "| Dataset | File | Present | Profile | Contract | Redaction | Ready | Open Items | Next Action |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in report.get("dataset_matrix", []):
        lines.append(
            "| "
            f"{row.get('dataset')} | `{row.get('file')}` | `{row.get('sample_present')}` | "
            f"`{row.get('profile_status')}` | `{row.get('contract_status')}` | "
            f"`{row.get('redaction_status')}` | `{row.get('ready')}` | "
            f"`{row.get('quality_open_items')}` | {row.get('next_action')} |"
        )
    lines.extend(
        [
            "",
            "## Quality Summary",
            "",
            f"- failure_categories: `{summary.get('failure_categories')}`",
            f"- warning_categories: `{summary.get('warning_categories')}`",
            f"- profile_quality_summary: `{report.get('profile_check', {}).get('quality_summary')}`",
            f"- redaction_status: `{report.get('redaction', {}).get('status')}`",
            "",
            "## Evidence Boundary",
            "",
            str(report.get("evidence_boundary_note")),
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_matrix(
    sample_dir: Path | None = None,
    mapping_profile: str = DEFAULT_PROFILE,
    mapping_path: Path | None = None,
    require_redaction: bool = True,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    report = build_matrix(
        sample_dir=sample_dir,
        mapping_profile=mapping_profile,
        mapping_path=mapping_path,
        require_redaction=require_redaction,
    )
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a dataset-level go/no-go matrix for sanitized operator real_api samples."
    )
    parser.add_argument("--sample-dir", type=Path)
    parser.add_argument("--mapping-profile", default=DEFAULT_PROFILE)
    parser.add_argument("--mapping-path", type=Path)
    parser.add_argument("--require-redaction", action="store_true", default=True)
    parser.add_argument("--skip-redaction", action="store_true")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_matrix(
        sample_dir=args.sample_dir,
        mapping_profile=args.mapping_profile,
        mapping_path=args.mapping_path,
        require_redaction=False if args.skip_redaction else args.require_redaction,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
