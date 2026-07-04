from __future__ import annotations

import json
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

from network_demo.evaluation.run_production_readiness_gate import run_gate


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "production_readiness_receipt_edge_case_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "production_readiness_receipt_edge_case_smoke.md"
DEFAULT_SAMPLE_PATH = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"
APPROVAL_REJECTED_SAMPLE = REPO_ROOT / "network_demo" / "data" / "noc_receipt_cases" / "approval_rejected.json"
SANITIZED_TEMP_RECEIPT_SAMPLE = "<temporary_receipt_sample>"


def _find_check(report: dict[str, Any], name: str) -> dict[str, Any]:
    return next((item for item in report.get("checks", []) if item.get("name") == name), {})


def _sanitize_evidence(value: Any) -> Any:
    if isinstance(value, str) and "network_demo_gate_receipt_edges_" in value:
        return SANITIZED_TEMP_RECEIPT_SAMPLE
    return value


def _receipt_summary(report: dict[str, Any]) -> dict[str, Any]:
    check = _find_check(report, "noc_receipt_contract_check")
    details = check.get("details", {}) if isinstance(check.get("details"), dict) else {}
    return {
        "gate_status": report.get("status"),
        "production_applicable": report.get("production_applicable"),
        "failed_errors": report.get("summary", {}).get("failed_errors"),
        "failed_warnings": report.get("summary", {}).get("failed_warnings"),
        "receipt_ok": check.get("ok"),
        "receipt_severity": check.get("severity"),
        "receipt_evidence": _sanitize_evidence(check.get("evidence")),
        "receipt_status": details.get("status"),
        "contract_ready": details.get("contract_ready"),
        "closeout_ready": details.get("closeout_ready"),
        "top_level_errors": details.get("top_level_errors", []),
        "redaction_finding_count": details.get("redaction", {}).get("finding_count"),
        "blocked_incidents": details.get("blocked_incidents", []),
    }


def _case(name: str, expected: str, report: dict[str, Any], ok: bool) -> dict[str, Any]:
    return {
        "case": name,
        "status": "ok" if ok else "failed",
        "expected": expected,
        "readiness_gate": _receipt_summary(report),
    }


