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


DEFAULT_HANDOFF_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_handoff_checklist.json"
DEFAULT_ACCEPTANCE_JSON = REPO_ROOT / "network_demo" / "docs" / "controlled_pilot_acceptance.json"
DEFAULT_GATE_JSON = REPO_ROOT / "network_demo" / "docs" / "production_readiness_gate.json"
DEFAULT_TEMPLATE_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_onboarding_bundle_template.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_runbook.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_pilot_runbook.md"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"status": "missing", "path": str(path)}
    return json.loads(path.read_text(encoding="utf-8"))


def _command_map(*sources: dict[str, Any]) -> dict[str, dict[str, str]]:
    commands: dict[str, dict[str, str]] = {}
    for source in sources:
        for item in source.get("validation_commands", []) + source.get("preflight_commands", []):
            if not isinstance(item, dict) or not item.get("name"):
                continue
            commands[str(item["name"])] = {
                "name": str(item.get("name")),
                "purpose": str(item.get("purpose") or ""),
                "command": str(item.get("command") or ""),
            }
    return commands


def _pick_commands(commands: dict[str, dict[str, str]], names: list[str]) -> list[dict[str, str]]:
    return [commands[name] for name in names if name in commands]


def _blocking_item_name(item: Any) -> str:
    if isinstance(item, dict):
        return str(item.get("name") or item.get("condition") or item.get("id") or item)
    return str(item)


def _blocking_items(*groups: Any) -> list[str]:
    items: list[str] = []
    for group in groups:
        if not isinstance(group, list):
            continue
        for item in group:
            name = _blocking_item_name(item).strip()
            if name:
                items.append(name)
    return list(dict.fromkeys(items))


def _hard_stop_conditions(
    gate: dict[str, Any],
    acceptance: dict[str, Any],
) -> list[dict[str, str]]:
    return [
        {
            "condition": "production_applicable_false",
            "source": "production_readiness_gate",
            "current_value": str(gate.get("production_applicable")),
            "action": "Stop pilot execution until strict production readiness passes with real operator evidence.",
        },
        {
            "condition": "operator_evidence_intake_not_ready",
            "source": "controlled_pilot_acceptance.operator_evidence_audit",
            "current_value": str(acceptance.get("operator_evidence_audit", {}).get("ready")),
            "action": "Return the evidence gap report to the listed NOC/operator owners.",
        },
        {
            "condition": "pilot_authorization_not_ready",
            "source": "controlled_pilot_acceptance.pilot_authorization_check",
            "current_value": str(acceptance.get("pilot_authorization_check", {}).get("ready")),
            "action": "Do not submit external tickets or run production-like demo outside an approved pilot window.",
        },
        {
            "condition": "receipt_closeout_not_ready",
            "source": "controlled_pilot_acceptance.evidence_pack.receipt_contract_check",
            "current_value": str(
                acceptance.get("evidence_pack", {})
                .get("receipt_contract_check", {})
                .get("closeout_ready")
            ),
            "action": "Keep work orders open until external approval, execution, and verification receipts pass.",
        },
        {
            "condition": "controlled_demo_not_ready",
            "source": "controlled_pilot_acceptance",
            "current_value": str(acceptance.get("controlled_pilot_ready")),
            "action": "Run only preflight checks; do not enable --run-demo --allow-external-submission.",
        },
        {
            "condition": "source_fallback_used",
            "source": "production_like_demo",
            "current_value": "must_be_false",
            "action": "Stop if any production-like run falls back to synthetic or local demo data.",
        },
        {
            "condition": "emergency_stop_triggered",
            "source": "NOC bridge",
            "current_value": "operator_signal_required",
            "action": "Abort submission, preserve evidence, notify rollback owner, and keep tickets open.",
        },
    ]


def _phase(
    name: str,
    objective: str,
    owners: list[str],
    entry_criteria: list[str],
    actions: list[str],
    exit_criteria: list[str],
    commands: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "name": name,
        "objective": objective,
        "owners": owners,
        "entry_criteria": entry_criteria,
        "actions": actions,
        "exit_criteria": exit_criteria,
        "commands": commands or [],
    }


