from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
import warnings
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from network_demo.diagnosis import DiagnosisWorkflow, IncidentContext
from network_demo.diagnosis.noc_event_parser import parse_noc_event_input, validate_noc_event_for_pilot
from network_demo.diagnosis.reporting import write_html_dashboard, write_json_report, write_markdown_report
from network_demo.diagnosis.scenario_loader import (
    get_scenario,
    list_scenarios,
    load_scenario_catalog,
    scenario_to_context_kwargs,
)
from network_demo.runtime_paths import runtime_docs_dir, runtime_or_repo_docs_path


DEFAULT_SCENARIO_ID = "CASE-5G-SPEED-DROP-001"
SCORECARD_JSON = runtime_or_repo_docs_path("scorecard.json")
LAST_DEMO_EXIT_CODE = 1

warnings.simplefilter("ignore", ResourceWarning)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the competition-grade communication-network diagnosis demo.")
    parser.add_argument("--scenario-id", default=DEFAULT_SCENARIO_ID)
    parser.add_argument("--list-scenarios", action="store_true")
    parser.add_argument("--verbose", action="store_true", help="Keep Co-Sight INFO logs and MCP stderr for troubleshooting.")
    parser.add_argument("--data-mode", choices=("synthetic", "real_api"), help="Override NETWORK_DEMO_DATA_MODE for this run.")
    parser.add_argument("--handoff-mode", choices=("local_json", "real_api", "disabled"), help="Override NETWORK_DEMO_HANDOFF_MODE for this run.")
    parser.add_argument("--receipt-mode", choices=("disabled", "replay_json", "real_api"), help="Override NETWORK_DEMO_RECEIPT_MODE for this run.")
    parser.add_argument(
        "--closed-loop-replay",
        action="store_true",
        help="Shortcut for --receipt-mode replay_json, showing the post-action closeout path.",
    )
    parser.add_argument("--integration-profile", type=Path, help="Set NETWORK_DEMO_INTEGRATION_PROFILE_PATH for this run.")
    parser.add_argument("--receipt-path", type=Path, help="Set NETWORK_DEMO_RECEIPT_PATH for replay_json mode.")
    parser.add_argument("--incident-json", type=Path, help="Read a NOC incident JSON file and normalize it into the diagnosis context.")
    parser.add_argument("--incident-text", help="Normalize a NOC key-value/free-text incident description into the diagnosis context.")
    parser.add_argument(
        "--strict-incident-input",
        action="store_true",
        help="Reject NOC incident input that lacks pilot-ready fields or only matches the fallback scenario.",
    )
    parser.add_argument(
        "--manifest-json",
        type=Path,
        default=runtime_docs_dir() / "competition_demo_manifest.json",
        help="Write a compact demo manifest with artifacts, modes, closeout, and scorecard snapshot.",
    )
    parser.add_argument("--city")
    parser.add_argument("--district")
    parser.add_argument("--cell-id")
    parser.add_argument("--site-id")
    parser.add_argument("--ne-id")
    parser.add_argument("--service")
    parser.add_argument("--incident-time")
    parser.add_argument("--start-time")
    parser.add_argument("--end-time")
    return parser.parse_args()


def _configure_logging(verbose: bool) -> None:
    if verbose:
        os.environ["NETWORK_DEMO_SUPPRESS_MCP_STDERR"] = "0"
        return
    os.environ.setdefault("NETWORK_DEMO_SUPPRESS_MCP_STDERR", "1")
    co_sight_logger = logging.getLogger("co-sight")
    co_sight_logger.setLevel(logging.WARNING)
    for handler in co_sight_logger.handlers:
        handler.setLevel(logging.WARNING)


@contextmanager
def _temporary_env(overrides: dict[str, str | None]) -> Iterator[None]:
    original: dict[str, str | None] = {}
    for key, value in overrides.items():
        if value is None:
            continue
        original[key] = os.environ.get(key)
        os.environ[key] = value
    try:
        yield
    finally:
        for key, value in original.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _run_overrides(args: argparse.Namespace) -> dict[str, str | None]:
    receipt_mode = "replay_json" if args.closed_loop_replay else args.receipt_mode
    return {
        "NETWORK_DEMO_DATA_MODE": args.data_mode,
        "NETWORK_DEMO_HANDOFF_MODE": args.handoff_mode,
        "NETWORK_DEMO_RECEIPT_MODE": receipt_mode,
        "NETWORK_DEMO_INTEGRATION_PROFILE_PATH": str(args.integration_profile) if args.integration_profile else None,
        "NETWORK_DEMO_RECEIPT_PATH": str(args.receipt_path) if args.receipt_path else None,
    }


