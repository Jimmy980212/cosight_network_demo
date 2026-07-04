from __future__ import annotations

import json
import shutil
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
from network_demo.evaluation.run_operator_evidence_intake_audit import run_audit


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit_smoke.md"
DATA_DIR = REPO_ROOT / "network_demo" / "data"
DEFAULT_REHEARSAL_FEEDBACK = DATA_DIR / "noc_expert_feedback.json"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Evidence Intake Audit Smoke",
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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "noc_pilot_authorization.v1",
                "approval_id": "PILOT-EVIDENCE-AUDIT-SMOKE-001",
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


def _category_map(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item.get("name"): item
        for item in report.get("evidence_categories", [])
        if isinstance(item, dict)
    }


def _action_map(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        item.get("category"): item
        for item in report.get("owner_action_queue", [])
        if isinstance(item, dict)
    }


def _copy_samples(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    for filename in DATASET_FILES:
        shutil.copy2(DATA_DIR / filename, target_dir / filename)


def _remove_required_kpi_field(sample_dir: Path) -> None:
    kpi_path = sample_dir / "kpi_samples.json"
    payload = json.loads(kpi_path.read_text(encoding="utf-8"))
    payload["records"][0].pop("cell_id", None)
    kpi_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _production_expert_feedback(source: Path, target: Path) -> None:
    payload = json.loads(source.read_text(encoding="utf-8"))
    payload["evidence_scope"] = "operator_controlled_pilot_feedback"
    payload["production_feedback_evidence"] = True
    payload.setdefault("review_policy", {})["source"] = "operator_approved_noc_review"
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _duplicate_vendor_kpi_record(sample_dir: Path) -> None:
    kpi_path = sample_dir / "kpi_samples.json"
    payload = json.loads(kpi_path.read_text(encoding="utf-8"))
    records = payload.get("result", {}).get("tables", {}).get("kpiRecords", [])
    if not records:
        raise RuntimeError("kpiRecords missing from rehearsal vendor sample.")
    records.append(dict(records[0]))
    kpi_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    default_audit = run_audit(output_json=None, output_md=None)
    default_categories = _category_map(default_audit)
    default_actions = _action_map(default_audit)
    default_contract = default_audit.get("operator_data_contract_check", {})

    with tempfile.TemporaryDirectory(prefix="network_demo_operator_evidence_audit_") as temp_dir:
        root = Path(temp_dir)
        bundle_dir = root / "rehearsal_bundle"
        create_rehearsal_bundle(
            output_dir=bundle_dir,
            force=True,
            output_json=None,
            output_md=None,
        )
        rehearsal_audit = run_audit(
            bundle_dir=bundle_dir,
            profile=bundle_dir / "operator_noc_profile.env.json",
            sample_dir=bundle_dir / "samples",
            receipt_sample_path=bundle_dir / "receipts" / "noc_receipts.json",
            pilot_authorization_path=bundle_dir / "pilot_authorization.json",
            output_json=None,
            output_md=None,
        )
        _duplicate_vendor_kpi_record(bundle_dir / "samples")
        duplicate_quality_audit = run_audit(
            bundle_dir=bundle_dir,
            profile=bundle_dir / "operator_noc_profile.env.json",
            sample_dir=bundle_dir / "samples",
            receipt_sample_path=bundle_dir / "receipts" / "noc_receipts.json",
            pilot_authorization_path=bundle_dir / "pilot_authorization.json",
            output_json=None,
            output_md=None,
        )

        authorization_only_path = root / "approved_authorization.json"
        _approved_authorization(authorization_only_path)
        authorization_only_audit = run_audit(
            bundle_dir=root / "missing_bundle",
            profile=root / "profiles" / "operator_noc_profile.json",
            sample_dir=root / "samples",
            receipt_sample_path=root / "receipts" / "noc_receipts.json",
            pilot_authorization_path=authorization_only_path,
            output_json=None,
            output_md=None,
        )

        bad_sample_dir = root / "bad_samples"
        _copy_samples(bad_sample_dir)
        _remove_required_kpi_field(bad_sample_dir)
        bad_sample_audit = run_audit(
            bundle_dir=root / "missing_bundle_for_bad_samples",
            profile=root / "profiles" / "operator_noc_profile.json",
            sample_dir=bad_sample_dir,
            receipt_sample_path=root / "receipts" / "noc_receipts.json",
            output_json=None,
            output_md=None,
        )
        rehearsal_feedback_audit = run_audit(
            expert_feedback_path=DEFAULT_REHEARSAL_FEEDBACK,
            output_json=None,
            output_md=None,
        )
        production_feedback_path = root / "production_noc_expert_feedback.json"
        _production_expert_feedback(DEFAULT_REHEARSAL_FEEDBACK, production_feedback_path)
        production_feedback_audit = run_audit(
            expert_feedback_path=production_feedback_path,
            output_json=None,
            output_md=None,
        )

    bad_sample_categories = _category_map(bad_sample_audit)
    bad_sample_contract = bad_sample_audit.get("operator_data_contract_check", {})
    duplicate_quality_categories = _category_map(duplicate_quality_audit)
    duplicate_quality_profile = duplicate_quality_audit.get("operator_sample_profile_check", {})
    duplicate_quality_contract = duplicate_quality_audit.get("operator_data_contract_check", {})
    rehearsal_feedback_categories = _category_map(rehearsal_feedback_audit)
    production_feedback_categories = _category_map(production_feedback_audit)

    checks = {
        "default_generates_gap_report": (
            default_audit.get("status") == "needs_operator_evidence"
            and default_audit.get("ready") is False
            and default_audit.get("production_applicable") is False
        ),
        "default_tracks_core_evidence_categories": {
            "manifest",
            "profile",
            "endpoint_reachability",
            "sample_payloads",
            "sample_redaction",
            "noc_receipts",
            "noc_expert_feedback",
            "pilot_authorization",
            "production_readiness_gate",
        }.issubset(default_categories.keys()),
        "default_tracks_required_dataset_files": (
            set(DATASET_FILES)
            == {item.get("file") for item in default_audit.get("dataset_samples", [])}
        ),
        "default_reports_exact_sample_candidates": all(
            item.get("expected_candidates")
            for item in default_audit.get("dataset_samples", [])
            if isinstance(item, dict)
        ),
        "default_profile_category_reports_missing_item": (
            "profile_missing" in default_categories.get("profile", {}).get("open_items", [])
        ),
        "default_endpoint_category_reports_missing_profile": (
            "reachability_profile_missing"
            in default_categories.get("endpoint_reachability", {}).get("open_items", [])
        ),
        "default_sample_payloads_category_reports_missing_dir": (
            "sample_dir_missing"
            in default_categories.get("sample_payloads", {}).get("open_items", [])
        ),
        "default_includes_contract_check_summary": (
            default_contract.get("status") == "missing"
            and int(default_contract.get("failure_category_counts", {}).get("missing_file") or 0)
            == len(DATASET_FILES)
            and bool(str(default_contract.get("next_best_action", "")).strip())
        ),
        "default_sample_payloads_reports_contract_missing_file": (
            "contract_missing_file"
            in default_categories.get("sample_payloads", {}).get("open_items", [])
            and default_categories.get("sample_payloads", {})
            .get("details", {})
            .get("contract_status")
            == "missing"
        ),
        "default_points_to_first_operator_action": bool(
            str(default_audit.get("next_best_action", "")).strip()
        ),
        "default_owner_action_queue_prioritizes_manifest": (
            bool(default_audit.get("owner_action_queue"))
            and default_audit.get("owner_action_queue", [{}])[0].get("category") == "manifest"
            and "operator pilot owner"
            in str(default_audit.get("owner_action_queue", [{}])[0].get("owner"))
            and "operator pilot owner"
            in str(default_audit.get("owner_action_queue", [{}])[0].get("owner_hint"))
        ),
        "default_owner_action_queue_has_machine_owner": (
            bool(default_audit.get("owner_action_queue"))
            and all(
                bool(str(item.get("owner") or "").strip())
                for item in default_audit.get("owner_action_queue", [])
                if isinstance(item, dict)
            )
            and all(
                item.get("owner") == item.get("owner_hint")
                for item in default_audit.get("owner_action_queue", [])
                if isinstance(item, dict)
            )
        ),
        "default_owner_action_queue_routes_sample_payloads": (
            set(default_actions.get("sample_payloads", {}).get("dataset_files", []))
            == set(DATASET_FILES)
            and "run_operator_data_contract_check.py"
            in str(default_actions.get("sample_payloads", {}).get("recommended_validation", ""))
        ),
        "default_owner_action_queue_routes_noc_receipts": (
            "NOC ticket/approval/verification system owner"
            == default_actions.get("noc_receipts", {}).get("owner_hint")
            and "run_noc_receipt_contract_check.py"
            in str(default_actions.get("noc_receipts", {}).get("recommended_validation", ""))
        ),
        "default_owner_action_queue_routes_noc_expert_feedback": (
            "NOC RCA lead or pilot expert reviewer"
            == default_actions.get("noc_expert_feedback", {}).get("owner_hint")
            and "run_noc_expert_feedback_audit.py"
            in str(default_actions.get("noc_expert_feedback", {}).get("recommended_validation", ""))
        ),
        "default_owner_action_queue_routes_production_gate": (
            "run_production_readiness_gate.py"
            in str(
                default_actions.get("production_readiness_gate", {}).get(
                    "recommended_validation", ""
                )
            )
            and "--expert-feedback-path"
            in str(
                default_actions.get("production_readiness_gate", {}).get(
                    "recommended_validation", ""
                )
            )
            and "--require-expert-feedback"
            in str(
                default_actions.get("production_readiness_gate", {}).get(
                    "recommended_validation", ""
                )
            )
        ),
        "default_noc_expert_feedback_missing_visible": (
            "expert_feedback_missing"
            in default_categories.get("noc_expert_feedback", {}).get("open_items", [])
            and "expert_feedback_not_production_evidence"
            in default_categories.get("noc_expert_feedback", {}).get("open_items", [])
        ),
        "rehearsal_expert_feedback_not_production_evidence": (
            rehearsal_feedback_categories.get("noc_expert_feedback", {}).get("ready") is False
            and "expert_feedback_not_production_evidence"
            in rehearsal_feedback_categories.get("noc_expert_feedback", {}).get("open_items", [])
            and rehearsal_feedback_audit.get("noc_expert_feedback_audit", {}).get(
                "production_feedback_evidence"
            )
            is False
        ),
        "production_expert_feedback_category_ready": (
            production_feedback_categories.get("noc_expert_feedback", {}).get("ready") is True
            and production_feedback_audit.get("noc_expert_feedback_audit", {}).get(
                "production_feedback_evidence"
            )
            is True
            and production_feedback_audit.get("ready") is False
        ),
        "bad_samples_not_operator_ready": (
            bad_sample_audit.get("status") == "needs_operator_evidence"
            and bad_sample_audit.get("ready") is False
        ),
        "bad_samples_contract_failure_visible": (
            bad_sample_contract.get("status") == "failed"
            and int(
                bad_sample_contract.get("failure_category_counts", {}).get("missing_required_field")
                or 0
            )
            > 0
        ),
        "bad_samples_contract_failed_dataset_visible": any(
            item.get("file") == "kpi_samples.json"
            and "missing_required_field" in item.get("failure_categories", [])
            for item in bad_sample_contract.get("failed_datasets", [])
            if isinstance(item, dict)
        ),
        "bad_samples_sample_payloads_reports_contract_failure": (
            "contract_missing_required_field"
            in bad_sample_categories.get("sample_payloads", {}).get("open_items", [])
            and int(
                bad_sample_categories.get("sample_payloads", {})
                .get("details", {})
                .get("failure_category_counts", {})
                .get("missing_required_field")
                or 0
            )
            > 0
        ),
        "duplicate_quality_sample_profile_exposes_summary": (
            int(
                duplicate_quality_profile.get("quality_summary", {}).get("duplicate_records")
                or 0
            )
            > 0
            and "sample_quality_duplicate_records"
            in duplicate_quality_profile.get("quality_open_items", [])
        ),
        "duplicate_quality_sample_payloads_reports_open_item": (
            "sample_quality_duplicate_records"
            in duplicate_quality_categories.get("sample_payloads", {}).get("open_items", [])
            and int(
                duplicate_quality_categories.get("sample_payloads", {})
                .get("details", {})
                .get("quality_summary", {})
                .get("duplicate_records")
                or 0
            )
            > 0
        ),
        "duplicate_quality_contract_preserves_sample_summary": (
            int(
                duplicate_quality_contract.get("sample_quality_summary", {}).get("duplicate_records")
                or 0
            )
            > 0
            and "sample_quality_duplicate_records"
            in duplicate_quality_contract.get("sample_quality_open_items", [])
        ),
        "rehearsal_bundle_not_production_evidence": (
            rehearsal_audit.get("status") == "needs_operator_evidence"
            and rehearsal_audit.get("ready") is False
            and rehearsal_audit.get("production_applicable") is False
        ),
        "rehearsal_authorization_is_visible_but_not_sufficient": (
            _category_map(rehearsal_audit).get("pilot_authorization", {}).get("ready") is True
            and rehearsal_audit.get("ready") is False
        ),
        "approved_authorization_alone_not_enough": (
            _category_map(authorization_only_audit).get("pilot_authorization", {}).get("ready") is True
            and authorization_only_audit.get("ready") is False
            and authorization_only_audit.get("production_applicable") is False
        ),
        "audit_does_not_run_controlled_demo": not any(
            "run-demo" in item.get("command", "")
            for item in default_audit.get("validation_commands", [])
            if item.get("name") == "operator_evidence_intake_audit"
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "default_status": default_audit.get("status"),
        "rehearsal_status": rehearsal_audit.get("status"),
        "authorization_only_status": authorization_only_audit.get("status"),
        "bad_sample_status": bad_sample_audit.get("status"),
        "rehearsal_feedback_status": rehearsal_feedback_audit.get("status"),
        "production_feedback_status": production_feedback_audit.get("status"),
        "default_contract": {
            "status": default_contract.get("status"),
            "failure_category_counts": default_contract.get("failure_category_counts", {}),
            "missing_files": default_contract.get("missing_files", []),
        },
        "default_owner_action_queue": [
            item.get("category")
            for item in default_audit.get("owner_action_queue", [])
            if isinstance(item, dict)
        ],
        "bad_sample_contract": {
            "status": bad_sample_contract.get("status"),
            "failure_category_counts": bad_sample_contract.get("failure_category_counts", {}),
            "failed_datasets": bad_sample_contract.get("failed_datasets", []),
        },
        "duplicate_quality_profile": {
            "status": duplicate_quality_profile.get("status"),
            "quality_summary": duplicate_quality_profile.get("quality_summary", {}),
            "quality_open_items": duplicate_quality_profile.get("quality_open_items", []),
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
