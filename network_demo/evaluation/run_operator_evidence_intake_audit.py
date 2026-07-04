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
from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check
from network_demo.evaluation.run_pilot_authorization_check import (
    run_check as run_pilot_authorization_check,
)
from network_demo.evaluation.run_real_api_profile_check import (
    DEFAULT_PROFILE as DEFAULT_SAMPLE_PROFILE,
)
from network_demo.evaluation.run_operator_data_contract_check import (
    run_contract_check as run_operator_data_contract_check,
)
from network_demo.evaluation.run_noc_expert_feedback_audit import (
    run_audit as run_noc_expert_feedback_audit,
)


DEFAULT_BUNDLE_DIR = Path(r"D:\secure\operator_onboarding_bundle")
DEFAULT_PROFILE = Path(r"D:\secure\profiles\operator_noc_profile.json")
DEFAULT_SAMPLE_DIR = Path(r"D:\secure\samples\operator_payloads")
DEFAULT_RECEIPT_SAMPLE_PATH = Path(r"D:\secure\samples\noc_receipts.json")
DEFAULT_EXPERT_FEEDBACK_PATH = Path(r"D:\secure\samples\noc_expert_feedback.json")
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit.md"

DATASET_SOURCE_HINTS = {
    "kpi_samples.json": "OSS/NMS performance KPI platform",
    "alarm_events.json": "alarm or event management platform",
    "topology.json": "CMDB, topology inventory, or network inventory",
    "config_snapshots.json": "configuration, change, or parameter management platform",
    "tickets.json": "ticket, complaint, or customer-care platform",
    "fault_cases.json": "fault knowledge base or historical incident repository",
    "business_impact.json": "CRM, SLA, VIP customer, or business-impact platform",
    "action_policy.json": "change policy, risk policy, or automation governance source",
}


def _sample_candidates(sample_dir: Path, filename: str) -> list[Path]:
    stem = Path(filename).stem
    return list(dict.fromkeys([
        sample_dir / filename,
        sample_dir / f"{stem}.json",
        sample_dir / f"{stem}_response.json",
        sample_dir / f"{stem}.sample.json",
    ]))


def _first_existing(paths: list[Path]) -> Path | None:
    return next((path for path in paths if path.is_file()), None)


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _owner_hint(category: str) -> str:
    return {
        "manifest": "operator pilot owner and security reviewer",
        "profile": "operator OSS/NMS integration owner",
        "endpoint_reachability": "operator API gateway or integration owner",
        "sample_payloads": "source-system data owner",
        "sample_redaction": "security reviewer or data desensitization owner",
        "noc_receipts": "NOC ticket/approval/verification system owner",
        "noc_expert_feedback": "NOC RCA lead or pilot expert reviewer",
        "pilot_authorization": "NOC change manager or pilot approver",
        "production_readiness_gate": "joint operator and Co-Sight pilot owner",
    }.get(category, "operator pilot owner")


