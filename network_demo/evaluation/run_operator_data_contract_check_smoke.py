from __future__ import annotations

import json
import shutil
import sys
import tempfile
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
from network_demo.adapters.field_mapping import DEFAULT_PROFILE, build_mock_vendor_payload
from network_demo.evaluation.create_operator_data_contract import build_contract
from network_demo.evaluation.run_operator_data_contract_check import (
    DATA_DIR,
    run_contract_check,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_check_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_check_smoke.md"


def _copy_samples(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    for filename in DATASET_FILES:
        shutil.copy2(DATA_DIR / filename, target_dir / filename)


def _remove_required_field(sample_dir: Path) -> None:
    kpi_path = sample_dir / "kpi_samples.json"
    payload = json.loads(kpi_path.read_text(encoding="utf-8"))
    payload["records"][0].pop("cell_id", None)
    kpi_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_vendor_samples(sample_dir: Path) -> None:
    sample_dir.mkdir(parents=True, exist_ok=True)
    for filename in DATASET_FILES:
        dataset = Path(filename).stem
        canonical = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
        payload = build_mock_vendor_payload(dataset, canonical)
        (sample_dir / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _break_vendor_envelope(sample_dir: Path) -> None:
    alarm_path = sample_dir / "alarm_events.json"
    payload = json.loads(alarm_path.read_text(encoding="utf-8"))
    payload.get("result", {}).get("tables", {}).pop("activeAlarms", None)
    alarm_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_pagination_shape_mismatch(sample_dir: Path) -> None:
    kpi_path = sample_dir / "kpi_samples.json"
    payload = json.loads(kpi_path.read_text(encoding="utf-8"))
    kpi_records = payload.get("result", {}).get("tables", {}).get("kpiRecords", [])
    kpi_baselines = payload.get("result", {}).get("tables", {}).get("kpiBaselines", [])
    payload["result"]["tables"].pop("kpiRecords", None)
    payload["result"]["tables"].pop("kpiBaselines", None)
    payload["page"] = 1
    payload["pagination"] = {
        "page": 1,
        "page_size": len(kpi_records),
        "next_page": None,
    }
    payload["items"] = {
        "kpiRecords": kpi_records,
        "kpiBaselines": kpi_baselines,
    }
    kpi_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _has_missing_field(report: dict[str, Any], dataset_file: str, collection: str, field_path: str) -> bool:
    for dataset in report.get("datasets", []):
        if dataset.get("file") != dataset_file:
            continue
        for item in dataset.get("collections", []):
            if item.get("name") != collection:
                continue
            return any(
                missing.get("path") == field_path
                for missing in item.get("missing_required_fields", [])
            )
    return False


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Data Contract Check Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    contract = build_contract()
    positive = run_contract_check(sample_dir=DATA_DIR)

    with tempfile.TemporaryDirectory(prefix="operator_contract_vendor_samples_") as tmp:
        sample_dir = Path(tmp)
        _write_vendor_samples(sample_dir)
        vendor_positive = run_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
            mapping_profile=DEFAULT_PROFILE,
        )

    with tempfile.TemporaryDirectory(prefix="operator_contract_bad_vendor_envelope_") as tmp:
        sample_dir = Path(tmp)
        _write_vendor_samples(sample_dir)
        _break_vendor_envelope(sample_dir)
        bad_vendor_envelope = run_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
            mapping_profile=DEFAULT_PROFILE,
        )

    with tempfile.TemporaryDirectory(prefix="operator_contract_pagination_shape_") as tmp:
        sample_dir = Path(tmp)
        _write_vendor_samples(sample_dir)
        _write_pagination_shape_mismatch(sample_dir)
        pagination_shape_mismatch = run_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
            mapping_profile=DEFAULT_PROFILE,
        )

    with tempfile.TemporaryDirectory(prefix="operator_contract_missing_file_") as tmp:
        sample_dir = Path(tmp)
        _copy_samples(sample_dir)
        (sample_dir / "tickets.json").unlink()
        missing_file = run_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
        )

    with tempfile.TemporaryDirectory(prefix="operator_contract_missing_field_") as tmp:
        sample_dir = Path(tmp)
        _copy_samples(sample_dir)
        _remove_required_field(sample_dir)
        missing_field = run_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
        )

    checks = {
        "contract_generated": contract.get("status") == "ok",
        "canonical_samples_pass": positive.get("status") == "ok",
        "vendor_samples_pass_after_mapping": vendor_positive.get("status") == "ok",
        "positive_has_diff_summary": isinstance(positive.get("failure_category_counts"), dict),
        "vendor_samples_report_mapping_shape": all(
            item.get("mapping_diagnostics", {}).get("payload_shape") in {"vendor_envelope", "canonical"}
            for item in vendor_positive.get("datasets", [])
        ),
        "vendor_unmapped_fields_warn_only": (
            vendor_positive.get("status") == "ok"
            and int(vendor_positive.get("warning_category_counts", {}).get("unmapped_vendor_field") or 0) > 0
        ),
        "covers_all_datasets": positive.get("summary", {}).get("dataset_count") == len(DATASET_FILES),
        "missing_file_blocked": (
            missing_file.get("status") == "failed"
            and "tickets.json" in missing_file.get("missing_files", [])
        ),
        "missing_file_classified": int(missing_file.get("failure_category_counts", {}).get("missing_file") or 0) > 0,
        "missing_required_field_blocked": (
            missing_field.get("status") == "failed"
            and _has_missing_field(missing_field, "kpi_samples.json", "records", "cell_id")
        ),
        "missing_required_field_classified": (
            int(missing_field.get("failure_category_counts", {}).get("missing_required_field") or 0) > 0
        ),
        "bad_vendor_envelope_classified": (
            bad_vendor_envelope.get("status") == "failed"
            and int(bad_vendor_envelope.get("failure_category_counts", {}).get("envelope_mismatch") or 0) > 0
        ),
        "pagination_shape_mismatch_classified": (
            pagination_shape_mismatch.get("status") == "failed"
            and int(
                pagination_shape_mismatch.get("failure_category_counts", {}).get("pagination_shape_mismatch")
                or 0
            )
            > 0
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "positive": {
            "status": positive.get("status"),
            "summary": positive.get("summary", {}),
            "missing_files": positive.get("missing_files", []),
        },
        "vendor_positive": {
            "status": vendor_positive.get("status"),
            "summary": vendor_positive.get("summary", {}),
            "sample_mode": vendor_positive.get("sample_mode"),
            "warning_category_counts": vendor_positive.get("warning_category_counts", {}),
        },
        "negative_cases": {
            "missing_file_status": missing_file.get("status"),
            "missing_file_missing_files": missing_file.get("missing_files", []),
            "missing_file_failure_categories": missing_file.get("failure_category_counts", {}),
            "missing_field_status": missing_field.get("status"),
            "missing_field_failure_categories": missing_field.get("failure_category_counts", {}),
            "bad_vendor_envelope_status": bad_vendor_envelope.get("status"),
            "bad_vendor_envelope_failure_categories": bad_vendor_envelope.get("failure_category_counts", {}),
            "pagination_shape_mismatch_status": pagination_shape_mismatch.get("status"),
            "pagination_shape_mismatch_failure_categories": pagination_shape_mismatch.get(
                "failure_category_counts", {}
            ),
        },
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    report = run_smoke()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