def _scorecard_snapshot() -> dict[str, Any] | None:
    if not SCORECARD_JSON.exists():
        return None
    scorecard = json.loads(SCORECARD_JSON.read_text(encoding="utf-8"))
    return {
        "status": scorecard.get("status"),
        "scenario_count": scorecard.get("scenario_count"),
        "accuracy": scorecard.get("accuracy", {}),
        "incident_evidence_graph": scorecard.get("incident_evidence_graph", {}),
        "closed_loop_governance": scorecard.get("closed_loop_governance", {}),
        "business_value": scorecard.get("business_value", {}),
    }


def _incident_text_from_args(args: argparse.Namespace) -> str | None:
    if args.incident_json and args.incident_text:
        raise ValueError("Use either --incident-json or --incident-text, not both.")
    if args.incident_json:
        return args.incident_json.read_text(encoding="utf-8")
    if args.incident_text:
        return args.incident_text
    return None


def _build_context(args: argparse.Namespace) -> IncidentContext:
    incident_text = _incident_text_from_args(args)
    if incident_text is not None:
        parsed_event = parse_noc_event_input(incident_text, load_scenario_catalog(), get_scenario(args.scenario_id))
        pilot_readiness = validate_noc_event_for_pilot(parsed_event)
        parsed_event.metadata["pilot_readiness"] = pilot_readiness
        if args.strict_incident_input and not pilot_readiness["ready"]:
            raise ValueError(
                "Strict NOC incident input validation failed: "
                + json.dumps(pilot_readiness, ensure_ascii=False, sort_keys=True)
            )
        context_kwargs = scenario_to_context_kwargs(parsed_event.scenario)
        context_kwargs.update(parsed_event.context_overrides)
        context_kwargs["question"] = incident_text
        context_kwargs["input_metadata"] = parsed_event.metadata
    else:
        scenario = get_scenario(args.scenario_id)
        context_kwargs = scenario_to_context_kwargs(scenario)

    for field in (
        "city",
        "district",
        "cell_id",
        "site_id",
        "ne_id",
        "service",
        "incident_time",
        "start_time",
        "end_time",
    ):
        value = getattr(args, field)
        if value is not None:
            context_kwargs[field] = value
    return IncidentContext(**context_kwargs)


