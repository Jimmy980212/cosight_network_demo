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

from network_demo.evaluation.create_noc_receipt_contract import create_contract
from network_demo.evaluation.run_noc_receipt_contract_check import run_contract_check


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check_smoke.md"
DEFAULT_SAMPLE_PATH = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"
APPROVAL_REJECTED_SAMPLE = REPO_ROOT / "network_demo" / "data" / "noc_receipt_cases" / "approval_rejected.json"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Receipt Contract Check Smoke",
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


def _bad_missing_work_order_id(path: Path) -> None:
    payload = {
        "incident_id": "INC-BAD-RECEIPT",
        "source_system": "mock_bad_receipt",
        "captured_at": "2026-06-17 11:05:00",
        "work_order_receipts": [
            {
                "receipt_id": "R-WO-BAD-001",
                "external_ticket_id": "NOC-WO-BAD-001",
                "execution_status": "executed",
                "owner_acknowledgement": True,
            }
        ],
        "approval_receipts": [],
        "verification_receipts": [
            {
                "receipt_id": "R-VR-BAD-001",
                "checkpoint_id": "VERIFY-BAD-001",
                "result_state": "pass",
                "collected_at": "2026-06-17 11:06:00",
                "source_system": "mock_nms_kpi",
                "evidence_refs": ["KPI-BAD-001"],
            }
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _leaky_receipt(path: Path) -> None:
    payload = {
        "incident_id": "INC-LEAKY-RECEIPT",
        "source_system": "mock_receipt",
        "captured_at": "2026-06-17 11:05:00",
        "work_order_receipts": [
            {
                "receipt_id": "R-WO-LEAK-001",
                "work_order_id": "WO-LEAK-001",
                "external_ticket_id": "NOC-WO-LEAK-001",
                "execution_status": "executed",
                "owner_acknowledgement": True,
                "operator_email": "owner@example.com",
            }
        ],
        "approval_receipts": [],
        "verification_receipts": [],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    contract = create_contract()
    positive = run_contract_check(
        sample_path=DEFAULT_SAMPLE_PATH,
        require_redaction=True,
        require_closeout_ready=True,
        output_json=None,
        output_md=None,
    )
    grey_structural = run_contract_check(
        sample_path=APPROVAL_REJECTED_SAMPLE,
        require_redaction=True,
        require_closeout_ready=False,
        output_json=None,
        output_md=None,
    )
    grey_closeout = run_contract_check(
        sample_path=APPROVAL_REJECTED_SAMPLE,
        require_redaction=True,
        require_closeout_ready=True,
        output_json=None,
        output_md=None,
    )

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        bad_path = temp_path / "bad_receipts.json"
        leaky_path = temp_path / "leaky_receipts.json"
        _bad_missing_work_order_id(bad_path)
        _leaky_receipt(leaky_path)
        bad_missing_field = run_contract_check(
            sample_path=bad_path,
            require_redaction=False,
            require_closeout_ready=False,
            output_json=None,
            output_md=None,
        )
        leaky = run_contract_check(
            sample_path=leaky_path,
            require_redaction=True,
            require_closeout_ready=False,
            output_json=None,
            output_md=None,
        )
        copied_sample_dir = temp_path / "receipt_samples"
        copied_sample_dir.mkdir()
        shutil.copy2(DEFAULT_SAMPLE_PATH, copied_sample_dir / "noc_receipts.json")
        directory_positive = run_contract_check(
            sample_path=copied_sample_dir,
            require_redaction=True,
            require_closeout_ready=True,
            output_json=None,
            output_md=None,
        )

    checks = {
        "contract_generated": contract.get("status") == "ok",
        "default_sample_closeout_ready": positive.get("status") == "ok"
        and positive.get("closeout_ready") is True,
        "grey_receipt_structural_passes": grey_structural.get("status") == "ok"
        and grey_structural.get("contract_ready") is True
        and grey_structural.get("closeout_ready") is False,
        "grey_receipt_not_closeout_ready": grey_closeout.get("status") == "failed"
        and "closeout_ready_required_but_blocked" in grey_closeout.get("top_level_errors", []),
        "missing_required_field_blocked": bad_missing_field.get("status") == "failed",
        "redaction_leak_blocked": leaky.get("status") == "failed"
        and leaky.get("redaction", {}).get("finding_count", 0) > 0,
        "directory_sample_supported": directory_positive.get("status") == "ok"
        and directory_positive.get("closeout_ready") is True,
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "positive_summary": positive.get("summary", {}),
        "grey_closeout_blockers": [
            item.get("closeout_blockers", [])
            for item in grey_closeout.get("incidents", [])
        ],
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
