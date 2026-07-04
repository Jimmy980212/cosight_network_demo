from __future__ import annotations

import json
import sys
import tempfile
from copy import deepcopy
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
from network_demo.evaluation.run_operator_sample_quality_matrix import run_matrix
from network_demo.evaluation.run_real_api_sample_onboarding_smoke import write_sample_payloads


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_sample_quality_matrix_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_sample_quality_matrix_smoke.md"
SANITIZED_SAMPLE_DIR = "<temporary_sanitized_sample_dir>"


def _sanitize(value: Any) -> Any:
    sanitized = deepcopy(value)
    if isinstance(sanitized, dict):
        if sanitized.get("sample_dir"):
            sanitized["sample_dir"] = SANITIZED_SAMPLE_DIR
        coverage = sanitized.get("sample_coverage")
        if isinstance(coverage, dict):
            coverage["sample_dir"] = SANITIZED_SAMPLE_DIR
            coverage["found_files"] = [Path(str(path)).name for path in coverage.get("found_files", [])]
        redaction = sanitized.get("redaction")
        if isinstance(redaction, dict) and redaction.get("sample_dir"):
            redaction["sample_dir"] = SANITIZED_SAMPLE_DIR
        for row in sanitized.get("dataset_matrix", []):
            if isinstance(row, dict) and row.get("sample_path"):
                row["sample_path"] = Path(str(row["sample_path"])).name
    return sanitized


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _inject_redaction_leak(sample_dir: Path) -> None:
    path = sample_dir / "tickets.json"
    payload = _load(path)
    records = (
        payload.get("result", {}).get("tables", {}).get("workOrders")
        or payload.get("data", {}).get("vendorTickets")
        or payload.get("vendorTickets")
    )
    if isinstance(records, list) and records and isinstance(records[0], dict):
        records[0]["api_token"] = "leaky-token-value"
        records[0]["customer_msisdn"] = "13800138000"
    _write(path, payload)


def _inject_duplicate_and_out_of_order(sample_dir: Path) -> None:
    path = sample_dir / "kpi_samples.json"
    payload = _load(path)
    records = (
        payload.get("result", {}).get("tables", {}).get("kpiRecords")
        or payload.get("data", {}).get("vendorKpiRecords")
        or payload.get("vendorKpiRecords")
    )
    if isinstance(records, list) and len(records) >= 2:
        duplicate = deepcopy(records[0])
        records.insert(1, duplicate)
        if isinstance(records[-1], dict):
            records[-1]["sampleTime"] = "2000-01-01T00:00:00"
    _write(path, payload)


def _case_ready() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_operator_sample_matrix_ready_") as temp_dir:
        sample_dir = Path(temp_dir)
        write_sample_payloads(sample_dir)
        report = run_matrix(sample_dir=sample_dir, output_json=None, output_md=None)
    return _sanitize(report)


def _case_missing_dataset() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_operator_sample_matrix_missing_") as temp_dir:
        sample_dir = Path(temp_dir)
        write_sample_payloads(sample_dir)
        (sample_dir / DATASET_FILES[0]).unlink()
        report = run_matrix(sample_dir=sample_dir, output_json=None, output_md=None)
    return _sanitize(report)


def _case_redaction_leak() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_operator_sample_matrix_redaction_") as temp_dir:
        sample_dir = Path(temp_dir)
        write_sample_payloads(sample_dir)
        _inject_redaction_leak(sample_dir)
        report = run_matrix(sample_dir=sample_dir, output_json=None, output_md=None)
    return _sanitize(report)


def _case_quality_warning() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_operator_sample_matrix_quality_") as temp_dir:
        sample_dir = Path(temp_dir)
        write_sample_payloads(sample_dir)
        _inject_duplicate_and_out_of_order(sample_dir)
        report = run_matrix(sample_dir=sample_dir, output_json=None, output_md=None)
    return _sanitize(report)


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Sample Quality Matrix Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- case_count: `{report.get('case_count')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Cases", ""])
    for case in report.get("cases", []):
        lines.append(
            f"- `{case.get('name')}`: status=`{case.get('matrix_status')}`, "
            f"production_sample_ready=`{case.get('production_sample_ready')}`, "
            f"next_best_action={case.get('next_best_action')}"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    ready = _case_ready()
    missing = _case_missing_dataset()
    redaction = _case_redaction_leak()
    quality = _case_quality_warning()

    cases = [
        {
            "name": "ready_sanitized_operator_samples",
            "matrix_status": ready.get("status"),
            "production_sample_ready": ready.get("production_sample_ready"),
            "go_no_go": ready.get("go_no_go"),
            "summary": ready.get("summary"),
            "next_best_action": ready.get("next_best_action"),
        },
        {
            "name": "missing_dataset_blocks_go_no_go",
            "matrix_status": missing.get("status"),
            "production_sample_ready": missing.get("production_sample_ready"),
            "go_no_go": missing.get("go_no_go"),
            "summary": missing.get("summary"),
            "missing_files": missing.get("sample_coverage", {}).get("missing_files", []),
            "blocked_rows": [
                row for row in missing.get("dataset_matrix", []) if row.get("ready") is not True
            ],
            "next_best_action": missing.get("next_best_action"),
        },
        {
            "name": "redaction_leak_blocks_go_no_go",
            "matrix_status": redaction.get("status"),
            "production_sample_ready": redaction.get("production_sample_ready"),
            "go_no_go": redaction.get("go_no_go"),
            "summary": redaction.get("summary"),
            "redaction": {
                "status": redaction.get("redaction", {}).get("status"),
                "finding_count": redaction.get("redaction", {}).get("finding_count"),
            },
            "next_best_action": redaction.get("next_best_action"),
        },
        {
            "name": "quality_warning_blocks_go_no_go",
            "matrix_status": quality.get("status"),
            "production_sample_ready": quality.get("production_sample_ready"),
            "go_no_go": quality.get("go_no_go"),
            "summary": quality.get("summary"),
            "profile_quality_summary": quality.get("profile_check", {}).get("quality_summary"),
            "next_best_action": quality.get("next_best_action"),
        },
    ]
    checks = {
        "ready_case_passes": ready.get("status") == "ready"
        and ready.get("production_sample_ready") is True
        and ready.get("go_no_go", {}).get("production_sample_ready") is True,
        "ready_case_all_rows_ready": all(
            row.get("ready") is True for row in ready.get("dataset_matrix", [])
        ),
        "missing_dataset_blocks": missing.get("status") == "waiting_for_operator_samples"
        and missing.get("go_no_go", {}).get("sample_coverage_ready") is False
        and missing.get("summary", {}).get("missing_count") == 1,
        "redaction_leak_blocks": redaction.get("status") == "blocked"
        and redaction.get("go_no_go", {}).get("redaction_ready") is False
        and int(redaction.get("redaction", {}).get("finding_count") or 0) > 0,
        "quality_warning_blocks": quality.get("status") == "blocked"
        and quality.get("go_no_go", {}).get("quality_ready") is False
        and int(quality.get("profile_check", {}).get("summary", {}).get("warnings") or 0) > 0,
        "evidence_boundary_declared": "production applicable" in str(
            ready.get("evidence_boundary_note", "")
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "case_count": len(cases),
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
