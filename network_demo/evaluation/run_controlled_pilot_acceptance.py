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

from network_demo.evaluation.run_noc_pilot_evidence_pack import run_evidence_pack
from network_demo.evaluation.run_operator_evidence_intake_audit import run_audit as run_operator_evidence_audit
from network_demo.evaluation.run_pilot_authorization_check import (
    run_check as run_pilot_authorization_check,
)
from network_demo.evaluation.run_production_readiness_gate import run_gate


DEFAULT_BUNDLE_DIR = Path(r"D:\secure\operator_onboarding_bundle")
DEFAULT_PROFILE = Path(r"D:\secure\profiles\operator_noc_profile.json")
DEFAULT_SAMPLE_DIR = Path(r"D:\secure\samples\operator_payloads")
DEFAULT_RECEIPT_SAMPLE_PATH = Path(r"D:\secure\samples\noc_receipts.json")
DEFAULT_EXPERT_FEEDBACK_PATH = Path(r"D:\secure\samples\noc_expert_feedback.json")
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_acceptance.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_acceptance.md"


def _failed_checks(report: dict[str, Any], severity: str | None = None) -> list[str]:
    names: list[str] = []
    for item in report.get("checks", []):
        if not isinstance(item, dict) or item.get("ok") is True:
            continue
        if severity and item.get("severity") != severity:
            continue
        names.append(str(item.get("name")))
    return names


