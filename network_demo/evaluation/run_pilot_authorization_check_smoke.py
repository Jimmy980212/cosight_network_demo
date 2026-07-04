from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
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

from network_demo.evaluation.run_pilot_authorization_check import run_check


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "pilot_authorization_check_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "pilot_authorization_check_smoke.md"
DEFAULT_AUTHORIZATION_PATH = (
    REPO_ROOT
    / "network_demo"
    / "docs"
    / "operator_onboarding_bundle_template"
    / "pilot_authorization.json"
)


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Pilot Authorization Check Smoke",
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


def _authorization_payload(operator_approved: bool = True) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    return {
        "schema_version": "noc_pilot_authorization.v1",
        "approval_id": "PILOT-AUTH-SMOKE-001",
        "approver": "NOC_CHANGE_MANAGER",
        "window_start": (now - timedelta(minutes=5)).isoformat(),
        "window_end": (now + timedelta(minutes=30)).isoformat(),
        "scope": {
            "environment": "controlled_pilot",
            "allowed_data_mode": "real_api",
            "allowed_handoff_mode": "real_api",
            "allowed_receipt_mode": "real_api",
            "allowed_scenarios": ["CASE-5G-SPEED-DROP-001"],
            "allowed_external_targets": [
                "operator_ticket_system",
                "operator_receipt_system",
            ],
            "allowed_action_modes": [
                "manual_only_high_risk",
                "automation_dry_run_only",
            ],
        },
        "safety_controls": {
            "operator_approved": operator_approved,
            "redaction_checked": True,
            "rollback_owner": "NOC_ROLLBACK_OWNER",
            "emergency_stop_contact": "NOC_BRIDGE",
        },
    }


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    default_template = run_check(
        authorization_path=DEFAULT_AUTHORIZATION_PATH,
        allow_external_submission=True,
        output_json=None,
        output_md=None,
    )
    with tempfile.TemporaryDirectory(prefix="network_demo_pilot_auth_") as temp_dir:
        temp_path = Path(temp_dir)
        approved_path = temp_path / "approved_authorization.json"
        approved_path.write_text(
            json.dumps(_authorization_payload(operator_approved=True), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        approved = run_check(
            authorization_path=approved_path,
            allow_external_submission=True,
            scenario_id="CASE-5G-SPEED-DROP-001",
            output_json=None,
            output_md=None,
        )
        unconfirmed = run_check(
            authorization_path=approved_path,
            allow_external_submission=False,
            scenario_id="CASE-5G-SPEED-DROP-001",
            output_json=None,
            output_md=None,
        )
        scenario_mismatch = run_check(
            authorization_path=approved_path,
            allow_external_submission=True,
            scenario_id="CASE-NOT-AUTHORIZED-999",
            output_json=None,
            output_md=None,
        )
        bom_unapproved_path = temp_path / "bom_unapproved_authorization.json"
        bom_unapproved_path.write_text(
            json.dumps(_authorization_payload(operator_approved=False), ensure_ascii=False, indent=2),
            encoding="utf-8-sig",
        )
        bom_unapproved = run_check(
            authorization_path=bom_unapproved_path,
            allow_external_submission=True,
            scenario_id="CASE-5G-SPEED-DROP-001",
            output_json=None,
            output_md=None,
        )
        missing_action_modes_path = temp_path / "missing_action_modes_authorization.json"
        missing_action_modes_payload = _authorization_payload(operator_approved=True)
        missing_action_modes_payload["scope"].pop("allowed_action_modes", None)
        missing_action_modes_path.write_text(
            json.dumps(missing_action_modes_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        missing_action_modes = run_check(
            authorization_path=missing_action_modes_path,
            allow_external_submission=True,
            scenario_id="CASE-5G-SPEED-DROP-001",
            output_json=None,
            output_md=None,
        )

    checks = {
        "default_template_authorization_blocked": (
            default_template.get("status") == "failed"
            and default_template.get("ready") is False
            and default_template.get("reason") == "pilot_authorization_missing"
            and set(default_template.get("missing_fields", []))
            == {
                "pilot_approval_id",
                "pilot_window_start",
                "pilot_window_end",
                "pilot_approver",
            }
        ),
        "default_scope_diagnostics_exposes_missing_authorization": (
            default_template.get("scope_diagnostics", {}).get("scope_ready") is False
            and default_template.get("scope_diagnostics", {}).get("external_submission_go_no_go") is False
            and bool(default_template.get("scope_diagnostics", {}).get("open_items"))
        ),
        "approved_authorization_ready": (
            approved.get("status") == "ok"
            and approved.get("ready") is True
            and approved.get("reason") == "operator_approved_pilot_window"
            and approved.get("scenario_id") == "CASE-5G-SPEED-DROP-001"
            and "manual_only_high_risk" in approved.get("scope", {}).get("allowed_action_modes", [])
            and "automation_dry_run_only" in approved.get("scope", {}).get("allowed_action_modes", [])
        ),
        "approved_scope_diagnostics_go_no_go_ready": (
            approved.get("scope_diagnostics", {}).get("scope_ready") is True
            and approved.get("scope_diagnostics", {}).get("external_submission_go_no_go") is True
            and approved.get("scope_diagnostics", {})
            .get("scope_checks", {})
            .get("scenario_authorized")
            is True
            and not approved.get("scope_diagnostics", {}).get("open_items")
        ),
        "external_submission_confirmation_required": (
            unconfirmed.get("status") == "failed"
            and unconfirmed.get("reason") == "external_submission_not_confirmed"
        ),
        "bom_unapproved_authorization_blocks_controls": (
            bom_unapproved.get("status") == "failed"
            and bom_unapproved.get("authorization_file", {}).get("status") == "ok"
            and bom_unapproved.get("reason") == "pilot_authorization_controls_not_approved"
            and "operator_approved_must_be_true" in bom_unapproved.get("errors", [])
        ),
        "scenario_scope_mismatch_blocks_authorization": (
            scenario_mismatch.get("status") == "failed"
            and scenario_mismatch.get("reason") == "pilot_authorization_controls_not_approved"
            and "scenario_not_authorized:CASE-NOT-AUTHORIZED-999" in scenario_mismatch.get("errors", [])
        ),
        "missing_action_modes_blocks_authorization": (
            missing_action_modes.get("status") == "failed"
            and missing_action_modes.get("reason") == "pilot_authorization_controls_not_approved"
            and any(
                str(error).startswith("allowed_action_modes_missing:")
                for error in missing_action_modes.get("errors", [])
            )
        ),
        "missing_action_modes_visible_in_scope_diagnostics": (
            missing_action_modes.get("scope_diagnostics", {})
            .get("scope_checks", {})
            .get("action_modes_authorized")
            is False
            and missing_action_modes.get("scope_diagnostics", {}).get("missing_action_modes")
            == ["automation_dry_run_only", "manual_only_high_risk"]
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "default_template_reason": default_template.get("reason"),
        "approved_reason": approved.get("reason"),
        "bom_unapproved_reason": bom_unapproved.get("reason"),
        "scenario_mismatch_reason": scenario_mismatch.get("reason"),
        "missing_action_modes_reason": missing_action_modes.get("reason"),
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