def _bad_missing_work_order_id(path: Path) -> None:
    payload = {
        "incident_id": "INC-GATE-BAD-RECEIPT",
        "source_system": "mock_bad_receipt",
        "captured_at": "2026-06-17 11:05:00",
        "work_order_receipts": [
            {
                "receipt_id": "R-WO-GATE-BAD-001",
                "external_ticket_id": "NOC-WO-GATE-BAD-001",
                "execution_status": "executed",
                "owner_acknowledgement": True,
            }
        ],
        "approval_receipts": [],
        "verification_receipts": [],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _leaky_receipt(path: Path) -> None:
    payload = {
        "incident_id": "INC-GATE-LEAKY-RECEIPT",
        "source_system": "mock_receipt",
        "captured_at": "2026-06-17 11:05:00",
        "work_order_receipts": [
            {
                "receipt_id": "R-WO-GATE-LEAK-001",
                "work_order_id": "WO-GATE-LEAK-001",
                "external_ticket_id": "NOC-WO-GATE-LEAK-001",
                "execution_status": "executed",
                "owner_acknowledgement": True,
                "operator_email": "noc.owner@example.com",
            }
        ],
        "approval_receipts": [],
        "verification_receipts": [],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Production Readiness Receipt Edge Case Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- case_count: `{report.get('case_count')}`",
        f"- failed_cases: `{report.get('failed_cases')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Cases", ""])
    for item in report.get("cases", []):
        gate = item.get("readiness_gate", {})
        lines.append(
            f"- `{item.get('case')}`: status=`{item.get('status')}`, "
            f"gate=`{gate.get('gate_status')}`, receipt_ok=`{gate.get('receipt_ok')}`"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    missing_required = run_gate(
        output_json=None,
        output_md=None,
        include_sample_smoke_artifacts=False,
        require_receipt_sample=True,
    )
    missing_check = _find_check(missing_required, "noc_receipt_contract_check")
    missing_case = _case(
        "missing_required_receipt_sample_blocks_gate",
        "gate fails when --require-receipt-sample is set without a receipt sample",
        missing_required,
        missing_required.get("status") == "failed"
        and missing_check.get("ok") is False
        and missing_check.get("severity") == "error"
        and int(missing_required.get("summary", {}).get("failed_errors") or 0) >= 1,
    )

    valid_required = run_gate(
        output_json=None,
        output_md=None,
        include_sample_smoke_artifacts=False,
        receipt_sample_path=DEFAULT_SAMPLE_PATH,
        require_receipt_sample=True,
    )
    valid_check = _find_check(valid_required, "noc_receipt_contract_check")
    valid_case = _case(
        "valid_required_receipt_sample_passes_gate_receipt_check",
        "valid closeout-ready receipts satisfy the gate receipt check without creating hard errors",
        valid_required,
        valid_required.get("status") == "warning"
        and valid_check.get("ok") is True
        and int(valid_required.get("summary", {}).get("failed_errors") or 0) == 0,
    )

    with tempfile.TemporaryDirectory(prefix="network_demo_gate_receipt_edges_") as temp_dir:
        temp_path = Path(temp_dir)
        bad_path = temp_path / "bad_receipts.json"
        leaky_path = temp_path / "leaky_receipts.json"
        _bad_missing_work_order_id(bad_path)
        _leaky_receipt(leaky_path)

        bad_contract = run_gate(
            output_json=None,
            output_md=None,
            include_sample_smoke_artifacts=False,
            receipt_sample_path=bad_path,
            require_receipt_sample=True,
            require_receipt_redaction=False,
            require_receipt_closeout_ready=False,
        )
        bad_summary = _receipt_summary(bad_contract)
        bad_case = _case(
            "bad_receipt_contract_blocks_gate",
            "gate fails when the provided receipt sample violates the receipt contract",
            bad_contract,
            bad_contract.get("status") == "failed"
            and bad_summary.get("receipt_ok") is False
            and bad_summary.get("receipt_status") == "failed"
            and bad_summary.get("contract_ready") is False,
        )

        leaky_contract = run_gate(
            output_json=None,
            output_md=None,
            include_sample_smoke_artifacts=False,
            receipt_sample_path=leaky_path,
            require_receipt_sample=True,
            require_receipt_redaction=True,
            require_receipt_closeout_ready=False,
        )
        leaky_summary = _receipt_summary(leaky_contract)
        leaky_case = _case(
            "receipt_redaction_leak_blocks_gate",
            "gate fails when external receipt samples leak email or secret-like content",
            leaky_contract,
            leaky_contract.get("status") == "failed"
            and leaky_summary.get("receipt_ok") is False
            and int(leaky_summary.get("redaction_finding_count") or 0) > 0,
        )

    grey_closeout = run_gate(
        output_json=None,
        output_md=None,
        include_sample_smoke_artifacts=False,
        receipt_sample_path=APPROVAL_REJECTED_SAMPLE,
        require_receipt_sample=True,
        require_receipt_redaction=True,
        require_receipt_closeout_ready=True,
    )
    grey_summary = _receipt_summary(grey_closeout)
    grey_case = _case(
        "grey_receipt_not_closeout_ready_blocks_gate",
        "gate fails when structurally valid grey-state receipts are not closeout-ready",
        grey_closeout,
        grey_closeout.get("status") == "failed"
        and grey_summary.get("receipt_ok") is False
        and "closeout_ready_required_but_blocked" in grey_summary.get("top_level_errors", []),
    )

    redaction_skip = run_gate(
        output_json=None,
        output_md=None,
        include_sample_smoke_artifacts=False,
        receipt_sample_path=DEFAULT_SAMPLE_PATH,
        require_receipt_sample=True,
        require_receipt_redaction=False,
        require_receipt_closeout_ready=True,
    )
    redaction_gate_check = _find_check(redaction_skip, "receipt_redaction_gate_enabled")
    redaction_skip_case = _case(
        "receipt_redaction_skip_blocks_production_gate",
        "gate fails when receipt redaction scanning is disabled",
        redaction_skip,
        redaction_skip.get("status") == "failed"
        and redaction_gate_check.get("ok") is False
        and redaction_gate_check.get("severity") == "error"
        and redaction_skip.get("production_applicable") is False,
    )

    closeout_skip = run_gate(
        output_json=None,
        output_md=None,
        include_sample_smoke_artifacts=False,
        receipt_sample_path=DEFAULT_SAMPLE_PATH,
        require_receipt_sample=True,
        require_receipt_redaction=True,
        require_receipt_closeout_ready=False,
    )
    closeout_gate_check = _find_check(closeout_skip, "receipt_closeout_gate_enabled")
    closeout_skip_case = _case(
        "receipt_closeout_skip_blocks_production_gate",
        "gate fails when closeout-ready receipt validation is disabled",
        closeout_skip,
        closeout_skip.get("status") == "failed"
        and closeout_gate_check.get("ok") is False
        and closeout_gate_check.get("severity") == "error"
        and closeout_skip.get("production_applicable") is False,
    )

    cases = [
        missing_case,
        valid_case,
        bad_case,
        leaky_case,
        grey_case,
        redaction_skip_case,
        closeout_skip_case,
    ]
    failed_cases = [item["case"] for item in cases if item.get("status") != "ok"]
    checks = {
        item["case"]: item.get("status") == "ok"
        for item in cases
    }
    report = {
        "status": "ok" if not failed_cases else "failed",
        "case_count": len(cases),
        "failed_cases": failed_cases,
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