def build_runbook(
    handoff_json: Path = DEFAULT_HANDOFF_JSON,
    acceptance_json: Path = DEFAULT_ACCEPTANCE_JSON,
    gate_json: Path = DEFAULT_GATE_JSON,
    template_json: Path = DEFAULT_TEMPLATE_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    handoff = _load_json(handoff_json)
    acceptance = _load_json(acceptance_json)
    gate = _load_json(gate_json)
    template = _load_json(template_json)
    commands = _command_map(handoff, template)

    phases = [
        _phase(
            "intake",
            "Collect the private operator profile, sanitized samples, receipts, manifest, and pilot authorization.",
            ["operator pilot owner", "security reviewer", "Co-Sight integration owner"],
            ["Handoff checklist is generated.", "Operator bundle path is agreed."],
            [
                "Create or refresh the operator onboarding bundle.",
                "Populate all required sample and receipt files.",
                "Assign owners for profile, endpoint reachability, sample payloads, receipt samples, and authorization.",
            ],
            ["All required files exist in the private bundle.", "No raw secrets or customer identifiers are present."],
            _pick_commands(commands, ["create_bundle_template", "bundle_check"]),
        ),
        _phase(
            "preflight_go_no_go",
            "Run strict gates without external submission and produce a go/no-go decision.",
            ["NOC change manager", "Co-Sight pilot owner"],
            ["Private evidence bundle is populated.", "Pilot authorization candidate is present."],
            [
                "Run strict operator evidence intake audit with --fail-on-gaps.",
                "Run production readiness with real profile, samples, receipts, and endpoint checks.",
                "Run controlled pilot acceptance without --run-demo first.",
            ],
            [
                "production_readiness_gate.production_applicability_blockers_cleared=true",
                "operator_evidence_intake_audit.ready=true",
                "controlled_pilot_acceptance.status is pilot_preflight_ready or controlled_pilot_ready",
            ],
            _pick_commands(
                commands,
                [
                    "operator_evidence_intake_audit_strict",
                    "production_readiness_gate",
                    "controlled_pilot_acceptance",
                ],
            ),
        ),
        _phase(
            "approved_execution_window",
            "Run the production-like diagnosis and handoff only inside the approved pilot window.",
            ["NOC bridge", "rollback owner", "Co-Sight operator"],
            [
                "Preflight gates pass.",
                "Pilot authorization is active and names rollback owner plus emergency contact.",
            ],
            [
                "Run controlled pilot acceptance with --run-demo --allow-external-submission.",
                "Monitor handoff submissions, receipt polling, and source_fallback_used.",
                "Stop immediately if emergency_stop_triggered or source_fallback_used is observed.",
            ],
            ["External NOC receipt confirms approval, execution, and verification.", "No emergency stop condition is active."],
            _pick_commands(commands, ["controlled_pilot_acceptance", "production_like_demo"]),
        ),
        _phase(
            "receipt_closeout",
            "Close work orders only from external receipt and verification evidence.",
            ["NOC ticket owner", "verification owner"],
            ["External receipts are available.", "Handoff submission IDs are mapped to NOC work orders."],
            [
                "Validate receipt contract and redaction.",
                "Confirm ready_for_ticket_closure only after approval, execution, and verification evidence.",
                "Archive receipt evidence with the diagnosis trace and report.",
            ],
            ["noc_receipt_contract_check.closeout_ready=true", "ready_for_ticket_closure=true"],
            _pick_commands(commands, ["noc_receipt_contract_check", "production_readiness_receipt_edge_case_smoke"]),
        ),
        _phase(
            "rollback_and_emergency_stop",
            "Keep all network-impacting actions under human approval and rollback governance.",
            ["rollback owner", "NOC bridge", "change manager"],
            ["Any hard stop condition is triggered, or verification fails."],
            [
                "Abort external submission if it has not started.",
                "If work orders were created, keep them open and attach rollback instructions.",
                "Preserve KPI, alarm, topology, config, ticket, receipt, and operator decision evidence.",
            ],
            ["Rollback owner confirms state.", "NOC bridge decides whether to resume or end the pilot."],
        ),
        _phase(
            "evidence_archive",
            "Package pilot evidence for audit, business-value review, and next iteration.",
            ["Co-Sight pilot owner", "operator pilot owner"],
            ["Pilot execution or blocked preflight has completed."],
            [
                "Archive production readiness gate, controlled acceptance, handoff outbox, receipts, and scorecard.",
                "Record MTTR, handoff success, closeout readiness, fallback count, and unresolved blockers.",
                "Update next pilot scope from evidence gaps and incident review.",
            ],
            ["Evidence pack is complete.", "Next pilot decision is documented."],
            _pick_commands(commands, ["noc_pilot_evidence_pack"]),
        ),
    ]

    report = {
        "status": "ready_for_operator_handoff"
        if handoff.get("status") == "ready_for_operator_handoff"
        else "needs_handoff_checklist",
        "production_applicable": gate.get("production_applicable") is True
        and acceptance.get("production_applicable") is True,
        "controlled_pilot_status": acceptance.get("status"),
        "next_best_action": acceptance.get("next_best_action") or handoff.get("next_best_action"),
        "source_artifacts": {
            "handoff_checklist": str(handoff_json),
            "controlled_pilot_acceptance": str(acceptance_json),
            "production_readiness_gate": str(gate_json),
            "operator_onboarding_template": str(template_json),
        },
        "hard_stop_conditions": _hard_stop_conditions(gate, acceptance),
        "operator_evidence_gaps": acceptance.get("operator_evidence_audit", {}),
        "blocking_items": _blocking_items(
            handoff.get("open_items", []),
            acceptance.get("blocking_items", []),
        ),
        "phases": phases,
    }

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Controlled Pilot Runbook",
        "",
        f"- status: `{report.get('status')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- controlled_pilot_status: `{report.get('controlled_pilot_status')}`",
        f"- next_best_action: {report.get('next_best_action')}",
        "",
        "## Hard Stop Conditions",
        "",
        "| Condition | Source | Current Value | Action |",
        "| --- | --- | --- | --- |",
    ]
    for item in report.get("hard_stop_conditions", []):
        lines.append(
            f"| `{item.get('condition')}` | {item.get('source')} | "
            f"`{item.get('current_value')}` | {item.get('action')} |"
        )

    if report.get("blocking_items"):
        lines.extend(["", "## Current Blocking Items", ""])
        lines.extend(f"- `{item}`" for item in report.get("blocking_items", []))

    lines.extend(["", "## Runbook Phases", ""])
    for phase in report.get("phases", []):
        lines.extend(
            [
                f"### {phase.get('name')}",
                "",
                f"- objective: {phase.get('objective')}",
                f"- owners: `{phase.get('owners')}`",
                "- entry_criteria:",
            ]
        )
        lines.extend(f"  - {item}" for item in phase.get("entry_criteria", []))
        lines.append("- actions:")
        lines.extend(f"  - {item}" for item in phase.get("actions", []))
        lines.append("- exit_criteria:")
        lines.extend(f"  - {item}" for item in phase.get("exit_criteria", []))
        commands = phase.get("commands", [])
        if commands:
            lines.extend(["", "Commands:", ""])
            for item in commands:
                lines.extend(
                    [
                        f"#### {item.get('name')}",
                        "",
                        "```powershell",
                        str(item.get("command")),
                        "```",
                        "",
                    ]
                )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a NOC controlled pilot runbook.")
    parser.add_argument("--handoff-json", type=Path, default=DEFAULT_HANDOFF_JSON)
    parser.add_argument("--acceptance-json", type=Path, default=DEFAULT_ACCEPTANCE_JSON)
    parser.add_argument("--gate-json", type=Path, default=DEFAULT_GATE_JSON)
    parser.add_argument("--template-json", type=Path, default=DEFAULT_TEMPLATE_JSON)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = build_runbook(
        handoff_json=args.handoff_json,
        acceptance_json=args.acceptance_json,
        gate_json=args.gate_json,
        template_json=args.template_json,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ready_for_operator_handoff" else 1


if __name__ == "__main__":
    raise SystemExit(main())
