from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlencode


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from network_demo.adapters import load_dataset
from network_demo.adapters.mock_real_api_server import DATASET_FILES, create_server


DATA_DIR = REPO_ROOT / "network_demo" / "data"
DEFAULT_OUTPUT = REPO_ROOT / "network_demo" / "docs" / "real_api_adapter_smoke.json"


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


def collect_source_datasets(value: Any) -> set[str]:
    datasets: set[str] = set()
    if isinstance(value, dict):
        if isinstance(value.get("data_source"), dict) and value["data_source"].get("dataset"):
            datasets.add(str(value["data_source"]["dataset"]))
        if value.get("source_dataset"):
            datasets.add(str(value["source_dataset"]))
        for child in value.values():
            datasets.update(collect_source_datasets(child))
    elif isinstance(value, list):
        for item in value:
            datasets.update(collect_source_datasets(item))
    return datasets


def stamped_collections(payload: dict[str, Any]) -> dict[str, int]:
    collections: dict[str, int] = {}
    for key, value in payload.items():
        if not isinstance(value, list):
            continue
        count = sum(1 for item in value if isinstance(item, dict) and item.get("source_mode") == "real_api")
        if count:
            collections[key] = count
    return collections


def top_level_list_counts(payload: dict[str, Any]) -> dict[str, int]:
    return {key: len(value) for key, value in payload.items() if isinstance(value, list)}


def endpoint_env_key(filename: str) -> str:
    stem = Path(filename).stem
    return "NETWORK_DEMO_" + re.sub(r"[^A-Z0-9]+", "_", stem.upper()) + "_URL"


def validate_dataset(filename: str) -> dict[str, Any]:
    payload = load_dataset(filename, DATA_DIR)
    metadata = payload.get("_adapter_metadata", {})
    expected_dataset = Path(filename).stem
    errors = []
    if metadata.get("mode") != "real_api":
        errors.append(f"{filename} mode is {metadata.get('mode')!r}, expected real_api.")
    if metadata.get("source_system") != "mock_oss_nms":
        errors.append(f"{filename} source_system is {metadata.get('source_system')!r}, expected mock_oss_nms.")
    if metadata.get("dataset") != expected_dataset:
        errors.append(f"{filename} dataset is {metadata.get('dataset')!r}, expected {expected_dataset}.")
    if metadata.get("fallback_used"):
        errors.append(f"{filename} unexpectedly used fallback.")
    diagnostics = metadata.get("fetch_diagnostics", {})
    if not isinstance(diagnostics, dict):
        errors.append(f"{filename} fetch_diagnostics missing.")
        diagnostics = {}
    if int(metadata.get("page_count") or 0) < 1:
        errors.append(f"{filename} page_count missing or zero.")
    if int(metadata.get("request_attempts") or 0) < int(metadata.get("page_count") or 0):
        errors.append(f"{filename} request_attempts lower than page_count.")
    if os.getenv("NETWORK_DEMO_REAL_API_EXPECT_FIELD_MAPPING") == "1":
        normalization = payload.get("_normalization_metadata", {})
        if normalization.get("profile") != "mock_vendor_envelope":
            errors.append(f"{filename} did not use mock_vendor_envelope field normalization.")

    collections = stamped_collections(payload)
    if not collections:
        errors.append(f"{filename} has no real_api-stamped top-level records.")
    expected_counts = top_level_list_counts(json.loads((DATA_DIR / filename).read_text(encoding="utf-8")))
    actual_counts = top_level_list_counts(payload)
    for collection, expected_count in expected_counts.items():
        actual_count = actual_counts.get(collection, 0)
        if actual_count != expected_count:
            errors.append(
                f"{filename}.{collection} merged {actual_count} records, expected {expected_count}."
            )

    if errors:
        raise AssertionError("; ".join(errors))

    return {
        "filename": filename,
        "dataset": expected_dataset,
        "mode": metadata.get("mode"),
        "source_system": metadata.get("source_system"),
        "endpoint": metadata.get("endpoint"),
        "page_count": metadata.get("page_count"),
        "request_attempts": metadata.get("request_attempts"),
        "retry_count": metadata.get("retry_count"),
        "fetch_diagnostics": diagnostics,
        "stamped_collections": collections,
        "actual_collection_counts": actual_counts,
        "expected_collection_counts": expected_counts,
    }


