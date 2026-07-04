from __future__ import annotations

import argparse
import json
import shutil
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


DEFAULT_PROFILE = REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_noc_profile.env.example.json"
DEFAULT_MANIFEST = REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_onboarding_manifest.example.json"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_template"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_template.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_template.md"
REQUIRED_RECEIPT_SAMPLE_FILES = ("noc_receipts.json",)
REQUIRED_PILOT_AUTHORIZATION_FILES = ("pilot_authorization.json",)
REQUIRED_EXPERT_FEEDBACK_FILES = ("noc_expert_feedback.json",)


def _write_text(path: Path, text: str, force: bool, written: list[str], skipped: list[str]) -> None:
    if path.exists() and not force:
        skipped.append(str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown(text) if path.suffix.lower() == ".md" else text, encoding="utf-8")
    written.append(str(path))


def _copy_file(source: Path, target: Path, force: bool, written: list[str], skipped: list[str]) -> None:
    if target.exists() and not force:
        skipped.append(str(target))
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    written.append(str(target))


def _samples_readme() -> str:
    lines = [
        "# Sanitized Sample Payloads",
        "",
        "Place one sanitized vendor-style JSON payload for each required dataset in this directory.",
        "Payloads should match the field mapping profile used by `operator_noc_profile.env.json`.",
        "",
        "Required files:",
        "",
    ]
    lines.extend(f"- `{filename}`" for filename in DATASET_FILES)
    lines.extend(
        [
            "",
            "Do not include raw hosts, IPv4/IPv6 addresses, MAC addresses, emails, phone numbers, IMSI, IMEI, ICCID, MSISDN, precise site coordinates, site addresses, credentials, cookies, API keys, or customer identifiers.",
            "Run the bundle checker before sharing the bundle:",
            "",
            "```powershell",
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_onboarding_bundle_check.py --bundle-dir <bundle-dir> --check-env",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _receipts_readme() -> str:
    lines = [
        "# Sanitized NOC Receipt Samples",
        "",
        "Place sanitized external NOC closeout receipt samples in this directory.",
        "",
        "Required files:",
        "",
    ]
    lines.extend(f"- `{filename}`" for filename in REQUIRED_RECEIPT_SAMPLE_FILES)
    lines.extend(
        [
            "",
            "`noc_receipts.json` must contain ticket, approval, execution, and verification receipts.",
            "It must pass the NOC receipt contract, redaction scan, and closeout-ready gate before this bundle can be used for a controlled pilot.",
            "",
            "Validation commands:",
            "",
            "```powershell",
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_receipt_contract_check.py --sample-path <bundle-dir>\\receipts\\noc_receipts.json --require-redaction --require-closeout-ready",
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_production_readiness_receipt_edge_case_smoke.py",
            "```",
            "",
            "Do not include raw external ticket URLs, operator staff emails, phone numbers, IPv4/IPv6 addresses, MAC addresses, IMSI, IMEI, ICCID, MSISDN, precise site coordinates, site addresses, credentials, cookies, API keys, or customer identifiers.",
            "",
        ]
    )
    return "\n".join(lines)


def _expert_feedback_readme() -> str:
    lines = [
        "# NOC Expert Feedback",
        "",
        "Place operator-approved NOC expert review feedback in this directory.",
        "",
        "Required files:",
        "",
    ]
    lines.extend(f"- `{filename}`" for filename in REQUIRED_EXPERT_FEEDBACK_FILES)
    lines.extend(
        [
            "",
            "`noc_expert_feedback.json` must confirm RCA, Top3 ranking, action governance, closure decision, and false-dispatch risk for pilot incidents.",
            "",
            "Validation command:",
            "",
            "```powershell",
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_expert_feedback_audit.py --feedback-path <bundle-dir>\\expert_feedback\\noc_expert_feedback.json --require-production-feedback",
            "```",
            "",
            "Do not include raw staff emails, phone numbers, customer identifiers, ticket URLs, IP addresses, credentials, cookies, API keys, or subscriber identifiers.",
            "",
        ]
    )
    return "\n".join(lines)


def _pilot_authorization_template() -> str:
    return json.dumps(
        {
            "schema_version": "noc_pilot_authorization.v1",
            "approval_id": "REPLACE_WITH_APPROVED_CHANGE_OR_PILOT_ID",
            "approver": "REPLACE_WITH_OPERATOR_APPROVER_OR_APPROVAL_GROUP",
            "window_start": "REPLACE_WITH_TIMEZONE_AWARE_ISO8601_START",
            "window_end": "REPLACE_WITH_TIMEZONE_AWARE_ISO8601_END",
            "scope": {
                "environment": "staging_or_controlled_pilot",
                "allowed_data_mode": "real_api",
                "allowed_handoff_mode": "real_api",
                "allowed_receipt_mode": "real_api",
                "allowed_scenarios": ["REPLACE_WITH_APPROVED_SCENARIO_ID_OR_ALL"],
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
                "operator_approved": False,
                "redaction_checked": True,
                "rollback_owner": "REPLACE_WITH_ROLLBACK_OWNER",
                "emergency_stop_contact": "REPLACE_WITH_NOC_CONTACT_OR_BRIDGE",
            },
            "notes": (
                "Replace every REPLACE_WITH_* value before running a production-like demo. "
                "The evidence pack still requires the explicit --allow-external-submission flag."
            ),
        },
        ensure_ascii=False,
        indent=2,
    ) + "\n"


def _preflight_commands(output_dir: Path) -> list[dict[str, str]]:
    profile = output_dir / "operator_noc_profile.env.json"
    sample_dir = output_dir / "samples"
    receipt_sample_path = output_dir / "receipts" / "noc_receipts.json"
    expert_feedback_path = output_dir / "expert_feedback" / "noc_expert_feedback.json"
    pilot_authorization_path = output_dir / "pilot_authorization.json"
    return [
        {
            "name": "bundle_check",
            "purpose": "Validate manifest, profile, samples, redaction, receipts, and strict production gate blockers.",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                f"network_demo\\evaluation\\run_operator_onboarding_bundle_check.py --bundle-dir {output_dir} --check-env"
            ),
        },
        {
            "name": "operator_evidence_intake_audit_strict",
            "purpose": "Fail fast when any production-required operator evidence is missing before pilot execution.",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_operator_evidence_intake_audit.py "
                f"--bundle-dir {output_dir} --profile {profile} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} "
                f"--expert-feedback-path {expert_feedback_path} "
                f"--pilot-authorization-path {pilot_authorization_path} --check-env --fail-on-gaps"
            ),
        },
        {
            "name": "controlled_pilot_acceptance",
            "purpose": "Run the NOC go/no-go gate without external submission; use this before enabling --run-demo.",
            "command": (
                ".venv\\Scripts\\python.exe -X utf8 "
                "network_demo\\evaluation\\run_controlled_pilot_acceptance.py "
                f"--bundle-dir {output_dir} --profile {profile} --sample-dir {sample_dir} "
                f"--receipt-sample-path {receipt_sample_path} "
                f"--expert-feedback-path {expert_feedback_path} "
                f"--pilot-authorization-path {pilot_authorization_path} --check-env"
            ),
        },
    ]


