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

from network_demo.evaluation.run_noc_pilot_evidence_pack import (
    DEFAULT_SCENARIO_ID,
    _load_pilot_authorization,
    _pilot_authorization,
    _pilot_authorization_scope_diagnostics,
)


DEFAULT_AUTHORIZATION_PATH = (
    REPO_ROOT
    / "network_demo"
    / "docs"
    / "operator_onboarding_bundle_template"
    / "pilot_authorization.json"
)
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "pilot_authorization_check.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "pilot_authorization_check.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Pilot Authorization Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- ready: `{report.get('ready')}`",
        f"- reason: {report.get('reason')}",
        f"- scenario_id: `{report.get('scenario_id')}`",
        f"- authorization_path: `{report.get('authorization_path')}`",
        "",
        "## Scope",
        "",
        f"- allowed_scenarios: `{report.get('scope', {}).get('allowed_scenarios')}`",
        f"- allowed_external_targets: `{report.get('scope', {}).get('allowed_external_targets')}`",
        f"- allowed_action_modes: `{report.get('scope', {}).get('allowed_action_modes')}`",
        f"- allowed_data_mode: `{report.get('scope', {}).get('allowed_data_mode')}`",
        f"- allowed_handoff_mode: `{report.get('scope', {}).get('allowed_handoff_mode')}`",
        f"- allowed_receipt_mode: `{report.get('scope', {}).get('allowed_receipt_mode')}`",
        "",
        "## Scope Diagnostics",
        "",
        f"- scope_ready: `{report.get('scope_diagnostics', {}).get('scope_ready')}`",
        f"- external_submission_go_no_go: `{report.get('scope_diagnostics', {}).get('external_submission_go_no_go')}`",
        f"- missing_external_targets: `{report.get('scope_diagnostics', {}).get('missing_external_targets')}`",
        f"- missing_action_modes: `{report.get('scope_diagnostics', {}).get('missing_action_modes')}`",
        f"- open_items: `{report.get('scope_diagnostics', {}).get('open_items')}`",
        "",
        "## Errors",
        "",
    ]
    errors = report.get("errors", [])
    lines.extend(f"- {error}" for error in errors)
    if not errors:
        lines.append("- none")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_check(
    authorization_path: Path = DEFAULT_AUTHORIZATION_PATH,
    allow_external_submission: bool = True,
    scenario_id: str | None = DEFAULT_SCENARIO_ID,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    authorization_file = _load_pilot_authorization(authorization_path)
    values = authorization_file.get("values", {})
    authorization = _pilot_authorization(
        allow_external_submission=allow_external_submission,
        approval_id=values.get("approval_id"),
        window_start=values.get("window_start"),
        window_end=values.get("window_end"),
        approver=values.get("approver"),
        source="file" if authorization_file.get("status") == "ok" else "missing",
        authorization_file=authorization_file,
        scenario_id=scenario_id,
    )
    scope_diagnostics = _pilot_authorization_scope_diagnostics(
        authorization_file,
        authorization,
        scenario_id,
    )
    ready = authorization.get("ready") is True
    status = "ok" if ready else "failed"
    report = {
        "status": status,
        "ready": ready,
        "reason": authorization.get("reason"),
        "scenario_id": scenario_id,
        "authorization_path": str(authorization_path),
        "authorization_file": authorization_file,
        "scope": authorization_file.get("scope", {}),
        "safety_controls": authorization_file.get("safety_controls", {}),
        "pilot_authorization": authorization,
        "scope_diagnostics": scope_diagnostics,
        "errors": list(authorization.get("errors", []))
        + list(authorization_file.get("errors", [])),
        "missing_fields": authorization.get("missing_fields", []),
        "blocking_items": [] if ready else [authorization.get("reason")],
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a controlled-pilot authorization file.")
    parser.add_argument("--authorization-path", type=Path, default=DEFAULT_AUTHORIZATION_PATH)
    parser.add_argument("--allow-external-submission", action="store_true")
    parser.add_argument("--scenario-id", default=DEFAULT_SCENARIO_ID)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_check(
        authorization_path=args.authorization_path,
        allow_external_submission=args.allow_external_submission,
        scenario_id=args.scenario_id,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