def validate_retry_success(base_url: str) -> dict[str, Any]:
    filename = "kpi_samples.json"
    endpoint = (
        f"{base_url}/datasets/{filename}?page_size=100&require_headers=1&format=vendor"
        "&fail_count=1&fail_status=503&failure_key=retry-success-kpi"
    )
    env = {
        "NETWORK_DEMO_DATA_MODE": "real_api",
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM": "mock_oss_nms",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK": "0",
        "NETWORK_DEMO_REAL_API_MAX_RETRIES": "2",
        "NETWORK_DEMO_REAL_API_API_KEY": "mock-api-key",
        "NETWORK_DEMO_REAL_API_API_KEY_HEADER": "X-API-Key",
        "NETWORK_DEMO_REAL_API_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
        "NETWORK_DEMO_KPI_SAMPLES_URL": endpoint,
        "NETWORK_DEMO_REAL_API_EXPECT_FIELD_MAPPING": "1",
    }
    with temporary_env(env):
        payload = load_dataset(filename, DATA_DIR)
    metadata = payload.get("_adapter_metadata", {})
    if metadata.get("mode") != "real_api":
        raise AssertionError("Retry success case did not use real_api mode.")
    if metadata.get("fallback_used"):
        raise AssertionError("Retry success case unexpectedly used fallback.")
    if int(metadata.get("retry_count") or 0) < 1:
        raise AssertionError(f"Retry success case did not record retry_count: {metadata}")
    return {
        "status": "ok",
        "filename": filename,
        "retry_count": metadata.get("retry_count"),
        "request_attempts": metadata.get("request_attempts"),
        "page_count": metadata.get("page_count"),
        "fetch_diagnostics": metadata.get("fetch_diagnostics", {}),
    }


def validate_retry_failure(base_url: str) -> dict[str, Any]:
    filename = "alarm_events.json"
    endpoint = (
        f"{base_url}/datasets/{filename}?page_size=100&require_headers=1&format=vendor"
        "&fail_count=3&fail_status=503&failure_key=retry-failure-alarm"
    )
    env = {
        "NETWORK_DEMO_DATA_MODE": "real_api",
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM": "mock_oss_nms",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK": "0",
        "NETWORK_DEMO_REAL_API_MAX_RETRIES": "1",
        "NETWORK_DEMO_REAL_API_API_KEY": "mock-api-key",
        "NETWORK_DEMO_REAL_API_API_KEY_HEADER": "X-API-Key",
        "NETWORK_DEMO_REAL_API_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
        "NETWORK_DEMO_ALARM_EVENTS_URL": endpoint,
        "NETWORK_DEMO_REAL_API_EXPECT_FIELD_MAPPING": "1",
    }
    try:
        with temporary_env(env):
            load_dataset(filename, DATA_DIR)
    except RuntimeError as exc:
        message = str(exc)
        if "after 2 attempt" not in message or "HTTP 503" not in message:
            raise AssertionError(f"Retry failure error was not diagnostic enough: {message}")
        return {"status": "ok", "filename": filename, "error": message}
    raise AssertionError("Retry failure case unexpectedly succeeded.")


def validate_max_pages_failure(base_url: str) -> dict[str, Any]:
    filename = "tickets.json"
    endpoint = f"{base_url}/datasets/{filename}?page_size=1&require_headers=1&format=vendor"
    env = {
        "NETWORK_DEMO_DATA_MODE": "real_api",
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM": "mock_oss_nms",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK": "0",
        "NETWORK_DEMO_REAL_API_MAX_PAGES": "1",
        "NETWORK_DEMO_REAL_API_API_KEY": "mock-api-key",
        "NETWORK_DEMO_REAL_API_API_KEY_HEADER": "X-API-Key",
        "NETWORK_DEMO_REAL_API_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
        "NETWORK_DEMO_TICKETS_URL": endpoint,
        "NETWORK_DEMO_REAL_API_EXPECT_FIELD_MAPPING": "1",
    }
    try:
        with temporary_env(env):
            load_dataset(filename, DATA_DIR)
    except RuntimeError as exc:
        message = str(exc)
        if "pagination exceeded" not in message:
            raise AssertionError(f"Max-pages error was not diagnostic enough: {message}")
        return {"status": "ok", "filename": filename, "error": message}
    raise AssertionError("Max-pages failure case unexpectedly succeeded.")


