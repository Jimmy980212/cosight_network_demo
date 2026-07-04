from __future__ import annotations

import asyncio
import json
import os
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

from network_demo.diagnosis import DiagnosisWorkflow, IncidentContext
from network_demo.diagnosis.scenario_loader import get_scenario, scenario_to_context_kwargs


OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operational_guardrails_smoke.json"
OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operational_guardrails_smoke.md"


def _write_outputs(result: dict[str, Any]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# Operational Guardrails Smoke",
        "",
        f"- status: `{result.get('status')}`",
        f"- scenario_id: `{result.get('scenario_id')}`",
        f"- guardrail_status: `{result.get('guardrail_status')}`",
        f"- failed_checks: `{', '.join(result.get('failed_checks', []))}`",
        f"- human_takeover_required: `{result.get('human_takeover_required')}`",
        f"- triggered_hard_stops: `{result.get('triggered_hard_stops')}`",
        f"- external_submission_allowed: `{result.get('external_submission_allowed')}`",
        f"- auto_execution_allowed: `{result.get('auto_execution_allowed')}`",
        f"- ticket_closure_allowed: `{result.get('ticket_closure_allowed')}`",
    ]
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


async def run_smoke() -> dict[str, Any]:
    scenario = get_scenario("CASE-5G-SPEED-DROP-001")
    previous_receipt_mode = os.environ.get("NETWORK_DEMO_RECEIPT_MODE")
    os.environ["NETWORK_DEMO_RECEIPT_MODE"] = "replay_json"
    try:
        report = await DiagnosisWorkflow(IncidentContext(**scenario_to_context_kwargs(scenario))).run()
    finally:
        if previous_receipt_mode is None:
            os.environ.pop("NETWORK_DEMO_RECEIPT_MODE", None)
        else:
            os.environ["NETWORK_DEMO_RECEIPT_MODE"] = previous_receipt_mode

    guardrails = report.get("operational_guardrails", {})
    go_no_go = guardrails.get("go_no_go", {})
    triggered = set(guardrails.get("triggered_hard_stops", []))
    required_evidence = {
        item.get("name"): item.get("ready")
        for item in guardrails.get("required_external_evidence", [])
        if isinstance(item, dict)
    }
    acceptance = report.get("acceptance_metrics", {})
    checks = {
        "guardrails_present": bool(guardrails.get("schema_version") == "noc_operational_guardrails.v1"),
        "diagnosis_ready": go_no_go.get("diagnosis_ready") is True,
        "operator_evidence_blocked_for_synthetic": go_no_go.get("operator_evidence_ready") is False,
        "external_submission_blocked_by_default": go_no_go.get("external_submission_allowed") is False,
        "auto_execution_blocked_by_guardrails": go_no_go.get("auto_execution_allowed") is False,
        "ticket_closure_allowed_after_receipt_replay": go_no_go.get("ticket_closure_allowed") is True,
        "human_takeover_required": guardrails.get("human_takeover_required") is True,
        "hard_stop_count_sufficient": int(guardrails.get("hard_stop_count", 0) or 0) >= 6,
        "operator_evidence_hard_stop_triggered": "operator_evidence_missing" in triggered,
        "manual_or_approval_hard_stop_triggered": "manual_or_approval_action_pending" in triggered,
        "external_receipt_evidence_required": required_evidence.get("external_noc_receipts") is False,
        "expert_feedback_required": required_evidence.get("noc_expert_feedback") is False,
        "acceptance_metrics_expose_guardrails": acceptance.get("has_operational_guardrails") is True,
    }
    failed_checks = [name for name, ok in checks.items() if not ok]
    result = {
        "status": "ok" if not failed_checks else "failed",
        "scenario_id": scenario["scenario_id"],
        "guardrail_status": guardrails.get("status"),
        "checks": checks,
        "failed_checks": failed_checks,
        "human_takeover_required": guardrails.get("human_takeover_required"),
        "triggered_hard_stops": guardrails.get("triggered_hard_stops", []),
        "hard_stop_count": guardrails.get("hard_stop_count"),
        "triggered_hard_stop_count": guardrails.get("triggered_hard_stop_count"),
        "external_submission_allowed": go_no_go.get("external_submission_allowed"),
        "auto_execution_allowed": go_no_go.get("auto_execution_allowed"),
        "ticket_closure_allowed": go_no_go.get("ticket_closure_allowed"),
        "json_report": str(OUTPUT_JSON),
        "markdown_report": str(OUTPUT_MD),
    }
    _write_outputs(result)
    return result


def main() -> int:
    result = asyncio.run(run_smoke())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
