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

from network_demo.adapters.mock_real_api_server import DATASET_FILES
from network_demo.evaluation.run_noc_pilot_evidence_pack import run_evidence_pack
from network_demo.evaluation.run_operator_evidence_intake_audit import run_audit
from network_demo.evaluation.run_pilot_authorization_check import run_check as run_authorization_check
from network_demo.evaluation.run_production_readiness_gate import run_gate


DEFAULT_BUNDLE_DIR = Path(r"D:\secure\operator_onboarding_bundle")
DEFAULT_PROFILE = Path(r"D:\secure\profiles\operator_noc_profile.json")
DEFAULT_SAMPLE_DIR = Path(r"D:\secure\samples\operator_payloads")
DEFAULT_RECEIPT_SAMPLE_PATH = Path(r"D:\secure\samples\noc_receipts.json")
DEFAULT_EXPERT_FEEDBACK_PATH = Path(r"D:\secure\samples\noc_expert_feedback.json")
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_preflight.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_preflight.md"
DEFAULT_SCENARIO_ID = "CASE-5G-SPEED-DROP-001"
SELF_REFERENTIAL_GATE_CHECKS = {"noc_pilot_evidence_archive_smoke"}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _unique(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value in (None, ""):
            continue
        text = str(value)
        if text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _failed_checks(
    report: dict[str, Any],
    severity: str | None = None,
    *,
    exclude_self_referential: bool = False,
) -> list[str]:
    names: list[str] = []
    for item in report.get("checks", []):
        if not isinstance(item, dict) or item.get("ok") is True:
            continue
        if exclude_self_referential and str(item.get("name")) in SELF_REFERENTIAL_GATE_CHECKS:
            continue
        if severity and item.get("severity") != severity:
            continue
        names.append(str(item.get("name")))
    return names


def _rehearsal_ready_without_self_reference(report: dict[str, Any]) -> bool:
    checks = [item for item in report.get("checks", []) if isinstance(item, dict)]
    if not checks:
        return report.get("rehearsal_ready") is True
    return not _failed_checks(
        report,
        severity="error",
        exclude_self_referential=True,
    )


def _self_referential_checks(report: dict[str, Any]) -> list[str]:
    return [
        str(item.get("name"))
        for item in report.get("checks", [])
        if isinstance(item, dict)
        and item.get("ok") is not True
        and str(item.get("name")) in SELF_REFERENTIAL_GATE_CHECKS
    ]


def _evidence_categories(audit: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for item in _as_list(audit.get("evidence_categories"))
        if isinstance(item, dict)
    ]


def _category_by_name(audit: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("name")): item
        for item in _evidence_categories(audit)
        if item.get("name")
    }


def _dataset_checklist(audit: dict[str, Any]) -> list[dict[str, Any]]:
    by_file = {
        str(item.get("file")): item
        for item in _as_list(audit.get("dataset_samples"))
        if isinstance(item, dict)
    }
    result: list[dict[str, Any]] = []
    for filename in DATASET_FILES:
        item = by_file.get(filename, {})
        result.append(
            {
                "file": filename,
                "dataset": Path(filename).stem,
                "status": item.get("status", "missing"),
                "source_hint": item.get("source_hint"),
                "found_path": item.get("found_path"),
                "open_items": item.get("open_items", ["sample_file_missing"]),
                "expected_candidates": item.get("expected_candidates", []),
            }
        )
    return result


def _owner_action_queue(audit: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for item in _as_list(audit.get("owner_action_queue"))
        if isinstance(item, dict)
    ]


def _hard_stop(
    name: str,
    ready: bool,
    owner_hint: str,
    required_files: list[str],
    open_items: list[Any],
    validation_command: str,
    remediation: str,
) -> dict[str, Any]:
    return {
        "name": name,
        "ready": ready,
        "state": "clear" if ready else "blocked",
        "owner_hint": owner_hint,
        "required_files": required_files,
        "open_items": _unique(open_items),
        "validation_command": validation_command,
        "remediation": remediation,
    }