def _demo_manifest(
    context: IncidentContext,
    report: dict[str, Any],
    artifacts: dict[str, str],
    overrides: dict[str, str | None],
) -> dict[str, Any]:
    metrics = report.get("acceptance_metrics", {})
    receipt = report.get("noc_receipt_replay", {})
    receipt_summary = receipt.get("receipt_summary", {}) if isinstance(receipt, dict) else {}
    operational_guardrails = report.get("operational_guardrails", {})
    guardrail_go_no_go = operational_guardrails.get("go_no_go", {})
    incident_evidence_graph = report.get("incident_evidence_graph", {})
    graph_summary = incident_evidence_graph.get("summary", {})
    graph_go_no_go = incident_evidence_graph.get("go_no_go", {})
    primary = report["root_cause_analysis"]["ranked_root_causes"][0]
    return {
        "status": "ok",
        "scenario_id": context.scenario_id,
        "incident": {
            "incident_id": context.incident_id,
            "cell_id": context.cell_id,
            "site_id": context.site_id,
            "ne_id": context.ne_id,
            "incident_time": context.incident_time,
            "window": [context.start_time, context.end_time],
            "input_metadata": context.input_metadata,
        },
        "runtime_overrides": {key: value for key, value in overrides.items() if value is not None},
        "artifacts": artifacts,
        "primary_root_cause": {
            "root_cause": primary.get("root_cause"),
            "confidence": primary.get("confidence"),
            "evidence_strength": primary.get("evidence_strength"),
        },
        "business_impact": {
            "affected_users": metrics.get("affected_users"),
            "business_priority": metrics.get("business_priority"),
            "sla_risk": metrics.get("sla_risk"),
            "mttr_saved_minutes": metrics.get("mttr_saved_minutes"),
        },
        "noc_handoff": {
            "work_orders": metrics.get("handoff_work_order_count"),
            "approvals": metrics.get("approval_request_count"),
            "manual_dispatch": metrics.get("manual_dispatch_count"),
            "dry_run": metrics.get("automation_dry_run_count"),
            "verification_points": metrics.get("verification_plan_count"),
            "submission_mode": metrics.get("handoff_submission_mode"),
            "submission_status": metrics.get("handoff_submission_status"),
            "submitted_count": metrics.get("handoff_submitted_count"),
            "failed_count": metrics.get("handoff_failed_count"),
        },
        "verification_closeout": {
            "present": metrics.get("has_verification_closeout"),
            "verification_results": metrics.get("verification_result_count"),
            "ticket_closeout_actions": metrics.get("ticket_closeout_action_count"),
            "audit_packet_update_ready": metrics.get("audit_packet_update_ready"),
            "closeout_state": metrics.get("closeout_state"),
            "ready_for_auto_closure": metrics.get("ready_for_auto_closure"),
        },
        "noc_receipt": {
            "status": metrics.get("noc_receipt_replay_status"),
            "mode": metrics.get("noc_receipt_replay_mode"),
            "applied_count": metrics.get("noc_receipt_applied_count"),
            "post_receipt_closeout_state": metrics.get("post_receipt_closeout_state"),
            "ready_for_ticket_closure": metrics.get("post_receipt_ready_for_ticket_closure"),
            "verification_pass_count": receipt_summary.get("verification_pass_count", 0),
            "ticket_close_ready_count": receipt_summary.get("ticket_close_ready_count", 0),
        },
        "operational_guardrails": {
            "status": metrics.get("guardrail_status"),
            "human_takeover_required": metrics.get("guardrail_human_takeover_required"),
            "triggered_hard_stop_count": metrics.get("guardrail_triggered_hard_stop_count"),
            "hard_stop_count": metrics.get("guardrail_hard_stop_count"),
            "diagnosis_ready": guardrail_go_no_go.get("diagnosis_ready"),
            "operator_evidence_ready": guardrail_go_no_go.get("operator_evidence_ready"),
            "external_submission_allowed": guardrail_go_no_go.get("external_submission_allowed"),
            "auto_execution_allowed": guardrail_go_no_go.get("auto_execution_allowed"),
            "ticket_closure_allowed": guardrail_go_no_go.get("ticket_closure_allowed"),
        },
        "incident_evidence_graph": {
            "status": incident_evidence_graph.get("status"),
            "schema_version": incident_evidence_graph.get("schema_version"),
            "node_count": graph_summary.get("node_count"),
            "edge_count": graph_summary.get("edge_count"),
            "domain_count": graph_summary.get("domain_count"),
            "root_cause_count": graph_summary.get("root_cause_count"),
            "action_count": graph_summary.get("action_count"),
            "work_order_count": graph_summary.get("work_order_count"),
            "verification_count": graph_summary.get("verification_count"),
            "counter_evidence_edge_count": graph_summary.get("counter_evidence_edge_count"),
            "closed_loop_ready": graph_go_no_go.get("closed_loop_chain_ready"),
            "rca_explainability_ready": graph_go_no_go.get("rca_explainability_ready"),
            "receipt_reconciliation_ready": graph_go_no_go.get("receipt_reconciliation_ready"),
            "operator_evidence_required_for_production": graph_go_no_go.get(
                "operator_evidence_required_for_production"
            ),
        },
        "tool_inventory": report["tool_inventory"],
        "scorecard_snapshot": _scorecard_snapshot(),
    }


async def main() -> int:
    global LAST_DEMO_EXIT_CODE

    args = _parse_args()
    _configure_logging(args.verbose)
    if args.list_scenarios:
        print(json.dumps({"scenarios": list_scenarios()}, ensure_ascii=False, indent=2))
        LAST_DEMO_EXIT_CODE = 0
        return LAST_DEMO_EXIT_CODE

    context = _build_context(args)
    overrides = _run_overrides(args)
    with _temporary_env(overrides):
        report = await DiagnosisWorkflow(context).run()

    output_dir = runtime_docs_dir()
    markdown_path = write_markdown_report(report, output_dir / "competition_demo_report.md")
    json_path = write_json_report(report, output_dir / "competition_demo_report.json")
    html_path = write_html_dashboard(report, output_dir / "competition_dashboard.html")
    trace_path = write_json_report({"trace": report["trace"], "dag": report["dag"]}, output_dir / "replay_trace.json")
    artifacts = {
        "markdown_report": str(markdown_path),
        "json_report": str(json_path),
        "html_dashboard": str(html_path),
        "replay_trace": str(trace_path),
    }
    manifest = _demo_manifest(context, report, artifacts, overrides)
    manifest_path = args.manifest_json
    manifest["artifacts"]["manifest_json"] = str(manifest_path)
    write_json_report(manifest, manifest_path)

    print(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        )
    )
    LAST_DEMO_EXIT_CODE = 0
    return LAST_DEMO_EXIT_CODE


if __name__ == "__main__":
    exit_code = 1
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        exit_code = loop.run_until_complete(main())
    except Exception as exc:
        LAST_DEMO_EXIT_CODE = 1
        print(f"run_competition_demo failed: {exc}", file=sys.stderr)
    finally:
        exit_code = LAST_DEMO_EXIT_CODE
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(exit_code)
