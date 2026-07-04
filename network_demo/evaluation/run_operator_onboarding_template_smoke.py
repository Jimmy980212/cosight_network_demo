from __future__ import annotations

import json
import sys
import tempfile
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
    REQUIRED_EXPERT_FEEDBACK_FILES,
    REQUIRED_PILOT_AUTHORIZATION_FILES,
    REQUIRED_RECEIPT_SAMPLE_FILES,
    create_template,
)
from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_template_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_template_smoke.md"
SANITIZED_BUNDLE_DIR = "<temporary_operator_onboarding_bundle_template>"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Onboarding Template Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- template_status: `{report.get('template_status')}`",
        f"- bundle_status: `{report.get('bundle_status')}`",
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
    with tempfile.TemporaryDirectory(prefix="network_demo_operator_template_") as temp_dir:
        output_dir = Path(temp_dir)
        template = create_template(output_dir=output_dir, output_json=None, output_md=None)
        bundle = run_bundle_check(
            bundle_dir=output_dir,
            check_env=False,
            require_endpoint_reachability=False,
            include_sample_smoke_artifacts=False,
            output_json=None,
            output_md=None,
        )

        expected_paths = [
            output_dir / "operator_onboarding_manifest.json",
            output_dir / "operator_noc_profile.env.json",
            output_dir / "pilot_authorization.json",
            output_dir / "README.md",
            output_dir / "samples" / "README.md",
            output_dir / "receipts" / "README.md",
            output_dir / "expert_feedback" / "README.md",
        ]
        bundle_readme = (output_dir / "README.md").read_text(encoding="utf-8")
        receipt_readme = (output_dir / "receipts" / "README.md").read_text(encoding="utf-8")
        expert_feedback_readme = (
            output_dir / "expert_feedback" / "README.md"
        ).read_text(encoding="utf-8")
        pilot_authorization = json.loads((output_dir / "pilot_authorization.json").read_text(encoding="utf-8"))
        checks = {
            "template_created": template.get("status") == "ok",
            "required_files_present": all(path.is_file() for path in expected_paths),
            "sample_readme_lists_all_datasets": all(
                filename in (output_dir / "samples" / "README.md").read_text(encoding="utf-8")
                for filename in DATASET_FILES
            ),
            "receipt_readme_lists_required_receipts": all(
                filename in receipt_readme
                for filename in REQUIRED_RECEIPT_SAMPLE_FILES
            ),
            "expert_feedback_readme_lists_required_feedback": all(
                filename in expert_feedback_readme
                for filename in REQUIRED_EXPERT_FEEDBACK_FILES
            ),
            "bundle_readme_lists_pilot_authorization": all(
                filename in bundle_readme
                for filename in REQUIRED_PILOT_AUTHORIZATION_FILES
            ),
            "bundle_readme_lists_expert_feedback": all(
                filename in bundle_readme
                for filename in REQUIRED_EXPERT_FEEDBACK_FILES
            ),
            "bundle_readme_mentions_strict_evidence_audit": (
                "run_operator_evidence_intake_audit.py" in bundle_readme
                and "--fail-on-gaps" in bundle_readme
                and "--expert-feedback-path" in bundle_readme
            ),
            "bundle_readme_mentions_controlled_acceptance": (
                "run_controlled_pilot_acceptance.py" in bundle_readme
                and "--run-demo --allow-external-submission" in bundle_readme
                and "--expert-feedback-path" in bundle_readme
            ),
            "expert_feedback_readme_mentions_feedback_audit": (
                "run_noc_expert_feedback_audit.py" in expert_feedback_readme
                and "--require-production-feedback" in expert_feedback_readme
            ),
            "template_report_includes_preflight_commands": {
                "bundle_check",
                "operator_evidence_intake_audit_strict",
                "controlled_pilot_acceptance",
            }.issubset(
                {item.get("name") for item in template.get("preflight_commands", [])}
            ),
            "pilot_authorization_template_created": (
                pilot_authorization.get("schema_version") == "noc_pilot_authorization.v1"
                and pilot_authorization.get("safety_controls", {}).get("operator_approved") is False
                and str(pilot_authorization.get("approval_id", "")).startswith("REPLACE_WITH_")
            ),
            "receipt_readme_mentions_closeout_gate": (
                "run_noc_receipt_contract_check.py" in receipt_readme
                and "run_production_readiness_receipt_edge_case_smoke.py" in receipt_readme
            ),
            "manifest_ready": bundle.get("manifest", {}).get("ready") is True,
            "sample_redaction_ready": bundle.get("sample_redaction", {}).get("ready") is True,
            "template_not_production_applicable": bundle.get("production_applicable") is False,
            "samples_still_required": "samples_not_production_ready" in bundle.get("blocking_items", []),
            "receipt_sample_still_required": "receipt_sample_missing" in bundle.get("blocking_items", []),
        }
        report = {
            "status": "ok" if all(checks.values()) else "failed",
            "template_status": template.get("status"),
            "bundle_status": bundle.get("status"),
            "bundle_dir": SANITIZED_BUNDLE_DIR,
            "required_sample_files": list(DATASET_FILES),
            "required_receipt_sample_files": list(REQUIRED_RECEIPT_SAMPLE_FILES),
            "required_expert_feedback_files": list(REQUIRED_EXPERT_FEEDBACK_FILES),
            "required_pilot_authorization_files": list(REQUIRED_PILOT_AUTHORIZATION_FILES),
            "failed_checks": [key for key, value in checks.items() if not value],
            "checks": checks,
            "blocking_items": bundle.get("blocking_items", []),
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
