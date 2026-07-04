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

from network_demo.adapters.field_mapping import build_mock_vendor_payload
from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.run_real_api_profile_check import (
    DATA_DIR,
    DEFAULT_PROFILE,
    load_json,
    run_profile_check,
)
from network_demo.evaluation.run_production_readiness_gate import run_gate


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "real_api_sample_onboarding_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "real_api_sample_onboarding_smoke.md"
SANITIZED_SAMPLE_DIR = "<temporary_sanitized_sample_dir>"


def write_sample_payloads(sample_dir: Path) -> list[Path]:
    written: list[Path] = []
    for filename in DATASET_FILES:
        dataset = Path(filename).stem
        canonical = load_json(DATA_DIR / filename)
        payload = build_mock_vendor_payload(dataset, canonical)
        output_path = sample_dir / filename
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append(output_path)
    return written


def _sanitize_report(report: dict[str, Any]) -> dict[str, Any]:
    sanitized = deepcopy(report)
    sanitized["sample_dir"] = SANITIZED_SAMPLE_DIR
    coverage = sanitized.get("sample_coverage", {})
    if isinstance(coverage, dict):
        coverage["sample_dir"] = SANITIZED_SAMPLE_DIR
        coverage["found_files"] = [Path(path).name for path in coverage.get("found_files", [])]
    for item in sanitized.get("datasets", []):
        if isinstance(item, dict) and item.get("source"):
            item["source"] = Path(str(item["source"])).name
    return sanitized


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    coverage = report.get("sample_coverage", {})
    lines = [
        "# Real API 样例 Onboarding Smoke",
        "",
        f"- 状态：`{report.get('status')}`",
        f"- 生产样例就绪：`{report.get('production_sample_ready')}`",
        f"- Profile：`{report.get('profile')}`",
        f"- 样例模式：`{report.get('sample_mode')}`",
        f"- 样例目录：`{report.get('sample_dir')}`",
        f"- 期望样例数：`{len(coverage.get('expected_files', []))}`",
        f"- 发现样例数：`{len(coverage.get('found_files', []))}`",
        f"- 缺失样例：`{coverage.get('missing_files', [])}`",
        f"- 数据集：`{report.get('dataset_count')}`",
        f"- 通过：`{report.get('summary', {}).get('passed')}`",
        f"- 失败：`{report.get('summary', {}).get('failed')}`",
        f"- 警告：`{report.get('summary', {}).get('warnings')}`",
        f"- Readiness gate 样例检查：`{report.get('readiness_gate_sample_check', {}).get('operator_sample_mapping_ok')}`",
        "",
        "## 数据集结果",
        "",
    ]
    for item in report.get("datasets", []):
        lines.append(
            f"- `{item.get('dataset')}`: status=`{item.get('status')}`, source=`{item.get('source')}`"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_real_api_samples_") as temp_dir:
        sample_dir = Path(temp_dir)
        written = write_sample_payloads(sample_dir)
        raw_report = run_profile_check(
            sample_dir=sample_dir,
            profile=DEFAULT_PROFILE,
            json_output=None,
            markdown_output=None,
            require_external_samples=True,
            fail_on_warnings=True,
        )
        gate = run_gate(
            output_json=None,
            output_md=None,
            sample_dir=sample_dir,
            require_sample_dir=True,
            include_sample_smoke_artifacts=False,
        )

    report = _sanitize_report(raw_report)
    sample_gate_check = next(
        (item for item in gate.get("checks", []) if item.get("name") == "operator_sample_mapping"),
        {},
    )
    coverage = report.get("sample_coverage", {})
    report["status"] = "ok" if raw_report.get("status") == "ok" else "failed"
    report["readiness_gate_sample_check"] = {
        "gate_status": gate.get("status"),
        "operator_sample_mapping_ok": sample_gate_check.get("ok") is True,
        "operator_sample_mapping_severity": sample_gate_check.get("severity"),
    }
    report["smoke_checks"] = {
        "wrote_expected_samples": len(written) == len(DATASET_FILES),
        "all_samples_found": not coverage.get("missing_files"),
        "production_sample_ready": report.get("production_sample_ready") is True,
        "all_datasets_passed": report.get("summary", {}).get("failed") == 0,
        "warnings_blocked": report.get("summary", {}).get("warnings") == 0,
        "readiness_gate_sample_check_ok": sample_gate_check.get("ok") is True,
        "readiness_gate_has_no_errors": gate.get("status") != "failed",
    }
    if not all(report["smoke_checks"].values()):
        report["status"] = "failed"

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
