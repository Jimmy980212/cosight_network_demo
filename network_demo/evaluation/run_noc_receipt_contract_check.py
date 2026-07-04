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

from network_demo.evaluation.operator_onboarding_validation import _scan_payload
from network_demo.evaluation.operator_onboarding_validation import scan_sample_redaction


DEFAULT_SAMPLE_PATH = REPO_ROOT / "network_demo" / "data" / "noc_receipts.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_receipt_contract_check.md"

EXECUTION_READY_VALUES = {
    "executed",
    "observed",
    "closed",
    "verified",
    "complete",
    "completed",
    "success",
    "succeeded",
}
EXECUTION_ALLOWED_VALUES = EXECUTION_READY_VALUES | {
    "timeout",
    "timed_out",
    "expired",
    "sla_timeout",
    "no_response",
    "failed",
    "failure",
    "error",
    "errored",
    "cancelled",
    "canceled",
    "aborted",
    "partial",
    "partially_executed",
    "partial_success",
    "partially_completed",
    "pending",
    "queued",
    "running",
    "in_progress",
    "submitted",
    "accepted",
    "scheduled",
    "delayed",
    "not_executed",
    "blocked",
    "skipped",
}
APPROVAL_READY_VALUES = {"approved", "approve", "pass", "passed", "ok"}
APPROVAL_ALLOWED_VALUES = APPROVAL_READY_VALUES | {
    "rejected",
    "reject",
    "denied",
    "deny",
    "declined",
    "not_approved",
    "needs_evidence",
    "need_evidence",
    "more_evidence",
    "pending_evidence",
    "requires_evidence",
    "supplement_required",
    "supplemental_evidence_required",
}
VERIFICATION_PASS_VALUES = {"pass", "passed", "ok"}
VERIFICATION_ALLOWED_VALUES = VERIFICATION_PASS_VALUES | {"fail", "failed", "ng", "not_ok"}

CONTRACT_SPEC = {
    "schema_version": "1.0",
    "payload_shapes": [
        "single incident object",
        "object with receipts[] incident list",
        "list of incident objects",
    ],
    "incident_required_fields": ["incident_id"],
    "incident_recommended_fields": ["source_system", "captured_at"],
    "collections": {
        "work_order_receipts": {
            "required": True,
            "min_records": 1,
            "required_fields": [
                "receipt_id",
                "work_order_id",
                "external_ticket_id",
                "owner_acknowledgement",
            ],
            "any_of": [["status", "execution_status"]],
            "state_field": "execution_status or status",
            "allowed_states": sorted(EXECUTION_ALLOWED_VALUES),
        },
        "approval_receipts": {
            "required": True,
            "min_records": 0,
            "required_fields": ["receipt_id", "approval_id", "work_order_id", "decision"],
            "any_of": [],
            "state_field": "decision",
            "allowed_states": sorted(APPROVAL_ALLOWED_VALUES),
        },
        "verification_receipts": {
            "required": True,
            "min_records": 0,
            "required_fields": [
                "receipt_id",
                "result_state",
                "collected_at",
                "source_system",
                "evidence_refs",
            ],
            "any_of": [["checkpoint_id", "verification_result_id"]],
            "state_field": "result_state",
            "allowed_states": sorted(VERIFICATION_ALLOWED_VALUES),
        },
    },
    "closeout_ready_rules": [
        "at least one work_order_receipt is present",
        "at least one verification_receipt is present",
        "all approval decisions are approved/pass/ok",
        "all work-order execution states are executed/observed/closed/verified/complete",
        "all work-order receipts include owner_acknowledgement=true",
        "all verification result_state values are pass/passed/ok",
    ],
    "redaction_rules": [
        "No credentials, tokens, cookies, API keys, or secret-like fields.",
        "No raw customer identifiers, mobile numbers, emails, URLs, IPv4/IPv6 addresses, MAC addresses, IMSI, IMEI, ICCID, or MSISDN.",
        "Use stable synthetic IDs for incidents, tickets, work orders, approvals, and evidence refs.",
    ],
}


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _value_present(payload: dict[str, Any], key: str) -> bool:
    if key not in payload:
        return False
    value = payload.get(key)
    if value is None:
        return False
    if isinstance(value, str) and not value.strip():
        return False
    return True