def validate_mcp_tools() -> dict[str, Any]:
    from network_demo.mcp_servers.network_alarm_mcp import build_alarm_timeline
    from network_demo.mcp_servers.network_config_mcp import query_config_snapshots
    from network_demo.mcp_servers.network_impact_mcp import estimate_affected_users
    from network_demo.mcp_servers.network_knowledge_mcp import retrieve_similar_fault_cases
    from network_demo.mcp_servers.network_kpi_mcp import summarize_kpi_window
    from network_demo.mcp_servers.network_policy_mcp import list_action_policies
    from network_demo.mcp_servers.network_ticket_mcp import query_complaints
    from network_demo.mcp_servers.network_topology_mcp import query_service_chain

    checks = {
        "kpi_samples": json.loads(
            summarize_kpi_window(
                cell_id="NJ-GL-001-5G-01",
                start_time="2026-06-17 09:30:00",
                end_time="2026-06-17 10:30:00",
            )
        ),
        "alarm_events": json.loads(
            build_alarm_timeline(
                site_id="NJ-GL-001",
                start_time="2026-06-17 09:30:00",
                end_time="2026-06-17 10:30:00",
            )
        ),
        "topology": json.loads(query_service_chain(cell_id="NJ-GL-001-5G-01", service="5G eMBB")),
        "config_snapshots": json.loads(
            query_config_snapshots(
                cell_id="NJ-GL-001-5G-01",
                start_time="2026-06-17 09:30:00",
                end_time="2026-06-17 10:30:00",
            )
        ),
        "tickets": json.loads(
            query_complaints(
                related_cell_id="NJ-GL-001-5G-01",
                start_time="2026-06-17 09:30:00",
                end_time="2026-06-17 10:30:00",
            )
        ),
        "fault_cases": json.loads(
            retrieve_similar_fault_cases(
                symptom_text="5G downlink throughput drop with transport packet loss",
                root_cause_hint="transport congestion",
                kpi_metrics="backhaul_latency_ms,packet_loss_pct",
                alarm_names="packet loss,latency",
            )
        ),
        "business_impact": json.loads(
            estimate_affected_users(
                cell_id="NJ-GL-001-5G-01",
                root_cause_category="transport_congestion",
                degradation_ratio=0.8,
            )
        ),
        "action_policy": json.loads(list_action_policies(root_cause_category="transport_congestion")),
    }

    results: dict[str, Any] = {}
    for expected_dataset, payload in checks.items():
        datasets = sorted(collect_source_datasets(payload))
        if expected_dataset not in datasets:
            raise AssertionError(f"{expected_dataset} not found in MCP tool source datasets: {datasets}")
        results[expected_dataset] = datasets
    return results


async def validate_workflow() -> dict[str, Any]:
    from network_demo.diagnosis import DiagnosisWorkflow

    report = await DiagnosisWorkflow().run()
    metrics = report.get("acceptance_metrics", {})
    ranked = report.get("root_cause_analysis", {}).get("ranked_root_causes", [])
    trace = report.get("trace", [])
    if "real_api" not in metrics.get("data_modes", []):
        raise AssertionError(f"Workflow data_modes did not include real_api: {metrics.get('data_modes')}")
    if metrics.get("source_fallback_used"):
        raise AssertionError("Workflow unexpectedly used source fallback.")
    if not metrics.get("has_noc_handoff"):
        raise AssertionError("Workflow did not generate NOC handoff package.")
    if not metrics.get("has_handoff_submission"):
        raise AssertionError("Workflow did not submit NOC handoff package.")
    if not metrics.get("has_verification_closeout"):
        raise AssertionError("Workflow did not generate verification closeout package.")
    if not metrics.get("audit_packet_update_ready"):
        raise AssertionError("Workflow did not prepare audit packet update.")
    return {
        "primary_root_cause": ranked[0].get("root_cause") if ranked else None,
        "confidence": ranked[0].get("confidence") if ranked else None,
        "data_modes": metrics.get("data_modes", []),
        "source_systems": metrics.get("source_systems", []),
        "source_datasets": metrics.get("source_datasets", []),
        "source_fallback_used": metrics.get("source_fallback_used"),
        "trace_call_count": len(trace),
        "trace_items_with_sources": sum(1 for item in trace if "data_sources" in item),
        "has_noc_handoff": metrics.get("has_noc_handoff"),
        "handoff_work_order_count": metrics.get("handoff_work_order_count"),
        "approval_request_count": metrics.get("approval_request_count"),
        "manual_dispatch_count": metrics.get("manual_dispatch_count"),
        "automation_dry_run_count": metrics.get("automation_dry_run_count"),
        "customer_update_ready": metrics.get("customer_update_ready"),
        "verification_plan_count": metrics.get("verification_plan_count"),
        "audit_packet_ready": metrics.get("audit_packet_ready"),
        "has_handoff_submission": metrics.get("has_handoff_submission"),
        "handoff_submission_mode": metrics.get("handoff_submission_mode"),
        "handoff_submission_status": metrics.get("handoff_submission_status"),
        "handoff_submitted_count": metrics.get("handoff_submitted_count"),
        "handoff_failed_count": metrics.get("handoff_failed_count"),
        "has_verification_closeout": metrics.get("has_verification_closeout"),
        "verification_result_count": metrics.get("verification_result_count"),
        "ticket_closeout_action_count": metrics.get("ticket_closeout_action_count"),
        "audit_packet_update_ready": metrics.get("audit_packet_update_ready"),
        "closeout_state": metrics.get("closeout_state"),
        "ready_for_auto_closure": metrics.get("ready_for_auto_closure"),
    }


