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
from network_demo.evaluation.create_operator_onboarding_bundle_template import (
    REQUIRED_PILOT_AUTHORIZATION_FILES,
    REQUIRED_RECEIPT_SAMPLE_FILES,
)


DEFAULT_GATE_JSON = REPO_ROOT / "network_demo" / "docs" / "production_readiness_gate.json"
DEFAULT_EVIDENCE_AUDIT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit.json"
DEFAULT_EVIDENCE_AUDIT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit.md"
DEFAULT_TEMPLATE_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_template.json"
DEFAULT_DATA_CONTRACT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract.json"
DEFAULT_DATA_CONTRACT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract.md"
DEFAULT_DATA_CONTRACT_CHECK_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_check.json"
DEFAULT_DATA_CONTRACT_CHECK_MD = REPO_ROOT / "network_demo" / "docs" / "operator_data_contract_check.md"
DEFAULT_RECEIPT_CONTRACT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract.json"
DEFAULT_RECEIPT_CONTRACT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract.md"
DEFAULT_RECEIPT_CONTRACT_CHECK_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check.json"
DEFAULT_RECEIPT_CONTRACT_CHECK_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check.md"
DEFAULT_RECEIPT_GATE_EDGE_SMOKE_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "production_readiness_receipt_edge_case_smoke.json"
)
DEFAULT_RECEIPT_GATE_EDGE_SMOKE_MD = (
    REPO_ROOT / "network_demo" / "docs" / "production_readiness_receipt_edge_case_smoke.md"
)
DEFAULT_EXPERT_FEEDBACK_AUDIT_JSON = (
    REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit.json"
)
DEFAULT_EXPERT_FEEDBACK_AUDIT_MD = (
    REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit.md"
)
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_handoff_checklist.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_handoff_checklist.md"
OPERATOR_MAPPING_BASE_PROFILE = "operator_variant_aliases"
OPERATOR_MAPPING_DRAFT_PROFILE = "operator_mapping_profile_draft"
OPERATOR_MAPPING_DRAFT_FILENAME = "operator_mapping_profile.draft.json"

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