def _state(value: Any) -> str:
    return str(value or "").strip().lower()


def _receipt_payloads(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict) and isinstance(payload.get("receipts"), list):
        return [item for item in payload["receipts"] if isinstance(item, dict)]
    if isinstance(payload, dict) and payload.get("incident_id"):
        return [payload]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def _field_errors(record: dict[str, Any], required_fields: list[str], any_of: list[list[str]]) -> list[str]:
    errors = [f"{field}_missing" for field in required_fields if not _value_present(record, field)]
    for options in any_of:
        if not any(_value_present(record, option) for option in options):
            errors.append("one_of_" + "_or_".join(options) + "_required")
    return errors


def _validate_work_order(record: dict[str, Any]) -> list[str]:
    errors = _field_errors(
        record,
        CONTRACT_SPEC["collections"]["work_order_receipts"]["required_fields"],
        CONTRACT_SPEC["collections"]["work_order_receipts"]["any_of"],
    )
    execution_state = _state(record.get("execution_status") or record.get("status"))
    if execution_state and execution_state not in EXECUTION_ALLOWED_VALUES:
        errors.append(f"unsupported_execution_state:{execution_state}")
    if "owner_acknowledgement" in record and not isinstance(record.get("owner_acknowledgement"), bool):
        errors.append("owner_acknowledgement_must_be_boolean")
    return errors


def _validate_approval(record: dict[str, Any]) -> list[str]:
    errors = _field_errors(
        record,
        CONTRACT_SPEC["collections"]["approval_receipts"]["required_fields"],
        CONTRACT_SPEC["collections"]["approval_receipts"]["any_of"],
    )
    decision = _state(record.get("decision"))
    if decision and decision not in APPROVAL_ALLOWED_VALUES:
        errors.append(f"unsupported_approval_decision:{decision}")
    return errors


def _validate_verification(record: dict[str, Any]) -> list[str]:
    errors = _field_errors(
        record,
        CONTRACT_SPEC["collections"]["verification_receipts"]["required_fields"],
        CONTRACT_SPEC["collections"]["verification_receipts"]["any_of"],
    )
    result_state = _state(record.get("result_state"))
    if result_state and result_state not in VERIFICATION_ALLOWED_VALUES:
        errors.append(f"unsupported_verification_result_state:{result_state}")
    if "evidence_refs" in record and not isinstance(record.get("evidence_refs"), list):
        errors.append("evidence_refs_must_be_list")
    return errors


def _collection_validator(name: str):
    if name == "work_order_receipts":
        return _validate_work_order
    if name == "approval_receipts":
        return _validate_approval
    if name == "verification_receipts":
        return _validate_verification
    raise ValueError(f"Unsupported receipt collection: {name}")