def _hard_stops(
    *,
    strict_gate: dict[str, Any],
    audit: dict[str, Any],
    authorization: dict[str, Any],
    evidence_pack: dict[str, Any],
    bundle_dir: Path,
    profile: Path,
    sample_dir: Path,
    receipt_sample_path: Path,
    expert_feedback_path: Path,
    authorization_path: Path,
) -> list[dict[str, Any]]:
    categories = _category_by_name(audit)
    profile_category = categories.get("profile", {})
    endpoint_category = categories.get("endpoint_reachability", {})
    samples_category = categories.get("sample_payloads", {})
    redaction_category = categories.get("sample_redaction", {})
    receipts_category = categories.get("noc_receipts", {})
    expert_feedback_category = categories.get("noc_expert_feedback", {})
    manifest_category = categories.get("manifest", {})
    authorization_category = categories.get("pilot_authorization", {})

    dataset_files = [str(sample_dir / filename) for filename in DATASET_FILES]
    strict_failed = _failed_checks(strict_gate, exclude_self_referential=True)
    evidence_blockers = _as_list(evidence_pack.get("blocking_items"))
    return [
        _hard_stop(
            "operator_manifest",
            manifest_category.get("ready") is True,
            str(manifest_category.get("owner_hint") or "operator pilot owner and security reviewer"),
            [str(bundle_dir / "operator_onboarding_manifest.json")],
            _as_list(manifest_category.get("open_items")),
            "run_operator_evidence_intake_audit.py --check-env --fail-on-gaps",
            "Complete the operator onboarding manifest with owners, redaction, retention, and health-check policy.",
        ),
        _hard_stop(
            "real_operator_profile",
            profile_category.get("ready") is True,
            str(profile_category.get("owner_hint") or "operator OSS/NMS integration owner"),
            [str(profile)],
            _as_list(profile_category.get("open_items")),
            "run_integration_profile_check.py --production --check-env --fail-on-warnings",
            "Provide a production-style operator profile with env-referenced secrets and no local/mock endpoints.",
        ),
        _hard_stop(
            "endpoint_reachability",
            endpoint_category.get("ready") is True,
            str(endpoint_category.get("owner_hint") or "operator API gateway or integration owner"),
            [str(profile)],
            _as_list(endpoint_category.get("open_items")),
            "run_integration_reachability_check.py --profile <operator-profile>",
            "Expose non-mutating health endpoints for data, handoff, and receipt systems.",
        ),
        _hard_stop(
            "operator_payload_samples",
            samples_category.get("ready") is True,
            str(samples_category.get("owner_hint") or "source-system data owner"),
            dataset_files,
            _as_list(samples_category.get("open_items")),
            "run_operator_data_contract_check.py --sample-dir <operator-samples> --require-redaction",
            "Provide sanitized OSS/NMS/CMDB/ticket payloads for all required datasets.",
        ),
        _hard_stop(
            "sample_redaction",
            redaction_category.get("ready") is True,
            str(redaction_category.get("owner_hint") or "security reviewer or data desensitization owner"),
            dataset_files,
            _as_list(redaction_category.get("open_items")),
            "run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env",
            "Remove raw secrets, URLs, IPs, subscriber identifiers, and location-like values from samples.",
        ),
        _hard_stop(
            "external_noc_receipts",
            receipts_category.get("ready") is True,
            str(receipts_category.get("owner_hint") or "NOC ticket/approval/verification system owner"),
            [str(receipt_sample_path)],
            _as_list(receipts_category.get("open_items")),
            "run_noc_receipt_contract_check.py --sample-path <noc-receipts> --require-redaction --require-closeout-ready",
            "Provide external NOC approval, execution, verification, and closeout receipt samples.",
        ),
        _hard_stop(
            "operator_approved_noc_expert_feedback",
            expert_feedback_category.get("ready") is True,
            str(expert_feedback_category.get("owner_hint") or "NOC RCA lead or pilot expert reviewer"),
            [str(expert_feedback_path)],
            _as_list(expert_feedback_category.get("open_items")),
            "run_noc_expert_feedback_audit.py --feedback-path <noc-expert-feedback> --require-production-feedback",
            "Provide operator-approved expert feedback for RCA, Top3, action governance, closure, and false-dispatch risk.",
        ),
        _hard_stop(
            "pilot_authorization",
            authorization.get("ready") is True and authorization_category.get("ready") is True,
            str(authorization_category.get("owner_hint") or "NOC change manager or pilot approver"),
            [str(authorization_path)],
            _as_list(authorization.get("missing_fields"))
            + _as_list(authorization.get("errors"))
            + _as_list(authorization_category.get("open_items")),
            "run_pilot_authorization_check.py --authorization-path <pilot-authorization> --allow-external-submission",
            "Provide approved pilot authorization with active window, scope, rollback owner, and emergency contact.",
        ),
        _hard_stop(
            "strict_production_gate",
            strict_gate.get("production_applicable") is True,
            "joint operator and Co-Sight pilot owner",
            [
                str(profile),
                str(sample_dir),
                str(receipt_sample_path),
                str(expert_feedback_path),
                str(authorization_path),
            ],
            strict_failed,
            "run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback",
            "Resolve all strict production-readiness gate failures before external submission.",
        ),
        _hard_stop(
            "production_evidence_pack",
            evidence_pack.get("production_applicable") is True,
            "joint operator and Co-Sight pilot owner",
            [str(bundle_dir), str(profile), str(sample_dir), str(receipt_sample_path), str(authorization_path)],
            evidence_blockers,
            "run_noc_pilot_evidence_pack.py --bundle-dir <operator-bundle> --profile <operator-profile> --sample-dir <operator-samples> --receipt-sample-path <noc-receipts>",
            "Generate an evidence pack that proves bundle, sample contract, receipt contract, and safety gates are ready.",
        ),
    ]


