from __future__ import annotations

import json
import sys
import tempfile
from copy import deepcopy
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

from network_demo.evaluation.run_production_readiness_gate import run_gate
from network_demo.evaluation.run_real_api_profile_check import DEFAULT_PROFILE, run_profile_check
from network_demo.evaluation.run_real_api_sample_onboarding_smoke import (
    SANITIZED_SAMPLE_DIR,
    write_sample_payloads,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "real_api_sample_edge_case_smoke.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "real_api_sample_edge_case_smoke.md"
OPERATOR_VARIANT_PROFILE = "operator_variant_aliases"
REQUIRED_ALIAS_DATASETS = (
    "kpi_samples",
    "alarm_events",
    "topology",
    "config_snapshots",
    "tickets",
    "fault_cases",
    "business_impact",
    "action_policy",
)


def _profile_summary(report: dict[str, Any]) -> dict[str, Any]:
    coverage = report.get("sample_coverage", {})
    failed_datasets = [
        item.get("dataset")
        for item in report.get("datasets", [])
        if isinstance(item, dict) and item.get("status") != "ok"
    ]
    return {
        "status": report.get("status"),
        "production_sample_ready": report.get("production_sample_ready"),
        "sample_dir": SANITIZED_SAMPLE_DIR,
        "missing_files": coverage.get("missing_files", []),
        "dataset_count": report.get("dataset_count"),
        "summary": report.get("summary", {}),
        "quality_summary": report.get("quality_summary", {}),
        "failed_datasets": failed_datasets,
        "precheck_errors": report.get("precheck_errors", []),
    }


def _dataset(report: dict[str, Any], dataset: str) -> dict[str, Any]:
    return next(
        (
            item
            for item in report.get("datasets", [])
            if isinstance(item, dict) and item.get("dataset") == dataset
        ),
        {},
    )


def _vendor_rows(sample_dir: Path, dataset: str, table: str) -> list[dict[str, Any]]:
    payload = json.loads((sample_dir / f"{dataset}.json").read_text(encoding="utf-8"))
    rows = payload.get("result", {}).get("tables", {}).get(table, [])
    if not isinstance(rows, list):
        raise ValueError(f"{dataset}.{table} is not a list.")
    return rows


def _write_vendor_rows(sample_dir: Path, dataset: str, table: str, rows: list[dict[str, Any]]) -> None:
    path = sample_dir / f"{dataset}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload.setdefault("result", {}).setdefault("tables", {})[table] = rows
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _rewrite_kpi_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "kpi_samples.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"records": 0, "baselines": 0}

    for row in tables.get("kpiRecords", []):
        if not isinstance(row, dict):
            continue
        if "sampleTime" in row:
            row["collectTime"] = str(row.pop("sampleTime")).replace(" ", "T")
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        if "siteObjectId" in row:
            row["siteCode"] = row.pop("siteObjectId")
        if "dl_throughput_mbps" in row:
            row["dlThroughputKbps"] = round(float(row.pop("dl_throughput_mbps")) * 1000, 3)
        if "packet_loss_pct" in row:
            row["packetLossRatio"] = round(float(row.pop("packet_loss_pct")) / 100, 6)
        if "backhaul_latency_ms" in row:
            row["backhaulLatencyUs"] = round(float(row.pop("backhaul_latency_ms")) * 1000, 3)
        touched["records"] += 1

    for row in tables.get("kpiBaselines", []):
        if not isinstance(row, dict):
            continue
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        if "dl_throughput_mbps" in row:
            row["dlThroughputKbps"] = round(float(row.pop("dl_throughput_mbps")) * 1000, 3)
        if "backhaul_latency_ms" in row:
            row["backhaulLatencyUs"] = round(float(row.pop("backhaul_latency_ms")) * 1000, 3)
        touched["baselines"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_alarm_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "alarm_events.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"records": 0, "correlation_rules": 0}

    for row in tables.get("activeAlarms", []):
        if not isinstance(row, dict):
            continue
        if "alarmObjectId" in row:
            row["alarmNo"] = row.pop("alarmObjectId")
        if "eventTime" in row:
            row["raisedAt"] = str(row.pop("eventTime")).replace(" ", "T")
        if "clearTime" in row:
            clear_time = row.pop("clearTime")
            row["clearedAt"] = str(clear_time).replace(" ", "T") if clear_time else clear_time
        if "managedElementId" in row:
            row["neName"] = row.pop("managedElementId")
        if "siteObjectId" in row:
            row["siteCode"] = row.pop("siteObjectId")
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        if "severity" in row and isinstance(row["severity"], str):
            row["perceivedSeverity"] = row.pop("severity").upper()
        if "status" in row and isinstance(row["status"], str):
            row["eventStatus"] = row.pop("status").upper()
        touched["records"] += 1

    for row in tables.get("correlationRules", []):
        if not isinstance(row, dict):
            continue
        if "correlationRuleId" in row:
            row["ruleCode"] = row.pop("correlationRuleId")
        touched["correlation_rules"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_topology_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "topology.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"nodes": 0, "links": 0, "service_chains": 0}

    for row in tables.get("cmdbNodes", []):
        if not isinstance(row, dict):
            continue
        if "resourceId" in row:
            row["objectId"] = row.pop("resourceId")
        touched["nodes"] += 1

    for row in tables.get("cmdbLinks", []):
        if not isinstance(row, dict):
            continue
        if "sourceResourceId" in row:
            row["aEndId"] = row.pop("sourceResourceId")
        if "targetResourceId" in row:
            row["zEndId"] = row.pop("targetResourceId")
        touched["links"] += 1

    for row in tables.get("serviceChains", []):
        if not isinstance(row, dict):
            continue
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        touched["service_chains"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_config_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "config_snapshots.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"snapshots": 0, "change_records": 0}

    for row in tables.get("configSnapshots", []):
        if not isinstance(row, dict):
            continue
        if "snapshotObjectId" in row:
            row["snapshotNo"] = row.pop("snapshotObjectId")
        if "sampleTime" in row:
            row["snapshotTime"] = str(row.pop("sampleTime")).replace(" ", "T")
        if "managedElementId" in row:
            row["neName"] = row.pop("managedElementId")
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        touched["snapshots"] += 1

    for row in tables.get("changeOrders", []):
        if not isinstance(row, dict):
            continue
        if "changeOrderId" in row:
            row["changeNo"] = row.pop("changeOrderId")
        if "submitTime" in row:
            row["changeTime"] = str(row.pop("submitTime")).replace(" ", "T")
        if "managedElementId" in row:
            row["neName"] = row.pop("managedElementId")
        if "risk_level" in row and isinstance(row["risk_level"], str):
            row["riskLevel"] = row.pop("risk_level").upper()
        if "status" in row and isinstance(row["status"], str):
            row["changeStatus"] = row.pop("status").upper()
        touched["change_records"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_ticket_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "tickets.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"records": 0}

    for row in tables.get("workOrders", []):
        if not isinstance(row, dict):
            continue
        if "workOrderId" in row:
            row["ticketNo"] = row.pop("workOrderId")
        if "createTime" in row:
            row["createdAt"] = str(row.pop("createTime")).replace(" ", "T")
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        if "related_ne_id" in row:
            row["neName"] = row.pop("related_ne_id")
        if "status" in row and isinstance(row["status"], str):
            row["ticketStatus"] = row.pop("status").upper()
        touched["records"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_fault_case_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "fault_cases.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"records": 0}

    for row in tables.get("knowledgeCases", []):
        if not isinstance(row, dict):
            continue
        if "knowledgeCaseId" in row:
            row["caseNo"] = row.pop("knowledgeCaseId")
        if "root_cause_category" in row:
            row["rootCauseType"] = row.pop("root_cause_category")
        if "root_cause" in row:
            row["causeSummary"] = row.pop("root_cause")
        if "risk_notes" in row:
            row["riskControls"] = row.pop("risk_notes")
        touched["records"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_business_impact_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "business_impact.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"cell_profiles": 0, "priority_policy": 0}

    for row in tables.get("cellBusinessProfiles", []):
        if not isinstance(row, dict):
            continue
        if "cellObjectId" in row:
            row["nci"] = row.pop("cellObjectId")
        if "baseline_active_users" in row:
            row["baselineUsers"] = row.pop("baseline_active_users")
        if "busy_hour_multiplier" in row:
            row["busyHourMultiplier"] = row.pop("busy_hour_multiplier")
        if "vip_user_ratio" in row:
            row["vipUserRatio"] = row.pop("vip_user_ratio")
        if "enterprise_services" in row:
            row["enterpriseServices"] = row.pop("enterprise_services")
        if "sla_profile" in row:
            row["slaProfile"] = row.pop("sla_profile")
        if "customer_segment" in row:
            row["customerSegment"] = row.pop("customer_segment")
        touched["cell_profiles"] += 1

    for row in tables.get("priorityPolicies", []):
        if not isinstance(row, dict):
            continue
        if "priorityCode" in row:
            row["priorityLevel"] = row.pop("priorityCode")
        if "min_affected_users" in row:
            row["minAffectedUsers"] = row.pop("min_affected_users")
        if "min_sla_risk" in row:
            row["minSlaRisk"] = row.pop("min_sla_risk")
        touched["priority_policy"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _rewrite_action_policy_rows_with_operator_aliases(sample_dir: Path) -> dict[str, Any]:
    path = sample_dir / "action_policy.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    tables = payload.get("result", {}).get("tables", {})
    touched = {"action_type_definitions": 0, "maintenance_windows": 0}

    for row in tables.get("actionTypes", []):
        if not isinstance(row, dict):
            continue
        if "actionCode" in row:
            row["actionType"] = row.pop("actionCode")
        if "automation_allowed" in row:
            row["automationAllowed"] = row.pop("automation_allowed")
        if "approval_required" in row:
            row["approvalRequired"] = row.pop("approval_required")
        if "default_risk_level" in row:
            row["defaultRiskLevel"] = row.pop("default_risk_level")
        touched["action_type_definitions"] += 1

    for row in tables.get("maintenanceWindows", []):
        if not isinstance(row, dict):
            continue
        if "maintenanceWindowId" in row:
            row["windowNo"] = row.pop("maintenanceWindowId")
        if "start_time" in row:
            row["startTime"] = str(row.pop("start_time")).replace(" ", "T")
        if "end_time" in row:
            row["endTime"] = str(row.pop("end_time")).replace(" ", "T")
        if "allowed_action_types" in row:
            row["allowedActionTypes"] = row.pop("allowed_action_types")
        if "blocked_action_types" in row:
            row["blockedActionTypes"] = row.pop("blocked_action_types")
        touched["maintenance_windows"] += 1

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return touched


def _gate_sample_summary(report: dict[str, Any]) -> dict[str, Any]:
    sample_check = next(
        (item for item in report.get("checks", []) if item.get("name") == "operator_sample_mapping"),
        {},
    )
    details = sample_check.get("details", {}) if isinstance(sample_check.get("details"), dict) else {}
    return {
        "gate_status": report.get("status"),
        "production_applicable": report.get("production_applicable"),
        "operator_sample_mapping_ok": sample_check.get("ok"),
        "operator_sample_mapping_severity": sample_check.get("severity"),
        "sample_status": details.get("status"),
        "failed_datasets": details.get("failed_datasets", []),
        "missing_files": details.get("missing_files", []),
    }


def _missing_dataset_case(root: Path) -> dict[str, Any]:
    sample_dir = root / "missing_dataset"
    sample_dir.mkdir()
    write_sample_payloads(sample_dir)
    (sample_dir / "kpi_samples.json").unlink()
    report = run_profile_check(
        sample_dir=sample_dir,
        profile=DEFAULT_PROFILE,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    summary = _profile_summary(report)
    ok = report.get("status") == "failed" and "kpi_samples.json" in summary["missing_files"]
    return {
        "case": "missing_dataset_sample",
        "status": "ok" if ok else "failed",
        "expected": "profile check fails and reports kpi_samples.json as missing",
        "profile_check": summary,
    }


def _bad_mapping_case(root: Path) -> tuple[dict[str, Any], Path]:
    sample_dir = root / "bad_mapping"
    sample_dir.mkdir()
    write_sample_payloads(sample_dir)
    (sample_dir / "alarm_events.json").write_text(
        json.dumps(
            {
                "vendor_meta": {"profile": DEFAULT_PROFILE, "dataset": "alarm_events"},
                "result": {"tables": {"unexpected_alarm_rows": [{"bad_field": "ALM-1"}]}},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    report = run_profile_check(
        sample_dir=sample_dir,
        profile=DEFAULT_PROFILE,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    summary = _profile_summary(report)
    ok = report.get("status") == "failed" and "alarm_events" in summary["failed_datasets"]
    return (
        {
            "case": "bad_alarm_mapping",
            "status": "ok" if ok else "failed",
            "expected": "profile check fails when alarm_events payload does not match the mapping profile",
            "profile_check": summary,
        },
        sample_dir,
    )


def _duplicate_record_case(root: Path) -> dict[str, Any]:
    sample_dir = root / "duplicate_record"
    sample_dir.mkdir()
    write_sample_payloads(sample_dir)
    rows = _vendor_rows(sample_dir, "kpi_samples", "kpiRecords")
    rows.insert(1, deepcopy(rows[0]))
    _write_vendor_rows(sample_dir, "kpi_samples", "kpiRecords", rows)
    report = run_profile_check(
        sample_dir=sample_dir,
        profile=DEFAULT_PROFILE,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    summary = _profile_summary(report)
    kpi_dataset = _dataset(report, "kpi_samples")
    quality = kpi_dataset.get("quality_summary", {})
    ok = (
        report.get("status") == "failed"
        and int(quality.get("duplicate_record_count") or 0) >= 1
        and int(summary.get("quality_summary", {}).get("duplicate_records") or 0) >= 1
    )
    return {
        "case": "duplicate_record_quality_warning",
        "status": "ok" if ok else "failed",
        "expected": "profile check fails with fail_on_warnings when duplicate operator records are detected",
        "profile_check": summary,
        "dataset_quality": quality,
    }


def _out_of_order_timestamp_case(root: Path) -> dict[str, Any]:
    sample_dir = root / "out_of_order_timestamp"
    sample_dir.mkdir()
    write_sample_payloads(sample_dir)
    rows = _vendor_rows(sample_dir, "kpi_samples", "kpiRecords")
    first_cell_rows = [row for row in rows if row.get("cellObjectId") == rows[0].get("cellObjectId")]
    if len(first_cell_rows) < 2:
        raise ValueError("Need at least two KPI rows for one cell to build out-of-order case.")
    first_cell_rows[0]["sampleTime"], first_cell_rows[1]["sampleTime"] = (
        first_cell_rows[1]["sampleTime"],
        first_cell_rows[0]["sampleTime"],
    )
    _write_vendor_rows(sample_dir, "kpi_samples", "kpiRecords", rows)
    report = run_profile_check(
        sample_dir=sample_dir,
        profile=DEFAULT_PROFILE,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    summary = _profile_summary(report)
    kpi_dataset = _dataset(report, "kpi_samples")
    quality = kpi_dataset.get("quality_summary", {})
    ok = (
        report.get("status") == "failed"
        and int(quality.get("out_of_order_timestamp_count") or 0) >= 1
        and int(summary.get("quality_summary", {}).get("out_of_order_timestamps") or 0) >= 1
    )
    return {
        "case": "out_of_order_timestamp_quality_warning",
        "status": "ok" if ok else "failed",
        "expected": "profile check fails with fail_on_warnings when time-series samples are out of order",
        "profile_check": summary,
        "dataset_quality": quality,
    }


def _pagination_conflict_case(root: Path) -> dict[str, Any]:
    sample_dir = root / "pagination_conflict"
    sample_dir.mkdir()
    write_sample_payloads(sample_dir)
    path = sample_dir / "tickets.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["_page_conflicts"] = [
        {
            "key": "result.metadata.extract_window",
            "first_value": "2026-06-17T09:00:00Z",
            "later_value": "2026-06-17T09:05:00Z",
        }
    ]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report = run_profile_check(
        sample_dir=sample_dir,
        profile=DEFAULT_PROFILE,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    summary = _profile_summary(report)
    tickets_dataset = _dataset(report, "tickets")
    quality = tickets_dataset.get("quality_summary", {})
    ok = (
        report.get("status") == "failed"
        and int(quality.get("page_conflict_count") or 0) >= 1
        and int(summary.get("quality_summary", {}).get("page_conflicts") or 0) >= 1
    )
    return {
        "case": "pagination_conflict_quality_warning",
        "status": "ok" if ok else "failed",
        "expected": "profile check fails with fail_on_warnings when real_api pagination conflicts are carried in samples",
        "profile_check": summary,
        "dataset_quality": quality,
    }


def _operator_alias_mapping_case(root: Path) -> tuple[dict[str, Any], Path]:
    sample_dir = root / "operator_alias_mapping"
    sample_dir.mkdir()
    write_sample_payloads(sample_dir)
    kpi_aliases = _rewrite_kpi_rows_with_operator_aliases(sample_dir)
    alarm_aliases = _rewrite_alarm_rows_with_operator_aliases(sample_dir)

    report = run_profile_check(
        sample_dir=sample_dir,
        profile=OPERATOR_VARIANT_PROFILE,
        json_output=None,
        markdown_output=None,
        require_external_samples=True,
        fail_on_warnings=True,
    )
    summary = _profile_summary(report)
    kpi_dataset = _dataset(report, "kpi_samples")
    alarm_dataset = _dataset(report, "alarm_events")
    first_kpi = next(
        (
            item
            for item in kpi_dataset.get("collection_checks", {}).get("records", {}).get("quality", {}).get(
                "timestamp_order", {}
            ).get("examples", [])
            if isinstance(item, dict)
        ),
        None,
    )
    ok = (
        report.get("status") == "ok"
        and kpi_dataset.get("status") == "ok"
        and alarm_dataset.get("status") == "ok"
        and summary.get("quality_summary", {}).get("mapping_profile_unmatched") == []
    )
    return (
        {
            "case": "operator_alias_field_mapping",
            "status": "ok" if ok else "failed",
            "expected": "profile check passes when KPI and alarm samples use operator alias fields and unit variants",
            "profile": OPERATOR_VARIANT_PROFILE,
            "alias_rows_touched": {
                "kpi": kpi_aliases,
                "alarm": alarm_aliases,
            },
            "profile_check": summary,
            "dataset_statuses": {
                "kpi_samples": kpi_dataset.get("status"),
                "alarm_events": alarm_dataset.get("status"),
            },
            "timestamp_order_example": first_kpi,
        },
        sample_dir,
    )


def _gate_accepts_operator_alias_case(sample_dir: Path) -> dict[str, Any]:
    gate = run_gate(
        output_json=None,
        output_md=None,
        sample_dir=sample_dir,
        require_sample_dir=True,
        sample_profile=OPERATOR_VARIANT_PROFILE,
        include_sample_smoke_artifacts=False,
    )
    summary = _gate_sample_summary(gate)
    sample_check = next(
        (item for item in gate.get("checks", []) if item.get("name") == "operator_sample_mapping"),
        {},
    )
    contract_check = sample_check.get("details", {}).get("contract_check", {}) if isinstance(sample_check.get("details"), dict) else {}
    ok = (
        gate.get("status") != "failed"
        and summary.get("operator_sample_mapping_ok") is True
        and contract_check.get("status") == "ok"
    )
    return {
        "case": "readiness_gate_accepts_operator_alias_mapping",
        "status": "ok" if ok else "failed",
        "expected": "production readiness gate accepts sanitized operator alias samples for operator_sample_mapping",
        "profile": OPERATOR_VARIANT_PROFILE,
        "readiness_gate": summary,
        "contract_check": {
            "status": contract_check.get("status"),
            "failure_category_counts": contract_check.get("failure_category_counts", {}),
            "warning_category_counts": contract_check.get("warning_category_counts", {}),
        },
    }


def _gate_blocks_bad_mapping_case(sample_dir: Path) -> dict[str, Any]:
    gate = run_gate(
        output_json=None,
        output_md=None,
        sample_dir=sample_dir,
        require_sample_dir=True,
        include_sample_smoke_artifacts=False,
    )
    summary = _gate_sample_summary(gate)
    ok = (
        gate.get("status") == "failed"
        and summary.get("operator_sample_mapping_ok") is False
        and "alarm_events" in summary.get("failed_datasets", [])
    )
    return {
        "case": "readiness_gate_blocks_bad_mapping",
        "status": "ok" if ok else "failed",
        "expected": "production readiness gate fails through operator_sample_mapping",
        "readiness_gate": summary,
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Real API 样例 Edge-Case Smoke",
        "",
        f"- 状态：`{report.get('status')}`",
        f"- Case 数：`{report.get('case_count')}`",
        f"- 失败 case：`{report.get('failed_cases')}`",
        "",
        "## Cases",
        "",
    ]
    for item in report.get("cases", []):
        lines.append(f"- `{item.get('case')}`: `{item.get('status')}` - {item.get('expected')}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_real_api_sample_edges_") as temp_dir:
        root = Path(temp_dir)
        missing_case = _missing_dataset_case(root)
        bad_mapping_case, bad_mapping_dir = _bad_mapping_case(root)
        gate_case = _gate_blocks_bad_mapping_case(bad_mapping_dir)
        alias_case, alias_dir = _operator_alias_mapping_case(root)
        alias_gate_case = _gate_accepts_operator_alias_case(alias_dir)
        duplicate_case = _duplicate_record_case(root)
        out_of_order_case = _out_of_order_timestamp_case(root)
        pagination_case = _pagination_conflict_case(root)

    cases = [
        missing_case,
        bad_mapping_case,
        gate_case,
        alias_case,
        alias_gate_case,
        duplicate_case,
        out_of_order_case,
        pagination_case,
    ]
    failed_cases = [item["case"] for item in cases if item.get("status") != "ok"]
    checks = {
        item["case"]: item.get("status") == "ok"
        for item in cases
    }
    report = {
        "status": "ok" if not failed_cases else "failed",
        "case_count": len(cases),
        "failed_cases": failed_cases,
        "checks": checks,
        "cases": cases,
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
