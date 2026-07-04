from __future__ import annotations

import argparse
import json
import sys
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

from network_demo.evaluation.run_integration_profile_check import run_check as run_profile_check
from network_demo.evaluation.run_integration_reachability_check import run_check as run_reachability_check
from network_demo.evaluation.operator_onboarding_validation import scan_sample_redaction
from network_demo.evaluation.run_noc_expert_feedback_audit import run_audit as run_expert_feedback_audit
from network_demo.evaluation.run_noc_receipt_contract_check import run_contract_check as run_receipt_contract_check
from network_demo.evaluation.run_production_readiness_gate import run_gate
from network_demo.evaluation.run_real_api_profile_check import (
    DEFAULT_PROFILE as DEFAULT_SAMPLE_PROFILE,
    run_profile_check as run_sample_profile_check,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_check.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_check.md"
PROFILE_CANDIDATES = (
    "operator_noc_profile.json",
    "operator_noc_profile.env.json",
    "profile.json",
)
RECEIPT_SAMPLE_CANDIDATES = (
    Path("receipts") / "noc_receipts.json",
    Path("samples") / "noc_receipts.json",
    Path("noc_receipts.json"),
)
EXPERT_FEEDBACK_CANDIDATES = (
    Path("expert_feedback") / "noc_expert_feedback.json",
    Path("samples") / "noc_expert_feedback.json",
    Path("noc_expert_feedback.json"),
)
MANIFEST_CANDIDATES = (
    "operator_onboarding_manifest.json",
    "manifest.json",
)
ALLOWED_DATA_CLASSIFICATIONS = {"sanitized", "anonymized", "synthetic_replay"}
SAFE_HEALTH_METHODS = {"GET", "HEAD", "OPTIONS"}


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
    if not bundle_dir:
        return None
    return bundle_dir / "samples"


def _resolve_manifest(bundle_dir: Path | None, manifest_path: Path | None) -> Path | None:
    if manifest_path:
        return manifest_path
    if not bundle_dir:
        return None
    for name in MANIFEST_CANDIDATES:
        candidate = bundle_dir / name
        if candidate.is_file():
            return candidate
    return bundle_dir / MANIFEST_CANDIDATES[0]


def _resolve_receipt_sample(bundle_dir: Path | None, receipt_sample_path: Path | None) -> Path | None:
    if receipt_sample_path:
        return receipt_sample_path
    if not bundle_dir:
        return None
    for name in RECEIPT_SAMPLE_CANDIDATES:
        candidate = bundle_dir / name
        if candidate.is_file():
            return candidate
    return bundle_dir / RECEIPT_SAMPLE_CANDIDATES[0]


def _resolve_expert_feedback(bundle_dir: Path | None, expert_feedback_path: Path | None) -> Path | None:
    if expert_feedback_path:
        return expert_feedback_path
    if not bundle_dir:
        return None
    for name in EXPERT_FEEDBACK_CANDIDATES:
        candidate = bundle_dir / name
        if candidate.is_file():
            return candidate
    return bundle_dir / EXPERT_FEEDBACK_CANDIDATES[0]


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and value > 0


def _validate_manifest(manifest_path: Path | None, require_manifest: bool) -> dict[str, Any]:
    if not manifest_path or not manifest_path.is_file():
        return {
            "status": "missing" if require_manifest else "skipped",
            "ready": not require_manifest,
            "manifest_path": str(manifest_path) if manifest_path else None,
            "errors": ["manifest_missing"] if require_manifest else [],
            "warnings": [],
        }

    errors: list[str] = []
    warnings: list[str] = []
    try:
        manifest = _load_json(manifest_path)
    except Exception as exc:
        return {
            "status": "failed",
            "ready": False,
            "manifest_path": str(manifest_path),
            "errors": [f"manifest_load_failed: {exc}"],
            "warnings": [],
        }
    if not isinstance(manifest, dict):
        return {
            "status": "failed",
            "ready": False,
            "manifest_path": str(manifest_path),
            "errors": ["manifest_root_must_be_object"],
            "warnings": [],
        }

    required_scalars = (
        "bundle_name",
        "schema_version",
        "owner_team",
        "environment",
        "data_classification",
        "generated_at",
    )
    for key in required_scalars:
        if not str(manifest.get(key) or "").strip():
            errors.append(f"{key}_missing")

    classification = manifest.get("data_classification")
    if classification not in ALLOWED_DATA_CLASSIFICATIONS:
        errors.append(
            "data_classification_must_be_one_of_"
            + "_".join(sorted(ALLOWED_DATA_CLASSIFICATIONS))
        )
    if manifest.get("sanitized") is not True:
        errors.append("sanitized_must_be_true")

    source_systems = manifest.get("source_systems")
    if not isinstance(source_systems, list) or not source_systems:
        errors.append("source_systems_must_be_non_empty_list")

    sample_policy = manifest.get("sample_policy")
    if not isinstance(sample_policy, dict):
        errors.append("sample_policy_missing")
        sample_policy = {}
    for key in ("contains_pii", "contains_secret", "contains_customer_identifiers"):
        if sample_policy.get(key) is not False:
            errors.append(f"sample_policy.{key}_must_be_false")
    if not str(sample_policy.get("redaction_method") or "").strip():
        errors.append("sample_policy.redaction_method_missing")
    retention_days = sample_policy.get("retention_days")
    if not _is_positive_int(retention_days):
        errors.append("sample_policy.retention_days_must_be_positive_int")
    elif retention_days > 90:
        warnings.append("sample_policy.retention_days_exceeds_90")

    health_policy = manifest.get("health_check_policy")
    if not isinstance(health_policy, dict):
        errors.append("health_check_policy_missing")
        health_policy = {}
    if health_policy.get("non_mutating") is not True:
        errors.append("health_check_policy.non_mutating_must_be_true")
    methods = health_policy.get("allowed_methods")
    if not isinstance(methods, list) or not methods:
        errors.append("health_check_policy.allowed_methods_missing")
    else:
        unsafe_methods = [str(method).upper() for method in methods if str(method).upper() not in SAFE_HEALTH_METHODS]
        if unsafe_methods:
            errors.append("health_check_policy.allowed_methods_contains_unsafe_" + "_".join(unsafe_methods))
    if health_policy.get("requires_auth") is not True:
        warnings.append("health_check_policy.requires_auth_should_be_true")

    production_gate = manifest.get("production_gate")
    if not isinstance(production_gate, dict):
        errors.append("production_gate_missing")
        production_gate = {}
    if production_gate.get("requires_endpoint_reachability") is not True:
        errors.append("production_gate.requires_endpoint_reachability_must_be_true")
    if production_gate.get("requires_external_receipts") is not True:
        errors.append("production_gate.requires_external_receipts_must_be_true")

    approvals = manifest.get("approvals")
    if not isinstance(approvals, dict):
        errors.append("approvals_missing")
        approvals = {}
    for key in ("data_owner", "security_reviewer"):
        if not str(approvals.get(key) or "").strip():
            errors.append(f"approvals.{key}_missing")

    ready = not errors
    return {
        "status": "warning" if ready and warnings else ("ok" if ready else "failed"),
        "ready": ready,
        "manifest_path": str(manifest_path),
        "bundle_name": manifest.get("bundle_name"),
        "schema_version": manifest.get("schema_version"),
        "environment": manifest.get("environment"),
        "data_classification": classification,
        "source_system_count": len(source_systems) if isinstance(source_systems, list) else 0,
        "retention_days": retention_days,
        "errors": errors,
        "warnings": warnings,
    }


def _profile_summary(report: dict[str, Any] | None, profile_path: Path | None) -> dict[str, Any]:
    if report is None:
        return {
            "status": "missing",
            "production_ready": False,
            "profile_path": str(profile_path) if profile_path else None,
            "summary": {"errors": 1, "warnings": 0},
        }
    return {
        "status": report.get("status"),
        "production_ready": report.get("production_ready"),
        "profile_path": report.get("profile_path"),
        "profile_name": report.get("profile_name"),
        "summary": report.get("summary", {}),
        "unresolved_env_refs": report.get("unresolved_env_refs", []),
        "errors": report.get("errors", []),
        "warnings": report.get("warnings", []),
        "production_demo_command": report.get("checks", {}).get("production_demo_command", {}),
    }


def _empty_sample_quality_summary() -> dict[str, Any]:
    return {
        "page_conflicts": 0,
        "duplicate_records": 0,
        "out_of_order_timestamps": 0,
        "invalid_timestamps": 0,
        "non_object_records": 0,
        "mapping_profile_unmatched": [],
    }


def _quality_summary_has_signal(summary: dict[str, Any]) -> bool:
    for key in (
        "page_conflicts",
        "duplicate_records",
        "out_of_order_timestamps",
        "invalid_timestamps",
        "non_object_records",
    ):
        try:
            if int(summary.get(key) or 0) > 0:
                return True
        except (TypeError, ValueError):
            continue
    return bool(summary.get("mapping_profile_unmatched"))


def _sample_summary(report: dict[str, Any] | None, sample_dir: Path | None) -> dict[str, Any]:
    if report is None:
        return {
            "status": "missing",
            "production_sample_ready": False,
            "sample_dir": str(sample_dir) if sample_dir else None,
            "summary": {"failed": 1, "warnings": 0, "precheck_errors": 1},
            "quality_summary": _empty_sample_quality_summary(),
        }
    coverage = report.get("sample_coverage", {})
    failed_datasets = [
        item.get("dataset")
        for item in report.get("datasets", [])
        if isinstance(item, dict) and item.get("status") != "ok"
    ]
    return {
        "status": report.get("status"),
        "production_sample_ready": report.get("production_sample_ready"),
        "profile": report.get("profile"),
        "sample_dir": report.get("sample_dir"),
        "dataset_count": report.get("dataset_count"),
        "summary": report.get("summary", {}),
        "expected_sample_count": len(coverage.get("expected_files", [])),
        "found_sample_count": len(coverage.get("found_files", [])),
        "missing_files": coverage.get("missing_files", []),
        "failed_datasets": failed_datasets,
        "precheck_errors": report.get("precheck_errors", []),
        "quality_summary": report.get("quality_summary", _empty_sample_quality_summary()),
    }


def _run_receipt_sample_check(receipt_sample_path: Path, require_redaction: bool) -> dict[str, Any]:
    try:
        return run_receipt_contract_check(
            sample_path=receipt_sample_path,
            require_redaction=require_redaction,
            require_closeout_ready=True,
            output_json=None,
            output_md=None,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "contract_ready": False,
            "closeout_ready": False,
            "sample_path": str(receipt_sample_path),
            "top_level_errors": [f"receipt_check_failed: {exc}"],
            "incidents": [],
            "redaction": {"status": "failed", "ready": False, "finding_count": 0},
            "summary": {"top_level_errors": 1},
        }


def _receipt_summary(
    report: dict[str, Any] | None,
    receipt_sample_path: Path | None,
    skipped: bool,
) -> dict[str, Any]:
    if skipped:
        return {
            "status": "skipped",
            "ready": False,
            "receipt_sample_path": str(receipt_sample_path) if receipt_sample_path else None,
            "contract_ready": False,
            "closeout_ready": False,
            "summary": {},
            "top_level_errors": [],
            "blocked_incidents": [],
        }
    if report is None:
        return {
            "status": "missing",
            "ready": False,
            "receipt_sample_path": str(receipt_sample_path) if receipt_sample_path else None,
            "contract_ready": False,
            "closeout_ready": False,
            "summary": {"top_level_errors": 1},
            "top_level_errors": ["receipt_sample_missing"],
            "blocked_incidents": [],
        }
    return {
        "status": report.get("status"),
        "ready": (
            report.get("status") == "ok"
            and report.get("contract_ready") is True
            and report.get("closeout_ready") is True
        ),
        "receipt_sample_path": report.get("sample_path") or str(receipt_sample_path) if receipt_sample_path else None,
        "contract_ready": report.get("contract_ready"),
        "closeout_ready": report.get("closeout_ready"),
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
            if isinstance(item, dict) and item.get("closeout_ready") is not True
        ],
    }