def _bundle_readme(output_dir: Path) -> str:
    required_samples = ", ".join(DATASET_FILES)
    required_receipts = ", ".join(REQUIRED_RECEIPT_SAMPLE_FILES)
    required_authorization = ", ".join(REQUIRED_PILOT_AUTHORIZATION_FILES)
    required_feedback = ", ".join(REQUIRED_EXPERT_FEEDBACK_FILES)
    preflight_commands = _preflight_commands(output_dir)
    command_lines: list[str] = []
    for item in preflight_commands:
        command_lines.extend(
            [
                f"### {item['name']}",
                "",
                item["purpose"],
                "",
                "```powershell",
                item["command"],
                "```",
                "",
            ]
        )
    return "\n".join(
        [
            "# Operator Onboarding Bundle",
            "",
            "This private bundle is the handoff point between an operator NOC/staging system and NetSight-CoPilot.",
            "",
            "Expected layout:",
            "",
            "```text",
            "operator_onboarding_manifest.json",
            "operator_noc_profile.env.json",
            "pilot_authorization.json",
            "samples/",
            "receipts/",
            "expert_feedback/",
            "```",
            "",
            "Required sample files:",
            "",
            required_samples,
            "",
            "Required receipt sample files:",
            "",
            required_receipts,
            "",
            "Required NOC expert feedback files:",
            "",
            required_feedback,
            "",
            "Required pilot authorization files:",
            "",
            required_authorization,
            "",
            "Pre-pilot validation commands:",
            "",
            *command_lines,
            "Only after these gates pass inside the approved pilot window should the controlled pilot be run with `--run-demo --allow-external-submission`.",
            "",
            "Production applicability still requires real reachable endpoints and sanitized samples; this template is not production-ready until populated.",
            "",
        ]
    )


