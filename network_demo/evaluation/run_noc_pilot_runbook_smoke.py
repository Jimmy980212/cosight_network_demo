from __future__ import annotations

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

from network_demo.evaluation.create_noc_pilot_runbook import build_runbook


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_runbook_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_runbook_smoke.md"


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Pilot Runbook Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- failed_checks: `{report.get('failed_checks')}`",
        "",
        "## Checks",
        "",
    ]
    for key, value in report.get("checks", {}).items():
        lines.append(f"- {key}: `{value}`")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def _phase_names(report: dict[str, Any]) -> set[str]:
    return {
        str(item.get("name"))
        for item in report.get("phases", [])
        if isinstance(item, dict)
    }


def _phase_commands(report: dict[str, Any]) -> list[str]:
    commands: list[str] = []
    for phase in report.get("phases", []):
        if not isinstance(phase, dict):
            continue
        for item in phase.get("commands", []):
            if isinstance(item, dict):
                commands.append(str(item.get("command") or ""))
    return commands


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    runbook = build_runbook(output_json=None, output_md=None)
    phase_names = _phase_names(runbook)
    commands = _phase_commands(runbook)
    hard_stop_names = {
        str(item.get("condition"))
        for item in runbook.get("hard_stop_conditions", [])
        if isinstance(item, dict)
    }
    checks = {
        "runbook_generated": runbook.get("status") == "ready_for_operator_handoff",
        "keeps_production_false_without_operator_evidence": (
            runbook.get("production_applicable") is False
            and runbook.get("controlled_pilot_status") == "waiting_for_operator_evidence"
        ),
        "covers_required_pilot_phases": {
            "intake",
            "preflight_go_no_go",
            "approved_execution_window",
            "receipt_closeout",
            "rollback_and_emergency_stop",
            "evidence_archive",
        }.issubset(phase_names),
        "hard_stops_include_core_safety_conditions": {
            "production_applicable_false",
            "operator_evidence_intake_not_ready",
            "pilot_authorization_not_ready",
            "receipt_closeout_not_ready",
            "source_fallback_used",
            "emergency_stop_triggered",
        }.issubset(hard_stop_names),
        "preflight_includes_strict_evidence_audit": any(
            "run_operator_evidence_intake_audit.py" in command
            and "--fail-on-gaps" in command
            for command in commands
        ),
        "preflight_includes_controlled_acceptance": any(
            "run_controlled_pilot_acceptance.py" in command
            for command in commands
        ),
        "runbook_exposes_operator_gap_summary": (
            int(runbook.get("operator_evidence_gaps", {}).get("category_gap_count") or 0) >= 1
            and int(runbook.get("operator_evidence_gaps", {}).get("dataset_gap_count") or 0) >= 1
        ),
        "blocks_external_submission_until_preflight": any(
            phase.get("name") == "approved_execution_window"
            and any("Preflight gates pass." in item for item in phase.get("entry_criteria", []))
            for phase in runbook.get("phases", [])
            if isinstance(phase, dict)
        ),
    }
    report = {
        "status": "ok" if all(checks.values()) else "failed",
        "failed_checks": [key for key, value in checks.items() if not value],
        "checks": checks,
        "runbook_status": runbook.get("status"),
        "controlled_pilot_status": runbook.get("controlled_pilot_status"),
        "phase_count": len(runbook.get("phases", [])),
        "hard_stop_count": len(runbook.get("hard_stop_conditions", [])),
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