def _run_expert_feedback_check(expert_feedback_path: Path) -> dict[str, Any]:
    try:
        return run_expert_feedback_audit(
            feedback_path=expert_feedback_path,
            output_json=None,
            output_md=None,
            require_production_feedback=True,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "production_feedback_evidence": False,
            "feedback_path": str(expert_feedback_path),
            "errors": [f"expert_feedback_audit_failed: {exc}"],
        }


def _expert_feedback_summary(
    report: dict[str, Any] | None,
    expert_feedback_path: Path | None,
) -> dict[str, Any]:
    if report is None:
        return {
            "status": "missing",
            "ready": False,
            "feedback_path": str(expert_feedback_path) if expert_feedback_path else None,
            "production_feedback_evidence": False,
            "agreement_summary": {},
            "checks": {},
            "errors": ["expert_feedback_missing"],
        }
    return {
        "status": report.get("status"),
        "ready": report.get("status") == "ok" and report.get("production_feedback_evidence") is True,
        "feedback_path": report.get("feedback_path") or str(expert_feedback_path) if expert_feedback_path else None,
        "feedback_scope": report.get("feedback_scope"),
        "production_feedback_evidence": report.get("production_feedback_evidence"),
        "scenario_count": report.get("scenario_count"),
        "feedback_record_count": report.get("feedback_record_count"),
        "agreement_summary": report.get("agreement_summary", {}),
        "checks": report.get("checks", {}),
        "errors": report.get("errors", []),
        "next_best_action": report.get("next_best_action"),
    }