def _write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# Operator Onboarding Bundle Template",
        "",
        f"- status: `{report.get('status')}`",
        f"- output_dir: `{report.get('output_dir')}`",
        f"- required_sample_count: `{len(report.get('required_sample_files', []))}`",
        f"- required_receipt_sample_count: `{len(report.get('required_receipt_sample_files', []))}`",
        f"- required_expert_feedback_count: `{len(report.get('required_expert_feedback_files', []))}`",
        f"- required_pilot_authorization_count: `{len(report.get('required_pilot_authorization_files', []))}`",
        f"- files_written: `{len(report.get('files_written', []))}`",
        f"- files_skipped: `{len(report.get('files_skipped', []))}`",
        "",
        "## Required Samples",
        "",
    ]
    lines.extend(f"- `{filename}`" for filename in report.get("required_sample_files", []))
    lines.extend(["", "## Required Receipt Samples", ""])
    lines.extend(f"- `{filename}`" for filename in report.get("required_receipt_sample_files", []))
    lines.extend(["", "## Required NOC Expert Feedback", ""])
    lines.extend(f"- `{filename}`" for filename in report.get("required_expert_feedback_files", []))
    lines.extend(["", "## Required Pilot Authorization Files", ""])
    lines.extend(f"- `{filename}`" for filename in report.get("required_pilot_authorization_files", []))
    lines.extend(["", "## Pre-Pilot Commands", ""])
    for item in report.get("preflight_commands", []):
        lines.extend(
            [
                f"### {item.get('name')}",
                "",
                str(item.get("purpose")),
                "",
                "```powershell",
                str(item.get("command")),
                "```",
                "",
            ]
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def create_template(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    force: bool = False,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    written: list[str] = []
    skipped: list[str] = []
    samples_dir = output_dir / "samples"
    receipts_dir = output_dir / "receipts"
    expert_feedback_dir = output_dir / "expert_feedback"
    samples_dir.mkdir(parents=True, exist_ok=True)
    receipts_dir.mkdir(parents=True, exist_ok=True)
    expert_feedback_dir.mkdir(parents=True, exist_ok=True)

    _copy_file(DEFAULT_MANIFEST, output_dir / "operator_onboarding_manifest.json", force, written, skipped)
    _copy_file(DEFAULT_PROFILE, output_dir / "operator_noc_profile.env.json", force, written, skipped)
    _write_text(output_dir / "pilot_authorization.json", _pilot_authorization_template(), force, written, skipped)
    _write_text(output_dir / "README.md", _bundle_readme(output_dir), force, written, skipped)
    _write_text(samples_dir / "README.md", _samples_readme(), force, written, skipped)
    _write_text(receipts_dir / "README.md", _receipts_readme(), force, written, skipped)
    _write_text(expert_feedback_dir / "README.md", _expert_feedback_readme(), force, written, skipped)

    report = {
        "status": "ok",
        "output_dir": str(output_dir),
        "force": force,
        "files_written": written,
        "files_skipped": skipped,
        "required_sample_files": list(DATASET_FILES),
        "required_receipt_sample_files": list(REQUIRED_RECEIPT_SAMPLE_FILES),
        "required_expert_feedback_files": list(REQUIRED_EXPERT_FEEDBACK_FILES),
        "required_pilot_authorization_files": list(REQUIRED_PILOT_AUTHORIZATION_FILES),
        "preflight_commands": _preflight_commands(output_dir),
        "next_command": (
            ".venv\\Scripts\\python.exe -X utf8 "
            f"network_demo\\evaluation\\run_operator_onboarding_bundle_check.py --bundle-dir {output_dir} --check-env"
        ),
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a private operator onboarding bundle template.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--force", action="store_true", help="Overwrite existing template files.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = create_template(
        output_dir=args.output_dir,
        force=args.force,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
