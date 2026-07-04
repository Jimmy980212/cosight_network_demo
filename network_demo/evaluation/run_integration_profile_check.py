from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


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
DEFAULT_PROFILE_PATH = REPO_ROOT / "network_demo" / "adapters" / "noc_integration_profile.template.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "integration_profile_check.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "integration_profile_check.md"

DATASET_KEYS = (
    "kpi_samples",
    "alarm_events",
    "topology",
    "config_snapshots",
    "tickets",
    "fault_cases",
    "business_impact",
    "action_policy",
)
HANDOFF_RESOURCES = (
    "work_orders",
    "approval_requests",
    "manual_dispatches",
    "automation_dry_run",
    "customer_update",
    "verification_plan",
    "audit_packet",
)
REAL_MODES = {"real", "real_api", "api", "http"}
DATA_MODES = {"synthetic", "json", "local", "real", "real_api", "api", "http"}
HANDOFF_MODES = {"local", "local_json", "outbox", "json", "real", "real_api", "api", "http", "off", "disabled", "none"}
RECEIPT_MODES = {"disabled", "off", "none", "replay", "replay_json", "json", "local_json", "real", "real_api", "api", "http"}
REPLAY_RECEIPT_MODES = {"replay", "replay_json", "json", "local_json"}
PLACEHOLDER_HOST_PARTS = ("example.internal", "example.com", "localhost", "127.0.0.1")
REQUIRED_OPERATIONAL_CONTROLS = {
    "no_inline_secrets": True,
    "allow_synthetic_fallback": False,
    "audit_required": True,
    "ticket_closure_requires_external_receipts": True,
}
HIGH_RISK_ACTION_POLICIES = {"manual_only_or_approval_required", "approval_required", "manual_only"}
ENV_REF_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")