def _reachability_summary(report: dict[str, Any] | None, skipped: bool) -> dict[str, Any]:
    if skipped:
        return {"status": "skipped", "ok": False, "failed_sections": []}
    if report is None:
        return {"status": "missing", "ok": False, "failed_sections": []}
    return {
        "status": report.get("status"),
        "ok": report.get("status") == "ok",
        "failed_sections": report.get("failed_sections", []),
        "checks": [
            {
                "section": item.get("section"),
                "ok": item.get("ok"),
                "status_code": item.get("status_code"),
                "url": item.get("url"),
                "auth_header_names": item.get("auth_header_names", []),
                "error": item.get("error"),
            }
            for item in report.get("checks", [])
        ],
    }


def _gate_summary(report: dict[str, Any]) -> dict[str, Any]:
    failed_checks = [
        item.get("name")
        for item in report.get("checks", [])
        if isinstance(item, dict) and item.get("ok") is not True
    ]
    return {
        "status": report.get("status"),
        "production_applicable": report.get("production_applicable"),
        "rehearsal_ready": report.get("rehearsal_ready"),
        "summary": report.get("summary", {}),
        "failed_checks": failed_checks,
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    blocking_items = report.get("blocking_items", [])
    redaction_findings = report.get("sample_redaction", {}).get("findings", [])
    sample_report = report.get("samples", {})
    receipt_report = report.get("receipts", {})
    expert_feedback = report.get("expert_feedback", {})
    reachability = report.get("reachability", {})
    readiness_gate = report.get("readiness_gate", {})

    lines = [
        "# Operator Onboarding Bundle Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- bundle_dir: `{report.get('bundle_dir')}`",
        f"- profile_path: `{report.get('profile', {}).get('profile_path')}`",
        f"- sample_dir: `{report.get('samples', {}).get('sample_dir')}`",
        f"- manifest_path: `{report.get('manifest', {}).get('manifest_path')}`",
        f"- blocking_items: `{report.get('blocking_items')}`",
        "",
        "## Summary",
        "",
        f"- manifest_ready: `{report.get('manifest', {}).get('ready')}`",
        f"- sample_redaction_ready: `{report.get('sample_redaction', {}).get('ready')}`",
        f"- profile_ready: `{report.get('profile', {}).get('production_ready')}`",
        f"- sample_ready: `{report.get('samples', {}).get('production_sample_ready')}`",
        f"- receipt_ready: `{report.get('receipts', {}).get('ready')}`",
        f"- expert_feedback_ready: `{expert_feedback.get('ready')}`",
        f"- reachability_ok: `{report.get('reachability', {}).get('ok')}`",
        f"- gate_status: `{report.get('readiness_gate', {}).get('status')}`",
        "",
    ]

    if blocking_items:
        lines.extend(["## Blocking Items", ""])
        lines.extend(f"- `{item}`" for item in blocking_items)
        lines.append("")

    if redaction_findings:
        lines.extend(
            [
                "## Redaction Findings",
                "",
                "| Path | Kind | Detail |",
                "| --- | --- | --- |",
            ]
        )
        for item in redaction_findings[:30]:
            lines.append(
                f"| `{item.get('path')}` | `{item.get('kind')}` | {item.get('detail')} |"
            )
        if len(redaction_findings) > 30:
            lines.append(f"| `...` | `truncated` | {len(redaction_findings) - 30} more findings omitted |")
        lines.append("")

    missing_files = sample_report.get("missing_files", [])
    failed_datasets = sample_report.get("failed_datasets", [])
    precheck_errors = sample_report.get("precheck_errors", [])
    quality_summary = sample_report.get("quality_summary", {})
    if missing_files or failed_datasets or precheck_errors or _quality_summary_has_signal(quality_summary):
        lines.extend(["## Sample Mapping Open Items", ""])
        if missing_files:
            lines.append("Missing sample files:")
            lines.extend(f"- `{item}`" for item in missing_files)
        if failed_datasets:
            lines.append("Failed datasets:")
            lines.extend(f"- `{item}`" for item in failed_datasets)
        if precheck_errors:
            lines.append("Precheck errors:")
            lines.extend(f"- `{item}`" for item in precheck_errors)
        if _quality_summary_has_signal(quality_summary):
            lines.append("Sample quality summary:")
            lines.append(f"- page_conflicts: `{quality_summary.get('page_conflicts')}`")
            lines.append(f"- duplicate_records: `{quality_summary.get('duplicate_records')}`")
            lines.append(
                f"- out_of_order_timestamps: `{quality_summary.get('out_of_order_timestamps')}`"
            )
            lines.append(f"- invalid_timestamps: `{quality_summary.get('invalid_timestamps')}`")
            lines.append(f"- non_object_records: `{quality_summary.get('non_object_records')}`")
            lines.append(
                f"- mapping_profile_unmatched: `{quality_summary.get('mapping_profile_unmatched')}`"
            )
        lines.append("")

    receipt_errors = receipt_report.get("top_level_errors", [])
    blocked_incidents = receipt_report.get("blocked_incidents", [])
    receipt_redaction = receipt_report.get("redaction", {})
    if receipt_errors or blocked_incidents or receipt_redaction.get("finding_count"):
        lines.extend(["## Receipt Contract Open Items", ""])
        if receipt_errors:
            lines.append("Top-level errors:")
            lines.extend(f"- `{item}`" for item in receipt_errors)
        for incident in blocked_incidents:
            blockers = incident.get("closeout_blockers", [])
            lines.append(
                f"- incident `{incident.get('incident_id')}` blockers: "
                + ", ".join(f"`{item}`" for item in blockers)
            )
        if receipt_redaction.get("finding_count"):
            lines.append(
                f"- receipt redaction findings: `{receipt_redaction.get('finding_count')}`"
            )
        lines.append("")

    failed_reachability = [
        item for item in reachability.get("checks", []) if isinstance(item, dict) and item.get("ok") is not True
    ]
    if failed_reachability:
        lines.extend(
            [
                "## Endpoint Reachability Open Items",
                "",
                "| Section | Status | URL | Error |",
                "| --- | --- | --- | --- |",
            ]
        )
        for item in failed_reachability:
            lines.append(
                f"| `{item.get('section')}` | `{item.get('status_code')}` | `{item.get('url')}` | `{item.get('error')}` |"
            )
        lines.append("")

    failed_gate_checks = readiness_gate.get("failed_checks", [])
    if failed_gate_checks:
        lines.extend(["## Readiness Gate Open Items", ""])
        lines.extend(f"- `{item}`" for item in failed_gate_checks)
        lines.append("")

    demo_command = report.get("profile", {}).get("production_demo_command", {}).get("command")
    if demo_command:
        lines.extend(["## Production Demo Command", "", f"```powershell\n{demo_command}\n```", ""])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_bundle_check(
    bundle_dir: Path | None = None,
    profile_path: Path | None = None,
    sample_dir: Path | None = None,
    receipt_sample_path: Path | None = None,
    expert_feedback_path: Path | None = None,
    manifest_path: Path | None = None,
    check_env: bool = False,
    require_manifest: bool = True,
    require_redaction_scan: bool = True,
    require_endpoint_reachability: bool = True,
    require_receipt_sample: bool = True,
    sample_profile: str = DEFAULT_SAMPLE_PROFILE,
    sample_mapping_path: Path | None = None,
    include_sample_smoke_artifacts: bool = True,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    resolved_bundle_dir = bundle_dir.resolve() if bundle_dir else None
    resolved_profile = _resolve_profile(resolved_bundle_dir, profile_path)
    resolved_sample_dir = _resolve_sample_dir(resolved_bundle_dir, sample_dir)
    resolved_receipt_sample_path = _resolve_receipt_sample(resolved_bundle_dir, receipt_sample_path)
    resolved_expert_feedback_path = _resolve_expert_feedback(resolved_bundle_dir, expert_feedback_path)
    resolved_manifest = _resolve_manifest(resolved_bundle_dir, manifest_path)

    blocking_items: list[str] = []
    profile_report: dict[str, Any] | None = None
    sample_report: dict[str, Any] | None = None
    receipt_report: dict[str, Any] | None = None
    expert_feedback_report: dict[str, Any] | None = None
    reachability_report: dict[str, Any] | None = None
    manifest_report = _validate_manifest(resolved_manifest, require_manifest)
    if manifest_report.get("ready") is not True:
        blocking_items.append("manifest_not_ready")
    redaction_report = scan_sample_redaction(resolved_sample_dir, require_redaction_scan)
    if redaction_report.get("ready") is not True:
        blocking_items.append("sample_redaction_not_ready")

    if not resolved_profile or not resolved_profile.is_file():
        blocking_items.append("profile_missing")
    else:
        profile_report = run_profile_check(
            profile_path=resolved_profile,
            output_json=None,
            output_md=None,
            production=True,
            check_env=check_env,
            fail_on_warnings=True,
        )
        if profile_report.get("production_ready") is not True:
            blocking_items.append("profile_not_production_ready")

    if not resolved_sample_dir or not resolved_sample_dir.is_dir():
        blocking_items.append("sample_dir_missing")
    else:
        sample_report = run_sample_profile_check(
            sample_dir=resolved_sample_dir,
            profile=sample_profile,
            mapping_path=sample_mapping_path,
            json_output=None,
            markdown_output=None,
            require_external_samples=True,
            fail_on_warnings=True,
        )
        if sample_report.get("production_sample_ready") is not True:
            blocking_items.append("samples_not_production_ready")

    if require_receipt_sample and (
        not resolved_receipt_sample_path or not resolved_receipt_sample_path.exists()
    ):
        blocking_items.append("receipt_sample_missing")
    elif resolved_receipt_sample_path and resolved_receipt_sample_path.exists():
        receipt_report = _run_receipt_sample_check(
            resolved_receipt_sample_path,
            require_redaction=require_redaction_scan,
        )
        if not (
            receipt_report.get("status") == "ok"
            and receipt_report.get("contract_ready") is True
            and receipt_report.get("closeout_ready") is True
        ):
            blocking_items.append("receipt_sample_not_ready")

    if not resolved_expert_feedback_path or not resolved_expert_feedback_path.exists():
        blocking_items.append("expert_feedback_missing")
    else:
        expert_feedback_report = _run_expert_feedback_check(resolved_expert_feedback_path)
        if not (
            expert_feedback_report.get("status") == "ok"
            and expert_feedback_report.get("production_feedback_evidence") is True
        ):
            blocking_items.append("expert_feedback_not_ready")

    if require_endpoint_reachability:
        if not resolved_profile or not resolved_profile.is_file():
            blocking_items.append("reachability_profile_missing")
        else:
            reachability_report = run_reachability_check(
                profile_path=resolved_profile,
                output_json=None,
                output_md=None,
            )
            if reachability_report.get("status") != "ok":
                blocking_items.append("endpoint_reachability_failed")

    gate = run_gate(
        output_json=None,
        output_md=None,
        production_profile=resolved_profile if resolved_profile and resolved_profile.is_file() else None,
        require_production_profile=True,
        check_env=check_env,
        require_endpoint_reachability=require_endpoint_reachability,
        sample_dir=resolved_sample_dir if resolved_sample_dir and resolved_sample_dir.is_dir() else None,
        require_sample_dir=True,
        sample_profile=sample_profile,
        sample_mapping_path=sample_mapping_path,
        include_sample_smoke_artifacts=include_sample_smoke_artifacts,
        receipt_sample_path=(
            resolved_receipt_sample_path
            if resolved_receipt_sample_path and resolved_receipt_sample_path.exists()
            else None
        ),
        require_receipt_sample=require_receipt_sample,
        require_receipt_redaction=require_redaction_scan,
        require_receipt_closeout_ready=True,
        expert_feedback_path=(
            resolved_expert_feedback_path
            if resolved_expert_feedback_path and resolved_expert_feedback_path.exists()
            else None
        ),
        require_expert_feedback=True,
    )
    if gate.get("production_applicable") is not True:
        blocking_items.append("production_readiness_gate_not_applicable")

    # Preserve order while removing duplicates.
    unique_blocking_items = list(dict.fromkeys(blocking_items))
    status = "ok" if not unique_blocking_items else "failed"
    report = {
        "status": status,
        "production_applicable": gate.get("production_applicable") is True,
        "bundle_dir": str(resolved_bundle_dir) if resolved_bundle_dir else None,
        "options": {
            "check_env": check_env,
            "require_manifest": require_manifest,
            "require_redaction_scan": require_redaction_scan,
            "require_endpoint_reachability": require_endpoint_reachability,
            "sample_profile": sample_profile,
            "sample_mapping_path": str(sample_mapping_path) if sample_mapping_path else None,
            "receipt_sample_path": str(resolved_receipt_sample_path) if resolved_receipt_sample_path else None,
            "expert_feedback_path": str(resolved_expert_feedback_path) if resolved_expert_feedback_path else None,
            "require_receipt_sample": require_receipt_sample,
            "include_sample_smoke_artifacts": include_sample_smoke_artifacts,
        },
        "blocking_items": unique_blocking_items,
        "manifest": manifest_report,
        "sample_redaction": redaction_report,
        "profile": _profile_summary(profile_report, resolved_profile),
        "samples": _sample_summary(sample_report, resolved_sample_dir),
        "receipts": _receipt_summary(
            receipt_report,
            resolved_receipt_sample_path,
            skipped=(
                not require_receipt_sample
                and not (resolved_receipt_sample_path and resolved_receipt_sample_path.exists())
            ),
        ),
        "expert_feedback": _expert_feedback_summary(expert_feedback_report, resolved_expert_feedback_path),
        "reachability": _reachability_summary(reachability_report, not require_endpoint_reachability),
        "readiness_gate": _gate_summary(gate),
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a private NOC operator onboarding bundle.")
    parser.add_argument("--bundle-dir", type=Path, help="Directory containing operator_noc_profile.json and samples/.")
    parser.add_argument("--profile", type=Path, help="Explicit integration profile path.")
    parser.add_argument("--sample-dir", type=Path, help="Explicit sanitized sample payload directory.")
    parser.add_argument("--receipt-sample-path", type=Path, help="Explicit sanitized NOC receipt sample path.")
    parser.add_argument("--expert-feedback-path", type=Path, help="Explicit operator-approved NOC expert feedback path.")
    parser.add_argument("--manifest", type=Path, help="Explicit operator onboarding manifest path.")
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument(
        "--skip-manifest",
        action="store_true",
        help="Skip operator onboarding manifest validation. Use only for local debugging.",
    )
    parser.add_argument(
        "--skip-redaction-scan",
        action="store_true",
        help="Skip sample redaction leak scanning. Use only for local debugging.",
    )
    parser.add_argument(
        "--skip-endpoint-reachability",
        action="store_true",
        help="Skip live endpoint health checks; report cannot become production_applicable.",
    )
    parser.add_argument(
        "--skip-receipt-sample",
        action="store_true",
        help="Skip external receipt sample validation. Use only for local debugging.",
    )
    parser.add_argument("--sample-profile", default=DEFAULT_SAMPLE_PROFILE)
    parser.add_argument("--sample-mapping-path", type=Path)
    parser.add_argument(
        "--skip-sample-smoke-artifacts",
        action="store_true",
        help="Do not require previously generated sample onboarding smoke artifacts.",
    )
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_bundle_check(
        bundle_dir=args.bundle_dir,
        profile_path=args.profile,
        sample_dir=args.sample_dir,
        receipt_sample_path=args.receipt_sample_path,
        expert_feedback_path=args.expert_feedback_path,
        manifest_path=args.manifest,
        check_env=args.check_env,
        require_manifest=not args.skip_manifest,
        require_redaction_scan=not args.skip_redaction_scan,
        require_endpoint_reachability=not args.skip_endpoint_reachability,
        require_receipt_sample=not args.skip_receipt_sample,
        sample_profile=args.sample_profile,
        sample_mapping_path=args.sample_mapping_path,
        include_sample_smoke_artifacts=not args.skip_sample_smoke_artifacts,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