BASELINE_BOOTSTRAP_GATE_CHECKS = {
    "operator_evidence_intake_audit_smoke",
    "operator_evidence_request_packet_smoke",
    "operator_delivery_status_smoke",
    "noc_pilot_handoff_checklist_smoke",
    "controlled_pilot_acceptance_smoke",
    "controlled_pilot_preflight_smoke",
    "noc_pilot_runbook_smoke",
    "noc_pilot_evidence_archive_smoke",
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else {}


def _open_items(gate: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for check in gate.get("checks", []):
        if not isinstance(check, dict) or check.get("ok") is True:
            continue
        if str(check.get("name")) in BASELINE_BOOTSTRAP_GATE_CHECKS:
            continue
        details = check.get("details", {})
        message = details.get("message") if isinstance(details, dict) else None
        items.append(
            {
                "name": check.get("name"),
                "severity": check.get("severity"),
                "evidence": check.get("evidence"),
                "message": message or "Resolve this readiness check before claiming production applicability.",
            }
        )
    return items


def _baseline_rehearsal_ready(gate: dict[str, Any]) -> bool:
    failed_core_errors = [
        check
        for check in gate.get("checks", [])
        if (
            isinstance(check, dict)
            and check.get("ok") is not True
            and check.get("severity") == "error"
            and str(check.get("name")) not in BASELINE_BOOTSTRAP_GATE_CHECKS
        )
    ]
    return gate.get("rehearsal_ready") is True or not failed_core_errors


def _dataset_requirements() -> list[dict[str, Any]]:
    return [
        {
            "file": filename,
            "required": True,
            "source_hint": DATASET_SOURCE_HINTS.get(filename, "operator source system"),
            "redaction_required": True,
        }
        for filename in DATASET_FILES
    ]


def _template_artifacts(template: dict[str, Any]) -> dict[str, Any]:
    output_dir = Path(template.get("output_dir", "")) if template.get("output_dir") else None
    expected_files = []
    if output_dir:
        expected_files = [
            output_dir / "operator_onboarding_manifest.json",
            output_dir / "operator_noc_profile.env.json",
            output_dir / "pilot_authorization.json",
            output_dir / "README.md",
            output_dir / "samples" / "README.md",
            output_dir / "receipts" / "README.md",
        ]
    return {
        "status": template.get("status"),
        "output_dir": str(output_dir) if output_dir else None,
        "files_present": {
            str(path): path.exists()
            for path in expected_files
        },
        "required_sample_files": template.get("required_sample_files", list(DATASET_FILES)),
        "required_receipt_sample_files": template.get(
            "required_receipt_sample_files",
            list(REQUIRED_RECEIPT_SAMPLE_FILES),
        ),
        "required_pilot_authorization_files": template.get(
            "required_pilot_authorization_files",
            list(REQUIRED_PILOT_AUTHORIZATION_FILES),
        ),
    }


def _validation_commands(
    bundle_dir: str,
    profile_path: str,
    sample_dir: str,
    receipt_sample_path: str,
    expert_feedback_path: str,
) -> list[dict[str, str]]:
    mapping_profile_path = f"{bundle_dir}\\{OPERATOR_MAPPING_DRAFT_FILENAME}"
    return [
        {
            "name": "create_bundle_template",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                f"network_demo\\evaluation\\create_operator_onboarding_bundle_template.py --output-dir {bundle_dir}"
            ),
        },
        {
            "name": "create_noc_pilot_rehearsal_bundle",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\create_noc_pilot_rehearsal_bundle.py "
                f"--output-dir {bundle_dir} --force"
            ),
        },
        {
            "name": "validate_bundle",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                f"network_demo\\evaluation\\run_operator_onboarding_bundle_check.py --bundle-dir {bundle_dir} --check-env"
            ),
        },
        {
            "name": "operator_evidence_intake_audit",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_evidence_intake_audit.py "
                f"--bundle-dir {bundle_dir} --profile {profile_path} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} "
                f"--expert-feedback-path {expert_feedback_path} "
                f"--pilot-authorization-path {bundle_dir}\\pilot_authorization.json --check-env"
            ),
        },
        {
            "name": "operator_evidence_intake_audit_strict",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_evidence_intake_audit.py "
                f"--bundle-dir {bundle_dir} --profile {profile_path} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} "
                f"--expert-feedback-path {expert_feedback_path} "
                f"--pilot-authorization-path {bundle_dir}\\pilot_authorization.json --check-env "
                "--fail-on-gaps"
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
            "name": "operator_data_contract",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\create_operator_data_contract.py"
            ),
        },
        {
            "name": "operator_mapping_profile_template",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\create_operator_mapping_profile_template.py "
                f"--sample-dir {sample_dir} --base-profile {OPERATOR_MAPPING_BASE_PROFILE} "
                f"--draft-profile-name {OPERATOR_MAPPING_DRAFT_PROFILE} "
                f"--output-profile {mapping_profile_path}"
            ),
        },
        {
            "name": "operator_data_contract_check",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_data_contract_check.py "
                f"--sample-dir {sample_dir} --mapping-profile {OPERATOR_MAPPING_DRAFT_PROFILE} "
                f"--mapping-path {mapping_profile_path} --require-redaction"
            ),
        },
        {
            "name": "noc_receipt_contract",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\create_noc_receipt_contract.py"
            ),
        },
        {
            "name": "noc_receipt_contract_check",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_noc_receipt_contract_check.py "
                f"--sample-path {receipt_sample_path} --require-redaction --require-closeout-ready"
            ),
        },
        {
            "name": "production_readiness_receipt_edge_case_smoke",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_production_readiness_receipt_edge_case_smoke.py"
            ),
        },
        {
            "name": "production_readiness_gate",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_production_readiness_gate.py "
                f"--production-profile {profile_path} --require-production-profile --check-env "
                f"--require-endpoint-reachability --sample-dir {sample_dir} --require-sample-dir "
                f"--sample-profile {OPERATOR_MAPPING_DRAFT_PROFILE} "
                f"--sample-mapping-path {mapping_profile_path} "
                f"--receipt-sample-path {receipt_sample_path} --require-receipt-sample "
                f"--expert-feedback-path {expert_feedback_path} --require-expert-feedback"
            ),
        },
        {
            "name": "pilot_authorization_check",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_pilot_authorization_check.py "
                f"--authorization-path {bundle_dir}\\pilot_authorization.json "
                "--allow-external-submission"
            ),
        },
        {
            "name": "noc_pilot_evidence_pack",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_noc_pilot_evidence_pack.py "
                f"--bundle-dir {bundle_dir} --profile {profile_path} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} --check-env --run-demo "
                f"--pilot-authorization-path {bundle_dir}\\pilot_authorization.json "
                "--allow-external-submission"
            ),
        },
        {
            "name": "controlled_pilot_acceptance",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_controlled_pilot_acceptance.py "
                f"--bundle-dir {bundle_dir} --profile {profile_path} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} --check-env --run-demo "
                f"--expert-feedback-path {expert_feedback_path} "
                f"--pilot-authorization-path {bundle_dir}\\pilot_authorization.json "
                "--allow-external-submission"
            ),
        },
        {
            "name": "production_like_demo",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 network_demo\\run_competition_demo.py "
                "--data-mode real_api --handoff-mode real_api --receipt-mode real_api "
                f"--integration-profile {profile_path}"
            ),
        },
    ]


