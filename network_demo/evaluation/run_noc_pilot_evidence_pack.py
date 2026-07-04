from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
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

from network_demo.evaluation.create_noc_pilot_handoff_checklist import build_checklist
from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.run_noc_receipt_contract_check import run_contract_check as run_receipt_contract_check
from network_demo.evaluation.run_operator_data_contract_check import run_contract_check
from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_pack.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_evidence_pack.md"
DEFAULT_BUNDLE_DIR = "D:\\secure\\operator_onboarding_bundle"
DEFAULT_PROFILE_PATH = "D:\\secure\\profiles\\operator_noc_profile.json"
DEFAULT_SAMPLE_DIR = "D:\\secure\\samples\\operator_payloads"
DEFAULT_RECEIPT_SAMPLE_PATH = "D:\\secure\\samples\\noc_receipts.json"
DEFAULT_SCENARIO_ID = "CASE-5G-SPEED-DROP-001"
REQUIRED_EXTERNAL_TARGETS = (
    "operator_ticket_system",
    "operator_receipt_system",
)
REQUIRED_ACTION_MODES = (
    "manual_only_high_risk",
    "automation_dry_run_only",
)
PROFILE_CANDIDATES = (
    "operator_noc_profile.json",
    "operator_noc_profile.env.json",
    "profile.json",
)
MANIFEST_CANDIDATES = (
    "operator_onboarding_manifest.json",
    "manifest.json",
)
PILOT_AUTHORIZATION_CANDIDATES = (
    "pilot_authorization.json",
    "noc_pilot_authorization.json",
)


def _resolve_profile(bundle_dir: Path | None, profile: Path | None) -> Path | None:
    if profile:
        return profile
    if not bundle_dir:
        return None
    for name in PROFILE_CANDIDATES:
        candidate = bundle_dir / name
        if candidate.is_file():
            return candidate
    return bundle_dir / PROFILE_CANDIDATES[0]


def _resolve_sample_dir(bundle_dir: Path | None, sample_dir: Path | None) -> Path | None:
    if sample_dir:
        return sample_dir
    if bundle_dir:
        return bundle_dir / "samples"
    return None


def _resolve_manifest(bundle_dir: Path | None, manifest: Path | None) -> Path | None:
    if manifest:
        return manifest
    if not bundle_dir:
        return None
    for name in MANIFEST_CANDIDATES:
        candidate = bundle_dir / name
        if candidate.is_file():
            return candidate
    return bundle_dir / MANIFEST_CANDIDATES[0]


def _resolve_receipt_sample_path(bundle_dir: Path | None, receipt_sample_path: Path | None) -> Path | None:
    if receipt_sample_path:
        return receipt_sample_path
    if bundle_dir:
        return bundle_dir / "receipts" / "noc_receipts.json"
    return None


def _resolve_pilot_authorization_path(
    bundle_dir: Path | None,
    pilot_authorization_path: Path | None,
) -> Path | None:
    if pilot_authorization_path:
        return pilot_authorization_path
    if not bundle_dir:
        return None
    for name in PILOT_AUTHORIZATION_CANDIDATES:
        candidate = bundle_dir / name
        if candidate.is_file():
            return candidate
    return bundle_dir / PILOT_AUTHORIZATION_CANDIDATES[0]