def _category(
    name: str,
    ready: bool,
    status: str | None,
    evidence: str | None,
    required_for_production: bool,
    open_items: list[str],
    remediation: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if ready:
        state = "ready"
    elif evidence and Path(evidence).exists():
        state = "invalid"
    else:
        state = "missing"
    return {
        "name": name,
        "state": state,
        "ready": ready,
        "status": status,
        "required_for_production": required_for_production,
        "evidence": evidence,
        "owner": _owner_hint(name),
        "owner_hint": _owner_hint(name),
        "open_items": list(dict.fromkeys(open_items)),
        "remediation": remediation,
        "details": details or {},
    }


def _open_items_with_missing_marker(
    open_items: list[Any],
    *,
    status: str | None,
    evidence: str | None,
    missing_marker: str,
) -> list[str]:
    items = [str(item) for item in open_items if item]
    evidence_missing = bool(evidence) and not Path(evidence).exists()
    if status == "missing" or evidence_missing:
        items.append(missing_marker)
    return list(dict.fromkeys(items))


def _dataset_audit(sample_dir: Path, bundle: dict[str, Any]) -> list[dict[str, Any]]:
    samples = bundle.get("samples", {})
    redaction = bundle.get("sample_redaction", {})
    missing_files = set(_as_list(samples.get("missing_files")))
    failed_datasets = set(_as_list(samples.get("failed_datasets")))
    redaction_findings = [
        item for item in _as_list(redaction.get("findings")) if isinstance(item, dict)
    ]

    dataset_items: list[dict[str, Any]] = []
    for filename in DATASET_FILES:
        stem = Path(filename).stem
        candidates = _sample_candidates(sample_dir, filename)
        found_path = _first_existing(candidates)
        findings = [
            item
            for item in redaction_findings
            if str(item.get("path", "")).startswith(filename)
            or str(item.get("path", "")).startswith(stem)
        ]
        open_items: list[str] = []
        if filename in missing_files or found_path is None:
            open_items.append("sample_file_missing")
        if stem in failed_datasets:
            open_items.append("field_mapping_failed")
        if findings:
            open_items.append("redaction_findings")

        dataset_items.append(
            {
                "file": filename,
                "dataset": stem,
                "status": "ok" if not open_items else "failed",
                "source_hint": DATASET_SOURCE_HINTS.get(filename, "operator source system"),
                "expected_candidates": [str(path) for path in candidates],
                "found_path": str(found_path) if found_path else None,
                "redaction_finding_count": len(findings),
                "open_items": open_items,
            }
        )
    return dataset_items


def _run_data_contract_check(
    sample_dir: Path,
    mapping_profile: str,
    sample_mapping_path: Path | None,
) -> dict[str, Any]:
    try:
        return run_operator_data_contract_check(
            sample_dir=sample_dir,
            output_json=None,
            output_md=None,
            require_redaction=True,
            mapping_profile=mapping_profile,
            mapping_path=sample_mapping_path,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "ready": False,
            "summary": {"top_level_errors": 1},
            "failure_category_counts": {"contract_check_failed": 1},
            "warning_category_counts": {},
            "missing_files": [],
            "failed_datasets": [],
            "next_best_action": f"Fix operator data contract check failure: {exc}",
            "errors": [f"operator_data_contract_check_failed: {exc}"],
        }


def _contract_open_items(contract_check: dict[str, Any]) -> list[str]:
    items: list[str] = []
    for category, count in contract_check.get("failure_category_counts", {}).items():
        if int(count or 0) > 0:
            items.append(f"contract_{category}")
    for category, count in contract_check.get("warning_category_counts", {}).items():
        if int(count or 0) > 0:
            items.append(f"contract_warning_{category}")
    return items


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


def _contract_failed_datasets(contract_check: dict[str, Any]) -> list[dict[str, Any]]:
    failed: list[dict[str, Any]] = []
    for item in contract_check.get("datasets", []):
        if not isinstance(item, dict):
            continue
        failure_categories = item.get("failure_categories", [])
        warning_categories = item.get("warning_categories", [])
        if item.get("status") == "ok" and not failure_categories and not warning_categories:
            continue
        failed.append(
            {
                "file": item.get("file"),
                "status": item.get("status"),
                "failure_categories": failure_categories,
                "warning_categories": warning_categories,
                "errors": item.get("errors", []),
            }
        )
    return failed


def _run_expert_feedback_audit(feedback_path: Path) -> dict[str, Any]:
    if not feedback_path.is_file():
        return {
            "status": "missing",
            "ready": False,
            "feedback_path": str(feedback_path),
            "production_feedback_evidence": False,
            "checks": {"feedback_file_present": False},
            "next_best_action": "Provide operator-approved NOC expert feedback for benchmark or pilot incidents.",
        }
    try:
        return run_noc_expert_feedback_audit(
            feedback_path=feedback_path,
            output_json=None,
            output_md=None,
            require_production_feedback=True,
        )
    except Exception as exc:
        return {
            "status": "failed",
            "ready": False,
            "feedback_path": str(feedback_path),
            "production_feedback_evidence": False,
            "checks": {"audit_exception": False},
            "errors": [f"noc_expert_feedback_audit_failed: {exc}"],
            "next_best_action": f"Fix NOC expert feedback audit failure: {exc}",
        }


def _expert_feedback_open_items(report: dict[str, Any], feedback_path: Path) -> list[str]:
    items: list[str] = []
    if not feedback_path.is_file() or report.get("status") == "missing":
        items.append("expert_feedback_missing")
    if report.get("production_feedback_evidence") is not True:
        items.append("expert_feedback_not_production_evidence")
    if report.get("status") not in {"ok", "missing"}:
        items.append("expert_feedback_audit_failed")
    for name, ok in report.get("checks", {}).items():
        if ok is not True:
            items.append(f"expert_feedback_{name}")
    for name in [
        "missing_scenarios",
        "orphan_feedback_scenarios",
        "duplicate_scenarios",
    ]:
        if report.get(name):
            items.append(f"expert_feedback_{name}")
    if report.get("errors"):
        items.extend(str(item) for item in report.get("errors", []))
    return list(dict.fromkeys(items))


def _next_best_action(categories: list[dict[str, Any]], dataset_items: list[dict[str, Any]]) -> str:
    not_ready = [item for item in categories if item.get("ready") is not True]
    if not not_ready:
        return "Run controlled_pilot_acceptance with the approved pilot authorization before any external submission."
    first = not_ready[0].get("name")
    if first == "profile":
        return "Populate a real operator integration profile with non-placeholder endpoints and env-referenced secrets."
    if first == "endpoint_reachability":
        return "Expose non-mutating health endpoints for data, handoff, and receipt systems, then rerun with --check-env."
    if first == "sample_payloads":
        missing = [item["file"] for item in dataset_items if "sample_file_missing" in item.get("open_items", [])]
        return "Add sanitized operator sample payloads for: " + ", ".join(missing[:8])
    if first == "sample_redaction":
        return "Remove raw secrets, URLs, IPs, subscriber identifiers, and location-like values from sample payloads."
    if first == "noc_receipts":
        return "Provide external NOC receipt samples proving approval, execution, verification, and closeout readiness."
    if first == "noc_expert_feedback":
        return "Provide operator-approved NOC expert feedback and rerun run_noc_expert_feedback_audit.py with --require-production-feedback."
    if first == "pilot_authorization":
        return "Add an approved pilot_authorization.json with active window, approver, redaction check, rollback owner, and emergency contact."
    return str(not_ready[0].get("remediation"))


def _category_deliverable(category: str) -> str:
    return {
        "manifest": "operator_onboarding_manifest.json with owners, redaction policy, retention, and health-check policy",
        "profile": "operator_noc_profile.json or operator_noc_profile.env.json with production-style endpoints and env-referenced secrets",
        "endpoint_reachability": "reachable non-mutating health endpoints for data, handoff, and receipt systems",
        "sample_payloads": "sanitized OSS/NMS/CMDB/ticket JSON payloads for every required dataset",
        "sample_redaction": "security-reviewed sample directory with no raw secrets, URLs, IPs, subscriber IDs, or location-like values",
        "noc_receipts": "external NOC approval, execution, verification, and closeout receipt samples",
        "noc_expert_feedback": "operator-approved NOC expert feedback covering RCA, Top3, action governance, closure decision, and false-dispatch risk",
        "pilot_authorization": "approved pilot_authorization.json with active window, scope, rollback owner, and emergency contact",
        "production_readiness_gate": "strict production readiness run with real profile, samples, receipts, and endpoint checks",
    }.get(category, "operator evidence artifact")


def _category_validation(category: str) -> str:
    return {
        "manifest": "run_operator_evidence_intake_audit.py --check-env --fail-on-gaps",
        "profile": "run_integration_profile_check.py --production --check-env --fail-on-warnings",
        "endpoint_reachability": "run_integration_reachability_check.py --profile <operator-profile>",
        "sample_payloads": "run_operator_data_contract_check.py --sample-dir <operator-samples> --require-redaction",
        "sample_redaction": "run_operator_onboarding_bundle_check.py --bundle-dir <operator-bundle> --check-env",
        "noc_receipts": "run_noc_receipt_contract_check.py --sample-path <noc-receipts> --require-redaction --require-closeout-ready",
        "noc_expert_feedback": "run_noc_expert_feedback_audit.py --feedback-path <noc-expert-feedback> --require-production-feedback",
        "pilot_authorization": "run_pilot_authorization_check.py --authorization-path <pilot-authorization> --allow-external-submission",
        "production_readiness_gate": "run_production_readiness_gate.py --production-profile <operator-profile> --require-production-profile --check-env --require-endpoint-reachability --sample-dir <operator-samples> --require-sample-dir --receipt-sample-path <noc-receipts> --require-receipt-sample --expert-feedback-path <noc-expert-feedback> --require-expert-feedback",
    }.get(category, "run_operator_evidence_intake_audit.py --check-env")


def _owner_action_queue(
    categories: list[dict[str, Any]],
    dataset_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    queue: list[dict[str, Any]] = []
    blocked_datasets = [
        {
            "file": item.get("file"),
            "source_hint": item.get("source_hint"),
            "open_items": item.get("open_items", []),
            "expected_candidates": item.get("expected_candidates", []),
        }
        for item in dataset_items
        if item.get("status") != "ok"
    ]
    for index, item in enumerate(categories, start=1):
        if item.get("ready") is True:
            continue
        category = str(item.get("name"))
        owner = str(item.get("owner") or item.get("owner_hint") or _owner_hint(category))
        action = {
            "priority": index,
            "category": category,
            "owner": owner,
            "owner_hint": item.get("owner_hint"),
            "state": item.get("state"),
            "evidence": item.get("evidence"),
            "deliverable": _category_deliverable(category),
            "open_items": item.get("open_items", []),
            "recommended_validation": _category_validation(category),
            "remediation": item.get("remediation"),
        }
        if category == "sample_payloads":
            action["dataset_files"] = [entry.get("file") for entry in blocked_datasets]
            action["dataset_source_hints"] = blocked_datasets
            action["quality_open_items"] = item.get("details", {}).get("quality_open_items", [])
        queue.append(action)
    return queue


def _validation_commands(
    bundle_dir: Path,
    profile: Path,
    sample_dir: Path,
    receipt_sample_path: Path,
    expert_feedback_path: Path,
    pilot_authorization_path: Path,
) -> list[dict[str, str]]:
    return [
        {
            "name": "operator_evidence_intake_audit",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_evidence_intake_audit.py "
                f"--bundle-dir {bundle_dir} --profile {profile} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} "
                f"--expert-feedback-path {expert_feedback_path} "
                f"--pilot-authorization-path {pilot_authorization_path} --check-env"
            ),
        },
        {
            "name": "operator_onboarding_bundle_check",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_onboarding_bundle_check.py "
                f"--bundle-dir {bundle_dir} --profile {profile} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} --check-env"
            ),
        },
        {
            "name": "noc_expert_feedback_audit",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_noc_expert_feedback_audit.py "
                f"--feedback-path {expert_feedback_path} --require-production-feedback"
            ),
        },
        {
            "name": "controlled_pilot_acceptance",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_controlled_pilot_acceptance.py "
                f"--bundle-dir {bundle_dir} --profile {profile} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} "
                f"--expert-feedback-path {expert_feedback_path} --check-env --run-demo "
                f"--pilot-authorization-path {pilot_authorization_path} --allow-external-submission"
            ),
        },
    ]


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Evidence Intake Audit",
        "",
        f"- status: `{report.get('status')}`",
        f"- ready: `{report.get('ready')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Owner Action Queue",
        "",
        "| Priority | Category | Owner | Deliverable | Evidence | Open Items | Validation |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in report.get("owner_action_queue", []):
        lines.append(
            f"| `{item.get('priority')}` | `{item.get('category')}` | {item.get('owner_hint')} | "
            f"{item.get('deliverable')} | `{item.get('evidence')}` | `{item.get('open_items')}` | "
            f"`{item.get('recommended_validation')}` |"
        )
    lines.extend([
        "",
        "## Evidence Categories",
        "",
        "| Category | Ready | State | Evidence | Open Items | Owner Hint |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for item in report.get("evidence_categories", []):
        lines.append(
            f"| `{item.get('name')}` | `{item.get('ready')}` | `{item.get('state')}` | "
            f"`{item.get('evidence')}` | `{item.get('open_items')}` | {item.get('owner_hint')} |"
        )

    lines.extend(["", "## Dataset Samples", ""])
    lines.extend(["| File | Status | Source Hint | Found | Open Items |", "| --- | --- | --- | --- | --- |"])
    for item in report.get("dataset_samples", []):
        lines.append(
            f"| `{item.get('file')}` | `{item.get('status')}` | {item.get('source_hint')} | "
            f"`{item.get('found_path')}` | `{item.get('open_items')}` |"
        )

    sample_profile = report.get("operator_sample_profile_check", {})
    lines.extend(
        [
            "",
            "## Operator Sample Profile Check",
            "",
            f"- status: `{sample_profile.get('status')}`",
            f"- production_sample_ready: `{sample_profile.get('production_sample_ready')}`",
            f"- profile: `{sample_profile.get('profile')}`",
            f"- summary: `{sample_profile.get('summary')}`",
            f"- quality_summary: `{sample_profile.get('quality_summary')}`",
            f"- quality_open_items: `{sample_profile.get('quality_open_items')}`",
        ]
    )

    contract = report.get("operator_data_contract_check", {})
    lines.extend(
        [
            "",
            "## Operator Data Contract Check",
            "",
            f"- status: `{contract.get('status')}`",
            f"- ready: `{contract.get('ready')}`",
            f"- summary: `{contract.get('summary')}`",
            f"- failure_categories: `{contract.get('failure_category_counts')}`",
            f"- warning_categories: `{contract.get('warning_category_counts')}`",
            f"- missing_files: `{contract.get('missing_files')}`",
            f"- failed_datasets: `{contract.get('failed_datasets')}`",
            f"- next_best_action: {contract.get('next_best_action')}",
        ]
    )

    lines.extend(["", "## Validation Commands", ""])
    for item in report.get("validation_commands", []):
        lines.extend([f"### {item.get('name')}", "", "```powershell", str(item.get("command")), "```", ""])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_audit(
    bundle_dir: Path = DEFAULT_BUNDLE_DIR,
    profile: Path = DEFAULT_PROFILE,
    sample_dir: Path = DEFAULT_SAMPLE_DIR,
    receipt_sample_path: Path = DEFAULT_RECEIPT_SAMPLE_PATH,
    expert_feedback_path: Path = DEFAULT_EXPERT_FEEDBACK_PATH,
    manifest_path: Path | None = None,
    pilot_authorization_path: Path | None = None,
    check_env: bool = False,
    require_endpoint_reachability: bool = True,
    mapping_profile: str = DEFAULT_SAMPLE_PROFILE,
    sample_mapping_path: Path | None = None,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    resolved_authorization = pilot_authorization_path or bundle_dir / "pilot_authorization.json"
    bundle = run_bundle_check(
        bundle_dir=bundle_dir,
        profile_path=profile,
        sample_dir=sample_dir,
        receipt_sample_path=receipt_sample_path,
        expert_feedback_path=expert_feedback_path,
        manifest_path=manifest_path,
        check_env=check_env,
        require_endpoint_reachability=require_endpoint_reachability,
        require_receipt_sample=True,
        sample_profile=mapping_profile,
        sample_mapping_path=sample_mapping_path,
        include_sample_smoke_artifacts=False,
        output_json=None,
        output_md=None,
    )
    authorization = run_pilot_authorization_check(
        authorization_path=resolved_authorization,
        allow_external_submission=True,
        output_json=None,
        output_md=None,
    )

    manifest = bundle.get("manifest", {})
    profile_report = bundle.get("profile", {})
    samples = bundle.get("samples", {})
    sample_redaction = bundle.get("sample_redaction", {})
    receipts = bundle.get("receipts", {})
    reachability = bundle.get("reachability", {})
    readiness_gate = bundle.get("readiness_gate", {})
    expert_feedback = _run_expert_feedback_audit(expert_feedback_path)
    blocking_items = list(dict.fromkeys(_as_list(bundle.get("blocking_items")) + _as_list(authorization.get("blocking_items"))))
    dataset_items = _dataset_audit(sample_dir, bundle)
    data_contract_check = (
        _run_data_contract_check(sample_dir, mapping_profile, sample_mapping_path)
        if sample_dir.is_dir()
        else {
            "status": "missing",
            "summary": {},
            "failure_category_counts": {"missing_file": len(DATASET_FILES)},
            "warning_category_counts": {},
            "missing_files": list(DATASET_FILES),
            "failed_datasets": [],
            "datasets": [],
            "next_best_action": "Add sanitized operator sample payloads for all required datasets.",
        }
    )
    contract_failed_datasets = _contract_failed_datasets(data_contract_check)
    profile_evidence = profile_report.get("profile_path") or str(profile)
    sample_evidence = samples.get("sample_dir") or str(sample_dir)
    sample_quality_summary = samples.get("quality_summary", {})
    if not isinstance(sample_quality_summary, dict):
        sample_quality_summary = {}
    sample_quality_open_items = _sample_quality_open_items(sample_quality_summary)
    sample_payload_open_items = _open_items_with_missing_marker(
        _as_list(samples.get("missing_files"))
        + _as_list(samples.get("failed_datasets"))
        + _as_list(samples.get("precheck_errors"))
        + _contract_open_items(data_contract_check)
        + sample_quality_open_items,
        status=samples.get("status"),
        evidence=sample_evidence,
        missing_marker="sample_dir_missing",
    )

    categories = [
        _category(
            "manifest",
            manifest.get("ready") is True,
            manifest.get("status"),
            manifest.get("manifest_path"),
            True,
            _as_list(manifest.get("errors")) + _as_list(manifest.get("warnings")),
            "Complete operator_onboarding_manifest.json with owner, security review, redaction, retention, and health-check policy.",
            {"source_system_count": manifest.get("source_system_count")},
        ),
        _category(
            "profile",
            profile_report.get("production_ready") is True,
            profile_report.get("status"),
            profile_evidence,
            True,
            _open_items_with_missing_marker(
                _as_list(profile_report.get("errors")) + _as_list(profile_report.get("warnings")),
                status=profile_report.get("status"),
                evidence=profile_evidence,
                missing_marker="profile_missing",
            ),
            "Provide a real production-style profile with no placeholder/local URLs and no inline secrets.",
            {"unresolved_env_refs": profile_report.get("unresolved_env_refs", [])},
        ),
        _category(
            "endpoint_reachability",
            reachability.get("ok") is True,
            reachability.get("status"),
            profile_evidence,
            True,
            _open_items_with_missing_marker(
                _as_list(reachability.get("failed_sections")),
                status=reachability.get("status"),
                evidence=profile_evidence,
                missing_marker="reachability_profile_missing",
            ),
            "Make configured health endpoints reachable using non-mutating GET/HEAD/OPTIONS checks.",
            {"checks": reachability.get("checks", [])},
        ),
        _category(
            "sample_payloads",
            samples.get("production_sample_ready") is True
            and data_contract_check.get("status") == "ok",
            samples.get("status"),
            sample_evidence,
            True,
            sample_payload_open_items,
            "Provide one sanitized JSON payload for every required OSS/NMS/CMDB/ticket dataset and validate field mapping.",
            {
                "expected_sample_count": samples.get("expected_sample_count"),
                "found_sample_count": samples.get("found_sample_count"),
                "contract_status": data_contract_check.get("status"),
                "failure_category_counts": data_contract_check.get("failure_category_counts", {}),
                "warning_category_counts": data_contract_check.get("warning_category_counts", {}),
                "missing_files": data_contract_check.get("missing_files", []),
                "failed_datasets": contract_failed_datasets,
                "next_contract_action": data_contract_check.get("next_best_action"),
                "quality_summary": sample_quality_summary,
                "quality_open_items": sample_quality_open_items,
            },
        ),
        _category(
            "sample_redaction",
            sample_redaction.get("ready") is True,
            sample_redaction.get("status"),
            sample_redaction.get("sample_dir"),
            True,
            _as_list(sample_redaction.get("errors"))
            + (
                [f"{sample_redaction.get('finding_count')} redaction findings"]
                if sample_redaction.get("finding_count")
                else []
            ),
            "Remove raw secrets, URLs, IPs, subscriber identifiers, and raw location-like values from operator samples.",
            {"finding_count": sample_redaction.get("finding_count")},
        ),
        _category(
            "noc_receipts",
            receipts.get("ready") is True,
            receipts.get("status"),
            receipts.get("receipt_sample_path"),
            True,
            _as_list(receipts.get("top_level_errors"))
            + [
                ",".join(item.get("closeout_blockers", []))
                for item in _as_list(receipts.get("blocked_incidents"))
                if isinstance(item, dict)
            ],
            "Provide external receipt samples for work-order execution, approval, verification, and closeout readiness.",
            {
                "contract_ready": receipts.get("contract_ready"),
                "closeout_ready": receipts.get("closeout_ready"),
            },
        ),
        _category(
            "noc_expert_feedback",
            expert_feedback.get("status") == "ok"
            and expert_feedback.get("production_feedback_evidence") is True,
            expert_feedback.get("status"),
            str(expert_feedback_path),
            True,
            _expert_feedback_open_items(expert_feedback, expert_feedback_path),
            "Provide operator-approved NOC expert feedback that confirms RCA, Top3, action governance, closure, and false-dispatch risk.",
            {
                "feedback_scope": expert_feedback.get("feedback_scope"),
                "production_feedback_evidence": expert_feedback.get("production_feedback_evidence"),
                "require_production_feedback": expert_feedback.get("require_production_feedback"),
                "scenario_count": expert_feedback.get("scenario_count"),
                "feedback_record_count": expert_feedback.get("feedback_record_count"),
                "agreement_summary": expert_feedback.get("agreement_summary", {}),
                "checks": expert_feedback.get("checks", {}),
                "next_best_action": expert_feedback.get("next_best_action"),
            },
        ),
        _category(
            "pilot_authorization",
            authorization.get("ready") is True,
            authorization.get("status"),
            str(resolved_authorization),
            True,
            _as_list(authorization.get("errors")) + _as_list(authorization.get("missing_fields")),
            "Provide an approved pilot authorization with active time window and explicit external-submission scope.",
            {"reason": authorization.get("reason")},
        ),
        _category(
            "production_readiness_gate",
            readiness_gate.get("production_applicable") is True,
            readiness_gate.get("status"),
            None,
            True,
            _as_list(readiness_gate.get("failed_checks")),
            "Resolve all strict production-readiness checks before claiming operator applicability.",
            {"summary": readiness_gate.get("summary", {})},
        ),
    ]

    ready = all(item.get("ready") is True for item in categories)
    owner_action_queue = _owner_action_queue(categories, dataset_items)
    report = {
        "status": "operator_evidence_ready" if ready else "needs_operator_evidence",
        "ready": ready,
        "production_applicable": bundle.get("production_applicable") is True and authorization.get("ready") is True,
        "next_best_action": _next_best_action(categories, dataset_items),
        "owner_action_queue": owner_action_queue,
        "inputs": {
            "bundle_dir": str(bundle_dir),
            "profile": str(profile),
            "sample_dir": str(sample_dir),
            "receipt_sample_path": str(receipt_sample_path),
            "expert_feedback_path": str(expert_feedback_path),
            "manifest_path": str(manifest_path) if manifest_path else None,
            "pilot_authorization_path": str(resolved_authorization),
            "check_env": check_env,
            "require_endpoint_reachability": require_endpoint_reachability,
            "mapping_profile": mapping_profile,
            "sample_mapping_path": str(sample_mapping_path) if sample_mapping_path else None,
        },
        "blocking_items": blocking_items,
        "evidence_categories": categories,
        "dataset_samples": dataset_items,
        "operator_sample_profile_check": {
            "status": samples.get("status"),
            "production_sample_ready": samples.get("production_sample_ready"),
            "profile": samples.get("profile"),
            "sample_dir": samples.get("sample_dir"),
            "summary": samples.get("summary", {}),
            "quality_summary": sample_quality_summary,
            "quality_open_items": sample_quality_open_items,
        },
        "operator_data_contract_check": {
            "status": data_contract_check.get("status"),
            "ready": data_contract_check.get("status") == "ok",
            "summary": data_contract_check.get("summary", {}),
            "failure_category_counts": data_contract_check.get("failure_category_counts", {}),
            "warning_category_counts": data_contract_check.get("warning_category_counts", {}),
            "missing_files": data_contract_check.get("missing_files", []),
            "failed_datasets": contract_failed_datasets,
            "sample_dir": data_contract_check.get("sample_dir"),
            "sample_mode": data_contract_check.get("sample_mode"),
            "mapping_profile": data_contract_check.get("mapping_profile"),
            "sample_quality_summary": sample_quality_summary,
            "sample_quality_open_items": sample_quality_open_items,
            "next_best_action": data_contract_check.get("next_best_action"),
        },
        "noc_expert_feedback_audit": {
            "status": expert_feedback.get("status"),
            "ready": (
                expert_feedback.get("status") == "ok"
                and expert_feedback.get("production_feedback_evidence") is True
            ),
            "feedback_path": expert_feedback.get("feedback_path"),
            "feedback_scope": expert_feedback.get("feedback_scope"),
            "production_feedback_evidence": expert_feedback.get("production_feedback_evidence"),
            "agreement_summary": expert_feedback.get("agreement_summary", {}),
            "checks": expert_feedback.get("checks", {}),
            "next_best_action": expert_feedback.get("next_best_action"),
        },
        "bundle_check": {
            "status": bundle.get("status"),
            "production_applicable": bundle.get("production_applicable"),
            "blocking_items": bundle.get("blocking_items", []),
        },
        "pilot_authorization_check": {
            "status": authorization.get("status"),
            "ready": authorization.get("ready"),
            "reason": authorization.get("reason"),
            "missing_fields": authorization.get("missing_fields", []),
            "errors": authorization.get("errors", []),
        },
        "validation_commands": _validation_commands(
            bundle_dir,
            profile,
            sample_dir,
            receipt_sample_path,
            expert_feedback_path,
            resolved_authorization,
        ),
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit private operator evidence before a controlled NOC pilot. This does not run demo submission."
    )
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE_DIR)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--sample-dir", type=Path, default=DEFAULT_SAMPLE_DIR)
    parser.add_argument("--receipt-sample-path", type=Path, default=DEFAULT_RECEIPT_SAMPLE_PATH)
    parser.add_argument("--expert-feedback-path", type=Path, default=DEFAULT_EXPERT_FEEDBACK_PATH)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--pilot-authorization-path", type=Path)
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument("--skip-endpoint-reachability", action="store_true")
    parser.add_argument("--mapping-profile", default=DEFAULT_SAMPLE_PROFILE)
    parser.add_argument("--sample-mapping-path", type=Path)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    parser.add_argument(
        "--fail-on-gaps",
        action="store_true",
        help="Return a non-zero exit code when required operator evidence is still missing or invalid.",
    )
    args = parser.parse_args()

    report = run_audit(
        bundle_dir=args.bundle_dir,
        profile=args.profile,
        sample_dir=args.sample_dir,
        receipt_sample_path=args.receipt_sample_path,
        expert_feedback_path=args.expert_feedback_path,
        manifest_path=args.manifest,
        pilot_authorization_path=args.pilot_authorization_path,
        check_env=args.check_env,
        require_endpoint_reachability=not args.skip_endpoint_reachability,
        mapping_profile=args.mapping_profile,
        sample_mapping_path=args.sample_mapping_path,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if args.fail_on_gaps and not report["ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
