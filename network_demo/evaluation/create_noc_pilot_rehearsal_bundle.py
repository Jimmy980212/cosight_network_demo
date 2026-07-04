from __future__ import annotations

import argparse
import json
import shutil
import sys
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
from network_demo.evaluation.run_noc_receipt_contract_check import (
    run_contract_check as run_receipt_contract_check,
)
from network_demo.evaluation.run_operator_data_contract_check import (
    run_contract_check as run_operator_data_contract_check,
)
from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check
from network_demo.evaluation.run_pilot_authorization_check import run_check as run_pilot_authorization_check
from network_demo.evaluation.run_real_api_sample_onboarding_smoke import write_sample_payloads


DEFAULT_PROFILE = (
    REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_noc_profile.env.example.json"
)
DEFAULT_MANIFEST = (
    REPO_ROOT / "network_demo" / "adapters" / "profiles" / "operator_onboarding_manifest.example.json"
)
DEFAULT_RECEIPTS = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_rehearsal_bundle"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_rehearsal_bundle.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_rehearsal_bundle.md"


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


def _pilot_authorization(scenario_id: str, window_days: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "schema_version": "noc_pilot_authorization.v1",
        "approval_id": "REHEARSAL-PILOT-AUTH-001",
        "approver": "REHEARSAL_NOC_CHANGE_MANAGER",
        "window_start": (now - timedelta(minutes=5)).isoformat(),
        "window_end": (now + timedelta(days=window_days)).isoformat(),
        "scope": {
            "environment": "sanitized_rehearsal_only",
            "allowed_data_mode": "real_api",
            "allowed_handoff_mode": "real_api",
            "allowed_receipt_mode": "real_api",
            "allowed_scenarios": [scenario_id],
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
            "rollback_owner": "REHEARSAL_NOC_ROLLBACK_OWNER",
            "emergency_stop_contact": "REHEARSAL_NOC_BRIDGE",
        },
        "rehearsal_only": True,
        "production_applicable": False,
        "notes": (
            "This file is generated for sanitized NOC pilot rehearsal only. "
            "Do not use it as real operator authorization."
        ),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _readme(bundle_dir: Path) -> str:
    sample_list = "\n".join(f"- `samples/{filename}`" for filename in DATASET_FILES)
    return "\n".join(
        [
            "# NOC Pilot Rehearsal Bundle",
            "",
            "This bundle packages sanitized payloads, external receipt samples, an environment-driven profile,",
            "and a rehearsal-only pilot authorization file so the NOC onboarding path can be rehearsed end to end.",
            "",
            "It is not production evidence. Production applicability still requires a real operator profile,",
            "reachable operator endpoints, sanitized operator-owned samples, and external NOC receipts.",
            "",
            "## Contents",
            "",
            "- `operator_onboarding_manifest.json`",
            "- `operator_noc_profile.env.json`",
            "- `pilot_authorization.json`",
            "- `receipts/noc_receipts.json`",
            sample_list,
            "",
            "## Rehearsal Validation",
            "",
            "```powershell",
            f".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_pilot_authorization_check.py --authorization-path {bundle_dir}\\pilot_authorization.json --allow-external-submission",
            f".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_data_contract_check.py --sample-dir {bundle_dir}\\samples --mapping-profile mock_vendor_envelope --require-redaction",
            f".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_receipt_contract_check.py --sample-path {bundle_dir}\\receipts\\noc_receipts.json --require-redaction --require-closeout-ready",
            f".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_operator_onboarding_bundle_check.py --bundle-dir {bundle_dir} --skip-endpoint-reachability --skip-sample-smoke-artifacts",
            "```",
            "",
            "The last command is expected to remain non-production because this bundle uses rehearsal/example profile material.",
            "",
        ]
    )


def _markdown(report: dict[str, Any]) -> str:
    checks = report.get("rehearsal_checks", {})
    lines = [
        "# NOC Pilot Rehearsal Bundle",
        "",
        f"- status: `{report.get('status')}`",
        f"- rehearsal_only: `{report.get('rehearsal_only')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- output_dir: `{report.get('output_dir')}`",
        f"- sample_count: `{report.get('sample_count')}`",
        f"- files_written: `{len(report.get('files_written', []))}`",
        f"- files_skipped: `{len(report.get('files_skipped', []))}`",
        "",
        "## Rehearsal Checks",
        "",
    ]
    for name, check in checks.items():
        if isinstance(check, dict):
            lines.append(f"- `{name}`: status=`{check.get('status')}`, ready=`{check.get('ready')}`")
    lines.extend(["", "## Blocking Notes", ""])
    for item in report.get("blocking_notes", []):
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def _check_ready(report: dict[str, Any]) -> bool:
    if "ready" in report:
        return report.get("ready") is True
    if report.get("status") != "ok":
        return False
    if "production_sample_ready" in report:
        return report.get("production_sample_ready") is True
    if "contract_ready" in report:
        return report.get("contract_ready") is True
    return False


def create_rehearsal_bundle(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    force: bool = False,
    scenario_id: str = "CASE-5G-SPEED-DROP-001",
    authorization_window_days: int = 365,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    samples_dir = output_dir / "samples"
    receipts_dir = output_dir / "receipts"
    written: list[str] = []
    skipped: list[str] = []

    samples_dir.mkdir(parents=True, exist_ok=True)
    receipts_dir.mkdir(parents=True, exist_ok=True)
    _copy_file(DEFAULT_MANIFEST, output_dir / "operator_onboarding_manifest.json", force, written, skipped)
    _copy_file(DEFAULT_PROFILE, output_dir / "operator_noc_profile.env.json", force, written, skipped)
    _copy_file(DEFAULT_RECEIPTS, receipts_dir / "noc_receipts.json", force, written, skipped)
    _write_text(
        output_dir / "pilot_authorization.json",
        _pilot_authorization(scenario_id, authorization_window_days),
        force,
        written,
        skipped,
    )
    _write_text(output_dir / "README.md", _readme(output_dir), force, written, skipped)

    sample_paths = write_sample_payloads(samples_dir)
    written.extend(str(path) for path in sample_paths)

    authorization = run_pilot_authorization_check(
        authorization_path=output_dir / "pilot_authorization.json",
        allow_external_submission=True,
        output_json=None,
        output_md=None,
    )
    operator_contract = run_operator_data_contract_check(
        sample_dir=samples_dir,
        output_json=None,
        output_md=None,
        require_redaction=True,
        mapping_profile="mock_vendor_envelope",
    )
    receipt_contract = run_receipt_contract_check(
        sample_path=receipts_dir / "noc_receipts.json",
        require_redaction=True,
        require_closeout_ready=True,
        output_json=None,
        output_md=None,
    )
    bundle = run_bundle_check(
        bundle_dir=output_dir,
        check_env=False,
        require_endpoint_reachability=False,
        include_sample_smoke_artifacts=False,
        output_json=None,
        output_md=None,
    )

    rehearsal_checks = {
        "pilot_authorization": {
            "status": authorization.get("status"),
            "ready": authorization.get("ready"),
            "reason": authorization.get("reason"),
        },
        "operator_data_contract": {
            "status": operator_contract.get("status"),
            "ready": operator_contract.get("status") == "ok",
            "summary": operator_contract.get("summary", {}),
        },
        "noc_receipt_contract": {
            "status": receipt_contract.get("status"),
            "ready": receipt_contract.get("status") == "ok"
            and receipt_contract.get("closeout_ready") is True,
            "summary": receipt_contract.get("summary", {}),
        },
        "bundle_structure": {
            "status": bundle.get("status"),
            "ready": (
                bundle.get("manifest", {}).get("ready") is True
                and bundle.get("sample_redaction", {}).get("ready") is True
                and bundle.get("samples", {}).get("production_sample_ready") is True
                and bundle.get("receipts", {}).get("ready") is True
            ),
            "production_applicable": bundle.get("production_applicable"),
            "blocking_items": bundle.get("blocking_items", []),
        },
    }
    blocking_notes = [
        "This bundle is generated from sanitized demo fixtures and example profile material.",
        "Production readiness still requires real operator endpoints, operator-owned sample payloads, and external receipts.",
        "The rehearsal pilot authorization proves governance wiring only; it is not real operator authorization.",
    ]
    status = "ok" if all(_check_ready(check) for check in rehearsal_checks.values()) else "failed"
    report = {
        "status": status,
        "rehearsal_only": True,
        "production_applicable": False,
        "output_dir": str(output_dir),
        "scenario_id": scenario_id,
        "sample_count": len(sample_paths),
        "required_sample_files": list(DATASET_FILES),
        "files_written": list(dict.fromkeys(written)),
        "files_skipped": skipped,
        "rehearsal_checks": rehearsal_checks,
        "bundle_check": {
            "status": bundle.get("status"),
            "production_applicable": bundle.get("production_applicable"),
            "blocking_items": bundle.get("blocking_items", []),
        },
        "blocking_notes": blocking_notes,
        "validation_commands": [
            {
                "name": "pilot_authorization_check",
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_pilot_authorization_check.py "
                    f"--authorization-path {output_dir}\\pilot_authorization.json --allow-external-submission"
                ),
            },
            {
                "name": "operator_data_contract_check",
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_operator_data_contract_check.py "
                    f"--sample-dir {output_dir}\\samples --mapping-profile mock_vendor_envelope --require-redaction"
                ),
            },
            {
                "name": "noc_receipt_contract_check",
                "command": (
                    ".venv\\Scripts\\python.exe -X utf8 "
                    "network_demo\\evaluation\\run_noc_receipt_contract_check.py "
                    f"--sample-path {output_dir}\\receipts\\noc_receipts.json "
                    "--require-redaction --require-closeout-ready"
                ),
            },
        ],
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        output_md.parent.mkdir(parents=True, exist_ok=True)
        output_md.write_text(localize_markdown(_markdown(report)), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a sanitized NOC pilot rehearsal bundle.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--scenario-id", default="CASE-5G-SPEED-DROP-001")
    parser.add_argument("--authorization-window-days", type=int, default=365)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = create_rehearsal_bundle(
        output_dir=args.output_dir,
        force=args.force,
        scenario_id=args.scenario_id,
        authorization_window_days=args.authorization_window_days,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
