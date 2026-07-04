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

from network_demo.evaluation.run_noc_receipt_contract_check import CONTRACT_SPEC


DEFAULT_SAMPLE_PATH = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"
DEFAULT_CASE_DIR = REPO_ROOT / "network_demo" / "data" / "noc_receipt_cases"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract.md"


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _receipt_payloads(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict) and isinstance(payload.get("receipts"), list):
        return [item for item in payload["receipts"] if isinstance(item, dict)]
    if isinstance(payload, dict) and payload.get("incident_id"):
        return [payload]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def _sample_summary(sample_path: Path) -> dict[str, Any]:
    if not sample_path.exists():
        return {"path": str(sample_path), "exists": False}
    payload = _load_json(sample_path)
    incidents = _receipt_payloads(payload)
    return {
        "path": str(sample_path),
        "exists": True,
        "incident_count": len(incidents),
        "work_order_receipts": sum(len(item.get("work_order_receipts", [])) for item in incidents),
        "approval_receipts": sum(len(item.get("approval_receipts", [])) for item in incidents),
        "verification_receipts": sum(len(item.get("verification_receipts", [])) for item in incidents),
    }


def _case_summaries(case_dir: Path) -> list[dict[str, Any]]:
    if not case_dir.is_dir():
        return []
    summaries = []
    for path in sorted(case_dir.glob("*.json")):
        summary = _sample_summary(path)
        summary["case_name"] = path.stem
        summaries.append(summary)
    return summaries


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Receipt Contract",
        "",
        f"- status: `{report.get('status')}`",
        f"- schema_version: `{report.get('schema_version')}`",
        f"- default_sample: `{report.get('default_sample', {}).get('path')}`",
        "",
        "## Required Payload Shape",
        "",
    ]
    for shape in report.get("contract_spec", {}).get("payload_shapes", []):
        lines.append(f"- {shape}")
    lines.extend(["", "## Collections", ""])
    for name, spec in report.get("contract_spec", {}).get("collections", {}).items():
        lines.append(f"### {name}")
        lines.append(f"- required: `{spec.get('required')}`")
        lines.append(f"- min_records: `{spec.get('min_records')}`")
        lines.append(f"- required_fields: `{spec.get('required_fields')}`")
        if spec.get("any_of"):
            lines.append(f"- any_of: `{spec.get('any_of')}`")
        lines.append(f"- allowed_states: `{spec.get('allowed_states')}`")
        lines.append("")
    lines.extend(["## Validation Commands", ""])
    for command in report.get("validation_commands", []):
        lines.extend(["```powershell", command, "```", ""])
    lines.extend(["## Acceptance Criteria", ""])
    for item in report.get("acceptance_criteria", []):
        lines.append(f"- {item}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def create_contract(
    sample_path: Path = DEFAULT_SAMPLE_PATH,
    case_dir: Path = DEFAULT_CASE_DIR,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    report = {
        "status": "ok",
        "schema_version": CONTRACT_SPEC["schema_version"],
        "contract_spec": CONTRACT_SPEC,
        "default_sample": _sample_summary(sample_path),
        "edge_case_samples": _case_summaries(case_dir),
        "validation_commands": [
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_receipt_contract_check.py --sample-path D:\\secure\\samples\\noc_receipts.json --require-redaction",
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_receipt_contract_check.py --sample-path D:\\secure\\samples\\noc_receipts.json --require-redaction --require-closeout-ready",
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\evaluation\\run_noc_receipt_contract_check_smoke.py",
        ],
        "acceptance_criteria": [
            "External receipt samples pass structural contract validation.",
            "Samples pass redaction scanning with zero findings.",
            "Closeout-ready evidence passes only when execution, approval, owner acknowledgement, and verification receipts are all complete.",
            "Rejected approval, missing execution, partial execution, failed verification, and timeout samples remain not closeout-ready.",
            "ready_for_ticket_closure is claimed only after the real_api demo or receipt replay applies external receipts.",
        ],
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the external NOC receipt contract.")
    parser.add_argument("--sample-path", type=Path, default=DEFAULT_SAMPLE_PATH)
    parser.add_argument("--case-dir", type=Path, default=DEFAULT_CASE_DIR)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()
    report = create_contract(
        sample_path=args.sample_path,
        case_dir=args.case_dir,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
