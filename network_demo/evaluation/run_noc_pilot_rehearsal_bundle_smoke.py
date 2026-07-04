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
from network_demo.evaluation.create_noc_pilot_rehearsal_bundle import create_rehearsal_bundle
from network_demo.evaluation.run_noc_pilot_evidence_pack import run_evidence_pack
from network_demo.evaluation.run_noc_receipt_contract_check import (
    run_contract_check as run_receipt_contract_check,
)
from network_demo.evaluation.run_operator_data_contract_check import (
    run_contract_check as run_operator_data_contract_check,
)
from network_demo.evaluation.run_operator_onboarding_bundle_check import run_bundle_check
from network_demo.evaluation.run_pilot_authorization_check import run_check as run_pilot_authorization_check


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_rehearsal_bundle_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_rehearsal_bundle_smoke.md"
SANITIZED_BUNDLE_DIR = "<temporary_noc_pilot_rehearsal_bundle>"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Pilot Rehearsal Bundle Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        f"- bundle_status: `{report.get('bundle_status')}`",
        f"- bundle_production_applicable: `{report.get('bundle_production_applicable')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def _required_files(bundle_dir: Path) -> list[Path]:
    files = [
        bundle_dir / "operator_onboarding_manifest.json",
        bundle_dir / "operator_noc_profile.env.json",
        bundle_dir / "pilot_authorization.json",
        bundle_dir / "README.md",
        bundle_dir / "receipts" / "noc_receipts.json",
    ]
    files.extend(bundle_dir / "samples" / filename for filename in DATASET_FILES)
    return files


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_noc_rehearsal_bundle_") as temp_dir:
        bundle_dir = Path(temp_dir) / "bundle"
        generator = create_rehearsal_bundle(
            output_dir=bundle_dir,
            force=True,
            output_json=None,
            output_md=None,
        )
        required_files = _required_files(bundle_dir)
        authorization = run_pilot_authorization_check(
            authorization_path=bundle_dir / "pilot_authorization.json",
            allow_external_submission=True,
            output_json=None,
            output_md=None,
        )
        data_contract = run_operator_data_contract_check(
            sample_dir=bundle_dir / "samples",
            output_json=None,
            output_md=None,
            require_redaction=True,
            mapping_profile="mock_vendor_envelope",
        )
        receipt_contract = run_receipt_contract_check(
            sample_path=bundle_dir / "receipts" / "noc_receipts.json",
            require_redaction=True,
            require_closeout_ready=True,
            output_json=None,
            output_md=None,
        )
        bundle = run_bundle_check(
            bundle_dir=bundle_dir,
            check_env=False,
            require_endpoint_reachability=False,
            include_sample_smoke_artifacts=False,
            output_json=None,
            output_md=None,
        )
        evidence = run_evidence_pack(
            bundle_dir=bundle_dir,
            run_demo=False,
            output_json=None,
            output_md=None,
        )
        required_files_present = all(path.is_file() for path in required_files)

    checks = {
        "generator_status_ok": generator.get("status") == "ok",
        "generator_marks_rehearsal_only": generator.get("rehearsal_only") is True,
        "generator_keeps_production_false": generator.get("production_applicable") is False,
        "all_required_files_present": required_files_present,
        "writes_all_dataset_samples": len(DATASET_FILES) == len(generator.get("required_sample_files", [])),
        "pilot_authorization_ready": authorization.get("status") == "ok"
        and authorization.get("ready") is True,
        "operator_data_contract_ready": data_contract.get("status") == "ok"
        and data_contract.get("summary", {}).get("failed") == 0,
        "noc_receipt_contract_ready": receipt_contract.get("status") == "ok"
        and receipt_contract.get("closeout_ready") is True,
        "bundle_manifest_ready": bundle.get("manifest", {}).get("ready") is True,
        "bundle_samples_ready": bundle.get("samples", {}).get("production_sample_ready") is True,
        "bundle_receipts_ready": bundle.get("receipts", {}).get("ready") is True,
        "bundle_not_production_applicable": bundle.get("production_applicable") is False,
        "bundle_tracks_profile_blocker": "profile_not_production_ready" in bundle.get("blocking_items", []),
        "evidence_pack_uses_bundle": evidence.get("inputs", {}).get("bundle_dir") is not None,
        "evidence_pack_keeps_production_false": evidence.get("production_applicable") is False,
        "evidence_pack_contracts_ready": evidence.get("contract_check", {}).get("ready") is True
        and evidence.get("receipt_contract_check", {}).get("ready") is True,
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "bundle_dir": SANITIZED_BUNDLE_DIR,
        "bundle_status": bundle.get("status"),
        "bundle_production_applicable": bundle.get("production_applicable"),
        "bundle_blocking_items": bundle.get("blocking_items", []),
        "evidence_status": evidence.get("status"),
        "evidence_blocking_items": evidence.get("blocking_items", []),
        "checks": checks,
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