def build_checklist(
    gate_json: Path = DEFAULT_GATE_JSON,
    template_json: Path = DEFAULT_TEMPLATE_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    bundle_dir: str = "D:\\secure\\operator_onboarding_bundle",
    profile_path: str = "D:\\secure\\profiles\\operator_noc_profile.json",
    sample_dir: str = "D:\\secure\\samples\\operator_payloads",
    receipt_sample_path: str = "D:\\secure\\samples\\noc_receipts.json",
    expert_feedback_path: str = "D:\\secure\\samples\\noc_expert_feedback.json",
) -> dict[str, Any]:
    gate = _load_json(gate_json)
    template = _load_json(template_json)
    open_items = _open_items(gate)
    template_artifacts = _template_artifacts(template)
    template_ready = template.get("status") == "ok" and all(
        template_artifacts.get("files_present", {}).values()
    )
    rehearsal_ready = _baseline_rehearsal_ready(gate)
    production_applicable = gate.get("production_applicable") is True

    if production_applicable:
        status = "production_ready"
        next_best_action = "Run a controlled NOC rehearsal with the verified operator profile and receipt flow."
    elif rehearsal_ready and template_ready:
        status = "ready_for_operator_handoff"
        next_best_action = "Populate the private bundle with real reachable endpoints and sanitized operator samples."
    elif rehearsal_ready:
        status = "needs_bundle_template"
        next_best_action = "Generate the operator onboarding bundle template before requesting operator samples."
    else:
        status = "needs_demo_stabilization"
        next_best_action = "Resolve failing readiness checks before starting an operator-facing pilot."

    report = {
        "status": status,
        "production_applicable": production_applicable,
        "rehearsal_ready": rehearsal_ready,
        "next_best_action": next_best_action,
        "source_gate": str(gate_json),
        "source_template": str(template_json),
        "gate_summary": gate.get("summary", {}),
        "open_items": open_items,
        "operator_required_inputs": [
            {
                "name": "production_integration_profile",
                "required": True,
                "description": (
                    "Private operator profile with no placeholder or local URLs, no inline secrets, "
                    "allow_synthetic_fallback=false, and env references for sensitive values."
                ),
            },
            {
                "name": "reachable_health_endpoints",
                "required": True,
                "description": "Non-mutating health checks for data, handoff, and receipt systems.",
            },
            {
                "name": "sanitized_sample_payloads",
                "required": True,
                "description": (
                    "One redacted JSON sample for each required dataset in samples/, plus a reviewed "
                    "operator_mapping_profile.draft.json generated from those samples."
                ),
            },
            {
                "name": "operator_onboarding_manifest",
                "required": True,
                "description": "Data owner, security reviewer, redaction declaration, retention, and health-check policy.",
            },
            {
                "name": "external_receipt_contract",
                "required": True,
                "description": (
                    "Ticket, approval, execution, and verification receipt sample that passes "
                    "the NOC receipt contract and closeout-ready gate."
                ),
            },
            {
                "name": "operator_approved_noc_expert_feedback",
                "required": True,
                "description": (
                    "NOC expert review confirming RCA, Top3 ranking, action governance, "
                    "closure decision, and false-dispatch risk for pilot incidents."
                ),
            },
            {
                "name": "pilot_authorization",
                "required": True,
                "description": (
                    "Operator-approved pilot authorization record with approval id, approver, "
                    "active ISO-8601 pilot window, and external-submission scope."
                ),
            },
        ],
        "required_sample_files": list(DATASET_FILES),
        "dataset_requirements": _dataset_requirements(),
        "template_artifacts": template_artifacts,
        "operator_evidence_audit_artifact": {
            "json": str(DEFAULT_EVIDENCE_AUDIT_JSON),
            "markdown": str(DEFAULT_EVIDENCE_AUDIT_MD),
            "json_exists": DEFAULT_EVIDENCE_AUDIT_JSON.exists(),
            "markdown_exists": DEFAULT_EVIDENCE_AUDIT_MD.exists(),
        },
        "data_contract_artifact": {
            "json": str(DEFAULT_DATA_CONTRACT_JSON),
            "markdown": str(DEFAULT_DATA_CONTRACT_MD),
            "check_json": str(DEFAULT_DATA_CONTRACT_CHECK_JSON),
            "check_markdown": str(DEFAULT_DATA_CONTRACT_CHECK_MD),
            "json_exists": DEFAULT_DATA_CONTRACT_JSON.exists(),
            "markdown_exists": DEFAULT_DATA_CONTRACT_MD.exists(),
            "check_json_exists": DEFAULT_DATA_CONTRACT_CHECK_JSON.exists(),
            "check_markdown_exists": DEFAULT_DATA_CONTRACT_CHECK_MD.exists(),
        },
        "receipt_contract_artifact": {
            "json": str(DEFAULT_RECEIPT_CONTRACT_JSON),
            "markdown": str(DEFAULT_RECEIPT_CONTRACT_MD),
            "check_json": str(DEFAULT_RECEIPT_CONTRACT_CHECK_JSON),
            "check_markdown": str(DEFAULT_RECEIPT_CONTRACT_CHECK_MD),
            "json_exists": DEFAULT_RECEIPT_CONTRACT_JSON.exists(),
            "markdown_exists": DEFAULT_RECEIPT_CONTRACT_MD.exists(),
            "check_json_exists": DEFAULT_RECEIPT_CONTRACT_CHECK_JSON.exists(),
            "check_markdown_exists": DEFAULT_RECEIPT_CONTRACT_CHECK_MD.exists(),
        },
        "receipt_gate_edge_smoke_artifact": {
            "json": str(DEFAULT_RECEIPT_GATE_EDGE_SMOKE_JSON),
            "markdown": str(DEFAULT_RECEIPT_GATE_EDGE_SMOKE_MD),
            "json_exists": DEFAULT_RECEIPT_GATE_EDGE_SMOKE_JSON.exists(),
            "markdown_exists": DEFAULT_RECEIPT_GATE_EDGE_SMOKE_MD.exists(),
        },
        "expert_feedback_audit_artifact": {
            "json": str(DEFAULT_EXPERT_FEEDBACK_AUDIT_JSON),
            "markdown": str(DEFAULT_EXPERT_FEEDBACK_AUDIT_MD),
            "json_exists": DEFAULT_EXPERT_FEEDBACK_AUDIT_JSON.exists(),
            "markdown_exists": DEFAULT_EXPERT_FEEDBACK_AUDIT_MD.exists(),
        },
        "validation_commands": _validation_commands(
            bundle_dir,
            profile_path,
            sample_dir,
            receipt_sample_path,
            expert_feedback_path,
        ),
        "acceptance_criteria": [
            "production_readiness_gate.status=ok",
            "production_readiness_gate.production_applicability_blockers_cleared=true",
            "operator_evidence_intake_audit.ready=true",
            "operator_evidence_intake_audit_strict exits 0 before pilot execution",
            "operator_evidence_intake_audit lists missing/invalid profile, samples, receipts, expert feedback, and authorization before pilot",
            "noc_expert_feedback_audit.production_feedback_evidence=true",
            "real_operator_profile.ok=true",
            "endpoint_reachability.ok=true",
            "operator_mapping_profile_template.status in {ready_for_contract_check, needs_mapping_review}",
            "operator_sample_mapping.ok=true",
            "operator_sample_redaction.ok=true",
            "noc_receipt_contract_check.status=ok",
            "noc_receipt_contract_check.closeout_ready=true",
            "production_readiness_receipt_edge_case_smoke.status=ok",
            "bad receipt, redaction leak, and grey-state receipt samples block production readiness",
            "source_fallback_used=false in production-like demo",
            "pilot_authorization_check.status=ok",
            "production-like demo requires --allow-external-submission plus pilot_authorization.json or equivalent pilot approval metadata",
            "controlled_pilot_acceptance.status=controlled_pilot_ready before claiming an operator-facing pilot",
            "controlled_pilot_acceptance blocks rehearsal-only bundles and authorization-only inputs",
            "ready_for_ticket_closure only after external receipts and verification evidence",
        ],
        "competition_alignment": {
            "innovation_30": "Turns NOC multi-hop diagnosis into an auditable Co-Sight DAG with closed-loop governance.",
            "technical_depth_10": "Exercises MCP tools, field mapping, readiness gates, receipts, and structured traces.",
            "completeness_practicality_20": "Provides a runnable pilot bundle path rather than a synthetic-only demo.",
            "business_social_value_40": "Shows what an operator must provide to quantify SLA risk, users affected, and MTTR savings.",
        },
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def _write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# NOC Pilot Handoff Checklist",
        "",
        f"- status: `{report.get('status')}`",
        f"- rehearsal_ready: `{report.get('rehearsal_ready')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Open Items",
        "",
    ]
    for item in report.get("open_items", []):
        lines.append(
            f"- `{item.get('name')}` ({item.get('severity')}): {item.get('message')}"
        )

    lines.extend(["", "## Required Operator Inputs", ""])
    for item in report.get("operator_required_inputs", []):
        lines.append(f"- `{item.get('name')}`: {item.get('description')}")

    lines.extend(["", "## Required Sample Files", ""])
    lines.append(
        "Operator evidence intake audit: "
        f"`{report.get('operator_evidence_audit_artifact', {}).get('markdown')}`"
    )
    lines.append(f"Data contract: `{report.get('data_contract_artifact', {}).get('markdown')}`")
    lines.append(f"Receipt contract: `{report.get('receipt_contract_artifact', {}).get('markdown')}`")
    lines.append(
        "Receipt readiness edge smoke: "
        f"`{report.get('receipt_gate_edge_smoke_artifact', {}).get('markdown')}`"
    )
    lines.append("")
    for item in report.get("dataset_requirements", []):
        lines.append(f"- `{item.get('file')}`: {item.get('source_hint')}")

    lines.extend(["", "## Validation Commands", ""])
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

    lines.extend(["## Acceptance Criteria", ""])
    for item in report.get("acceptance_criteria", []):
        lines.append(f"- `{item}`")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a NOC pilot handoff checklist from readiness evidence.")
    parser.add_argument("--gate-json", type=Path, default=DEFAULT_GATE_JSON)
    parser.add_argument("--template-json", type=Path, default=DEFAULT_TEMPLATE_JSON)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--bundle-dir", default="D:\\secure\\operator_onboarding_bundle")
    parser.add_argument("--profile-path", default="D:\\secure\\profiles\\operator_noc_profile.json")
    parser.add_argument("--sample-dir", default="D:\\secure\\samples\\operator_payloads")
    parser.add_argument("--receipt-sample-path", default="D:\\secure\\samples\\noc_receipts.json")
    parser.add_argument("--expert-feedback-path", default="D:\\secure\\samples\\noc_expert_feedback.json")
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = build_checklist(
        gate_json=args.gate_json,
        template_json=args.template_json,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        bundle_dir=args.bundle_dir,
        profile_path=args.profile_path,
        sample_dir=args.sample_dir,
        receipt_sample_path=args.receipt_sample_path,
        expert_feedback_path=args.expert_feedback_path,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] in {"ready_for_operator_handoff", "production_ready"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