def _validate_collection(incident: dict[str, Any], name: str, spec: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    value = incident.get(name)
    if value is None:
        if spec.get("required"):
            errors.append("collection_missing")
        return {
            "name": name,
            "status": "failed" if errors else "skipped",
            "present": False,
            "record_count": 0,
            "errors": errors,
            "warnings": warnings,
        }
    if not isinstance(value, list):
        return {
            "name": name,
            "status": "failed",
            "present": True,
            "record_count": 0,
            "errors": ["collection_must_be_list"],
            "warnings": warnings,
        }
    if len(value) < int(spec.get("min_records") or 0):
        errors.append("collection_below_min_records")
    validator = _collection_validator(name)
    record_errors = []
    non_object_count = 0
    for index, record in enumerate(value):
        if not isinstance(record, dict):
            non_object_count += 1
            record_errors.append({"index": index, "errors": ["record_must_be_object"]})
            continue
        errors_for_record = validator(record)
        if errors_for_record:
            record_errors.append({"index": index, "errors": errors_for_record})
    if non_object_count:
        errors.append("collection_contains_non_object_records")
    if record_errors:
        errors.append("record_contract_mismatch")
    return {
        "name": name,
        "status": "ok" if not errors else "failed",
        "present": True,
        "record_count": len([item for item in value if isinstance(item, dict)]),
        "record_errors": record_errors,
        "errors": errors,
        "warnings": warnings,
    }


def _incident_closeout_ready(incident: dict[str, Any]) -> tuple[bool, list[str]]:
    blockers: list[str] = []
    work_orders = [item for item in incident.get("work_order_receipts", []) if isinstance(item, dict)]
    approvals = [item for item in incident.get("approval_receipts", []) if isinstance(item, dict)]
    verifications = [item for item in incident.get("verification_receipts", []) if isinstance(item, dict)]
    if not work_orders:
        blockers.append("work_order_receipts_missing")
    if not verifications:
        blockers.append("verification_receipts_missing")
    for record in approvals:
        if _state(record.get("decision")) not in APPROVAL_READY_VALUES:
            blockers.append("approval_not_approved")
            break
    for record in work_orders:
        execution_state = _state(record.get("execution_status") or record.get("status"))
        if execution_state not in EXECUTION_READY_VALUES:
            blockers.append("execution_not_complete")
            break
        if record.get("owner_acknowledgement") is not True:
            blockers.append("owner_acknowledgement_missing")
            break
    for record in verifications:
        if _state(record.get("result_state")) not in VERIFICATION_PASS_VALUES:
            blockers.append("verification_not_passed")
            break
    return not blockers, list(dict.fromkeys(blockers))


def _validate_incident(incident: dict[str, Any], index: int) -> dict[str, Any]:
    errors = [
        f"{field}_missing"
        for field in CONTRACT_SPEC["incident_required_fields"]
        if not _value_present(incident, field)
    ]
    warnings = [
        f"{field}_missing"
        for field in CONTRACT_SPEC["incident_recommended_fields"]
        if not _value_present(incident, field)
    ]
    collection_results = [
        _validate_collection(incident, name, spec)
        for name, spec in CONTRACT_SPEC["collections"].items()
    ]
    if any(item.get("status") == "failed" for item in collection_results):
        errors.append("collection_contract_mismatch")
    closeout_ready, closeout_blockers = _incident_closeout_ready(incident)
    return {
        "index": index,
        "incident_id": incident.get("incident_id"),
        "status": "ok" if not errors else "failed",
        "closeout_ready": closeout_ready,
        "closeout_blockers": closeout_blockers,
        "collections": collection_results,
        "errors": errors,
        "warnings": warnings,
    }


def _redaction_result(sample_path: Path, require_redaction: bool) -> dict[str, Any]:
    if sample_path.is_dir():
        return scan_sample_redaction(sample_path, require_redaction)
    if not sample_path.is_file():
        return {
            "status": "missing" if require_redaction else "skipped",
            "ready": not require_redaction,
            "sample_path": str(sample_path),
            "files_scanned": 0,
            "finding_count": 0,
            "findings": [],
            "errors": ["sample_path_missing"] if require_redaction else [],
        }
    findings: list[dict[str, str]] = []
    errors: list[str] = []
    try:
        _scan_payload(_load_json(sample_path), sample_path.name, findings)
    except Exception as exc:
        errors.append(f"{sample_path.name}: {exc}")
    ready = not findings and not errors
    return {
        "status": "ok" if ready else "failed",
        "ready": ready,
        "sample_path": str(sample_path),
        "files_scanned": 1,
        "finding_count": len(findings),
        "findings": findings,
        "errors": errors,
    }


def _load_sample(sample_path: Path) -> tuple[Any, list[str]]:
    if not sample_path.exists():
        return None, ["sample_path_missing"]
    if sample_path.is_dir():
        candidates = [
            sample_path / "noc_receipts.json",
            sample_path / "incident_receipts.json",
            sample_path / "receipt_payload.json",
        ]
        sample_file = next((path for path in candidates if path.is_file()), None)
        if not sample_file:
            return None, ["receipt_sample_file_missing"]
        sample_path = sample_file
    try:
        return _load_json(sample_path), []
    except Exception as exc:
        return None, [f"sample_load_failed: {exc}"]


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Receipt Contract Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- contract_ready: `{report.get('contract_ready')}`",
        f"- closeout_ready: `{report.get('closeout_ready')}`",
        f"- incident_count: `{report.get('summary', {}).get('incident_count')}`",
        f"- failed_incidents: `{report.get('summary', {}).get('failed_incidents')}`",
        f"- closeout_blocked_incidents: `{report.get('summary', {}).get('closeout_blocked_incidents')}`",
        "",
        "## Redaction",
        "",
        f"- status: `{report.get('redaction', {}).get('status')}`",
        f"- finding_count: `{report.get('redaction', {}).get('finding_count')}`",
        "",
        "## Incidents",
        "",
    ]
    for item in report.get("incidents", []):
        lines.append(
            f"- `{item.get('incident_id')}` status=`{item.get('status')}` "
            f"closeout_ready=`{item.get('closeout_ready')}` blockers=`{item.get('closeout_blockers')}`"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_contract_check(
    sample_path: Path = DEFAULT_SAMPLE_PATH,
    require_redaction: bool = False,
    require_closeout_ready: bool = False,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
) -> dict[str, Any]:
    payload, load_errors = _load_sample(sample_path)
    incidents = _receipt_payloads(payload) if not load_errors else []
    incident_results = [_validate_incident(incident, index) for index, incident in enumerate(incidents)]
    top_level_errors = list(load_errors)
    if not load_errors and not incidents:
        top_level_errors.append("no_incident_receipts_found")

    failed_incidents = [item for item in incident_results if item.get("status") != "ok"]
    closeout_blocked = [item for item in incident_results if item.get("closeout_ready") is not True]
    redaction = _redaction_result(sample_path, require_redaction)
    if require_redaction and redaction.get("ready") is not True:
        top_level_errors.append("redaction_scan_failed")
    if require_closeout_ready and closeout_blocked:
        top_level_errors.append("closeout_ready_required_but_blocked")

    contract_ready = not top_level_errors and not failed_incidents
    closeout_ready = contract_ready and bool(incident_results) and not closeout_blocked
    report = {
        "status": "ok" if contract_ready and (not require_closeout_ready or closeout_ready) else "failed",
        "contract_ready": contract_ready,
        "closeout_ready": closeout_ready,
        "require_redaction": require_redaction,
        "require_closeout_ready": require_closeout_ready,
        "sample_path": str(sample_path),
        "summary": {
            "incident_count": len(incident_results),
            "failed_incidents": len(failed_incidents),
            "closeout_ready_incidents": len([item for item in incident_results if item.get("closeout_ready") is True]),
            "closeout_blocked_incidents": len(closeout_blocked),
            "top_level_errors": len(top_level_errors),
        },
        "top_level_errors": top_level_errors,
        "redaction": redaction,
        "incidents": incident_results,
        "contract_spec": CONTRACT_SPEC,
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate external NOC receipt samples against the closeout contract.")
    parser.add_argument("--sample-path", type=Path, default=DEFAULT_SAMPLE_PATH)
    parser.add_argument("--require-redaction", action="store_true")
    parser.add_argument("--require-closeout-ready", action="store_true")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_contract_check(
        sample_path=args.sample_path,
        require_redaction=args.require_redaction,
        require_closeout_ready=args.require_closeout_ready,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
