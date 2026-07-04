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
from network_demo.diagnosis.scenario_loader import (
    get_scenario,
    load_scenario_catalog,
    scenario_to_context_kwargs,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_multi_scenario_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_multi_scenario_smoke.md"
DEFAULT_RECEIPT_OUTPUT = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_multi_scenario_receipts.json"
NOC_HANDOFF_OUTBOX = REPO_ROOT / "network_demo" / "docs" / "noc_handoff_outbox"

warnings.simplefilter("ignore", ResourceWarning)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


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
def temporary_env(updates: dict[str, str]):
    previous = {key: os.environ.get(key) for key in updates}
    os.environ.update(updates)
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _scenario_key(incident_id: str) -> str:
    return incident_id.removeprefix("INC-")


def _receipt_timestamp(report: dict[str, Any]) -> str:
    return str(report.get("context", {}).get("end_time") or report.get("context", {}).get("incident_time") or "")


def _receipt_payload_from_report(report: dict[str, Any]) -> dict[str, Any]:
    """Build a closeout-ready local replay receipt for the exact generated handoff IDs."""

    noc_handoff = report.get("noc_handoff", {})
    verification_closeout = report.get("verification_closeout", {})
    incident_id = str(
        noc_handoff.get("incident_summary", {}).get("incident_id")
        or verification_closeout.get("incident_id")
        or "INC-UNKNOWN"
    )
    scenario_key = _scenario_key(incident_id)
    captured_at = _receipt_timestamp(report)
    work_orders = [
        item for item in noc_handoff.get("work_order_drafts", []) if isinstance(item, dict)
    ]
    approval_requests = [
        item for item in noc_handoff.get("approval_requests", []) if isinstance(item, dict)
    ]
    verification_results = [
        item for item in verification_closeout.get("verification_results", []) if isinstance(item, dict)
    ]

    work_order_receipts = []
    for index, item in enumerate(work_orders, start=1):
        work_order_id = str(item.get("work_order_id") or f"WO-{scenario_key}-{index:02d}")
        work_order_receipts.append(
            {
                "receipt_id": f"R-{work_order_id}",
                "work_order_id": work_order_id,
                "external_ticket_id": f"NOC-{scenario_key}-{index:04d}",
                "status": "executed",
                "execution_status": "executed",
                "owner_acknowledgement": True,
                "owner_acknowledged_at": captured_at,
            }
        )

    approval_receipts = []
    for index, item in enumerate(approval_requests, start=1):
        approval_id = str(item.get("approval_id") or f"APR-{scenario_key}-{index:02d}")
        work_order_id = str(item.get("work_order_id") or "")
        approval_receipts.append(
            {
                "receipt_id": f"R-{approval_id}",
                "approval_id": approval_id,
                "work_order_id": work_order_id,
                "decision": "approved",
                "approved_by": "multi-scenario replay duty lead",
                "approved_at": captured_at,
                "approval_note": "Local replay approval for multi-scenario closeout smoke; not production evidence.",
            }
        )

    verification_receipts = []
    for index, item in enumerate(verification_results, start=1):
        verification_result_id = str(item.get("verification_result_id") or f"VR-{scenario_key}-{index:02d}")
        checkpoint_id = str(item.get("checkpoint_id") or f"VERIFY-{scenario_key}-{index:02d}")
        verification_receipts.append(
            {
                "receipt_id": f"R-{verification_result_id}",
                "verification_result_id": verification_result_id,
                "checkpoint_id": checkpoint_id,
                "result_state": "pass",
                "metric_value": f"{item.get('metric') or 'verification'} passed in local replay",
                "collected_at": captured_at,
                "source_system": "multi_scenario_replay_noc",
                "evidence_refs": [f"REPLAY-{scenario_key}-{index:02d}"],
            }
        )

    return {
        "incident_id": incident_id,
        "source_system": "multi_scenario_replay_noc",
        "captured_at": captured_at,
        "evidence_boundary": "local_replay_only_not_production_evidence",
        "work_order_receipts": work_order_receipts,
        "approval_receipts": approval_receipts,
        "verification_receipts": verification_receipts,
    }


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _receipt_payload_from_outbox(scenario: dict[str, Any]) -> dict[str, Any] | None:
    incident_id = f"INC-{scenario.get('scenario_id')}"
    outbox = NOC_HANDOFF_OUTBOX / incident_id
    work_orders_path = outbox / "work_orders.json"
    verification_plan_path = outbox / "verification_plan.json"
    if not work_orders_path.exists() or not verification_plan_path.exists():
        return None

    work_orders = [item for item in _load_json(work_orders_path) if isinstance(item, dict)]
    verification_plan = [item for item in _load_json(verification_plan_path) if isinstance(item, dict)]
    approval_requests_path = outbox / "approval_requests.json"
    approval_requests = (
        [item for item in _load_json(approval_requests_path) if isinstance(item, dict)]
        if approval_requests_path.exists()
        else []
    )
    work_order_by_step = {
        int(item.get("source_action_step", index + 1) or index + 1): item
        for index, item in enumerate(work_orders)
    }
    verification_results = []
    for index, checkpoint in enumerate(verification_plan, start=1):
        source_step = int(checkpoint.get("source_action_step", 0) or 0)
        work_order = work_order_by_step.get(source_step)
        verification_results.append(
            {
                "verification_result_id": f"VR-{incident_id.removeprefix('INC-')}-{index:02d}",
                "checkpoint_id": checkpoint.get("checkpoint_id"),
                "source_action_step": source_step,
                "work_order_id": work_order.get("work_order_id") if work_order else None,
                "metric": checkpoint.get("metric"),
            }
        )

    return {
        "incident_id": incident_id,
        "source_system": "multi_scenario_replay_noc",
        "captured_at": str(scenario.get("end_time") or scenario.get("incident_time") or ""),
        "evidence_boundary": "local_replay_only_not_production_evidence",
        "work_order_receipts": [
            {
                "receipt_id": f"R-{str(item.get('work_order_id'))}",
                "work_order_id": str(item.get("work_order_id")),
                "external_ticket_id": f"NOC-{incident_id.removeprefix('INC-')}-{index:04d}",
                "status": "executed",
                "execution_status": "executed",
                "owner_acknowledgement": True,
                "owner_acknowledged_at": str(scenario.get("end_time") or scenario.get("incident_time") or ""),
            }
            for index, item in enumerate(work_orders, start=1)
            if item.get("work_order_id")
        ],
        "approval_receipts": [
            {
                "receipt_id": f"R-{str(item.get('approval_id'))}",
                "approval_id": str(item.get("approval_id")),
                "work_order_id": str(item.get("work_order_id") or ""),
                "decision": "approved",
                "approved_by": "multi-scenario replay duty lead",
                "approved_at": str(scenario.get("end_time") or scenario.get("incident_time") or ""),
                "approval_note": "Local replay approval for multi-scenario closeout smoke; not production evidence.",
            }
            for item in approval_requests
            if item.get("approval_id")
        ],
        "verification_receipts": [
            {
                "receipt_id": f"R-{str(item.get('verification_result_id'))}",
                "verification_result_id": str(item.get("verification_result_id")),
                "checkpoint_id": str(item.get("checkpoint_id") or ""),
                "result_state": "pass",
                "metric_value": f"{item.get('metric') or 'verification'} passed in local replay",
                "collected_at": str(scenario.get("end_time") or scenario.get("incident_time") or ""),
                "source_system": "multi_scenario_replay_noc",
                "evidence_refs": [f"REPLAY-{incident_id.removeprefix('INC-')}-{index:02d}"],
            }
            for index, item in enumerate(verification_results, start=1)
        ],
    }


async def _run_workflow(scenario: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    context = IncidentContext(**scenario_to_context_kwargs(scenario))
    with temporary_env(env):
        return await DiagnosisWorkflow(context).run()


def _summarize_result(scenario: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    metrics = report.get("acceptance_metrics", {})
    receipt = report.get("noc_receipt_replay", {})
    receipt_summary = receipt.get("receipt_summary", {})
    graph = report.get("incident_evidence_graph", {})
    graph_go_no_go = graph.get("go_no_go", {})
    guardrail_go_no_go = report.get("operational_guardrails", {}).get("go_no_go", {})
    checks = {
        "receipt_replay_applied": metrics.get("has_noc_receipt_replay") is True,
        "receipt_status_applied": metrics.get("noc_receipt_replay_status") == "applied",
        "receipt_closeout_state_ready": metrics.get("post_receipt_closeout_state") == "close_ready",
        "ticket_closure_ready": metrics.get("post_receipt_ready_for_ticket_closure") is True,
        "all_verifications_passed": metrics.get("post_receipt_verification_pass_count")
        == metrics.get("verification_result_count"),
        "no_verification_failures": metrics.get("post_receipt_verification_fail_count") == 0,
        "all_tickets_close_ready": metrics.get("post_receipt_ticket_close_ready_count")
        == metrics.get("ticket_closeout_action_count"),
        "incident_graph_receipt_reconciled": metrics.get("evidence_graph_receipt_reconciliation_ready") is True
        and graph_go_no_go.get("receipt_reconciliation_ready") is True,
        "guardrail_ticket_closure_allowed_after_receipt": guardrail_go_no_go.get("ticket_closure_allowed") is True,
        "production_boundary_preserved": graph.get("production_boundary", {}).get("production_applicable") is False,
    }
    failed_checks = [name for name, ok in checks.items() if not ok]
    return {
        "scenario_id": scenario.get("scenario_id"),
        "name": scenario.get("name", ""),
        "incident_id": report.get("context", {}).get("incident_id")
        or report.get("noc_handoff", {}).get("incident_summary", {}).get("incident_id"),
        "status": "ok" if not failed_checks else "failed",
        "failed_checks": failed_checks,
        "checks": checks,
        "receipt_mode": receipt.get("mode"),
        "receipt_status": receipt.get("status"),
        "applied_count": receipt.get("applied_count", 0),
        "post_receipt_closeout_state": metrics.get("post_receipt_closeout_state"),
        "ready_for_ticket_closure": metrics.get("post_receipt_ready_for_ticket_closure"),
        "verification_result_count": metrics.get("verification_result_count", 0),
        "verification_pass_count": metrics.get("post_receipt_verification_pass_count", 0),
        "verification_fail_count": metrics.get("post_receipt_verification_fail_count", 0),
        "ticket_closeout_action_count": metrics.get("ticket_closeout_action_count", 0),
        "ticket_close_ready_count": metrics.get("post_receipt_ticket_close_ready_count", 0),
        "work_order_count": metrics.get("handoff_work_order_count", 0),
        "approval_request_count": metrics.get("approval_request_count", 0),
        "receipt_summary": {
            "verification_pending_count": receipt_summary.get("verification_pending_count", 0),
            "approval_approved_count": receipt_summary.get("approval_approved_count", 0),
            "execution_state_counts": receipt_summary.get("execution_state_counts", {}),
        },
        "incident_evidence_graph": {
            "node_count": metrics.get("evidence_graph_node_count", 0),
            "edge_count": metrics.get("evidence_graph_edge_count", 0),
            "receipt_reconciliation_ready": metrics.get("evidence_graph_receipt_reconciliation_ready"),
            "operator_evidence_required_for_production": metrics.get(
                "evidence_graph_operator_evidence_required_for_production"
            ),
        },
        "guardrails": {
            "ticket_closure_allowed": guardrail_go_no_go.get("ticket_closure_allowed"),
            "external_submission_allowed": guardrail_go_no_go.get("external_submission_allowed"),
            "auto_execution_allowed": guardrail_go_no_go.get("auto_execution_allowed"),
        },
    }


async def _run_scenarios(scenarios: list[dict[str, Any]], receipt_output: Path) -> dict[str, Any]:
    receipts = []
    receipt_generation_sources = {"handoff_outbox": 0, "workflow_baseline": 0}
    baseline_env = {
        "NETWORK_DEMO_RECEIPT_MODE": "disabled",
    }
    for scenario in scenarios:
        receipt = _receipt_payload_from_outbox(scenario)
        if receipt is not None:
            receipt_generation_sources["handoff_outbox"] += 1
        else:
            report = await _run_workflow(scenario, baseline_env)
            receipt = _receipt_payload_from_report(report)
            receipt_generation_sources["workflow_baseline"] += 1
        receipts.append(receipt)

    receipt_output.parent.mkdir(parents=True, exist_ok=True)
    receipt_payload = {
        "schema_version": "noc_receipt_multi_scenario_replay.v1",
        "evidence_boundary": "Generated from local DiagnosisWorkflow outputs for smoke testing; not production evidence.",
        "receipts": receipts,
    }
    receipt_output.write_text(json.dumps(receipt_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    replay_env = {
        "NETWORK_DEMO_RECEIPT_MODE": "replay_json",
        "NETWORK_DEMO_RECEIPT_PATH": str(receipt_output),
    }
    results = []
    for scenario in scenarios:
        report = await _run_workflow(scenario, replay_env)
        results.append(_summarize_result(scenario, report))

    scenario_count = len(results)
    passed_count = sum(1 for item in results if item.get("status") == "ok")
    failed_results = [item for item in results if item.get("status") != "ok"]
    receipt_ready_count = sum(
        1
        for item in results
        if item.get("incident_evidence_graph", {}).get("receipt_reconciliation_ready") is True
    )
    ticket_closure_ready_count = sum(1 for item in results if item.get("ready_for_ticket_closure") is True)
    total_verification_results = sum(int(item.get("verification_result_count") or 0) for item in results)
    total_verification_passed = sum(int(item.get("verification_pass_count") or 0) for item in results)
    total_ticket_actions = sum(int(item.get("ticket_closeout_action_count") or 0) for item in results)
    total_ticket_ready = sum(int(item.get("ticket_close_ready_count") or 0) for item in results)
    total_applied_receipts = sum(int(item.get("applied_count") or 0) for item in results)
    all_checks = {
        "all_scenarios_passed": passed_count == scenario_count,
        "receipt_reconciliation_ready_all_scenarios": receipt_ready_count == scenario_count,
        "ticket_closure_ready_all_scenarios": ticket_closure_ready_count == scenario_count,
        "all_verification_results_passed": total_verification_passed == total_verification_results,
        "all_ticket_closeout_actions_ready": total_ticket_ready == total_ticket_actions,
        "production_boundary_preserved": all(
            item.get("checks", {}).get("production_boundary_preserved") is True for item in results
        ),
    }
    failed_checks = [name for name, ok in all_checks.items() if not ok]
    return {
        "status": "ok" if not failed_checks else "failed",
        "schema_version": "noc_receipt_multi_scenario_smoke.v1",
        "evidence_boundary": "local_replay_only_not_production_evidence",
        "production_applicable": False,
        "scenario_count": scenario_count,
        "passed_count": passed_count,
        "failed_count": len(failed_results),
        "failed_scenarios": [item.get("scenario_id") for item in failed_results],
        "checks": all_checks,
        "failed_checks": failed_checks,
        "receipt_payload_path": str(receipt_output),
        "receipt_generation_sources": receipt_generation_sources,
        "metrics": {
            "receipt_reconciliation_ready_count": receipt_ready_count,
            "receipt_reconciliation_ready_rate": round(receipt_ready_count / scenario_count, 4)
            if scenario_count
            else 0.0,
            "ticket_closure_ready_count": ticket_closure_ready_count,
            "ticket_closure_ready_rate": round(ticket_closure_ready_count / scenario_count, 4)
            if scenario_count
            else 0.0,
            "total_applied_receipts": total_applied_receipts,
            "total_verification_results": total_verification_results,
            "total_verification_passed": total_verification_passed,
            "total_ticket_closeout_actions": total_ticket_actions,
            "total_ticket_close_ready": total_ticket_ready,
        },
        "results": results,
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    metrics = report.get("metrics", {})
    lines = [
        "# NOC Receipt Multi-Scenario Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- evidence_boundary: `{report.get('evidence_boundary')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- scenario_count: `{report.get('scenario_count')}`",
        f"- passed_count: `{report.get('passed_count')}`",
        f"- failed_count: `{report.get('failed_count')}`",
        f"- receipt_reconciliation_ready_rate: `{metrics.get('receipt_reconciliation_ready_rate')}`",
        f"- ticket_closure_ready_rate: `{metrics.get('ticket_closure_ready_rate')}`",
        f"- total_applied_receipts: `{metrics.get('total_applied_receipts')}`",
        f"- total_verification_results: `{metrics.get('total_verification_results')}`",
        f"- total_ticket_closeout_actions: `{metrics.get('total_ticket_closeout_actions')}`",
        f"- receipt_payload_path: `{report.get('receipt_payload_path')}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in report.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    lines.extend(["", "## Scenario Results", ""])
    for item in report.get("results", []):
        lines.extend(
            [
                f"### {item.get('scenario_id')} {item.get('name')}",
                "",
                f"- status: `{item.get('status')}`",
                f"- receipt_status: `{item.get('receipt_status')}`",
                f"- post_receipt_closeout_state: `{item.get('post_receipt_closeout_state')}`",
                f"- ready_for_ticket_closure: `{item.get('ready_for_ticket_closure')}`",
                f"- verification: `{item.get('verification_pass_count')}/{item.get('verification_result_count')}`",
                f"- ticket_closeout: `{item.get('ticket_close_ready_count')}/{item.get('ticket_closeout_action_count')}`",
                f"- failed_checks: `{', '.join(item.get('failed_checks', []))}`",
                "",
            ]
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    receipt_output: Path = DEFAULT_RECEIPT_OUTPUT,
    scenario_ids: list[str] | None = None,
) -> dict[str, Any]:
    if scenario_ids:
        scenarios = [get_scenario(item) for item in scenario_ids]
    else:
        scenarios = load_scenario_catalog()
    report = asyncio.run(_run_scenarios(scenarios, receipt_output))
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate closeout-ready NOC receipt replay across all network scenarios."
    )
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--receipt-output", type=Path, default=DEFAULT_RECEIPT_OUTPUT)
    parser.add_argument("--scenario-id", action="append", help="Limit smoke to one or more scenario IDs.")
    parser.add_argument("--no-output", action="store_true")
    parser.add_argument("--verbose", action="store_true", help="Keep Co-Sight INFO logs and MCP stderr.")
    args = parser.parse_args()
    _configure_logging(args.verbose)
    report = run_smoke(
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        receipt_output=args.receipt_output,
        scenario_ids=args.scenario_id,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
