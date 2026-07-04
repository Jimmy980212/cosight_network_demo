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

from network_demo.adapters.field_mapping import DEFAULT_PROFILE
from network_demo.adapters.field_mapping import build_mock_vendor_payload
from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.create_operator_mapping_profile_template import (
    build_mapping_profile_template,
)
from network_demo.evaluation.run_operator_data_contract_check import DATA_DIR
from network_demo.evaluation.run_operator_data_contract_check import run_contract_check
from network_demo.evaluation.run_real_api_sample_edge_case_smoke import (
    OPERATOR_VARIANT_PROFILE,
    _rewrite_alarm_rows_with_operator_aliases,
    _rewrite_kpi_rows_with_operator_aliases,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_mapping_profile_template_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_mapping_profile_template_smoke.md"


def _copy_canonical_samples(sample_dir: Path) -> None:
    sample_dir.mkdir(parents=True, exist_ok=True)
    for filename in DATASET_FILES:
        shutil.copy2(DATA_DIR / filename, sample_dir / filename)


def _write_vendor_samples(sample_dir: Path) -> None:
    sample_dir.mkdir(parents=True, exist_ok=True)
    for filename in DATASET_FILES:
        dataset = Path(filename).stem
        canonical = json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
        payload = build_mock_vendor_payload(dataset, canonical)
        (sample_dir / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_template_case(
    sample_dir: Path,
    output_dir: Path,
    *,
    base_profile: str = DEFAULT_PROFILE,
    draft_profile_name: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    output_profile = output_dir / f"{draft_profile_name}.json"
    report = build_mapping_profile_template(
        sample_dir=sample_dir,
        draft_profile_name=draft_profile_name,
        base_profile_name=base_profile,
        output_json=None,
        output_md=None,
        output_profile=output_profile,
    )
    contract = run_contract_check(
        sample_dir=sample_dir,
        mapping_profile=draft_profile_name,
        mapping_path=output_profile,
        output_json=None,
        output_md=None,
    )
    return report, contract


def _case_summary(report: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    return {
        "template_status": report.get("status"),
        "contract_status": contract.get("status"),
        "summary": report.get("summary", {}),
        "contract_summary": contract.get("summary", {}),
        "next_best_action": report.get("next_best_action"),
    }


def _missing_sample_case(root: Path) -> dict[str, Any]:
    sample_dir = root / "missing_sample"
    output_dir = root / "missing_sample_output"
    _write_vendor_samples(sample_dir)
    (sample_dir / "tickets.json").unlink()
    report = build_mapping_profile_template(
        sample_dir=sample_dir,
        draft_profile_name="operator_missing_sample_draft",
        output_json=None,
        output_md=None,
        output_profile=output_dir / "operator_missing_sample_draft.json",
    )
    ok = (
        report.get("status") == "needs_samples"
        and report.get("summary", {}).get("missing_samples") == 1
        and any(
            item.get("file") == "tickets.json" and item.get("status") == "sample_missing"
            for item in report.get("datasets", [])
        )
    )
    return {
        "case": "missing_sample_reported",
        "status": "ok" if ok else "failed",
        "template_status": report.get("status"),
        "summary": report.get("summary", {}),
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Mapping Profile Template Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Cases", ""])
    for item in report.get("cases", []):
        lines.append(f"- `{item.get('case')}`: `{item.get('status')}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="operator_mapping_profile_template_") as tmp:
        root = Path(tmp)

        canonical_dir = root / "canonical"
        canonical_out = root / "canonical_out"
        _copy_canonical_samples(canonical_dir)
        canonical_report, canonical_contract = _build_template_case(
            canonical_dir,
            canonical_out,
            draft_profile_name="operator_canonical_draft",
        )

        vendor_dir = root / "vendor"
        vendor_out = root / "vendor_out"
        _write_vendor_samples(vendor_dir)
        vendor_report, vendor_contract = _build_template_case(
            vendor_dir,
            vendor_out,
            draft_profile_name="operator_vendor_draft",
        )

        alias_dir = root / "alias"
        alias_out = root / "alias_out"
        _write_vendor_samples(alias_dir)
        _rewrite_kpi_rows_with_operator_aliases(alias_dir)
        _rewrite_alarm_rows_with_operator_aliases(alias_dir)
        alias_report, alias_contract = _build_template_case(
            alias_dir,
            alias_out,
            base_profile=OPERATOR_VARIANT_PROFILE,
            draft_profile_name="operator_alias_draft",
        )

        missing_case = _missing_sample_case(root)

    checks = {
        "canonical_template_ready": canonical_report.get("status") == "ready_for_contract_check",
        "canonical_contract_passes_with_draft": canonical_contract.get("status") == "ok",
        "vendor_template_ready": vendor_report.get("status") == "ready_for_contract_check",
        "vendor_contract_passes_with_draft": vendor_contract.get("status") == "ok",
        "alias_template_ready": alias_report.get("status") == "ready_for_contract_check",
        "alias_contract_passes_with_draft": alias_contract.get("status") == "ok",
        "alias_extends_operator_variant_profile": (
            alias_report.get("draft_profile", {})
            .get("profiles", {})
            .get("operator_alias_draft", {})
            .get("extends")
            == OPERATOR_VARIANT_PROFILE
        ),
        "missing_sample_reported": missing_case.get("status") == "ok",
    }
    cases = [
        {
            "case": "canonical_samples_generate_profile",
            "status": "ok" if checks["canonical_template_ready"] and checks["canonical_contract_passes_with_draft"] else "failed",
            **_case_summary(canonical_report, canonical_contract),
        },
        {
            "case": "vendor_samples_generate_profile",
            "status": "ok" if checks["vendor_template_ready"] and checks["vendor_contract_passes_with_draft"] else "failed",
            **_case_summary(vendor_report, vendor_contract),
        },
        {
            "case": "operator_alias_samples_generate_profile",
            "status": "ok" if checks["alias_template_ready"] and checks["alias_contract_passes_with_draft"] else "failed",
            **_case_summary(alias_report, alias_contract),
        },
        missing_case,
    ]
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "cases": cases,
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