def run_smoke(
    output_path: Path | None = DEFAULT_OUTPUT,
    include_workflow: bool = False,
    page_size: int = 5,
    vendor_format: bool = True,
) -> dict[str, Any]:
    server = create_server("127.0.0.1", 0, DATA_DIR)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    base_url = f"http://{host}:{port}"

    env = {
        "NETWORK_DEMO_DATA_MODE": "real_api",
        "NETWORK_DEMO_REAL_API_BASE_URL": base_url,
        "NETWORK_DEMO_REAL_API_SOURCE_SYSTEM": "mock_oss_nms",
        "NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK": "0",
        "NETWORK_DEMO_REAL_API_TIMEOUT_SECONDS": "5",
        "NETWORK_DEMO_REAL_API_MAX_PAGES": "20",
    }
    endpoint_overrides: dict[str, str] = {}
    if page_size > 0 or vendor_format:
        query_params = {}
        if page_size > 0:
            query_params.update({"page_size": str(page_size), "require_headers": "1"})
        if vendor_format:
            query_params["format"] = "vendor"
        endpoint_query = urlencode(query_params)
        endpoint_overrides = {
            endpoint_env_key(filename): f"{base_url}/datasets/{filename}?{endpoint_query}"
            for filename in DATASET_FILES
        }
        env.update(endpoint_overrides)
    if page_size > 0:
        env.update(
            {
                "NETWORK_DEMO_REAL_API_API_KEY": "mock-api-key",
                "NETWORK_DEMO_REAL_API_API_KEY_HEADER": "X-API-Key",
                "NETWORK_DEMO_REAL_API_HEADERS_JSON": json.dumps({"X-NOC-Tenant": "network-demo"}),
            }
        )
    if vendor_format:
        env["NETWORK_DEMO_REAL_API_EXPECT_FIELD_MAPPING"] = "1"
    try:
        with temporary_env(env):
            dataset_results = [validate_dataset(filename) for filename in DATASET_FILES]
            mcp_results = validate_mcp_tools()
            workflow_result = asyncio.run(validate_workflow()) if include_workflow else None
            retry_success = validate_retry_success(base_url)
            retry_failure = validate_retry_failure(base_url)
            max_pages_failure = validate_max_pages_failure(base_url)
        result = {
            "status": "ok",
            "base_url": base_url,
            "dataset_count": len(dataset_results),
            "datasets": dataset_results,
            "mcp_tool_source_datasets": mcp_results,
            "workflow": workflow_result,
            "retry_diagnostics": {
                "transient_failure_recovered": retry_success,
                "persistent_failure_blocked": retry_failure,
                "max_pages_failure_blocked": max_pages_failure,
            },
            "fallback_disabled": True,
            "pagination": {
                "enabled": page_size > 0,
                "page_size": page_size,
                "endpoint_overrides": sorted(endpoint_overrides),
            },
            "auth_headers_checked": page_size > 0,
            "field_mapping": {
                "enabled": vendor_format,
                "profile": "mock_vendor_envelope" if vendor_format else None,
            },
        }
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate real_api adapter coverage against the local mock NOC API.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--no-output", action="store_true")
    parser.add_argument("--include-workflow", action="store_true", help="Also run the full diagnosis workflow against mock real_api.")
    parser.add_argument("--page-size", type=int, default=5, help="Mock API page size. Use 0 to disable pagination.")
    parser.add_argument(
        "--vendor-format",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Use a mock vendor envelope and field mapping. Use --no-vendor-format for canonical JSON.",
    )
    args = parser.parse_args()

    result = run_smoke(
        None if args.no_output else args.output,
        include_workflow=args.include_workflow,
        page_size=args.page_size,
        vendor_format=args.vendor_format,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
