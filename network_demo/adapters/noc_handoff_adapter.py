from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Any

from network_demo.adapters.integration_profile import (
    build_endpoint_url,
    profile_auth_headers,
    profile_endpoint_url,
    profile_file_path,
    profile_value,
)
from network_demo.runtime_paths import runtime_docs_dir


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTBOX_ROOT = runtime_docs_dir() / "noc_handoff_outbox"


RESOURCE_DEFINITIONS = (
    {
        "name": "work_orders",
        "handoff_key": "work_order_drafts",
        "filename": "work_orders.json",
        "route": "/work-orders",
        "env": "NETWORK_DEMO_HANDOFF_WORK_ORDER_URL",
    },
    {
        "name": "approval_requests",
        "handoff_key": "approval_requests",
        "filename": "approval_requests.json",
        "route": "/approval-requests",
        "env": "NETWORK_DEMO_HANDOFF_APPROVAL_URL",
    },
    {
        "name": "manual_dispatches",
        "handoff_key": "manual_dispatches",
        "filename": "manual_dispatches.json",
        "route": "/manual-dispatches",
        "env": "NETWORK_DEMO_HANDOFF_MANUAL_DISPATCH_URL",
    },
    {
        "name": "automation_dry_run",
        "handoff_key": "automation_dry_run",
        "filename": "automation_dry_run.json",
        "route": "/automation-dry-run",
        "env": "NETWORK_DEMO_HANDOFF_AUTOMATION_DRY_RUN_URL",
    },
    {
        "name": "customer_update",
        "handoff_key": "customer_update",
        "filename": "customer_update.json",
        "route": "/customer-updates",
        "env": "NETWORK_DEMO_HANDOFF_CUSTOMER_UPDATE_URL",
    },
    {
        "name": "verification_plan",
        "handoff_key": "verification_plan",
        "filename": "verification_plan.json",
        "route": "/verification-plans",
        "env": "NETWORK_DEMO_HANDOFF_VERIFICATION_PLAN_URL",
    },
    {
        "name": "audit_packet",
        "handoff_key": "audit_packet",
        "filename": "audit_packet.json",
        "route": "/audit-packets",
        "env": "NETWORK_DEMO_HANDOFF_AUDIT_PACKET_URL",
    },
)


def get_handoff_mode() -> str:
    configured = os.getenv("NETWORK_DEMO_HANDOFF_MODE", "").strip().lower()
    if configured:
        return configured
    return str(profile_value("handoff", "mode", "local_json")).strip().lower() or "local_json"


def submit_noc_handoff(
    noc_handoff: dict[str, Any],
    outbox_root: Path | None = None,
) -> dict[str, Any]:
    """Submit a NOC handoff package to a local outbox or an HTTP handoff API."""

    mode = get_handoff_mode()
    if mode in {"off", "disabled", "none"}:
        return {
            "mode": mode,
            "status": "skipped",
            "submitted_count": 0,
            "failed_count": 0,
            "results": [],
            "reason": "NETWORK_DEMO_HANDOFF_MODE disabled outbound handoff.",
        }
    if mode in {"local", "local_json", "outbox", "json"}:
        return _submit_local_json(noc_handoff, outbox_root or _outbox_root())
    if mode in {"real", "real_api", "api", "http"}:
        return _submit_real_api(noc_handoff)
    raise ValueError("Unsupported NETWORK_DEMO_HANDOFF_MODE. Use local_json, real_api, or disabled.")


def _outbox_root() -> Path:
    configured = os.getenv("NETWORK_DEMO_HANDOFF_OUTBOX_DIR", "").strip()
    if configured:
        return Path(configured)
    return profile_file_path("handoff", "outbox_dir") or DEFAULT_OUTBOX_ROOT


def _submit_local_json(noc_handoff: dict[str, Any], outbox_root: Path) -> dict[str, Any]:
    incident_id = _incident_id(noc_handoff)
    outbox_dir = outbox_root / _safe_path_part(incident_id)
    outbox_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    submitted_count = 0
    for definition in RESOURCE_DEFINITIONS:
        value = noc_handoff.get(definition["handoff_key"])
        count = _item_count(value)
        path = outbox_dir / str(definition["filename"])
        _write_json(path, value or ([] if definition["name"].endswith("s") else {}))
        submitted_count += count
        results.append(
            {
                "resource": definition["name"],
                "status": "ok",
                "count": count,
                "path": str(path),
            }
        )

    summary_path = outbox_dir / "submission_summary.json"
    submission = {
        "mode": "local_json",
        "status": "ok",
        "incident_id": incident_id,
        "submitted_count": submitted_count,
        "failed_count": 0,
        "outbox_dir": str(outbox_dir),
        "summary_path": str(summary_path),
        "results": results,
    }
    _write_json(summary_path, submission)
    return submission


