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
from network_demo.evaluation.run_noc_pilot_evidence_pack import run_evidence_pack


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_pack_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_pack_smoke.md"


def _commands_by_name(report: dict[str, Any]) -> dict[str, str]:
    return {
        str(item.get("name")): str(item.get("command", ""))
        for item in report.get("validation_commands", [])
        if isinstance(item, dict)
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Pilot Evidence Pack Smoke",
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
    evidence = run_evidence_pack()
    redaction_skip = run_evidence_pack(
        require_redaction=False,
        output_json=None,
        output_md=None,
    )
    receipt_closeout_skip = run_evidence_pack(
        require_receipt_closeout_ready=False,
        output_json=None,
        output_md=None,
    )
    with tempfile.TemporaryDirectory(prefix="network_demo_external_submission_") as temp_dir:
        fake_profile = Path(temp_dir) / "operator_noc_profile.json"
        fake_profile.write_text(
            (REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_noc_profile.example.json").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        unconfirmed_demo = run_evidence_pack(
            profile=fake_profile,
            run_demo=True,
            allow_external_submission=False,
            output_json=None,
            output_md=None,
        )
        missing_authorization_demo = run_evidence_pack(
            profile=fake_profile,
            run_demo=True,
            allow_external_submission=True,
            output_json=None,
            output_md=None,
        )
        bundle_dir = Path(temp_dir) / "operator_bundle"
        bundle_dir.mkdir()
        bundle_profile = bundle_dir / "operator_noc_profile.json"
        bundle_profile.write_text(fake_profile.read_text(encoding="utf-8"), encoding="utf-8")
        placeholder_authorization = bundle_dir / "pilot_authorization.json"
        placeholder_authorization.write_text(
            json.dumps(
                {
                    "schema_version": "noc_pilot_authorization.v1",
                    "approval_id": "REPLACE_WITH_APPROVED_CHANGE_OR_PILOT_ID",
                    "approver": "REPLACE_WITH_OPERATOR_APPROVER_OR_APPROVAL_GROUP",
                    "window_start": "REPLACE_WITH_TIMEZONE_AWARE_ISO8601_START",
                    "window_end": "REPLACE_WITH_TIMEZONE_AWARE_ISO8601_END",
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        placeholder_authorization_demo = run_evidence_pack(
            bundle_dir=bundle_dir,
            run_demo=True,
            allow_external_submission=True,
            output_json=None,
            output_md=None,
        )
        active_window_start = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        active_window_end = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        unapproved_bundle_dir = Path(temp_dir) / "unapproved_operator_bundle"
        unapproved_bundle_dir.mkdir()
        (unapproved_bundle_dir / "operator_noc_profile.json").write_text(
            fake_profile.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (unapproved_bundle_dir / "pilot_authorization.json").write_text(
            json.dumps(
                {
                    "schema_version": "noc_pilot_authorization.v1",
                    "approval_id": "PILOT-APPROVAL-001",
                    "approver": "NOC_CHANGE_MANAGER",
                    "window_start": active_window_start,
                    "window_end": active_window_end,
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
                    },
                    "safety_controls": {
                        "operator_approved": False,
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
        unapproved_authorization_demo = run_evidence_pack(
            bundle_dir=unapproved_bundle_dir,
            run_demo=True,
            allow_external_submission=True,
            output_json=None,
            output_md=None,
        )
        bom_bundle_dir = Path(temp_dir) / "bom_operator_bundle"
        bom_bundle_dir.mkdir()
        (bom_bundle_dir / "operator_noc_profile.json").write_text(
            fake_profile.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (bom_bundle_dir / "pilot_authorization.json").write_text(
            json.dumps(
                {
                    "schema_version": "noc_pilot_authorization.v1",
                    "approval_id": "PILOT-APPROVAL-BOM-001",
                    "approver": "NOC_CHANGE_MANAGER",
                    "window_start": active_window_start,
                    "window_end": active_window_end,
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
                    },
                    "safety_controls": {
                        "operator_approved": False,
                        "redaction_checked": True,
                        "rollback_owner": "NOC_ROLLBACK_OWNER",
                        "emergency_stop_contact": "NOC_BRIDGE",
                    },
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8-sig",
        )
        bom_authorization_demo = run_evidence_pack(
            bundle_dir=bom_bundle_dir,
            run_demo=True,
            allow_external_submission=True,
            output_json=None,
            output_md=None,
        )
    commands = _commands_by_name(evidence)
    command_names = set(commands)

    with tempfile.TemporaryDirectory(prefix="network_demo_evidence_paths_") as temp_dir:
        root = Path(temp_dir)
        custom_bundle = root / "operator_bundle"
        custom_profile = root / "profiles" / "operator_noc_profile.json"
        custom_samples = root / "payloads"
        custom_receipts = root / "receipts" / "noc_receipts.json"
        custom_evidence = run_evidence_pack(
            bundle_dir=custom_bundle,
            profile=custom_profile,
            sample_dir=custom_samples,
            receipt_sample_path=custom_receipts,
            output_json=None,
            output_md=None,
        )
    custom_commands = _commands_by_name(custom_evidence)
    custom_bundle_text = str(custom_bundle.resolve())
    custom_profile_text = str(custom_profile)
    custom_samples_text = str(custom_samples)
    custom_receipts_text = str(custom_receipts)
    evidence_pack_command = commands.get("noc_pilot_evidence_pack", "")
    evidence_pack_uses_authorization_file = "--pilot-authorization-path" in evidence_pack_command
    evidence_pack_uses_authorization_flags = (
        "--pilot-approval-id" in evidence_pack_command
        and "--pilot-window-start" in evidence_pack_command
        and "--pilot-window-end" in evidence_pack_command
        and "--pilot-approver" in evidence_pack_command
    )
    contract_check = evidence.get("contract_check", {})
    contract_gap = contract_check.get("external_sample_gap", {})
    authorization_scope = evidence.get("pilot_authorization_scope", {})
    required_dataset_count = len(DATASET_FILES)

    checks = {
        "evidence_pack_generated": evidence.get("status") == "ready_for_operator_handoff",
        "keeps_production_false_without_operator_inputs": evidence.get("production_applicable") is False,
        "includes_pilot_authorization_scope_diagnostics": (
            isinstance(authorization_scope, dict)
            and authorization_scope.get("scope_ready") is False
            and authorization_scope.get("requested_scenario_id") == "CASE-5G-SPEED-DROP-001"
            and "operator_ticket_system"
            in authorization_scope.get("requested_scope", {}).get("required_external_targets", [])
            and "manual_only_high_risk"
            in authorization_scope.get("requested_scope", {}).get("required_action_modes", [])
        ),
        "tracks_bundle_blockers": "profile_missing" in evidence.get("blocking_items", []),
        "tracks_contract_blocker": "operator_data_contract_check_not_ready" in evidence.get("blocking_items", []),
        "tracks_receipt_contract_blocker": "noc_receipt_contract_check_not_ready" in evidence.get("blocking_items", []),
        "missing_operator_samples_expose_required_files": (
            contract_check.get("status") == "missing"
            and len(contract_check.get("missing_files", [])) >= required_dataset_count
            and set(DATASET_FILES).issubset(set(contract_check.get("missing_files", [])))
        ),
        "missing_operator_samples_expose_failed_dataset_details": (
            len(contract_check.get("failed_dataset_details", [])) >= required_dataset_count
            and all(
                "missing_file" in item.get("failure_categories", [])
                for item in contract_check.get("failed_dataset_details", [])[:required_dataset_count]
                if isinstance(item, dict)
            )
        ),
        "missing_operator_samples_expose_failure_category_counts": (
            int(contract_check.get("failure_category_counts", {}).get("missing_file") or 0)
            >= required_dataset_count
        ),
        "contract_diagnostics_declares_evidence_boundary": (
            contract_check.get("contract_check_ready") is False
            and contract_check.get("readiness_scope") == "external_sample_missing"
            and bool(contract_check.get("evidence_boundary_note"))
        ),
        "contract_not_production_evidence_without_operator_samples": (
            contract_check.get("production_evidence") is False
        ),
        "contract_external_sample_gap_blocks_readiness": (
            contract_check.get("external_sample_ready") is False
            and "sample_dir_missing" in contract_gap.get("open_items", [])
            and "operator_sample_payloads_not_ready" in contract_gap.get("open_items", [])
        ),
        "contract_boundary_exposes_sample_quality_summary": (
            isinstance(contract_gap.get("quality_summary"), dict)
            and isinstance(contract_gap.get("quality_open_items"), list)
        ),
        "includes_bundle_profile_summary": isinstance(evidence.get("bundle_check", {}).get("profile"), dict),
        "includes_bundle_sample_summary": isinstance(evidence.get("bundle_check", {}).get("samples"), dict),
        "includes_bundle_sample_quality_summary": isinstance(
            evidence.get("bundle_check", {}).get("samples", {}).get("quality_summary"),
            dict,
        ),
        "includes_bundle_receipt_summary": isinstance(evidence.get("bundle_check", {}).get("receipts"), dict),
        "includes_bundle_readiness_failed_checks": bool(
            evidence.get("bundle_check", {}).get("readiness_gate", {}).get("failed_checks")
        ),
        "includes_contract_check_command": "operator_data_contract_check" in command_names,
        "includes_receipt_contract_check_command": "noc_receipt_contract_check" in command_names,
        "includes_receipt_gate_edge_smoke_command": (
            "production_readiness_receipt_edge_case_smoke" in command_names
        ),
        "includes_pilot_authorization_check_command": "pilot_authorization_check" in command_names,
        "includes_evidence_pack_command": "noc_pilot_evidence_pack" in command_names,
        "includes_production_demo_command": "production_like_demo" in command_names,
        "evidence_pack_command_confirms_external_submission": (
            "--allow-external-submission" in commands.get("noc_pilot_evidence_pack", "")
        ),
        "evidence_pack_command_includes_pilot_authorization_metadata": (
            evidence_pack_uses_authorization_file or evidence_pack_uses_authorization_flags
        ),
        "evidence_pack_command_accepts_pilot_authorization_file": (
            evidence_pack_uses_authorization_file
        ),
        "custom_paths_propagate_to_validation_commands": (
            custom_bundle_text in custom_commands.get("validate_bundle", "")
            and custom_bundle_text in custom_commands.get("noc_pilot_evidence_pack", "")
            and custom_profile_text in custom_commands.get("production_readiness_gate", "")
            and custom_profile_text in custom_commands.get("production_like_demo", "")
            and custom_profile_text in custom_commands.get("noc_pilot_evidence_pack", "")
            and custom_samples_text in custom_commands.get("operator_data_contract_check", "")
            and custom_samples_text in custom_commands.get("production_readiness_gate", "")
            and custom_samples_text in custom_commands.get("noc_pilot_evidence_pack", "")
            and custom_receipts_text in custom_commands.get("noc_receipt_contract_check", "")
            and custom_receipts_text in custom_commands.get("production_readiness_gate", "")
            and custom_receipts_text in custom_commands.get("noc_pilot_evidence_pack", "")
            and custom_bundle_text in custom_commands.get("pilot_authorization_check", "")
        ),
        "demo_skipped_by_default": (
            evidence.get("production_like_demo", {}).get("status") == "skipped"
            and evidence.get("production_like_demo", {}).get("ready") is False
            and evidence.get("production_like_demo", {}).get("required") is False
            and evidence.get("production_like_demo", {}).get("reason") == "run_demo_not_requested"
        ),
        "run_demo_requires_external_submission_confirmation": (
            unconfirmed_demo.get("production_applicable") is False
            and unconfirmed_demo.get("status") == "production_like_demo_blocked"
            and unconfirmed_demo.get("production_like_demo", {}).get("status") == "blocked"
            and unconfirmed_demo.get("production_like_demo", {}).get("ready") is False
            and unconfirmed_demo.get("production_like_demo", {}).get("required") is True
            and unconfirmed_demo.get("production_like_demo", {}).get("reason")
            == "external_submission_not_confirmed"
            and unconfirmed_demo.get("pilot_authorization_scope", {}).get("external_submission_go_no_go")
            is False
            and "external_submission_not_confirmed" in unconfirmed_demo.get("blocking_items", [])
        ),
        "run_demo_requires_pilot_authorization_metadata": (
            missing_authorization_demo.get("production_applicable") is False
            and missing_authorization_demo.get("status") == "production_like_demo_blocked"
            and missing_authorization_demo.get("production_like_demo", {}).get("status") == "blocked"
            and missing_authorization_demo.get("production_like_demo", {}).get("ready") is False
            and missing_authorization_demo.get("production_like_demo", {}).get("reason")
            == "pilot_authorization_missing"
            and missing_authorization_demo.get("pilot_authorization", {}).get("ready") is False
            and set(missing_authorization_demo.get("pilot_authorization", {}).get("missing_fields", []))
            == {
                "pilot_approval_id",
                "pilot_window_start",
                "pilot_window_end",
                "pilot_approver",
            }
            and "pilot_authorization_missing" in missing_authorization_demo.get("blocking_items", [])
        ),
        "run_demo_reads_pilot_authorization_file_before_submission": (
            placeholder_authorization_demo.get("production_applicable") is False
            and placeholder_authorization_demo.get("status") == "production_like_demo_blocked"
            and placeholder_authorization_demo.get("production_like_demo", {}).get("status")
            == "blocked"
            and placeholder_authorization_demo.get("production_like_demo", {}).get("ready")
            is False
            and placeholder_authorization_demo.get("production_like_demo", {}).get("reason")
            == "pilot_authorization_missing"
            and placeholder_authorization_demo.get("pilot_authorization", {}).get("source")
            == "file"
            and placeholder_authorization_demo.get("pilot_authorization", {})
            .get("authorization_file", {})
            .get("status")
            == "ok"
            and placeholder_authorization_demo.get("pilot_authorization", {})
            .get("authorization_file", {})
            .get("path")
            == str(placeholder_authorization)
            and placeholder_authorization_demo.get("inputs", {}).get("pilot_authorization_path")
            == str(placeholder_authorization)
            and set(
                placeholder_authorization_demo.get("pilot_authorization", {})
                .get("authorization_file", {})
                .get("placeholder_fields", [])
            )
            == {
                "approval_id",
                "window_start",
                "window_end",
                "approver",
            }
            and "pilot_authorization_missing"
            in placeholder_authorization_demo.get("blocking_items", [])
        ),
        "run_demo_requires_operator_approved_authorization_file": (
            unapproved_authorization_demo.get("production_applicable") is False
            and unapproved_authorization_demo.get("status") == "production_like_demo_blocked"
            and unapproved_authorization_demo.get("production_like_demo", {}).get("status")
            == "blocked"
            and unapproved_authorization_demo.get("production_like_demo", {}).get("reason")
            == "pilot_authorization_controls_not_approved"
            and unapproved_authorization_demo.get("pilot_authorization", {}).get("source")
            == "file"
            and "operator_approved_must_be_true"
            in unapproved_authorization_demo.get("pilot_authorization", {}).get("errors", [])
            and unapproved_authorization_demo.get("pilot_authorization_scope", {})
            .get("safety_control_checks", {})
            .get("operator_approved")
            is False
            and "pilot_authorization_controls_not_approved"
            in unapproved_authorization_demo.get("blocking_items", [])
        ),
        "run_demo_reads_bom_encoded_pilot_authorization_file": (
            bom_authorization_demo.get("status") == "production_like_demo_blocked"
            and bom_authorization_demo.get("pilot_authorization", {}).get("source") == "file"
            and bom_authorization_demo.get("pilot_authorization", {})
            .get("authorization_file", {})
            .get("status")
            == "ok"
            and bom_authorization_demo.get("pilot_authorization", {}).get("reason")
            == "pilot_authorization_controls_not_approved"
            and "operator_approved_must_be_true"
            in bom_authorization_demo.get("pilot_authorization", {}).get("errors", [])
        ),
        "skip_redaction_blocks_evidence_pack": (
            redaction_skip.get("production_applicable") is False
            and redaction_skip.get("safety_controls", {}).get("ready") is False
            and "redaction_gate_disabled" in redaction_skip.get("blocking_items", [])
        ),
        "skip_receipt_closeout_blocks_evidence_pack": (
            receipt_closeout_skip.get("production_applicable") is False
            and receipt_closeout_skip.get("safety_controls", {}).get("ready") is False
            and "receipt_closeout_gate_disabled" in receipt_closeout_skip.get("blocking_items", [])
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "evidence_status": evidence.get("status"),
        "blocking_items": evidence.get("blocking_items", []),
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