def _as_repo_path(path: Path | str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _env_is_set(env_name: str) -> bool:
    return os.getenv(env_name) not in (None, "")


def _env_ref(env_name: str, path: str, *, has_default: bool = False) -> dict[str, Any]:
    return {
        "name": env_name,
        "path": path,
        "set": _env_is_set(env_name),
        "has_default": has_default,
        "required": not has_default,
    }


def _dedupe_env_refs(refs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: dict[tuple[str, str], dict[str, Any]] = {}
    for ref in refs:
        name = str(ref.get("name") or "").strip()
        path = str(ref.get("path") or "").strip()
        if not name:
            continue
        key = (name, path)
        deduped[key] = ref
    return sorted(deduped.values(), key=lambda item: (item["name"], item["path"]))


def _collect_env_refs(value: Any, path: str) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    if isinstance(value, dict):
        env_name = str(value.get("env") or "").strip()
        if env_name:
            refs.append(_env_ref(env_name, path, has_default="default" in value))
        for key, item in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            if key.endswith("_env") and isinstance(item, str) and item.strip():
                refs.append(_env_ref(item.strip(), child_path))
                continue
            if key == "env":
                continue
            refs.extend(_collect_env_refs(item, child_path))
        return refs
    if isinstance(value, list):
        for index, item in enumerate(value):
            refs.extend(_collect_env_refs(item, f"{path}[{index}]"))
        return refs
    if isinstance(value, str):
        for match in ENV_REF_PATTERN.finditer(value):
            env_name = match.group(1) or match.group(2)
            refs.append(_env_ref(env_name, path))
    return refs


def _resolve_profile_value(value: Any) -> Any:
    if isinstance(value, dict):
        env_name = str(value.get("env") or "").strip()
        if env_name:
            env_value = os.getenv(env_name)
            if env_value not in (None, ""):
                return env_value
            return value.get("default")
        return {key: _resolve_profile_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_resolve_profile_value(item) for item in value]
    if isinstance(value, str):
        return ENV_REF_PATTERN.sub(lambda match: os.getenv(match.group(1) or match.group(2), ""), value)
    return value


def _profile_value(config: dict[str, Any], key: str, default: Any = None) -> Any:
    env_name = str(config.get(f"{key}_env") or "").strip()
    if env_name:
        return os.getenv(env_name, default)
    return _resolve_profile_value(config.get(key, default))


def _value_configured(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, dict):
        if str(value.get("env") or "").strip():
            return True
        return bool(_resolve_profile_value(value))
    if isinstance(value, str):
        return bool(value.strip())
    return bool(value)


def _config_value_configured(config: dict[str, Any], key: str) -> bool:
    return bool(str(config.get(f"{key}_env") or "").strip()) or _value_configured(config.get(key))


def _profile_env_report(profile: dict[str, Any]) -> dict[str, Any]:
    refs = _dedupe_env_refs(_collect_env_refs(profile, "profile"))
    unresolved = [ref for ref in refs if ref.get("required") and not ref.get("set")]
    required_refs = [ref for ref in refs if ref.get("required")]
    optional_refs = [ref for ref in refs if not ref.get("required")]
    return {
        "env_refs": refs,
        "env_ref_names": sorted({ref["name"] for ref in refs}),
        "required_env_ref_names": sorted({ref["name"] for ref in required_refs}),
        "optional_env_ref_names": sorted({ref["name"] for ref in optional_refs}),
        "resolved_env_ref_count": sum(1 for ref in refs if ref.get("set")),
        "unresolved_env_refs": unresolved,
        "unresolved_env_ref_names": sorted({ref["name"] for ref in unresolved}),
    }


def _section(profile: dict[str, Any], name: str, errors: list[str]) -> dict[str, Any]:
    value = profile.get(name, {})
    if value is None:
        return {}
    if not isinstance(value, dict):
        errors.append(f"{name} must be a JSON object.")
        return {}
    return value


def _mode(section: dict[str, Any], default: str) -> str:
    return str(section.get("mode") or default).strip().lower() or default


def _is_real_mode(mode: str) -> bool:
    return mode in REAL_MODES


def _is_replay_mode(mode: str) -> bool:
    return mode in REPLAY_RECEIPT_MODES


def _is_positive_number(value: Any) -> bool:
    try:
        return float(value) > 0
    except (TypeError, ValueError):
        return False


def _is_positive_int(value: Any) -> bool:
    try:
        return int(value) > 0
    except (TypeError, ValueError):
        return False


def _endpoints(config: dict[str, Any], section_name: str, errors: list[str]) -> dict[str, Any]:
    endpoints = config.get("endpoints", {})
    if endpoints is None:
        return {}
    if not isinstance(endpoints, dict):
        errors.append(f"{section_name}.endpoints must be a JSON object when configured.")
        return {}
    return endpoints


def _validate_auth(
    section_name: str,
    config: dict[str, Any],
    production: bool,
    check_env: bool,
    errors: list[str],
    warnings: list[str],
) -> dict[str, Any]:
    auth = config.get("auth", {})
    if auth is None:
        return {"configured": False, "env_refs": []}
    if not isinstance(auth, dict):
        errors.append(f"{section_name}.auth must be a JSON object when configured.")
        return {"configured": False, "env_refs": []}

    headers = auth.get("headers", {})
    if headers is not None and not isinstance(headers, dict):
        errors.append(f"{section_name}.auth.headers must be a JSON object when configured.")

    env_refs: list[str] = []
    for key in ("token_env", "api_key_env"):
        env_name = str(auth.get(key) or "").strip()
        if not env_name:
            continue
        env_refs.append(env_name)

    if auth.get("api_key") and not auth.get("api_key_header"):
        warnings.append(f"{section_name}.auth.api_key is configured without api_key_header; X-API-Key will be assumed.")

    if production:
        for secret_key in ("token", "api_key"):
            if auth.get(secret_key):
                warnings.append(f"{section_name}.auth.{secret_key} is an inline secret; use {secret_key}_env for production.")

    return {"configured": bool(auth), "env_refs": env_refs}


def _configured_endpoint_count(config: dict[str, Any], required_keys: tuple[str, ...], section_name: str, errors: list[str]) -> int:
    endpoints = _endpoints(config, section_name, errors)
    return sum(1 for key in required_keys if _value_configured(endpoints.get(key)))


def _validate_required_endpoints(
    section_name: str,
    config: dict[str, Any],
    required_keys: tuple[str, ...],
    errors: list[str],
) -> dict[str, Any]:
    endpoints = _endpoints(config, section_name, errors)
    missing = [key for key in required_keys if not _value_configured(endpoints.get(key))]
    has_base_url = _config_value_configured(config, "base_url")
    if missing and not has_base_url:
        errors.append(
            f"{section_name} real_api mode needs base_url or explicit endpoints for: {', '.join(missing)}."
        )
    return {
        "base_url_configured": has_base_url,
        "configured_endpoint_count": _configured_endpoint_count(config, required_keys, section_name, errors),
        "missing_explicit_endpoints": missing,
    }


def _validate_timeout(section_name: str, config: dict[str, Any], errors: list[str]) -> None:
    if "timeout_seconds" in config and not _is_positive_number(config.get("timeout_seconds")):
        errors.append(f"{section_name}.timeout_seconds must be greater than 0.")


def _validate_field_mapping(data_sources: dict[str, Any], errors: list[str], warnings: list[str]) -> dict[str, Any]:
    mapping_path_value = _profile_value(data_sources, "field_mapping_path")
    profile_name = str(data_sources.get("field_mapping_profile") or "").strip()
    result = {
        "field_mapping_path": str(mapping_path_value or ""),
        "field_mapping_profile": profile_name,
        "field_mapping_path_exists": False,
        "field_mapping_profile_exists": False,
    }

    if not mapping_path_value:
        if profile_name:
            warnings.append("data_sources.field_mapping_profile is configured without field_mapping_path.")
        return result

    mapping_path = _as_repo_path(str(mapping_path_value))
    result["field_mapping_path"] = str(mapping_path)
    if not mapping_path.exists():
        errors.append(f"data_sources.field_mapping_path does not exist: {mapping_path}.")
        return result
    result["field_mapping_path_exists"] = True

    if not profile_name:
        warnings.append("data_sources.field_mapping_path is configured without field_mapping_profile.")
        return result

    try:
        payload = _load_json(mapping_path)
    except Exception as exc:
        errors.append(f"data_sources.field_mapping_path could not be parsed: {exc}.")
        return result

    profiles = payload.get("profiles") if isinstance(payload, dict) else None
    if not isinstance(profiles, dict):
        errors.append("data_sources.field_mapping_path must contain a profiles object.")
        return result
    if profile_name not in profiles:
        errors.append(f"data_sources.field_mapping_profile '{profile_name}' is not present in {mapping_path}.")
    else:
        result["field_mapping_profile_exists"] = True
    return result


def _all_url_values(config: dict[str, Any], section_name: str, errors: list[str]) -> list[str]:
    values: list[str] = []
    for key in ("base_url", "url"):
        value = str(_profile_value(config, key, "") or "").strip()
        if value:
            values.append(value)
    for value in _endpoints(config, section_name, errors).values():
        resolved = _resolve_profile_value(value)
        if resolved:
            values.append(str(resolved))
    return values


def _warn_placeholder_urls(
    section_name: str,
    config: dict[str, Any],
    production: bool,
    errors: list[str],
    warnings: list[str],
) -> None:
    if not production:
        return
    for value in _all_url_values(config, section_name, errors):
        parsed = urlparse(value)
        host_or_path = parsed.netloc or value
        if any(part in host_or_path for part in PLACEHOLDER_HOST_PARTS):
            warnings.append(f"{section_name} uses placeholder or local URL '{value}' under --production.")


def _warn_non_real_mode(section_name: str, mode: str, production: bool, warnings: list[str]) -> None:
    if production and not _is_real_mode(mode):
        warnings.append(f"{section_name}.mode should be real_api under --production; got '{mode}'.")


def _validate_operational_controls(
    profile: dict[str, Any],
    production: bool,
    errors: list[str],
    warnings: list[str],
) -> dict[str, Any]:
    controls = profile.get("operational_controls", {})
    if controls is None:
        controls = {}
    if not isinstance(controls, dict):
        errors.append("operational_controls must be a JSON object when configured.")
        return {"ok": False, "configured": False, "required_controls": {}}

    required_results: dict[str, dict[str, Any]] = {}
    for key, expected in REQUIRED_OPERATIONAL_CONTROLS.items():
        actual = controls.get(key)
        ok = actual == expected
        required_results[key] = {
            "expected": expected,
            "actual": actual,
            "ok": ok,
        }
        if production and not ok:
            warnings.append(f"operational_controls.{key} should be {json.dumps(expected)} under --production.")

    high_risk_policy = str(controls.get("high_risk_action_policy") or "").strip()
    high_risk_ok = high_risk_policy in HIGH_RISK_ACTION_POLICIES
    if production and not high_risk_ok:
        warnings.append(
            "operational_controls.high_risk_action_policy should keep high-risk actions manual_only or approval_required."
        )

    ok = (not production and not controls) or (all(item["ok"] for item in required_results.values()) and high_risk_ok)
    return {
        "ok": ok,
        "configured": bool(controls),
        "required_controls": required_results,
        "high_risk_action_policy": high_risk_policy,
        "high_risk_action_policy_ok": high_risk_ok,
    }


def _validate_receipt_endpoint(receipt: dict[str, Any], errors: list[str], warnings: list[str]) -> dict[str, Any]:
    url = str(_profile_value(receipt, "url", "") or "").strip()
    endpoints = _endpoints(receipt, "receipt", errors)
    endpoint = str(_resolve_profile_value(endpoints.get("incident_receipts")) or "").strip()
    base_url = str(_profile_value(receipt, "base_url", "") or "").strip()
    configured = (
        _config_value_configured(receipt, "url")
        or _value_configured(endpoints.get("incident_receipts"))
        or _config_value_configured(receipt, "base_url")
    )

    if not configured:
        errors.append("receipt real_api mode needs url, base_url, or endpoints.incident_receipts.")
    for label, value in (("receipt.url", url), ("receipt.endpoints.incident_receipts", endpoint)):
        if value and "{incident_id}" not in value:
            warnings.append(f"{label} should include '{{incident_id}}' so callbacks can be correlated.")

    return {
        "base_url_configured": _config_value_configured(receipt, "base_url"),
        "url_configured": _config_value_configured(receipt, "url"),
        "incident_receipts_endpoint_configured": _value_configured(endpoints.get("incident_receipts")),
        "incident_id_placeholder_present": "{incident_id}" in (url or endpoint or ""),
    }


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# Integration Profile Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- production_ready: `{report.get('production_ready')}`",
        f"- profile_path: `{report.get('profile_path')}`",
        f"- profile_name: `{report.get('profile_name')}`",
        f"- errors: `{report.get('summary', {}).get('errors')}`",
        f"- warnings: `{report.get('summary', {}).get('warnings')}`",
        "",
        "## Sections",
        "",
    ]
    for name, details in report.get("checks", {}).items():
        if name in {"environment", "production_demo_command"}:
            continue
        mode = details.get("mode")
        lines.append(f"- {name}: mode=`{mode}`, ok=`{details.get('ok')}`")

    controls = report.get("checks", {}).get("operational_controls", {})
    if controls:
        lines.extend(["", "## Operational Controls", ""])
        for key, detail in controls.get("required_controls", {}).items():
            if isinstance(detail, dict):
                lines.append(
                    f"- {key}: expected=`{detail.get('expected')}`, "
                    f"actual=`{detail.get('actual')}`, ok=`{detail.get('ok')}`"
                )
            else:
                lines.append(f"- {key}: `{detail}`")
        lines.append(f"- high_risk_action_policy: `{controls.get('high_risk_action_policy')}`")
        lines.append(f"- high_risk_action_policy_ok: `{controls.get('high_risk_action_policy_ok')}`")

    environment = report.get("checks", {}).get("environment", {})
    if environment:
        lines.extend(["", "## Environment References", ""])
        lines.append(f"- env_refs: `{', '.join(environment.get('env_ref_names', [])) or 'none'}`")
        lines.append(f"- required_env_refs: `{', '.join(environment.get('required_env_ref_names', [])) or 'none'}`")
        lines.append(f"- optional_env_refs: `{', '.join(environment.get('optional_env_ref_names', [])) or 'none'}`")
        lines.append(
            "- unresolved_env_refs: "
            f"`{', '.join(environment.get('unresolved_env_ref_names', [])) or 'none'}`"
        )
        for ref in environment.get("unresolved_env_refs", []):
            lines.append(f"- `{ref.get('name')}` required by `{ref.get('path')}`")

    demo_command = report.get("checks", {}).get("production_demo_command", {})
    if demo_command:
        lines.extend(["", "## Production Demo Command", ""])
        lines.append(f"```powershell\n{demo_command.get('command')}\n```")
        env_refs = demo_command.get("requires_env_refs", [])
        lines.append(f"- requires_reachable_endpoints: `{demo_command.get('requires_reachable_endpoints')}`")
        lines.append(f"- requires_env_refs: `{', '.join(env_refs) if env_refs else 'none'}`")
        optional_env_refs = demo_command.get("optional_env_refs", [])
        unresolved_env_refs = demo_command.get("unresolved_env_refs", [])
        lines.append(f"- optional_env_refs: `{', '.join(optional_env_refs) if optional_env_refs else 'none'}`")
        lines.append(f"- unresolved_env_refs: `{', '.join(unresolved_env_refs) if unresolved_env_refs else 'none'}`")

    if report.get("errors"):
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {item}" for item in report["errors"])
    if report.get("warnings"):
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {item}" for item in report["warnings"])

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_check(
    profile_path: Path = DEFAULT_PROFILE_PATH,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    production: bool = False,
    check_env: bool = False,
    fail_on_warnings: bool = False,
) -> dict[str, Any]:
    profile_path = _as_repo_path(profile_path)
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, Any] = {}
    profile: dict[str, Any] = {}

    try:
        payload = _load_json(profile_path)
        if not isinstance(payload, dict):
            errors.append("Profile root must be a JSON object.")
        else:
            profile = payload
    except Exception as exc:
        errors.append(f"Profile could not be loaded: {exc}.")

    env_report = _profile_env_report(profile)
    if production and env_report["unresolved_env_refs"]:
        warnings.append(
            "Production profile has unresolved required environment variables: "
            + ", ".join(env_report["unresolved_env_ref_names"])
            + "."
        )
    if check_env:
        for ref in env_report["unresolved_env_refs"]:
            errors.append(f"{ref['path']} references unset environment variable {ref['name']}.")

    data_sources = _section(profile, "data_sources", errors)
    handoff = _section(profile, "handoff", errors)
    receipt = _section(profile, "receipt", errors)

    data_mode = _mode(data_sources, "synthetic")
    if data_mode not in DATA_MODES:
        errors.append(f"data_sources.mode '{data_mode}' is unsupported.")
    _warn_non_real_mode("data_sources", data_mode, production, warnings)
    data_auth = _validate_auth("data_sources", data_sources, production, check_env, errors, warnings)
    data_endpoint_check = {}
    if _is_real_mode(data_mode):
        data_endpoint_check = _validate_required_endpoints("data_sources", data_sources, DATASET_KEYS, errors)
        if "max_pages" in data_sources and not _is_positive_int(data_sources.get("max_pages")):
            errors.append("data_sources.max_pages must be greater than 0.")
        if data_sources.get("allow_synthetic_fallback") is True and production:
            warnings.append("data_sources.allow_synthetic_fallback is true under --production.")
    _validate_timeout("data_sources", data_sources, errors)
    field_mapping = _validate_field_mapping(data_sources, errors, warnings)
    _warn_placeholder_urls("data_sources", data_sources, production, errors, warnings)
    checks["data_sources"] = {
        "ok": not any(item.startswith("data_sources") for item in errors),
        "mode": data_mode,
        "auth": data_auth,
        "endpoints": data_endpoint_check,
        "field_mapping": field_mapping,
    }

    handoff_mode = _mode(handoff, "local_json")
    if handoff_mode not in HANDOFF_MODES:
        errors.append(f"handoff.mode '{handoff_mode}' is unsupported.")
    _warn_non_real_mode("handoff", handoff_mode, production, warnings)
    handoff_auth = _validate_auth("handoff", handoff, production, check_env, errors, warnings)
    handoff_endpoint_check = {}
    if _is_real_mode(handoff_mode):
        handoff_endpoint_check = _validate_required_endpoints("handoff", handoff, HANDOFF_RESOURCES, errors)
    _validate_timeout("handoff", handoff, errors)
    _warn_placeholder_urls("handoff", handoff, production, errors, warnings)
    checks["handoff"] = {
        "ok": not any(item.startswith("handoff") for item in errors),
        "mode": handoff_mode,
        "auth": handoff_auth,
        "endpoints": handoff_endpoint_check,
    }

    receipt_mode = _mode(receipt, "disabled")
    if receipt_mode not in RECEIPT_MODES:
        errors.append(f"receipt.mode '{receipt_mode}' is unsupported.")
    _warn_non_real_mode("receipt", receipt_mode, production, warnings)
    receipt_auth = _validate_auth("receipt", receipt, production, check_env, errors, warnings)
    receipt_endpoint_check = {}
    if _is_replay_mode(receipt_mode):
        receipt_path = receipt.get("path")
        if receipt_path:
            resolved_receipt_path = _as_repo_path(str(receipt_path))
            if not resolved_receipt_path.exists():
                errors.append(f"receipt.path does not exist: {resolved_receipt_path}.")
            receipt_endpoint_check["path"] = str(resolved_receipt_path)
            receipt_endpoint_check["path_exists"] = resolved_receipt_path.exists()
    if _is_real_mode(receipt_mode):
        receipt_endpoint_check.update(_validate_receipt_endpoint(receipt, errors, warnings))
    _validate_timeout("receipt", receipt, errors)
    _warn_placeholder_urls("receipt", receipt, production, errors, warnings)
    checks["receipt"] = {
        "ok": not any(item.startswith("receipt") for item in errors),
        "mode": receipt_mode,
        "auth": receipt_auth,
        "endpoints": receipt_endpoint_check,
    }
    checks["operational_controls"] = _validate_operational_controls(profile, production, errors, warnings)
    checks["environment"] = env_report
    checks["production_demo_command"] = {
        "command": (
            ".venv\\Scripts\\python.exe -X utf8 network_demo\\run_competition_demo.py "
            f"--data-mode real_api --handoff-mode real_api --receipt-mode real_api --integration-profile {profile_path}"
        ),
        "requires_reachable_endpoints": True,
        "requires_env_refs": env_report["required_env_ref_names"],
        "optional_env_refs": env_report["optional_env_ref_names"],
        "unresolved_env_refs": env_report["unresolved_env_ref_names"],
    }

    status = "failed" if errors or (warnings and fail_on_warnings) else ("warning" if warnings else "ok")
    production_ready = (
        production
        and status == "ok"
        and _is_real_mode(data_mode)
        and _is_real_mode(handoff_mode)
        and _is_real_mode(receipt_mode)
        and checks["operational_controls"].get("ok") is True
        and not env_report["unresolved_env_refs"]
    )
    report = {
        "status": status,
        "production_ready": production_ready,
        "profile_path": str(profile_path),
        "profile_name": profile.get("profile_name"),
        "options": {
            "production": production,
            "check_env": check_env,
            "fail_on_warnings": fail_on_warnings,
        },
        "summary": {"errors": len(errors), "warnings": len(warnings)},
        "unresolved_env_refs": env_report["unresolved_env_ref_names"],
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
    }

    if output_json:
        _write_json(_as_repo_path(output_json), report)
    if output_md:
        _write_markdown(report, _as_repo_path(output_md))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline validation for the network-demo NOC integration profile.")
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE_PATH)
    parser.add_argument("--production", action="store_true", help="Warn on production risks such as placeholders and inline secrets.")
    parser.add_argument("--check-env", action="store_true", help="Require env vars referenced by token_env/api_key_env to be set.")
    parser.add_argument("--fail-on-warnings", action="store_true", help="Exit non-zero when warnings are present.")
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_check(
        profile_path=args.profile,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        production=args.production,
        check_env=args.check_env,
        fail_on_warnings=args.fail_on_warnings,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