def _submit_real_api(noc_handoff: dict[str, Any]) -> dict[str, Any]:
    incident_id = _incident_id(noc_handoff)
    results: list[dict[str, Any]] = []
    submitted_count = 0
    failed_count = 0

    for definition in RESOURCE_DEFINITIONS:
        value = noc_handoff.get(definition["handoff_key"])
        items = _as_items(value)
        count = len(items)
        endpoint = _endpoint_for(definition)
        if count == 0:
            results.append({"resource": definition["name"], "status": "skipped", "count": 0, "endpoint": endpoint})
            continue
        if not endpoint:
            failed_count += count
            results.append(
                {
                    "resource": definition["name"],
                    "status": "failed",
                    "count": count,
                    "error": "Handoff endpoint is not configured.",
                }
            )
            continue

        payload = {
            "incident_summary": noc_handoff.get("incident_summary", {}),
            "resource": definition["name"],
            "record_count": count,
            "items": items,
        }
        try:
            response_payload = _post_json(endpoint, payload)
            accepted_count = int(response_payload.get("received_count", count) or count)
            submitted_count += count
            results.append(
                {
                    "resource": definition["name"],
                    "status": "ok",
                    "count": count,
                    "accepted_count": accepted_count,
                    "endpoint": endpoint,
                    "response": response_payload,
                }
            )
        except Exception as exc:
            failed_count += count
            results.append(
                {
                    "resource": definition["name"],
                    "status": "failed",
                    "count": count,
                    "endpoint": endpoint,
                    "error": str(exc),
                }
            )

    return {
        "mode": "real_api",
        "status": _submission_status(submitted_count, failed_count),
        "incident_id": incident_id,
        "submitted_count": submitted_count,
        "failed_count": failed_count,
        "endpoint_count": sum(1 for item in results if item.get("endpoint")),
        "results": results,
    }


def _endpoint_for(definition: dict[str, Any]) -> str | None:
    configured = os.getenv(str(definition["env"]), "").strip()
    if configured:
        return configured
    base_url = os.getenv("NETWORK_DEMO_HANDOFF_BASE_URL", "").strip() or str(profile_value("handoff", "base_url", "")).strip()
    endpoint = profile_endpoint_url("handoff", str(definition["name"]))
    if endpoint:
        return build_endpoint_url(endpoint, base_url)
    if not base_url:
        return None
    return f"{base_url.rstrip('/')}{definition['route']}"


def _post_json(endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(endpoint, data=body, method="POST")
    request.add_header("Content-Type", "application/json; charset=utf-8")
    request.add_header("Accept", "application/json")
    _add_headers(request)
    timeout = float(
        os.getenv("NETWORK_DEMO_HANDOFF_TIMEOUT_SECONDS", "").strip()
        or profile_value("handoff", "timeout_seconds", "5")
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        text = response.read().decode("utf-8")
    if not text:
        return {}
    payload = json.loads(text)
    if not isinstance(payload, dict):
        raise ValueError("Handoff API response must be a JSON object.")
    return payload


def _add_headers(request: urllib.request.Request) -> None:
    for key, value in profile_auth_headers("handoff").items():
        request.add_header(key, value)
    token = os.getenv("NETWORK_DEMO_HANDOFF_TOKEN", "").strip()
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    api_key = os.getenv("NETWORK_DEMO_HANDOFF_API_KEY", "").strip()
    if api_key:
        header_name = os.getenv("NETWORK_DEMO_HANDOFF_API_KEY_HEADER", "X-API-Key").strip() or "X-API-Key"
        request.add_header(header_name, api_key)
    custom_headers = os.getenv("NETWORK_DEMO_HANDOFF_HEADERS_JSON", "").strip()
    if custom_headers:
        headers = json.loads(custom_headers)
        if not isinstance(headers, dict):
            raise ValueError("NETWORK_DEMO_HANDOFF_HEADERS_JSON must be a JSON object.")
        for key, value in headers.items():
            if value is not None:
                request.add_header(str(key), str(value))


def _incident_id(noc_handoff: dict[str, Any]) -> str:
    incident_id = noc_handoff.get("incident_summary", {}).get("incident_id")
    if incident_id:
        return str(incident_id)
    scenario_id = noc_handoff.get("incident_summary", {}).get("scenario_id")
    return f"INC-{_safe_path_part(str(scenario_id or 'UNKNOWN')).upper()}"


def _safe_path_part(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9_.-]+", "-", value.strip())
    return text.strip("-") or "UNKNOWN"


def _as_items(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict) and value:
        return [value]
    return []


def _item_count(value: Any) -> int:
    return len(_as_items(value))


def _submission_status(submitted_count: int, failed_count: int) -> str:
    if failed_count == 0:
        return "ok"
    if submitted_count:
        return "partial"
    return "failed"


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
