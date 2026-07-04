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

from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.create_noc_pilot_rehearsal_bundle import create_rehearsal_bundle
from network_demo.evaluation.run_controlled_pilot_preflight import run_preflight


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_preflight_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_preflight_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Controlled NOC Pilot Preflight Smoke",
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


def _approved_authorization(path: Path) -> None:
    now = datetime.now(timezone.utc)
    path.write_text(
        json.dumps(
            {
                "schema_version": "noc_pilot_authorization.v1",
                "approval_id": "PILOT-PREFLIGHT-SMOKE-001",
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
                    "operator_approved": True,
                    "redaction_checked": True,
                    "rollback_owner": "NOC_ROLLBACK_OWNER",
                    "emergency_stop_contact": "NOC_BRIDGE",
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def _command_names(report: dict[str, Any], group: str) -> set[str]:
    return {
        str(item.get("name"))
        for item in report.get("next_commands", {}).get(group, [])
        if isinstance(item, dict)
    }


def _hard_stop(report: dict[str, Any], name: str) -> dict[str, Any]:
    for item in report.get("hard_stops", []):
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return {}


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    default_preflight = run_preflight(output_json=None, output_md=None)

    with tempfile.TemporaryDirectory(prefix="network_demo_controlled_preflight_") as temp_dir:
        root = Path(temp_dir)
        bundle_dir = root / "rehearsal_bundle"
        create_rehearsal_bundle(
            output_dir=bundle_dir,
            force=True,
            output_json=None,
            output_md=None,
        )
        rehearsal_preflight = run_preflight(
            bundle_dir=bundle_dir,
            profile=bundle_dir / "operator_noc_profile.env.json",
            sample_dir=bundle_dir / "samples",
            receipt_sample_path=bundle_dir / "receipts" / "noc_receipts.json",
            pilot_authorization_path=bundle_dir / "pilot_authorization.json",
            output_json=None,
            output_md=None,
        )

        authorization_path = root / "approved_authorization.json"
        _approved_authorization(authorization_path)
        authorization_only_preflight = run_preflight(
            bundle_dir=root / "missing_operator_bundle",
            profile=root / "profiles" / "operator_noc_profile.json",
            sample_dir=root / "samples",
            receipt_sample_path=root / "receipts" / "noc_receipts.json",
            pilot_authorization_path=authorization_path,
            output_json=None,
            output_md=None,
        )

    default_run_now = _command_names(default_preflight, "run_now")
    default_blocked = _command_names(default_preflight, "blocked_until_ready")
    dataset_files = {
        item.get("file")
        for item in default_preflight.get("required_dataset_checklist", [])
        if isinstance(item, dict)
    }
    hard_stop_names = {
        item.get("name")
        for item in default_preflight.get("hard_stops", [])
        if isinstance(item, dict)
    }
    checks = {
        "default_preflight_generated": (
            default_preflight.get("schema_version") == "controlled_pilot_preflight.v1"
            and default_preflight.get("status") == "waiting_for_operator_evidence"
        ),
        "default_is_read_only_and_non_submitting": (
            default_preflight.get("external_submission_performed") is False
            and default_preflight.get("safe_to_run_external_submission") is False
            and default_preflight.get("safety_boundary", {}).get("read_only_preflight") is True
        ),
        "default_keeps_production_false": (
            default_preflight.get("production_applicable") is False
            and default_preflight.get("ready_for_controlled_pilot_execution") is False
        ),
        "baseline_rehearsal_ready_but_strict_gate_blocked": (
            default_preflight.get("readiness_checks", {}).get("baseline_rehearsal_ready") is True
            and default_preflight.get("readiness_checks", {}).get("strict_production_gate_ready") is False
            and "real_operator_profile"
            in (
                default_preflight.get("strict_gate", {}).get("failed_errors", [])
                + default_preflight.get("strict_gate", {}).get("failed_warnings", [])
            )
        ),
        "exposes_expected_hard_stops": {
            "operator_manifest",
            "real_operator_profile",
            "endpoint_reachability",
            "operator_payload_samples",
            "sample_redaction",
            "external_noc_receipts",
            "operator_approved_noc_expert_feedback",
            "pilot_authorization",
            "strict_production_gate",
            "production_evidence_pack",
        }.issubset(hard_stop_names),
        "hard_stops_include_owner_and_validation": all(
            _hard_stop(default_preflight, name).get("owner_hint")
            and _hard_stop(default_preflight, name).get("validation_command")
            for name in (
                "real_operator_profile",
                "operator_payload_samples",
                "external_noc_receipts",
                "operator_approved_noc_expert_feedback",
                "pilot_authorization",
            )
        ),
        "owner_action_queue_present": any(
            item.get("category") == "sample_payloads"
            and "run_operator_data_contract_check.py" in str(item.get("recommended_validation", ""))
            for item in default_preflight.get("owner_action_queue", [])
            if isinstance(item, dict)
        ),
        "dataset_checklist_complete": (
            len(dataset_files) == len(DATASET_FILES)
            and dataset_files == set(DATASET_FILES)
        ),
        "commands_split_run_now_from_blocked": (
            {"controlled_pilot_preflight", "operator_evidence_intake_audit", "pilot_authorization_check"}
            .issubset(default_run_now)
            and {"strict_production_gate", "controlled_pilot_acceptance", "external_submission_demo"}
            .issubset(default_blocked)
        ),
        "blocked_commands_require_external_readiness": any(
            item.get("name") == "external_submission_demo"
            and "production_applicability_blockers_cleared" in item.get("requires", [])
            and "--allow-external-submission" in item.get("command", "")
            for item in default_preflight.get("next_commands", {}).get("blocked_until_ready", [])
            if isinstance(item, dict)
        ),
        "commands_carry_expert_feedback_path": (
            any(
                item.get("name") == "controlled_pilot_preflight"
                and "--expert-feedback-path" in item.get("command", "")
                for item in default_preflight.get("next_commands", {}).get("run_now", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "operator_evidence_intake_audit"
                and "--expert-feedback-path" in item.get("command", "")
                for item in default_preflight.get("next_commands", {}).get("run_now", [])
                if isinstance(item, dict)
            )
            and any(
                item.get("name") == "controlled_pilot_acceptance"
                and "operator_approved_noc_expert_feedback" in item.get("requires", [])
                and "--expert-feedback-path" in item.get("command", "")
                for item in default_preflight.get("next_commands", {}).get("blocked_until_ready", [])
                if isinstance(item, dict)
            )
        ),
        "rehearsal_bundle_not_production_evidence": (
            rehearsal_preflight.get("status") == "waiting_for_operator_evidence"
            and rehearsal_preflight.get("production_applicable") is False
            and rehearsal_preflight.get("pilot_authorization_check", {}).get("ready") is True
            and rehearsal_preflight.get("pilot_authorization_check", {})
            .get("scope_diagnostics", {})
            .get("scope_ready")
            is True
            and rehearsal_preflight.get("operator_evidence_audit", {}).get("ready") is False
        ),
        "approved_authorization_alone_not_enough": (
            authorization_only_preflight.get("pilot_authorization_check", {}).get("ready") is True
            and authorization_only_preflight.get("pilot_authorization_check", {})
            .get("scope_diagnostics", {})
            .get("external_submission_go_no_go")
            is True
            and authorization_only_preflight.get("production_applicable") is False
            and authorization_only_preflight.get("ready_for_controlled_pilot_execution") is False
        ),
        "evidence_pack_skips_demo": (
            default_preflight.get("readiness_checks", {}).get("evidence_pack_did_not_run_demo") is True
            and default_preflight.get("evidence_pack", {})
            .get("production_like_demo", {})
            .get("status")
            == "skipped"
        ),
        "safety_boundary_is_explicit": (
            default_preflight.get("safety_boundary", {}).get(
                "external_submission_requires_operator_authorization"
            )
            is True
            and default_preflight.get("safety_boundary", {}).get(
                "external_submission_requires_controlled_pilot_acceptance"
            )
            is True
            and default_preflight.get("safety_boundary", {}).get(
                "high_risk_actions_remain_manual_or_dry_run"
            )
            is True
            and default_preflight.get("safety_boundary", {}).get(
                "rehearsal_bundle_is_not_production_evidence"
            )
            is True
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "default_status": default_preflight.get("status"),
        "default_production_applicable": default_preflight.get("production_applicable"),
        "default_safe_to_run_external_submission": default_preflight.get(
            "safe_to_run_external_submission"
        ),
        "rehearsal_status": rehearsal_preflight.get("status"),
        "authorization_only_status": authorization_only_preflight.get("status"),
        "hard_stop_count": len(default_preflight.get("hard_stops", [])),
        "dataset_count": len(default_preflight.get("required_dataset_checklist", [])),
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