def _operator_evidence_gap_summary(operator_audit: dict[str, Any]) -> dict[str, Any]:
    category_gaps = []
    for item in operator_audit.get("evidence_categories", []):
        if not isinstance(item, dict) or item.get("ready") is True:
            continue
        category_gaps.append(
            {
                "name": item.get("name"),
                "state": item.get("state"),
                "status": item.get("status"),
                "owner_hint": item.get("owner_hint"),
                "evidence": item.get("evidence"),
                "open_items": item.get("open_items", []),
                "remediation": item.get("remediation"),
                "required_for_production": item.get("required_for_production"),
                "details": item.get("details", {}),
            }
        )

    dataset_gaps = []
    for item in operator_audit.get("dataset_samples", []):
        if not isinstance(item, dict) or not item.get("open_items"):
            continue
        dataset_gaps.append(
            {
                "file": item.get("file"),
                "dataset": item.get("dataset"),
                "status": item.get("status"),
                "source_hint": item.get("source_hint"),
                "found_path": item.get("found_path"),
                "open_items": item.get("open_items", []),
                "expected_candidates": item.get("expected_candidates", []),
            }
        )

    return {
        "status": operator_audit.get("status"),
        "ready": operator_audit.get("ready"),
        "production_applicable": operator_audit.get("production_applicable"),
        "next_best_action": operator_audit.get("next_best_action"),
        "blocking_items": operator_audit.get("blocking_items", []),
        "owner_action_queue": operator_audit.get("owner_action_queue", []),
        "category_gaps": category_gaps,
        "dataset_open_items": dataset_gaps,
        "operator_sample_profile_check": operator_audit.get("operator_sample_profile_check", {}),
        "category_gap_count": len(category_gaps),
        "dataset_gap_count": len(dataset_gaps),
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Controlled NOC Pilot Acceptance",
        "",
        f"- status: `{report.get('status')}`",
        f"- ready: `{report.get('ready')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- controlled_pilot_ready: `{report.get('controlled_pilot_ready')}`",
        f"- pilot_preflight_ready: `{report.get('pilot_preflight_ready')}`",
        f"- operator_evidence_status: `{report.get('operator_evidence_status')}`",
        f"- owner_action_queue_count: `{report.get('owner_action_queue_count')}`",
        f"- operator_evidence_next_best_action: {report.get('operator_evidence_next_best_action')}",
        "",
        "## Acceptance Checks",
        "",
    ]
    for key, value in report.get("acceptance_checks", {}).items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(["", "## Blocking Items", ""])
    blockers = report.get("blocking_items", [])
    if blockers:
        lines.extend(f"- `{item}`" for item in blockers)
    else:
        lines.append("- none")

    lines.extend(["", "## Required Inputs", ""])
    for key, value in report.get("inputs", {}).items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(["", "## Evidence Summary", ""])
    lines.append(f"- baseline_gate: `{report.get('baseline_gate', {}).get('status')}`")
    lines.append(f"- strict_gate: `{report.get('strict_gate', {}).get('status')}`")
    lines.append(f"- operator_evidence_audit: `{report.get('operator_evidence_audit', {}).get('status')}`")
    lines.append(f"- pilot_authorization: `{report.get('pilot_authorization_check', {}).get('status')}`")
    lines.append(f"- evidence_pack: `{report.get('evidence_pack', {}).get('status')}`")

    authorization_scope = report.get("pilot_authorization_check", {}).get("scope_diagnostics", {})
    if authorization_scope:
        lines.extend(["", "## Pilot Authorization Scope Diagnostics", ""])
        lines.append(f"- scope_ready: `{authorization_scope.get('scope_ready')}`")
        lines.append(
            f"- external_submission_go_no_go: `{authorization_scope.get('external_submission_go_no_go')}`"
        )
        lines.append(f"- requested_scenario_id: `{authorization_scope.get('requested_scenario_id')}`")
        lines.append(
            f"- allowed_scenarios: `{authorization_scope.get('approved_scope', {}).get('allowed_scenarios')}`"
        )
        lines.append(
            f"- required_external_targets: `{authorization_scope.get('requested_scope', {}).get('required_external_targets')}`"
        )
        lines.append(
            f"- allowed_external_targets: `{authorization_scope.get('approved_scope', {}).get('allowed_external_targets')}`"
        )
        lines.append(
            f"- required_action_modes: `{authorization_scope.get('requested_scope', {}).get('required_action_modes')}`"
        )
        lines.append(
            f"- allowed_action_modes: `{authorization_scope.get('approved_scope', {}).get('allowed_action_modes')}`"
        )
        if authorization_scope.get("open_items"):
            lines.append("Open items:")
            lines.extend(f"- `{item}`" for item in authorization_scope.get("open_items", []))

    audit = report.get("operator_evidence_audit", {})
    if audit:
        lines.extend(["", "## Operator Evidence Gap Report", ""])
        lines.append(f"- ready: `{audit.get('ready')}`")
        lines.append(f"- next_best_action: {audit.get('next_best_action')}")
        action_queue = audit.get("owner_action_queue", [])
        if action_queue:
            lines.extend(
                [
                    "",
                    "### Owner Action Queue",
                    "",
                    "| Priority | Category | Owner | Deliverable | Open Items | Validation |",
                    "| --- | --- | --- | --- | --- | --- |",
                ]
            )
            for item in action_queue:
                lines.append(
                    f"| `{item.get('priority')}` | `{item.get('category')}` | "
                    f"{item.get('owner_hint')} | {item.get('deliverable')} | "
                    f"`{item.get('open_items')}` | `{item.get('recommended_validation')}` |"
                )
        category_gaps = audit.get("category_gaps", [])
        if category_gaps:
            lines.extend(
                [
                    "",
                    "### Category Gaps",
                    "",
                    "| Category | State | Owner | Open Items | Remediation |",
                    "| --- | --- | --- | --- | --- |",
                ]
            )
            for item in category_gaps:
                lines.append(
                    f"| `{item.get('name')}` | `{item.get('state')}` | "
                    f"{item.get('owner_hint')} | `{item.get('open_items')}` | "
                    f"{item.get('remediation')} |"
                )
        dataset_gaps = audit.get("dataset_open_items", [])
        if dataset_gaps:
            lines.extend(
                [
                    "",
                    "### Dataset Sample Gaps",
                    "",
                    "| File | Source Hint | Open Items | Expected Candidates |",
                    "| --- | --- | --- | --- |",
                ]
            )
            for item in dataset_gaps:
                lines.append(
                    f"| `{item.get('file')}` | {item.get('source_hint')} | "
                    f"`{item.get('open_items')}` | `{item.get('expected_candidates')}` |"
                )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_acceptance(
    bundle_dir: Path = DEFAULT_BUNDLE_DIR,
    profile: Path = DEFAULT_PROFILE,
    sample_dir: Path = DEFAULT_SAMPLE_DIR,
    receipt_sample_path: Path = DEFAULT_RECEIPT_SAMPLE_PATH,
    expert_feedback_path: Path = DEFAULT_EXPERT_FEEDBACK_PATH,
    pilot_authorization_path: Path | None = None,
    check_env: bool = False,
    require_endpoint_reachability: bool = True,
    mapping_profile: str = "mock_vendor_envelope",
    run_demo: bool = False,
    allow_external_submission: bool = False,
    scenario_id: str | None = None,
    demo_timeout_seconds: int = 120,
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
    authorization = run_pilot_authorization_check(
        authorization_path=resolved_authorization,
        allow_external_submission=True,
        scenario_id=scenario_id or "CASE-5G-SPEED-DROP-001",
        output_json=None,
        output_md=None,
    )
    operator_audit = run_operator_evidence_audit(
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
    evidence = run_evidence_pack(
        bundle_dir=bundle_dir,
        profile=profile,
        sample_dir=sample_dir,
        receipt_sample_path=receipt_sample_path,
        check_env=check_env,
        mapping_profile=mapping_profile,
        run_demo=run_demo,
        allow_external_submission=allow_external_submission,
        pilot_authorization_path=resolved_authorization,
        scenario_id=scenario_id,
        demo_timeout_seconds=demo_timeout_seconds,
        output_json=None,
        output_md=None,
    )

    baseline_ready = baseline_gate.get("rehearsal_ready") is True
    strict_production = strict_gate.get("production_applicable") is True
    authorization_ready = authorization.get("ready") is True
    operator_evidence_ready = operator_audit.get("ready") is True
    evidence_production = evidence.get("production_applicable") is True
    safety_ready = evidence.get("safety_controls", {}).get("ready") is True
    demo_ready = evidence.get("controlled_pilot_ready") is True
    pilot_preflight_ready = (
        baseline_ready
        and strict_production
        and authorization_ready
        and operator_evidence_ready
        and evidence_production
        and safety_ready
        and not run_demo
    )
    controlled_pilot_ready = (
        baseline_ready
        and strict_production
        and authorization_ready
        and operator_evidence_ready
        and evidence_production
        and safety_ready
        and run_demo
        and demo_ready
    )

    strict_failed_errors = _failed_checks(strict_gate, severity="error")
    strict_failed_warnings = _failed_checks(strict_gate, severity="warning")
    blocking_items = list(
        dict.fromkeys(
            strict_failed_errors
            + strict_failed_warnings
            + list(operator_audit.get("blocking_items", []))
            + list(authorization.get("blocking_items", []))
            + list(evidence.get("blocking_items", []))
        )
    )

    if controlled_pilot_ready:
        status = "controlled_pilot_ready"
        next_best_action = "Run the approved controlled NOC pilot and monitor receipt-driven closeout."
    elif pilot_preflight_ready:
        status = "pilot_preflight_ready"
        next_best_action = (
            "Run with --run-demo and --allow-external-submission inside the approved pilot window."
        )
    elif baseline_ready:
        status = "waiting_for_operator_evidence"
        next_best_action = (
            "Populate the private operator bundle with a production profile, redacted samples, "
            "external receipts, and approved pilot authorization."
        )
    else:
        status = "needs_demo_stabilization"
        next_best_action = "Fix baseline demo/readiness errors before requesting operator pilot inputs."

    operator_evidence_summary = _operator_evidence_gap_summary(operator_audit)
    owner_action_queue = operator_evidence_summary.get("owner_action_queue", [])

    report = {
        "status": status,
        "ready": controlled_pilot_ready or pilot_preflight_ready,
        "production_applicable": (
            strict_production
            and authorization_ready
            and operator_evidence_ready
            and evidence_production
        ),
        "controlled_pilot_ready": controlled_pilot_ready,
        "pilot_preflight_ready": pilot_preflight_ready,
        "next_best_action": next_best_action,
        "operator_evidence_status": operator_evidence_summary.get("status"),
        "operator_evidence_ready": operator_evidence_summary.get("ready"),
        "operator_evidence_next_best_action": operator_evidence_summary.get("next_best_action"),
        "owner_action_queue": owner_action_queue,
        "owner_action_queue_count": len(owner_action_queue),
        "operator_evidence_gap_summary": {
            "category_gap_count": operator_evidence_summary.get("category_gap_count", 0),
            "dataset_gap_count": operator_evidence_summary.get("dataset_gap_count", 0),
            "blocking_items": operator_evidence_summary.get("blocking_items", []),
        },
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
            "run_demo": run_demo,
            "allow_external_submission": allow_external_submission,
            "scenario_id": scenario_id,
        },
        "acceptance_checks": {
            "baseline_rehearsal_ready": baseline_ready,
            "strict_gate_status_ok": strict_gate.get("status") == "ok",
            "strict_gate_production_applicable": strict_production,
            "operator_evidence_intake_ready": operator_evidence_ready,
            "pilot_authorization_ready": authorization_ready,
            "evidence_pack_production_applicable": evidence_production,
            "safety_controls_ready": safety_ready,
            "controlled_demo_ready": demo_ready if run_demo else "not_requested",
            "no_strict_gate_failed_errors": not strict_failed_errors,
        },
        "blocking_items": blocking_items,
        "baseline_gate": {
            "status": baseline_gate.get("status"),
            "rehearsal_ready": baseline_gate.get("rehearsal_ready"),
            "production_applicable": baseline_gate.get("production_applicable"),
            "summary": baseline_gate.get("summary", {}),
            "failed_errors": _failed_checks(baseline_gate, severity="error"),
            "failed_warnings": _failed_checks(baseline_gate, severity="warning"),
        },
        "strict_gate": {
            "status": strict_gate.get("status"),
            "rehearsal_ready": strict_gate.get("rehearsal_ready"),
            "production_applicable": strict_gate.get("production_applicable"),
            "summary": strict_gate.get("summary", {}),
            "failed_errors": strict_failed_errors,
            "failed_warnings": strict_failed_warnings,
        },
        "operator_evidence_audit": operator_evidence_summary,
        "pilot_authorization_check": {
            "status": authorization.get("status"),
            "ready": authorization.get("ready"),
            "reason": authorization.get("reason"),
            "missing_fields": authorization.get("missing_fields", []),
            "errors": authorization.get("errors", []),
            "scope": authorization.get("scope", {}),
            "safety_controls": authorization.get("safety_controls", {}),
            "scope_diagnostics": authorization.get("scope_diagnostics", {}),
        },
        "evidence_pack": {
            "status": evidence.get("status"),
            "production_applicable": evidence.get("production_applicable"),
            "controlled_pilot_ready": evidence.get("controlled_pilot_ready"),
            "blocking_items": evidence.get("blocking_items", []),
            "pilot_authorization_scope": evidence.get("pilot_authorization_scope", {}),
            "production_like_demo": evidence.get("production_like_demo", {}),
            "contract_check": evidence.get("contract_check", {}),
            "receipt_contract_check": evidence.get("receipt_contract_check", {}),
            "bundle_check": evidence.get("bundle_check", {}),
        },
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a go/no-go acceptance gate for a controlled NOC pilot.")
    parser.add_argument("--bundle-dir", type=Path, default=DEFAULT_BUNDLE_DIR)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--sample-dir", type=Path, default=DEFAULT_SAMPLE_DIR)
    parser.add_argument("--receipt-sample-path", type=Path, default=DEFAULT_RECEIPT_SAMPLE_PATH)
    parser.add_argument("--expert-feedback-path", type=Path, default=DEFAULT_EXPERT_FEEDBACK_PATH)
    parser.add_argument("--pilot-authorization-path", type=Path)
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument("--skip-endpoint-reachability", action="store_true")
    parser.add_argument("--mapping-profile", default="mock_vendor_envelope")
    parser.add_argument("--run-demo", action="store_true")
    parser.add_argument("--allow-external-submission", action="store_true")
    parser.add_argument("--scenario-id")
    parser.add_argument("--demo-timeout-seconds", type=int, default=120)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_acceptance(
        bundle_dir=args.bundle_dir,
        profile=args.profile,
        sample_dir=args.sample_dir,
        receipt_sample_path=args.receipt_sample_path,
        expert_feedback_path=args.expert_feedback_path,
        pilot_authorization_path=args.pilot_authorization_path,
        check_env=args.check_env,
        require_endpoint_reachability=not args.skip_endpoint_reachability,
        mapping_profile=args.mapping_profile,
        run_demo=args.run_demo,
        allow_external_submission=args.allow_external_submission,
        scenario_id=args.scenario_id,
        demo_timeout_seconds=args.demo_timeout_seconds,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