def _next_commands(
    bundle_dir: Path,
    profile: Path,
    sample_dir: Path,
    receipt_sample_path: Path,
    expert_feedback_path: Path,
    authorization_path: Path,
    mapping_profile: str,
    scenario_id: str,
) -> dict[str, list[dict[str, Any]]]:
    common_paths = (
        f"--bundle-dir {bundle_dir} --profile {profile} --sample-dir {sample_dir} "
        f"--receipt-sample-path {receipt_sample_path} "
        f"--pilot-authorization-path {authorization_path} --mapping-profile {mapping_profile}"
    )
    expert_feedback_arg = f"--expert-feedback-path {expert_feedback_path}"
    return {
        "run_now": [
            {
                "name": "controlled_pilot_preflight",
                "scope": "read_only_non_submitting",
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    f"network_demo\\evaluation\\run_controlled_pilot_preflight.py {common_paths} "
                    f"{expert_feedback_arg} "
                    f"--scenario-id {scenario_id}"
                ),
            },
            {
                "name": "operator_evidence_intake_audit",
                "scope": "read_only_gap_audit",
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_operator_evidence_intake_audit.py "
                    f"{common_paths} {expert_feedback_arg}"
                ),
            },
            {
                "name": "pilot_authorization_check",
                "scope": "read_only_authorization_check",
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_pilot_authorization_check.py "
                    f"--authorization-path {authorization_path} --allow-external-submission "
                    f"--scenario-id {scenario_id}"
                ),
            },
        ],
        "blocked_until_ready": [
            {
                "name": "strict_production_gate",
                "requires": [
                    "real_operator_profile",
                    "operator_payload_samples",
                    "external_noc_receipts",
                    "operator_approved_noc_expert_feedback",
                    "endpoint_reachability",
                ],
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_production_readiness_gate.py "
                    f"--production-profile {profile} --require-production-profile --check-env "
                    f"--require-endpoint-reachability --sample-dir {sample_dir} --require-sample-dir "
                    f"--receipt-sample-path {receipt_sample_path} --require-receipt-sample "
                    f"{expert_feedback_arg} --require-expert-feedback"
                ),
            },
            {
                "name": "controlled_pilot_acceptance",
                "requires": [
                    "controlled_pilot_preflight_ready",
                    "approved_pilot_authorization",
                    "operator_approved_noc_expert_feedback",
                    "operator_change_window",
                ],
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_controlled_pilot_acceptance.py "
                    f"{common_paths} {expert_feedback_arg} "
                    "--check-env --run-demo --allow-external-submission "
                    f"--scenario-id {scenario_id}"
                ),
            },
            {
                "name": "external_submission_demo",
                "requires": [
                    "production_applicability_blockers_cleared",
                    "controlled_pilot_acceptance_ready",
                    "operator_approved_authorization",
                ],
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_noc_pilot_evidence_pack.py "
                    f"{common_paths} --check-env --run-demo --allow-external-submission "
                    f"--scenario-id {scenario_id}"
                ),
            },
        ],
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Controlled NOC Pilot Preflight",
        "",
        f"- status: `{report.get('status')}`",
        f"- ready_for_controlled_pilot_execution: `{report.get('ready_for_controlled_pilot_execution')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- safe_to_run_external_submission: `{report.get('safe_to_run_external_submission')}`",
        f"- external_submission_performed: `{report.get('external_submission_performed')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Readiness",
        "",
    ]
    for key, value in report.get("readiness_checks", {}).items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(["", "## Hard Stops", ""])
    for item in report.get("hard_stops", []):
        lines.append(
            f"- `{item.get('name')}`: state=`{item.get('state')}`, "
            f"owner={item.get('owner_hint')}, open_items=`{item.get('open_items')}`"
        )

    lines.extend(["", "## Owner Action Queue", ""])
    owner_queue = report.get("owner_action_queue", [])
    if owner_queue:
        lines.extend(
            [
                "| Priority | Category | Owner | Deliverable | Open Items | Validation |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in owner_queue:
            lines.append(
                f"| `{item.get('priority')}` | `{item.get('category')}` | "
                f"{item.get('owner_hint')} | {item.get('deliverable')} | "
                f"`{item.get('open_items')}` | `{item.get('recommended_validation')}` |"
            )
    else:
        lines.append("- none")

    lines.extend(["", "## Required Dataset Samples", ""])
    lines.extend(["| File | Status | Source Hint | Open Items |", "| --- | --- | --- | --- |"])
    for item in report.get("required_dataset_checklist", []):
        lines.append(
            f"| `{item.get('file')}` | `{item.get('status')}` | "
            f"{item.get('source_hint')} | `{item.get('open_items')}` |"
        )

    lines.extend(["", "## Commands", ""])
    for group_name in ("run_now", "blocked_until_ready"):
        lines.extend(["", f"### {group_name}", ""])
        for item in report.get("next_commands", {}).get(group_name, []):
            lines.extend(
                [
                    f"#### {item.get('name')}",
                    "",
                    "```powershell",
                    str(item.get("command")),
                    "```",
                    "",
                ]
            )

    lines.extend(["", "## Safety Boundary", ""])
    for key, value in report.get("safety_boundary", {}).items():
        lines.append(f"- {key}: `{value}`")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_preflight(
    bundle_dir: Path = DEFAULT_BUNDLE_DIR,
    profile: Path = DEFAULT_PROFILE,
    sample_dir: Path = DEFAULT_SAMPLE_DIR,
    receipt_sample_path: Path = DEFAULT_RECEIPT_SAMPLE_PATH,
    expert_feedback_path: Path = DEFAULT_EXPERT_FEEDBACK_PATH,
    pilot_authorization_path: Path | None = None,
    check_env: bool = False,
    require_endpoint_reachability: bool = True,
    mapping_profile: str = "mock_vendor_envelope",
    scenario_id: str = DEFAULT_SCENARIO_ID,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    resolved_authorization = pilot_authorization_path or bundle_dir / "pilot_authorization.json"

    baseline_gate = run_gate(
        output_json=None,
        output_md=None,
        include_sample_smoke_artifacts=False,
    )
    strict_gate = run_gate(
        output_json=None,
        output_md=None,
        production_profile=profile,
        require_production_profile=True,
        check_env=check_env,
        require_endpoint_reachability=require_endpoint_reachability,
        sample_dir=sample_dir,
        require_sample_dir=True,
        sample_profile=mapping_profile,
        include_sample_smoke_artifacts=False,
        receipt_sample_path=receipt_sample_path,
        require_receipt_sample=True,
        expert_feedback_path=expert_feedback_path,
        require_expert_feedback=True,
    )
    audit = run_audit(
        bundle_dir=bundle_dir,
        profile=profile,
        sample_dir=sample_dir,
        receipt_sample_path=receipt_sample_path,
        expert_feedback_path=expert_feedback_path,
        pilot_authorization_path=resolved_authorization,
        check_env=check_env,
        require_endpoint_reachability=require_endpoint_reachability,
        mapping_profile=mapping_profile,
        output_json=None,
        output_md=None,
    )
    authorization = run_authorization_check(
        authorization_path=resolved_authorization,
        allow_external_submission=True,
        scenario_id=scenario_id,
        output_json=None,
        output_md=None,
    )
    evidence_pack = run_evidence_pack(
        bundle_dir=bundle_dir,
        profile=profile,
        sample_dir=sample_dir,
        receipt_sample_path=receipt_sample_path,
        check_env=check_env,
        mapping_profile=mapping_profile,
        run_demo=False,
        allow_external_submission=False,
        pilot_authorization_path=resolved_authorization,
        scenario_id=scenario_id,
        output_json=None,
        output_md=None,
    )

    hard_stops = _hard_stops(
        strict_gate=strict_gate,
        audit=audit,
        authorization=authorization,
        evidence_pack=evidence_pack,
        bundle_dir=bundle_dir,
        profile=profile,
        sample_dir=sample_dir,
        receipt_sample_path=receipt_sample_path,
        expert_feedback_path=expert_feedback_path,
        authorization_path=resolved_authorization,
    )
    blocking_hard_stops = [item for item in hard_stops if item.get("ready") is not True]
    authorization_scope_ready = (
        authorization.get("scope_diagnostics", {}).get("scope_ready") is True
        and authorization.get("scope_diagnostics", {}).get("external_submission_go_no_go") is True
    )
    baseline_rehearsal_ready = _rehearsal_ready_without_self_reference(baseline_gate)
    strict_rehearsal_ready = _rehearsal_ready_without_self_reference(strict_gate)
    readiness_checks = {
        "baseline_rehearsal_ready": baseline_rehearsal_ready,
        "strict_production_gate_ready": strict_gate.get("production_applicable") is True,
        "operator_evidence_ready": audit.get("ready") is True,
        "pilot_authorization_ready": authorization.get("ready") is True,
        "pilot_authorization_scope_ready": authorization_scope_ready,
        "evidence_pack_production_applicable": evidence_pack.get("production_applicable") is True,
        "evidence_pack_did_not_run_demo": evidence_pack.get("inputs", {}).get("run_demo") is False,
        "external_submission_not_performed": True,
    }
    ready_for_execution = all(readiness_checks.values()) and not blocking_hard_stops
    if ready_for_execution:
        status = "ready_for_controlled_pilot_execution"
        next_best_action = (
            "Run controlled_pilot_acceptance inside the approved window, with operator monitoring."
        )
    elif baseline_rehearsal_ready:
        status = "waiting_for_operator_evidence"
        next_best_action = (
            audit.get("next_best_action")
            or evidence_pack.get("next_best_action")
            or "Complete operator evidence before controlled pilot execution."
        )
    else:
        status = "needs_demo_stabilization"
        next_best_action = "Fix baseline rehearsal errors before collecting controlled-pilot evidence."

    strict_failed_errors = _failed_checks(
        strict_gate,
        severity="error",
        exclude_self_referential=True,
    )
    strict_failed_warnings = _failed_checks(
        strict_gate,
        severity="warning",
        exclude_self_referential=True,
    )
    next_commands = _next_commands(
        bundle_dir,
        profile,
        sample_dir,
        receipt_sample_path,
        expert_feedback_path,
        resolved_authorization,
        mapping_profile,
        scenario_id,
    )
    report = {
        "schema_version": "controlled_pilot_preflight.v1",
        "status": status,
        "ready": ready_for_execution,
        "ready_for_controlled_pilot_execution": ready_for_execution,
        "production_applicable": ready_for_execution,
        "safe_to_run_external_submission": ready_for_execution,
        "external_submission_performed": False,
        "next_best_action": next_best_action,
        "inputs": {
            "bundle_dir": str(bundle_dir),
            "profile": str(profile),
            "sample_dir": str(sample_dir),
            "receipt_sample_path": str(receipt_sample_path),
            "expert_feedback_path": str(expert_feedback_path),
            "pilot_authorization_path": str(resolved_authorization),
            "check_env": check_env,
            "require_endpoint_reachability": require_endpoint_reachability,
            "mapping_profile": mapping_profile,
            "scenario_id": scenario_id,
        },
        "readiness_checks": readiness_checks,
        "hard_stops": hard_stops,
        "blocking_items": _unique(
            [item.get("name") for item in blocking_hard_stops]
            + strict_failed_errors
            + strict_failed_warnings
            + _as_list(audit.get("blocking_items"))
            + _as_list(evidence_pack.get("blocking_items"))
        ),
        "owner_action_queue": _owner_action_queue(audit),
        "required_dataset_checklist": _dataset_checklist(audit),
        "baseline_gate": {
            "status": baseline_gate.get("status"),
            "rehearsal_ready": baseline_gate.get("rehearsal_ready"),
            "effective_rehearsal_ready": baseline_rehearsal_ready,
            "production_applicable": baseline_gate.get("production_applicable"),
            "summary": baseline_gate.get("summary", {}),
            "failed_errors": _failed_checks(
                baseline_gate,
                severity="error",
                exclude_self_referential=True,
            ),
            "failed_warnings": _failed_checks(
                baseline_gate,
                severity="warning",
                exclude_self_referential=True,
            ),
            "self_referential_checks_excluded": _self_referential_checks(baseline_gate),
        },
        "strict_gate": {
            "status": strict_gate.get("status"),
            "rehearsal_ready": strict_gate.get("rehearsal_ready"),
            "effective_rehearsal_ready": strict_rehearsal_ready,
            "production_applicable": strict_gate.get("production_applicable"),
            "summary": strict_gate.get("summary", {}),
            "failed_errors": strict_failed_errors,
            "failed_warnings": strict_failed_warnings,
            "self_referential_checks_excluded": _self_referential_checks(strict_gate),
        },
        "operator_evidence_audit": {
            "status": audit.get("status"),
            "ready": audit.get("ready"),
            "production_applicable": audit.get("production_applicable"),
            "next_best_action": audit.get("next_best_action"),
            "blocking_items": audit.get("blocking_items", []),
            "evidence_categories": _evidence_categories(audit),
            "operator_sample_profile_check": audit.get("operator_sample_profile_check", {}),
            "operator_data_contract_check": audit.get("operator_data_contract_check", {}),
        },
        "pilot_authorization_check": {
            "status": authorization.get("status"),
            "ready": authorization.get("ready"),
            "reason": authorization.get("reason"),
            "missing_fields": authorization.get("missing_fields", []),
            "errors": authorization.get("errors", []),
            "scope_diagnostics": authorization.get("scope_diagnostics", {}),
        },
        "evidence_pack": {
            "status": evidence_pack.get("status"),
            "production_applicable": evidence_pack.get("production_applicable"),
            "controlled_pilot_ready": evidence_pack.get("controlled_pilot_ready"),
            "blocking_items": evidence_pack.get("blocking_items", []),
            "pilot_authorization_scope": evidence_pack.get("pilot_authorization_scope", {}),
            "production_like_demo": evidence_pack.get("production_like_demo", {}),
            "contract_check": evidence_pack.get("contract_check", {}),
            "receipt_contract_check": evidence_pack.get("receipt_contract_check", {}),
            "bundle_check": evidence_pack.get("bundle_check", {}),
        },
        "next_commands": next_commands,
        "validation_commands": next_commands["run_now"],
        "preflight_commands": next_commands["blocked_until_ready"],
        "safety_boundary": {
            "read_only_preflight": True,
            "external_submission_performed": False,
            "external_submission_requires_ready_for_controlled_pilot_execution": True,
            "external_submission_requires_operator_authorization": True,
            "external_submission_requires_controlled_pilot_acceptance": True,
            "high_risk_actions_remain_manual_or_dry_run": True,
            "rehearsal_bundle_is_not_production_evidence": True,
        },
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run a read-only preflight before controlled NOC pilot execution. "
            "This command never submits to external systems."
        )
    )
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE_DIR)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--sample-dir", type=Path, default=DEFAULT_SAMPLE_DIR)
    parser.add_argument("--receipt-sample-path", type=Path, default=DEFAULT_RECEIPT_SAMPLE_PATH)
    parser.add_argument("--expert-feedback-path", type=Path, default=DEFAULT_EXPERT_FEEDBACK_PATH)
    parser.add_argument("--pilot-authorization-path", type=Path)
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument("--skip-endpoint-reachability", action="store_true")
    parser.add_argument("--mapping-profile", default="mock_vendor_envelope")
    parser.add_argument("--scenario-id", default=DEFAULT_SCENARIO_ID)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_preflight(
        bundle_dir=args.bundle_dir,
        profile=args.profile,
        sample_dir=args.sample_dir,
        receipt_sample_path=args.receipt_sample_path,
        expert_feedback_path=args.expert_feedback_path,
        pilot_authorization_path=args.pilot_authorization_path,
        check_env=args.check_env,
        require_endpoint_reachability=not args.skip_endpoint_reachability,
        mapping_profile=args.mapping_profile,
        scenario_id=args.scenario_id,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] != "needs_demo_stabilization" else 1


if __name__ == "__main__":
    raise SystemExit(main())
