from __future__ import annotations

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
from network_demo.evaluation.create_operator_data_contract import build_contract


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Data Contract Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- contract_status: `{report.get('contract_status')}`",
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
    datasets = contract.get("datasets", [])
    dataset_files = {dataset.get("file") for dataset in datasets if isinstance(dataset, dict)}
    datasets_missing_collections = [
        dataset.get("file")
        for dataset in datasets
        if not dataset.get("collections")
    ]
    datasets_missing_records = [
        dataset.get("file")
        for dataset in datasets
        if not any(collection.get("record_count", 0) > 0 for collection in dataset.get("collections", []))
    ]
    datasets_missing_required_fields = [
        dataset.get("file")
        for dataset in datasets
        if not any(collection.get("required_fields") for collection in dataset.get("collections", []))
    ]
    datasets_missing_mapping = [
        dataset.get("file")
        for dataset in datasets
        if not dataset.get("mapping", {}).get("collections")
    ]
    validation_commands = "\n".join(contract.get("validation_commands", []))

    checks = {
        "contract_generated": contract.get("status") == "ok",
        "covers_all_datasets": set(DATASET_FILES) == dataset_files,
        "has_required_sample_files": set(DATASET_FILES) == set(contract.get("required_sample_files", [])),
        "all_datasets_have_collections": not datasets_missing_collections,
        "all_datasets_have_records": not datasets_missing_records,
        "all_datasets_have_required_fields": not datasets_missing_required_fields,
        "all_datasets_have_vendor_mapping": not datasets_missing_mapping,
        "has_redaction_requirements": len(contract.get("redaction_requirements", [])) >= 4,
        "has_contract_check_command": "run_operator_data_contract_check.py" in validation_commands,
        "has_sample_validation_command": "run_real_api_profile_check.py" in validation_commands,
        "has_bundle_validation_command": "run_operator_onboarding_bundle_check.py" in validation_commands,
        "acceptance_requires_readiness_gate": any(
            "run_production_readiness_gate.py" in item
            for item in contract.get("acceptance_criteria", [])
        ),
    }

    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "contract_status": contract.get("status"),
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "dataset_count": contract.get("dataset_count"),
        "missing": {
            "collections": datasets_missing_collections,
            "records": datasets_missing_records,
            "required_fields": datasets_missing_required_fields,
            "vendor_mapping": datasets_missing_mapping,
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