def _authorization_value(payload: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = str(payload.get(key) or "").strip()
        if value:
            if value.startswith("REPLACE_WITH_"):
                return None
            return value
    return None


def _non_placeholder_list(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    result = []
    for value in values:
        text = str(value or "").strip()
        if text and not text.startswith("REPLACE_WITH_"):
            result.append(text)
    return result


def _pilot_authorization_control_errors(
    authorization_file: dict[str, Any] | None,
    scenario_id: str | None = None,
) -> list[str]:
    if not authorization_file or authorization_file.get("status") != "ok":
        return []
    errors: list[str] = []
    safety_controls = authorization_file.get("safety_controls", {})
    if not isinstance(safety_controls, dict):
        safety_controls = {}
    scope = authorization_file.get("scope", {})
    if not isinstance(scope, dict):
        scope = {}

    if safety_controls.get("operator_approved") is not True:
        errors.append("operator_approved_must_be_true")
    if safety_controls.get("redaction_checked") is not True:
        errors.append("redaction_checked_must_be_true")
    if not _authorization_value(safety_controls, "rollback_owner"):
        errors.append("rollback_owner_missing")
    if not _authorization_value(safety_controls, "emergency_stop_contact"):
        errors.append("emergency_stop_contact_missing")

    for field in ("allowed_data_mode", "allowed_handoff_mode", "allowed_receipt_mode"):
        if str(scope.get(field) or "").strip() != "real_api":
            errors.append(f"{field}_must_be_real_api")

    scenarios = _non_placeholder_list(scope.get("allowed_scenarios"))
    if not scenarios:
        errors.append("allowed_scenarios_missing")
    elif scenario_id:
        scenario_tokens = {item.strip() for item in scenarios}
        wildcard_tokens = {"*", "ALL", "all"}
        if scenario_id not in scenario_tokens and not (scenario_tokens & wildcard_tokens):
            errors.append(f"scenario_not_authorized:{scenario_id}")

    external_targets = set(_non_placeholder_list(scope.get("allowed_external_targets")))
    required_targets = set(REQUIRED_EXTERNAL_TARGETS)
    missing_targets = sorted(required_targets - external_targets)
    if missing_targets:
        errors.append("allowed_external_targets_missing:" + ",".join(missing_targets))

    action_modes = set(_non_placeholder_list(scope.get("allowed_action_modes")))
    missing_action_modes = sorted(set(REQUIRED_ACTION_MODES) - action_modes)
    if missing_action_modes:
        errors.append("allowed_action_modes_missing:" + ",".join(missing_action_modes))
    return errors


def _pilot_authorization_scope_diagnostics(
    authorization_file: dict[str, Any] | None,
    pilot_authorization: dict[str, Any] | None,
    scenario_id: str | None = None,
) -> dict[str, Any]:
    authorization_file = authorization_file or {}
    pilot_authorization = pilot_authorization or {}
    scope = authorization_file.get("scope", {})
    if not isinstance(scope, dict):
        scope = {}
    safety_controls = authorization_file.get("safety_controls", {})
    if not isinstance(safety_controls, dict):
        safety_controls = {}

    requested_scenario = scenario_id or pilot_authorization.get("scenario_id") or DEFAULT_SCENARIO_ID
    allowed_scenarios = _non_placeholder_list(scope.get("allowed_scenarios"))
    scenario_tokens = {item.strip() for item in allowed_scenarios}
    wildcard_tokens = {"*", "ALL", "all"}
    scenario_authorized = bool(
        allowed_scenarios
        and (requested_scenario in scenario_tokens or bool(scenario_tokens & wildcard_tokens))
    )

    allowed_external_targets = _non_placeholder_list(scope.get("allowed_external_targets"))
    allowed_external_target_set = set(allowed_external_targets)
    missing_external_targets = sorted(set(REQUIRED_EXTERNAL_TARGETS) - allowed_external_target_set)

    allowed_action_modes = _non_placeholder_list(scope.get("allowed_action_modes"))
    allowed_action_mode_set = set(allowed_action_modes)
    missing_action_modes = sorted(set(REQUIRED_ACTION_MODES) - allowed_action_mode_set)

    scope_checks = {
        "data_mode_real_api": str(scope.get("allowed_data_mode") or "").strip() == "real_api",
        "handoff_mode_real_api": str(scope.get("allowed_handoff_mode") or "").strip() == "real_api",
        "receipt_mode_real_api": str(scope.get("allowed_receipt_mode") or "").strip() == "real_api",
        "scenario_authorized": scenario_authorized,
        "external_targets_authorized": not missing_external_targets,
        "action_modes_authorized": not missing_action_modes,
    }
    safety_control_checks = {
        "operator_approved": safety_controls.get("operator_approved") is True,
        "redaction_checked": safety_controls.get("redaction_checked") is True,
        "rollback_owner_configured": bool(_authorization_value(safety_controls, "rollback_owner")),
        "emergency_stop_contact_configured": bool(
            _authorization_value(safety_controls, "emergency_stop_contact")
        ),
    }

    open_items: list[str] = []
    if authorization_file.get("status") != "ok":
        open_items.append(
            f"pilot_authorization_file_not_ready:{authorization_file.get('status') or 'not_configured'}"
        )
    for field in ("allowed_data_mode", "allowed_handoff_mode", "allowed_receipt_mode"):
        if str(scope.get(field) or "").strip() != "real_api":
            open_items.append(f"{field}_must_be_real_api")
    if not allowed_scenarios:
        open_items.append("allowed_scenarios_missing")
    elif not scenario_authorized:
        open_items.append(f"scenario_not_authorized:{requested_scenario}")
    if missing_external_targets:
        open_items.append("allowed_external_targets_missing:" + ",".join(missing_external_targets))
    if missing_action_modes:
        open_items.append("allowed_action_modes_missing:" + ",".join(missing_action_modes))
    for key, ok in safety_control_checks.items():
        if not ok:
            open_items.append(key + "_missing_or_false")
    open_items.extend(str(item) for item in pilot_authorization.get("missing_fields", []))
    open_items.extend(str(item) for item in pilot_authorization.get("errors", []))
    open_items.extend(str(item) for item in authorization_file.get("errors", []))
    open_items = list(dict.fromkeys(item for item in open_items if item))

    scope_ready = (
        authorization_file.get("status") == "ok"
        and all(scope_checks.values())
        and all(safety_control_checks.values())
    )
    return {
        "requested_scenario_id": requested_scenario,
        "source": pilot_authorization.get("source"),
        "required": pilot_authorization.get("required"),
        "authorization_ready": pilot_authorization.get("ready"),
        "authorization_reason": pilot_authorization.get("reason"),
        "authorization_file_status": authorization_file.get("status"),
        "authorization_file_path": authorization_file.get("path"),
        "scope_ready": scope_ready,
        "external_submission_go_no_go": bool(pilot_authorization.get("ready") is True and scope_ready),
        "requested_scope": {
            "required_data_mode": "real_api",
            "required_handoff_mode": "real_api",
            "required_receipt_mode": "real_api",
            "required_external_targets": list(REQUIRED_EXTERNAL_TARGETS),
            "required_action_modes": list(REQUIRED_ACTION_MODES),
        },
        "approved_scope": {
            "environment": scope.get("environment"),
            "allowed_data_mode": scope.get("allowed_data_mode"),
            "allowed_handoff_mode": scope.get("allowed_handoff_mode"),
            "allowed_receipt_mode": scope.get("allowed_receipt_mode"),
            "allowed_scenarios": allowed_scenarios,
            "allowed_external_targets": allowed_external_targets,
            "allowed_action_modes": allowed_action_modes,
        },
        "scope_checks": scope_checks,
        "safety_control_checks": safety_control_checks,
        "missing_external_targets": missing_external_targets,
        "missing_action_modes": missing_action_modes,
        "missing_fields": pilot_authorization.get("missing_fields", []),
        "authorization_errors": list(pilot_authorization.get("errors", []))
        + list(authorization_file.get("errors", [])),
        "open_items": open_items,
    }


def _load_pilot_authorization(path: Path | None) -> dict[str, Any]:
    if not path:
        return {
            "status": "not_configured",
            "path": None,
            "values": {},
            "errors": [],
            "placeholder_fields": [],
        }
    if not path.exists():
        return {
            "status": "missing",
            "path": str(path),
            "values": {},
            "errors": ["pilot_authorization_file_missing"],
            "placeholder_fields": [],
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return {
            "status": "failed",
            "path": str(path),
            "values": {},
            "errors": [f"pilot_authorization_file_load_failed: {exc}"],
            "placeholder_fields": [],
        }
    if not isinstance(payload, dict):
        return {
            "status": "failed",
            "path": str(path),
            "values": {},
            "errors": ["pilot_authorization_root_must_be_object"],
            "placeholder_fields": [],
        }
    raw_values = {
        "approval_id": str(payload.get("approval_id") or payload.get("pilot_approval_id") or "").strip(),
        "window_start": str(payload.get("window_start") or payload.get("pilot_window_start") or "").strip(),
        "window_end": str(payload.get("window_end") or payload.get("pilot_window_end") or "").strip(),
        "approver": str(payload.get("approver") or payload.get("pilot_approver") or "").strip(),
    }
    placeholder_fields = [
        key for key, value in raw_values.items() if value.startswith("REPLACE_WITH_")
    ]
    return {
        "status": "ok",
        "path": str(path),
        "schema_version": payload.get("schema_version"),
        "values": {
            "approval_id": _authorization_value(payload, "approval_id", "pilot_approval_id"),
            "window_start": _authorization_value(payload, "window_start", "pilot_window_start"),
            "window_end": _authorization_value(payload, "window_end", "pilot_window_end"),
            "approver": _authorization_value(payload, "approver", "pilot_approver"),
        },
        "scope": payload.get("scope", {}),
        "safety_controls": payload.get("safety_controls", {}),
        "errors": [],
        "placeholder_fields": placeholder_fields,
    }


def _contract_check(
    sample_dir: Path | None,
    mapping_profile: str | None,
    require_redaction: bool,
) -> dict[str, Any]:
    if not sample_dir or not sample_dir.is_dir():
        missing_files = list(DATASET_FILES)
        failed_dataset_details = [
            {
                "file": filename,
                "status": "missing",
                "failure_categories": ["missing_file"],
                "warning_categories": [],
                "errors": ["sample_file_missing"],
            }
            for filename in missing_files
        ]
        return {
            "status": "missing",
            "ready": False,
            "contract_check_ready": False,
            "sample_dir": str(sample_dir) if sample_dir else None,
            "sample_mode": None,
            "mapping_profile": mapping_profile,
            "missing_files": missing_files,
            "summary": {
                "dataset_count": 0,
                "passed": 0,
                "failed": len(missing_files),
                "top_level_errors": 1,
                "warnings": 0,
            },
            "failure_category_counts": {"missing_file": len(missing_files)},
            "warning_category_counts": {},
            "failed_datasets": missing_files,
            "failed_dataset_details": failed_dataset_details,
            "errors": ["sample_dir_missing"],
            "warnings": [],
            "next_best_action": "Provide sanitized operator payload samples for all required OSS/NMS/CMDB/ticket datasets.",
            "message": "Provide a sanitized sample directory before claiming pilot evidence readiness.",
        }
    report = run_contract_check(
        sample_dir=sample_dir,
        output_json=None,
        output_md=None,
        mapping_profile=mapping_profile,
        require_redaction=require_redaction,
    )
    failed_dataset_details = [
        {
            "file": item.get("file"),
            "status": item.get("status"),
            "failure_categories": item.get("failure_categories", []),
            "warning_categories": item.get("warning_categories", []),
            "errors": item.get("errors", []),
        }
        for item in report.get("datasets", [])
        if isinstance(item, dict)
        and (item.get("status") != "ok" or item.get("failure_categories") or item.get("warning_categories"))
    ]
    known_failed_files = {
        item.get("file")
        for item in failed_dataset_details
        if isinstance(item, dict) and item.get("file")
    }
    for filename in report.get("missing_files", []):
        if filename not in known_failed_files:
            failed_dataset_details.append(
                {
                    "file": filename,
                    "status": "missing",
                    "failure_categories": ["missing_file"],
                    "warning_categories": [],
                    "errors": ["sample_file_missing"],
                }
            )
    return {
        "status": report.get("status"),
        "ready": report.get("status") == "ok",
        "contract_check_ready": report.get("status") == "ok",
        "sample_mode": report.get("sample_mode"),
        "mapping_profile": report.get("mapping_profile"),
        "missing_files": report.get("missing_files", []),
        "summary": report.get("summary", {}),
        "failure_category_counts": report.get("failure_category_counts", {}),
        "warning_category_counts": report.get("warning_category_counts", {}),
        "next_best_action": report.get("next_best_action"),
        "redaction": {
            "status": report.get("redaction", {}).get("status"),
            "ready": report.get("redaction", {}).get("ready"),
            "finding_count": report.get("redaction", {}).get("finding_count"),
        },
        "failed_datasets": [
            item.get("file")
            for item in report.get("datasets", [])
            if isinstance(item, dict) and item.get("status") != "ok"
        ] + [filename for filename in report.get("missing_files", []) if filename not in known_failed_files],
        "failed_dataset_details": failed_dataset_details,
        "errors": report.get("errors", []),
        "warnings": report.get("warnings", []),
    }


def _positive_count(value: Any) -> bool:
    try:
        return int(value or 0) > 0
    except (TypeError, ValueError):
        return False


def _sample_quality_open_items(quality_summary: dict[str, Any]) -> list[str]:
    if not isinstance(quality_summary, dict):
        return []
    items: list[str] = []
    if _positive_count(quality_summary.get("page_conflicts")):
        items.append("sample_quality_page_conflicts")
    if _positive_count(quality_summary.get("duplicate_records")):
        items.append("sample_quality_duplicate_records")
    if _positive_count(quality_summary.get("out_of_order_timestamps")):
        items.append("sample_quality_out_of_order_timestamps")
    if _positive_count(quality_summary.get("invalid_timestamps")):
        items.append("sample_quality_invalid_timestamps")
    if _positive_count(quality_summary.get("non_object_records")):
        items.append("sample_quality_non_object_records")
    if quality_summary.get("mapping_profile_unmatched"):
        items.append("sample_quality_mapping_profile_unmatched")
    return list(dict.fromkeys(items))


def _contract_boundary(
    contract_check: dict[str, Any],
    bundle_check: dict[str, Any],
    require_redaction: bool,
) -> dict[str, Any]:
    samples = bundle_check.get("samples", {})
    if not isinstance(samples, dict):
        samples = {}
    redaction = bundle_check.get("sample_redaction", {})
    if not isinstance(redaction, dict):
        redaction = {}
    sample_quality_summary = samples.get("quality_summary", {})
    if not isinstance(sample_quality_summary, dict):
        sample_quality_summary = {}
    sample_quality_open_items = _sample_quality_open_items(sample_quality_summary)

    contract_check_ready = contract_check.get("ready") is True
    sample_payloads_ready = samples.get("production_sample_ready") is True
    redaction_ready = redaction.get("ready") is True
    external_sample_ready = sample_payloads_ready and (redaction_ready or not require_redaction)

    open_items: list[str] = []
    if contract_check.get("sample_dir") is None or contract_check.get("status") == "missing":
        open_items.append("sample_dir_missing")
    if sample_payloads_ready is not True:
        open_items.append("operator_sample_payloads_not_ready")
    if require_redaction and redaction_ready is not True:
        open_items.append("sample_redaction_not_ready")
    if contract_check.get("missing_files"):
        open_items.append("contract_missing_files")
    if contract_check.get("failed_dataset_details"):
        open_items.append("contract_failed_datasets")
    open_items.extend(sample_quality_open_items)
    open_items = list(dict.fromkeys(open_items))

    if contract_check.get("status") == "missing" or not contract_check.get("sample_dir"):
        readiness_scope = "external_sample_missing"
        boundary_note = (
            "No sanitized operator sample directory was provided. The evidence pack can guide NOC handoff "
            "preparation, but it is not production evidence for field mapping or data ingestion."
        )
    elif external_sample_ready and contract_check_ready:
        readiness_scope = "operator_external_samples"
        boundary_note = (
            "Sanitized operator samples passed bundle redaction and data-contract checks; this can support "
            "production readiness only when the strict profile, endpoint, receipt, and authorization gates also pass."
        )
    elif contract_check.get("sample_mode") == "canonical":
        readiness_scope = "local_canonical_rehearsal"
        boundary_note = (
            "Canonical local contract checks prove rehearsal data shape only. They do not prove operator "
            "field mapping until sanitized external samples are supplied."
        )
    else:
        readiness_scope = "operator_sample_check_pending"
        boundary_note = (
            "Contract diagnostics are not production evidence until sanitized operator samples pass the "
            "bundle check, redaction scan, and strict production readiness gate."
        )

    return {
        **contract_check,
        "contract_check_ready": contract_check_ready,
        "production_evidence": bool(contract_check_ready and external_sample_ready),
        "readiness_scope": readiness_scope,
        "external_sample_ready": external_sample_ready,
        "external_sample_gap": {
            "source": "bundle_check.samples + bundle_check.sample_redaction",
            "status": samples.get("status"),
            "production_sample_ready": samples.get("production_sample_ready"),
            "redaction_ready": redaction.get("ready"),
            "missing_files": samples.get("missing_files", contract_check.get("missing_files", [])),
            "failed_datasets": samples.get("failed_datasets", contract_check.get("failed_datasets", [])),
            "quality_summary": sample_quality_summary,
            "quality_open_items": sample_quality_open_items,
            "open_items": open_items,
        },
        "evidence_boundary_note": boundary_note,
    }


def _receipt_contract_check(
    receipt_sample_path: Path | None,
    require_redaction: bool,
    require_closeout_ready: bool,
) -> dict[str, Any]:
    if not receipt_sample_path or not receipt_sample_path.exists():
        return {
            "status": "missing",
            "ready": False,
            "sample_path": str(receipt_sample_path) if receipt_sample_path else None,
            "message": "Provide sanitized external NOC receipt samples before claiming closeout readiness.",
        }
    report = run_receipt_contract_check(
        sample_path=receipt_sample_path,
        require_redaction=require_redaction,
        require_closeout_ready=require_closeout_ready,
        output_json=None,
        output_md=None,
    )
    return {
        "status": report.get("status"),
        "ready": report.get("status") == "ok",
        "contract_ready": report.get("contract_ready"),
        "closeout_ready": report.get("closeout_ready"),
        "sample_path": report.get("sample_path"),
        "summary": report.get("summary", {}),
        "redaction": {
            "status": report.get("redaction", {}).get("status"),
            "ready": report.get("redaction", {}).get("ready"),
            "finding_count": report.get("redaction", {}).get("finding_count"),
        },
        "top_level_errors": report.get("top_level_errors", []),
        "blocked_incidents": [
            {
                "incident_id": item.get("incident_id"),
                "closeout_blockers": item.get("closeout_blockers", []),
            }
            for item in report.get("incidents", [])
            if item.get("closeout_ready") is not True
        ],
    }


def _demo_command(profile: Path, scenario_id: str | None) -> list[str]:
    command = [
        sys.executable,
        "-X",
        "utf8",
        "network_demo/run_competition_demo.py",
        "--data-mode",
        "real_api",
        "--handoff-mode",
        "real_api",
        "--receipt-mode",
        "real_api",
        "--integration-profile",
        str(profile),
    ]
    if scenario_id:
        command.extend(["--scenario-id", scenario_id])
    return command


def _parse_window_time(value: str | None, field_name: str, errors: list[str]) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{field_name}_must_be_iso8601")
        return None
    if parsed.tzinfo is None:
        errors.append(f"{field_name}_must_include_timezone")
        return None
    return parsed.astimezone(timezone.utc)


def _pilot_authorization(
    allow_external_submission: bool,
    approval_id: str | None,
    window_start: str | None,
    window_end: str | None,
    approver: str | None,
    source: str = "cli",
    authorization_file: dict[str, Any] | None = None,
    scenario_id: str | None = None,
) -> dict[str, Any]:
    approval_id = str(approval_id or "").strip()
    window_start = str(window_start or "").strip()
    window_end = str(window_end or "").strip()
    approver = str(approver or "").strip()
    base = {
        "required": True,
        "allow_external_submission": allow_external_submission,
        "approval_id": approval_id or None,
        "window_start": window_start or None,
        "window_end": window_end or None,
        "approver": approver or None,
        "source": source,
        "authorization_file": authorization_file or {},
        "scenario_id": scenario_id,
    }
    if not allow_external_submission:
        return {
            **base,
            "ready": False,
            "reason": "external_submission_not_confirmed",
            "missing_fields": ["allow_external_submission"],
            "errors": [],
        }

    missing_fields = []
    if not approval_id:
        missing_fields.append("pilot_approval_id")
    if not window_start:
        missing_fields.append("pilot_window_start")
    if not window_end:
        missing_fields.append("pilot_window_end")
    if not approver:
        missing_fields.append("pilot_approver")
    if missing_fields:
        return {
            **base,
            "ready": False,
            "reason": "pilot_authorization_missing",
            "missing_fields": missing_fields,
            "errors": [],
        }

    errors: list[str] = []
    parsed_start = _parse_window_time(window_start, "pilot_window_start", errors)
    parsed_end = _parse_window_time(window_end, "pilot_window_end", errors)
    if parsed_start and parsed_end and parsed_start >= parsed_end:
        errors.append("pilot_window_start_must_precede_end")
    if errors:
        return {
            **base,
            "ready": False,
            "reason": "pilot_window_invalid",
            "missing_fields": [],
            "errors": errors,
        }

    now = datetime.now(timezone.utc)
    if parsed_start and parsed_end and not (parsed_start <= now <= parsed_end):
        return {
            **base,
            "ready": False,
            "reason": "pilot_window_not_active",
            "missing_fields": [],
            "errors": [],
            "now_utc": now.isoformat(),
            "window_start_utc": parsed_start.isoformat(),
            "window_end_utc": parsed_end.isoformat(),
        }

    control_errors = _pilot_authorization_control_errors(authorization_file, scenario_id=scenario_id)
    if control_errors:
        return {
            **base,
            "ready": False,
            "reason": "pilot_authorization_controls_not_approved",
            "missing_fields": [],
            "errors": control_errors,
            "now_utc": now.isoformat(),
            "window_start_utc": parsed_start.isoformat() if parsed_start else None,
            "window_end_utc": parsed_end.isoformat() if parsed_end else None,
        }

    return {
        **base,
        "ready": True,
        "reason": "operator_approved_pilot_window",
        "missing_fields": [],
        "errors": [],
        "now_utc": now.isoformat(),
        "window_start_utc": parsed_start.isoformat() if parsed_start else None,
        "window_end_utc": parsed_end.isoformat() if parsed_end else None,
    }


def _run_demo(
    profile: Path | None,
    scenario_id: str | None,
    timeout_seconds: int,
    pilot_authorization: dict[str, Any],
) -> dict[str, Any]:
    if not profile or not profile.is_file():
        return {
            "status": "skipped",
            "ready": False,
            "required": True,
            "reason": "profile_missing",
        }
    command = _demo_command(profile, scenario_id)
    if pilot_authorization.get("ready") is not True:
        return {
            "status": "blocked",
            "ready": False,
            "required": True,
            "reason": pilot_authorization.get("reason", "pilot_authorization_not_ready"),
            "command": " ".join(command),
            "pilot_authorization": pilot_authorization,
        }
    completed = subprocess.run(
        command,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
    )
    manifest: dict[str, Any] = {}
    try:
        manifest = json.loads(completed.stdout)
    except Exception:
        manifest = {}
    return {
        "status": "ok" if completed.returncode == 0 and manifest.get("status") == "ok" else "failed",
        "ready": completed.returncode == 0 and manifest.get("status") == "ok",
        "command": " ".join(command),
        "returncode": completed.returncode,
        "required": True,
        "scenario_id": manifest.get("scenario_id"),
        "source_fallback_used": manifest.get("source_fallback_used"),
        "receipt": manifest.get("noc_receipt", {}),
        "stdout_tail": completed.stdout[-2000:],
        "stderr_tail": completed.stderr[-2000:],
        "pilot_authorization": pilot_authorization,
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    bundle_check = report.get("bundle_check", {})
    contract_check = report.get("contract_check", {})
    receipt_contract = report.get("receipt_contract_check", {})
    authorization_scope = report.get("pilot_authorization_scope", {})
    lines = [
        "# NOC Pilot Evidence Pack",
        "",
        f"- status: `{report.get('status')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- controlled_pilot_ready: `{report.get('controlled_pilot_ready')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        f"- blocking_items: `{report.get('blocking_items')}`",
        f"- safety_controls_ready: `{report.get('safety_controls', {}).get('ready')}`",
        "",
        "## Evidence",
        "",
        f"- checklist_status: `{report.get('checklist', {}).get('status')}`",
        f"- bundle_status: `{report.get('bundle_check', {}).get('status')}`",
        f"- contract_check_status: `{report.get('contract_check', {}).get('status')}`",
        f"- receipt_contract_check_status: `{report.get('receipt_contract_check', {}).get('status')}`",
        f"- demo_status: `{report.get('production_like_demo', {}).get('status')}`",
        f"- demo_ready: `{report.get('production_like_demo', {}).get('ready')}`",
        f"- demo_required: `{report.get('production_like_demo', {}).get('required')}`",
        f"- demo_reason: {report.get('production_like_demo', {}).get('reason')}",
        f"- pilot_authorization_ready: `{report.get('pilot_authorization', {}).get('ready')}`",
        f"- pilot_authorization_reason: {report.get('pilot_authorization', {}).get('reason')}",
        f"- pilot_authorization_source: {report.get('pilot_authorization', {}).get('source')}",
        f"- pilot_authorization_file: {report.get('pilot_authorization', {}).get('authorization_file', {}).get('path')}",
        f"- pilot_authorization_file_status: {report.get('pilot_authorization', {}).get('authorization_file', {}).get('status')}",
        f"- pilot_approval_id: {report.get('pilot_authorization', {}).get('approval_id')}",
        f"- pilot_window_start: {report.get('pilot_authorization', {}).get('window_start')}",
        f"- pilot_window_end: {report.get('pilot_authorization', {}).get('window_end')}",
        "",
    ]
    lines.extend(
        [
            "## Pilot Authorization Scope Diagnostics",
            "",
            f"- scope_ready: `{authorization_scope.get('scope_ready')}`",
            f"- external_submission_go_no_go: `{authorization_scope.get('external_submission_go_no_go')}`",
            f"- requested_scenario_id: `{authorization_scope.get('requested_scenario_id')}`",
            f"- authorization_file_status: `{authorization_scope.get('authorization_file_status')}`",
            f"- authorization_file_path: {authorization_scope.get('authorization_file_path')}",
            f"- approved_data_mode: `{authorization_scope.get('approved_scope', {}).get('allowed_data_mode')}`",
            f"- approved_handoff_mode: `{authorization_scope.get('approved_scope', {}).get('allowed_handoff_mode')}`",
            f"- approved_receipt_mode: `{authorization_scope.get('approved_scope', {}).get('allowed_receipt_mode')}`",
            f"- allowed_scenarios: `{authorization_scope.get('approved_scope', {}).get('allowed_scenarios')}`",
            f"- required_external_targets: `{authorization_scope.get('requested_scope', {}).get('required_external_targets')}`",
            f"- allowed_external_targets: `{authorization_scope.get('approved_scope', {}).get('allowed_external_targets')}`",
            f"- required_action_modes: `{authorization_scope.get('requested_scope', {}).get('required_action_modes')}`",
            f"- allowed_action_modes: `{authorization_scope.get('approved_scope', {}).get('allowed_action_modes')}`",
            f"- missing_external_targets: `{authorization_scope.get('missing_external_targets')}`",
            f"- missing_action_modes: `{authorization_scope.get('missing_action_modes')}`",
            "",
        ]
    )
    if authorization_scope.get("scope_checks"):
        lines.append("Scope checks:")
        for key, value in authorization_scope.get("scope_checks", {}).items():
            lines.append(f"- {key}: `{value}`")
        lines.append("")
    if authorization_scope.get("safety_control_checks"):
        lines.append("Safety control checks:")
        for key, value in authorization_scope.get("safety_control_checks", {}).items():
            lines.append(f"- {key}: `{value}`")
        lines.append("")
    if authorization_scope.get("open_items"):
        lines.append("Authorization scope open items:")
        lines.extend(f"- `{item}`" for item in authorization_scope.get("open_items", []))
        lines.append("")
 
    if report.get("blocking_items"):
        lines.extend(["## Blocking Items", ""])
        lines.extend(f"- `{item}`" for item in report.get("blocking_items", []))
        lines.append("")

    bundle_profile = bundle_check.get("profile", {})
    bundle_samples = bundle_check.get("samples", {})
    bundle_redaction = bundle_check.get("sample_redaction", {})
    bundle_receipts = bundle_check.get("receipts", {})
    bundle_gate = bundle_check.get("readiness_gate", {})
    if bundle_check.get("blocking_items"):
        lines.extend(["## Bundle Check Open Items", ""])
        lines.extend(f"- `{item}`" for item in bundle_check.get("blocking_items", []))
        if bundle_profile.get("unresolved_env_refs"):
            lines.append("Unresolved environment variables:")
            lines.extend(f"- `{item}`" for item in bundle_profile.get("unresolved_env_refs", []))
        if bundle_samples.get("missing_files"):
            lines.append("Missing sample files:")
            lines.extend(f"- `{item}`" for item in bundle_samples.get("missing_files", []))
        if bundle_samples.get("failed_datasets"):
            lines.append("Failed sample datasets:")
            lines.extend(f"- `{item}`" for item in bundle_samples.get("failed_datasets", []))
        if bundle_samples.get("quality_summary"):
            lines.append(f"Sample quality summary: `{bundle_samples.get('quality_summary')}`")
        if bundle_redaction.get("findings"):
            lines.append("Sample redaction findings:")
            for item in bundle_redaction.get("findings", [])[:20]:
                lines.append(f"- `{item.get('path')}` `{item.get('kind')}`: {item.get('detail')}")
        if bundle_receipts.get("top_level_errors"):
            lines.append("Receipt sample errors:")
            lines.extend(f"- `{item}`" for item in bundle_receipts.get("top_level_errors", []))
        if bundle_gate.get("failed_checks"):
            lines.append("Readiness gate failed checks:")
            lines.extend(f"- `{item}`" for item in bundle_gate.get("failed_checks", []))
        lines.append("")

    lines.extend(
        [
            "## Operator Data Contract Diagnostics",
            "",
            f"- contract_check_ready: `{contract_check.get('contract_check_ready')}`",
            f"- production_evidence: `{contract_check.get('production_evidence')}`",
            f"- readiness_scope: `{contract_check.get('readiness_scope')}`",
            f"- external_sample_ready: `{contract_check.get('external_sample_ready')}`",
            f"- external_sample_gap_open_items: `{contract_check.get('external_sample_gap', {}).get('open_items')}`",
            f"- external_sample_quality_summary: `{contract_check.get('external_sample_gap', {}).get('quality_summary')}`",
            f"- external_sample_quality_open_items: `{contract_check.get('external_sample_gap', {}).get('quality_open_items')}`",
            f"- evidence_boundary_note: {contract_check.get('evidence_boundary_note')}",
            "",
        ]
    )
    if contract_check.get("missing_files"):
        lines.append("Missing contract sample files:")
        lines.extend(f"- `{item}`" for item in contract_check.get("missing_files", []))
        lines.append("")
    if contract_check.get("failed_dataset_details"):
        lines.append("Failed dataset diagnostics:")
        for item in contract_check.get("failed_dataset_details", [])[:20]:
            lines.append(
                f"- `{item.get('file')}` status=`{item.get('status')}` "
                f"failures=`{item.get('failure_categories', [])}` warnings=`{item.get('warning_categories', [])}`"
            )
        lines.append("")

    if contract_check.get("ready") is not True:
        lines.extend(["## Operator Data Contract Open Items", ""])
        if contract_check.get("message"):
            lines.append(f"- {contract_check.get('message')}")
        if contract_check.get("missing_files"):
            lines.append("Missing files:")
            lines.extend(f"- `{item}`" for item in contract_check.get("missing_files", []))
        if contract_check.get("failed_datasets"):
            lines.append("Failed datasets:")
            lines.extend(f"- `{item}`" for item in contract_check.get("failed_datasets", []))
        if contract_check.get("failure_category_counts"):
            lines.append("Failure categories:")
            for name, count in contract_check.get("failure_category_counts", {}).items():
                lines.append(f"- `{name}`: `{count}`")
        if contract_check.get("warning_category_counts"):
            lines.append("Warning categories:")
            for name, count in contract_check.get("warning_category_counts", {}).items():
                lines.append(f"- `{name}`: `{count}`")
        if contract_check.get("next_best_action"):
            lines.append(f"Next action: {contract_check.get('next_best_action')}")
        if contract_check.get("errors"):
            lines.append("Errors:")
            lines.extend(f"- `{item}`" for item in contract_check.get("errors", []))
        lines.append("")

    if receipt_contract.get("ready") is not True:
        lines.extend(["## NOC Receipt Contract Open Items", ""])
        if receipt_contract.get("message"):
            lines.append(f"- {receipt_contract.get('message')}")
        if receipt_contract.get("top_level_errors"):
            lines.append("Top-level errors:")
            lines.extend(f"- `{item}`" for item in receipt_contract.get("top_level_errors", []))
        for item in receipt_contract.get("blocked_incidents", []):
            blockers = item.get("closeout_blockers", [])
            lines.append(
                f"- incident `{item.get('incident_id')}` blockers: "
                + ", ".join(f"`{blocker}`" for blocker in blockers)
            )
        lines.append("")

    lines.extend(["## Validation Commands", ""])
    for item in report.get("validation_commands", []):
        lines.extend(
            [
                f"### {item.get('name')}",
                "",
                "```powershell",
                str(item.get("command")),
                "```",
                "",
            ]
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_evidence_pack(
    bundle_dir: Path | None = None,
    profile: Path | None = None,
    sample_dir: Path | None = None,
    receipt_sample_path: Path | None = None,
    manifest: Path | None = None,
    check_env: bool = False,
    mapping_profile: str | None = "mock_vendor_envelope",
    require_redaction: bool = True,
    require_receipt_closeout_ready: bool = True,
    run_demo: bool = False,
    allow_external_submission: bool = False,
    pilot_authorization_path: Path | None = None,
    pilot_approval_id: str | None = None,
    pilot_window_start: str | None = None,
    pilot_window_end: str | None = None,
    pilot_approver: str | None = None,
    scenario_id: str | None = None,
    demo_timeout_seconds: int = 120,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    resolved_bundle = bundle_dir.resolve() if bundle_dir else None
    resolved_profile = _resolve_profile(resolved_bundle, profile)
    resolved_sample_dir = _resolve_sample_dir(resolved_bundle, sample_dir)
    resolved_receipt_sample_path = _resolve_receipt_sample_path(resolved_bundle, receipt_sample_path)
    resolved_manifest = _resolve_manifest(resolved_bundle, manifest)
    resolved_pilot_authorization_path = _resolve_pilot_authorization_path(
        resolved_bundle,
        pilot_authorization_path,
    )
    pilot_authorization_file = _load_pilot_authorization(resolved_pilot_authorization_path)
    file_values = pilot_authorization_file.get("values", {})
    cli_authorization_supplied = any(
        str(value or "").strip()
        for value in (
            pilot_approval_id,
            pilot_window_start,
            pilot_window_end,
            pilot_approver,
        )
    )
    pilot_authorization_source = (
        "cli"
        if cli_authorization_supplied
        else ("file" if pilot_authorization_file.get("status") == "ok" else "missing")
    )
    effective_pilot_approval_id = pilot_approval_id or file_values.get("approval_id")
    effective_pilot_window_start = pilot_window_start or file_values.get("window_start")
    effective_pilot_window_end = pilot_window_end or file_values.get("window_end")
    effective_pilot_approver = pilot_approver or file_values.get("approver")
    effective_scenario_id = scenario_id or DEFAULT_SCENARIO_ID

    checklist = build_checklist(
        output_json=None,
        output_md=None,
        bundle_dir=str(resolved_bundle) if resolved_bundle else DEFAULT_BUNDLE_DIR,
        profile_path=str(resolved_profile) if resolved_profile else DEFAULT_PROFILE_PATH,
        sample_dir=str(resolved_sample_dir) if resolved_sample_dir else DEFAULT_SAMPLE_DIR,
        receipt_sample_path=(
            str(resolved_receipt_sample_path)
            if resolved_receipt_sample_path
            else DEFAULT_RECEIPT_SAMPLE_PATH
        ),
    )
    bundle = run_bundle_check(
        bundle_dir=resolved_bundle,
        profile_path=resolved_profile,
        sample_dir=resolved_sample_dir,
        receipt_sample_path=resolved_receipt_sample_path,
        manifest_path=resolved_manifest,
        check_env=check_env,
        require_manifest=True,
        require_redaction_scan=require_redaction,
        require_endpoint_reachability=True,
        sample_profile=mapping_profile or "mock_vendor_envelope",
        output_json=None,
        output_md=None,
    )
    contract = _contract_check(resolved_sample_dir, mapping_profile, require_redaction)
    contract = _contract_boundary(contract, bundle, require_redaction)
    receipt_contract = _receipt_contract_check(
        resolved_receipt_sample_path,
        require_redaction,
        require_receipt_closeout_ready,
    )
    pilot_authorization = _pilot_authorization(
        allow_external_submission,
        effective_pilot_approval_id,
        effective_pilot_window_start,
        effective_pilot_window_end,
        effective_pilot_approver,
        source=pilot_authorization_source,
        authorization_file=pilot_authorization_file,
        scenario_id=effective_scenario_id,
    ) if run_demo else {
        "required": False,
        "ready": False,
        "reason": "run_demo_not_requested",
        "allow_external_submission": allow_external_submission,
        "approval_id": effective_pilot_approval_id,
        "window_start": effective_pilot_window_start,
        "window_end": effective_pilot_window_end,
        "approver": effective_pilot_approver,
        "source": pilot_authorization_source,
        "authorization_file": pilot_authorization_file,
        "scenario_id": effective_scenario_id,
        "missing_fields": [],
        "errors": [],
    }
    if (
        run_demo
        and allow_external_submission
        and not cli_authorization_supplied
        and pilot_authorization_file.get("status") == "failed"
    ):
        pilot_authorization = {
            "required": True,
            "ready": False,
            "reason": "pilot_authorization_file_invalid",
            "allow_external_submission": allow_external_submission,
            "approval_id": None,
            "window_start": None,
            "window_end": None,
            "approver": None,
            "source": "file",
            "authorization_file": pilot_authorization_file,
            "scenario_id": effective_scenario_id,
            "missing_fields": [],
            "errors": pilot_authorization_file.get("errors", []),
        }
    demo = _run_demo(
        resolved_profile,
        effective_scenario_id,
        demo_timeout_seconds,
        pilot_authorization,
    ) if run_demo else {
        "status": "skipped",
        "ready": False,
        "required": False,
        "reason": "run_demo_not_requested",
    }
    pilot_authorization_scope = _pilot_authorization_scope_diagnostics(
        pilot_authorization_file,
        pilot_authorization,
        effective_scenario_id,
    )

    blocking_items = []
    if bundle.get("production_applicable") is not True:
        blocking_items.extend(bundle.get("blocking_items", []))
    if contract.get("ready") is not True:
        blocking_items.append("operator_data_contract_check_not_ready")
    if receipt_contract.get("ready") is not True:
        blocking_items.append("noc_receipt_contract_check_not_ready")
    if run_demo and demo.get("ready") is not True:
        blocking_items.append("production_like_demo_not_ready")
        if demo.get("reason") == "external_submission_not_confirmed":
            blocking_items.append("external_submission_not_confirmed")
        elif demo.get("reason") in {
            "pilot_authorization_missing",
            "pilot_authorization_file_invalid",
            "pilot_authorization_controls_not_approved",
            "pilot_window_invalid",
            "pilot_window_not_active",
        }:
            blocking_items.append(demo.get("reason"))
    if not require_redaction:
        blocking_items.append("redaction_gate_disabled")
    if not require_receipt_closeout_ready:
        blocking_items.append("receipt_closeout_gate_disabled")
    blocking_items = list(dict.fromkeys(blocking_items))

    production_applicable = (
        bundle.get("production_applicable") is True
        and contract.get("ready") is True
        and receipt_contract.get("ready") is True
        and require_redaction
        and require_receipt_closeout_ready
        and (not run_demo or demo.get("ready") is True)
    )
    if production_applicable:
        status = "production_ready"
    elif run_demo and demo.get("status") == "blocked":
        status = "production_like_demo_blocked"
    else:
        status = checklist.get("status", "needs_operator_inputs")
    report = {
        "status": status,
        "production_applicable": production_applicable,
        "controlled_pilot_ready": production_applicable and run_demo and demo.get("ready") is True,
        "next_best_action": (
            "Run a controlled production-like NOC pilot."
            if production_applicable and run_demo and demo.get("ready") is True
            else (
                "Run the production-like demo with --run-demo before declaring controlled pilot readiness."
                if production_applicable
                else (
                    (
                        "Confirm operator approval metadata, safety controls, and an active pilot window, "
                        "then re-run with --allow-external-submission."
                    )
                    if run_demo and demo.get("status") == "blocked"
                    else checklist.get("next_best_action")
                )
            )
        ),
        "inputs": {
            "bundle_dir": str(resolved_bundle) if resolved_bundle else None,
            "profile": str(resolved_profile) if resolved_profile else None,
            "sample_dir": str(resolved_sample_dir) if resolved_sample_dir else None,
            "receipt_sample_path": str(resolved_receipt_sample_path) if resolved_receipt_sample_path else None,
            "manifest": str(resolved_manifest) if resolved_manifest else None,
            "pilot_authorization_path": (
                str(resolved_pilot_authorization_path)
                if resolved_pilot_authorization_path
                else None
            ),
            "mapping_profile": mapping_profile,
            "require_redaction": require_redaction,
            "require_receipt_closeout_ready": require_receipt_closeout_ready,
            "run_demo": run_demo,
            "allow_external_submission": allow_external_submission,
            "pilot_approval_id": effective_pilot_approval_id,
            "pilot_window_start": effective_pilot_window_start,
            "pilot_window_end": effective_pilot_window_end,
            "pilot_approver": effective_pilot_approver,
            "pilot_authorization_source": pilot_authorization_source,
            "scenario_id": effective_scenario_id,
        },
        "safety_controls": {
            "redaction_required": require_redaction,
            "receipt_closeout_ready_required": require_receipt_closeout_ready,
            "ready": require_redaction and require_receipt_closeout_ready,
        },
        "pilot_authorization": pilot_authorization,
        "pilot_authorization_scope": pilot_authorization_scope,
        "blocking_items": blocking_items,
        "checklist": {
            "status": checklist.get("status"),
            "open_items": checklist.get("open_items", []),
            "production_applicable": checklist.get("production_applicable"),
            "rehearsal_ready": checklist.get("rehearsal_ready"),
        },
        "bundle_check": {
            "status": bundle.get("status"),
            "production_applicable": bundle.get("production_applicable"),
            "blocking_items": bundle.get("blocking_items", []),
            "profile": bundle.get("profile", {}),
            "sample_redaction": bundle.get("sample_redaction", {}),
            "samples": bundle.get("samples", {}),
            "receipts": bundle.get("receipts", {}),
            "reachability": bundle.get("reachability", {}),
            "readiness_gate": bundle.get("readiness_gate", {}),
        },
        "contract_check": contract,
        "receipt_contract_check": receipt_contract,
        "production_like_demo": demo,
        "validation_commands": checklist.get("validation_commands", []),
        "acceptance_criteria": checklist.get("acceptance_criteria", []),
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate NOC pilot evidence for operator handoff or production-like validation.")
    parser.add_argument("--bundle-dir", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--sample-dir", type=Path)
    parser.add_argument("--receipt-sample-path", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument("--mapping-profile", default="mock_vendor_envelope")
    parser.add_argument("--skip-redaction", action="store_true")
    parser.add_argument("--skip-receipt-closeout-ready", action="store_true")
    parser.add_argument("--run-demo", action="store_true")
    parser.add_argument(
        "--allow-external-submission",
        action="store_true",
        help=(
            "Allow --run-demo to submit real_api handoff records. Use only after "
            "operator approval in a controlled pilot window."
        ),
    )
    parser.add_argument(
        "--pilot-authorization-path",
        type=Path,
        help=(
            "Path to pilot_authorization.json with approval id, approver, and "
            "approved external-submission window. Defaults to the bundle root when --bundle-dir is used."
        ),
    )
    parser.add_argument(
        "--pilot-approval-id",
        help="Operator-approved change, ticket, or pilot authorization identifier for external submission.",
    )
    parser.add_argument(
        "--pilot-window-start",
        help="Timezone-aware ISO-8601 start time for the approved external-submission pilot window.",
    )
    parser.add_argument(
        "--pilot-window-end",
        help="Timezone-aware ISO-8601 end time for the approved external-submission pilot window.",
    )
    parser.add_argument(
        "--pilot-approver",
        help="Operator approver or approval group that authorized the external-submission pilot window.",
    )
    parser.add_argument("--scenario-id")
    parser.add_argument("--demo-timeout-seconds", type=int, default=120)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_evidence_pack(
        bundle_dir=args.bundle_dir,
        profile=args.profile,
        sample_dir=args.sample_dir,
        receipt_sample_path=args.receipt_sample_path,
        manifest=args.manifest,
        check_env=args.check_env,
        mapping_profile=args.mapping_profile,
        require_redaction=not args.skip_redaction,
        require_receipt_closeout_ready=not args.skip_receipt_closeout_ready,
        run_demo=args.run_demo,
        allow_external_submission=args.allow_external_submission,
        pilot_authorization_path=args.pilot_authorization_path,
        pilot_approval_id=args.pilot_approval_id,
        pilot_window_start=args.pilot_window_start,
        pilot_window_end=args.pilot_window_end,
        pilot_approver=args.pilot_approver,
        scenario_id=args.scenario_id,
        demo_timeout_seconds=args.demo_timeout_seconds,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] in {"ready_for_operator_handoff", "production_ready"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
