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

from network_demo.evaluation.create_noc_pilot_rehearsal_bundle import create_rehearsal_bundle
from network_demo.evaluation.run_controlled_pilot_acceptance import run_acceptance


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_acceptance_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_acceptance_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Controlled NOC Pilot Acceptance Smoke",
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
                "approval_id": "PILOT-ACCEPTANCE-SMOKE-001",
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


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    default_acceptance = run_acceptance(output_json=None, output_md=None)

    with tempfile.TemporaryDirectory(prefix="network_demo_controlled_acceptance_") as temp_dir:
        root = Path(temp_dir)
        bundle_dir = root / "rehearsal_bundle"
        create_rehearsal_bundle(
            output_dir=bundle_dir,
            force=True,
            output_json=None,
            output_md=None,
        )
        rehearsal_acceptance = run_acceptance(
            bundle_dir=bundle_dir,
            profile=bundle_dir / "operator_noc_profile.env.json",
            sample_dir=bundle_dir / "samples",
            receipt_sample_path=bundle_dir / "receipts" / "noc_receipts.json",
            pilot_authorization_path=bundle_dir / "pilot_authorization.json",
            output_json=None,
            output_md=None,
        )
        authorization_only = root / "approved_authorization.json"
        _approved_authorization(authorization_only)
        approved_authorization_acceptance = run_acceptance(
            bundle_dir=root / "missing_operator_bundle",
            profile=root / "profiles" / "operator_noc_profile.json",
            sample_dir=root / "samples",
            receipt_sample_path=root / "receipts" / "noc_receipts.json",
            pilot_authorization_path=authorization_only,
            output_json=None,
            output_md=None,
        )
        blocked_demo_acceptance = run_acceptance(
            bundle_dir=bundle_dir,
            profile=bundle_dir / "operator_noc_profile.env.json",
            sample_dir=bundle_dir / "samples",
            receipt_sample_path=bundle_dir / "receipts" / "noc_receipts.json",
            pilot_authorization_path=bundle_dir / "pilot_authorization.json",
            run_demo=True,
            allow_external_submission=False,
            output_json=None,
            output_md=None,
        )

    checks = {
        "default_waits_for_operator_evidence": (
            default_acceptance.get("status") == "waiting_for_operator_evidence"
            and default_acceptance.get("ready") is False
        ),
        "default_tracks_required_operator_inputs": {
            "real_operator_profile",
            "operator_sample_mapping",
            "noc_receipt_contract_check",
        }.issubset(set(default_acceptance.get("blocking_items", []))),
        "default_includes_operator_evidence_gap_report": (
            default_acceptance.get("operator_evidence_audit", {}).get("status")
            == "needs_operator_evidence"
            and default_acceptance.get("operator_evidence_audit", {}).get("ready") is False
            and bool(default_acceptance.get("operator_evidence_audit", {}).get("dataset_open_items"))
        ),
        "default_gap_report_has_category_owner_remediation": any(
            item.get("name") == "profile"
            and item.get("owner_hint")
            and item.get("remediation")
            and "profile_missing" in item.get("open_items", [])
            for item in default_acceptance.get("operator_evidence_audit", {}).get(
                "category_gaps", []
            )
            if isinstance(item, dict)
        ),
        "default_gap_report_lists_sample_candidates": any(
            item.get("file") == "kpi_samples.json"
            and item.get("source_hint")
            and item.get("expected_candidates")
            and "sample_file_missing" in item.get("open_items", [])
            for item in default_acceptance.get("operator_evidence_audit", {}).get(
                "dataset_open_items", []
            )
            if isinstance(item, dict)
        ),
        "default_gap_report_preserves_owner_action_queue": any(
            item.get("category") == "sample_payloads"
            and "run_operator_data_contract_check.py"
            in str(item.get("recommended_validation", ""))
            and {"kpi_samples.json", "alarm_events.json"}.issubset(
                set(item.get("dataset_files", []))
            )
            for item in default_acceptance.get("operator_evidence_audit", {}).get(
                "owner_action_queue", []
            )
            if isinstance(item, dict)
        ),
        "default_exposes_top_level_owner_action_queue": (
            bool(default_acceptance.get("owner_action_queue"))
            and default_acceptance.get("owner_action_queue")
            == default_acceptance.get("operator_evidence_audit", {}).get(
                "owner_action_queue", []
            )
            and default_acceptance.get("owner_action_queue_count")
            == len(default_acceptance.get("owner_action_queue", []))
            and default_acceptance.get("operator_evidence_status")
            == default_acceptance.get("operator_evidence_audit", {}).get("status")
            and default_acceptance.get("operator_evidence_ready") is False
        ),
        "default_top_level_gap_summary_counts_missing_inputs": (
            default_acceptance.get("operator_evidence_gap_summary", {}).get(
                "category_gap_count", 0
            )
            >= 4
            and default_acceptance.get("operator_evidence_gap_summary", {}).get(
                "dataset_gap_count", 0
            )
            >= 8
            and "profile_missing"
            in default_acceptance.get("operator_evidence_gap_summary", {}).get(
                "blocking_items", []
            )
        ),
        "default_gap_report_requires_noc_expert_feedback": any(
            item.get("name") == "noc_expert_feedback"
            and "expert_feedback_missing" in item.get("open_items", [])
            and "run_noc_expert_feedback_audit.py"
            in str(
                next(
                    (
                        action.get("recommended_validation", "")
                        for action in default_acceptance.get("operator_evidence_audit", {}).get(
                            "owner_action_queue", []
                        )
                        if isinstance(action, dict)
                        and action.get("category") == "noc_expert_feedback"
                    ),
                    "",
                )
            )
            for item in default_acceptance.get("operator_evidence_audit", {}).get(
                "category_gaps", []
            )
            if isinstance(item, dict)
        ),
        "default_keeps_production_false": (
            default_acceptance.get("production_applicable") is False
            and default_acceptance.get("controlled_pilot_ready") is False
            and default_acceptance.get("pilot_preflight_ready") is False
        ),
        "baseline_gate_still_rehearsal_ready": (
            default_acceptance.get("baseline_gate", {}).get("rehearsal_ready") is True
        ),
        "rehearsal_bundle_not_accepted_as_production": (
            rehearsal_acceptance.get("status") == "waiting_for_operator_evidence"
            and rehearsal_acceptance.get("production_applicable") is False
            and rehearsal_acceptance.get("pilot_authorization_check", {}).get("ready") is True
            and rehearsal_acceptance.get("pilot_authorization_check", {})
            .get("scope_diagnostics", {})
            .get("scope_ready")
            is True
            and rehearsal_acceptance.get("operator_evidence_audit", {}).get("ready") is False
        ),
        "approved_authorization_alone_not_enough": (
            approved_authorization_acceptance.get("pilot_authorization_check", {}).get("ready") is True
            and approved_authorization_acceptance.get("pilot_authorization_check", {})
            .get("scope_diagnostics", {})
            .get("external_submission_go_no_go")
            is True
            and approved_authorization_acceptance.get("production_applicable") is False
            and approved_authorization_acceptance.get("ready") is False
        ),
        "run_demo_requires_external_submission_confirmation": (
            blocked_demo_acceptance.get("status") == "waiting_for_operator_evidence"
            and blocked_demo_acceptance.get("evidence_pack", {})
            .get("production_like_demo", {})
            .get("reason")
            == "external_submission_not_confirmed"
            and "external_submission_not_confirmed"
            in blocked_demo_acceptance.get("blocking_items", [])
        ),
        "acceptance_report_has_go_no_go_checks": {
            "baseline_rehearsal_ready",
            "strict_gate_production_applicable",
            "pilot_authorization_ready",
            "evidence_pack_production_applicable",
            "operator_evidence_intake_ready",
            "safety_controls_ready",
        }.issubset(set(default_acceptance.get("acceptance_checks", {}).keys())),
        "acceptance_report_exposes_authorization_scope": (
            isinstance(default_acceptance.get("pilot_authorization_check", {}).get("scope_diagnostics"), dict)
            and isinstance(default_acceptance.get("evidence_pack", {}).get("pilot_authorization_scope"), dict)
            and default_acceptance.get("pilot_authorization_check", {})
            .get("scope_diagnostics", {})
            .get("scope_ready")
            is False
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "default_status": default_acceptance.get("status"),
        "rehearsal_status": rehearsal_acceptance.get("status"),
        "approved_authorization_status": approved_authorization_acceptance.get("status"),
        "blocked_demo_status": blocked_demo_acceptance.get("status"),
        "default_owner_action_queue": [
            item.get("category")
            for item in default_acceptance.get("operator_evidence_audit", {}).get(
                "owner_action_queue", []
            )
            if isinstance(item, dict)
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
