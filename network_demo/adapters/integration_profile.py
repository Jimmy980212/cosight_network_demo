from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse


REPO_ROOT = Path(__file__).resolve().parents[2]


def profile_path() -> Path | None:
    configured = os.getenv("NETWORK_DEMO_INTEGRATION_PROFILE_PATH", "").strip()
    if not configured:
        return None
    path = Path(configured)
    return path if path.is_absolute() else REPO_ROOT / path


def load_integration_profile() -> dict[str, Any]:
    path = profile_path()
    if not path:
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("NETWORK_DEMO_INTEGRATION_PROFILE_PATH must point to a JSON object.")
    return payload


def profile_section(section: str) -> dict[str, Any]:
    value = load_integration_profile().get(section, {})
    return value if isinstance(value, dict) else {}


def profile_value(section: str, key: str, default: Any = None) -> Any:
    config = profile_section(section)
    env_name = str(config.get(f"{key}_env") or "").strip()
    if env_name:
        return os.getenv(env_name, default)
    return resolve_profile_value(config.get(key, default))


def profile_file_path(section: str, key: str) -> Path | None:
    value = profile_value(section, key)
    if not value:
        return None
    path = Path(str(value))
    return path if path.is_absolute() else REPO_ROOT / path


def profile_endpoint_url(section: str, key: str, default_route: str | None = None) -> str | None:
    config = profile_section(section)
    base_url = str(profile_value(section, "base_url", "") or "").strip()
    endpoints = config.get("endpoints", {})
    endpoint = resolve_profile_value(endpoints.get(key)) if isinstance(endpoints, dict) else None
    if endpoint:
        return build_endpoint_url(str(endpoint), base_url)
    if base_url and default_route:
        return build_endpoint_url(default_route, base_url)
    return None


def resolve_profile_value(value: Any) -> Any:
    if isinstance(value, dict):
        env_name = str(value.get("env") or "").strip()
        if env_name:
            env_value = os.getenv(env_name)
            if env_value not in (None, ""):
                return env_value
            return value.get("default")
        return {key: resolve_profile_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_profile_value(item) for item in value]
    if isinstance(value, str):
        return _expand_env_refs(value)
    return value


def _expand_env_refs(value: str) -> str:
    def replace(match: re.Match[str]) -> str:
        env_name = match.group(1) or match.group(2)
        return os.getenv(env_name, "")

    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)", replace, value)


def build_endpoint_url(endpoint: str, base_url: str | None = None) -> str:
    endpoint = str(resolve_profile_value(endpoint) or "").strip()
    if not endpoint:
        return endpoint
    base_url = str(resolve_profile_value(base_url) or "").strip() if base_url else None
    if urlparse(endpoint).scheme:
        return endpoint
    if not base_url:
        return endpoint
    return urljoin(f"{base_url.rstrip('/')}/", endpoint.lstrip("/"))


def profile_auth_headers(section: str, default_api_key_header: str = "X-API-Key") -> dict[str, str]:
    auth = profile_section(section).get("auth", {})
    if not isinstance(auth, dict):
        auth = {}

    headers: dict[str, str] = {}
    configured_headers = auth.get("headers", {})
    if isinstance(configured_headers, dict):
        for key, value in configured_headers.items():
            if value is not None:
                headers[str(key)] = str(resolve_profile_value(value))

    token = _secret_value(auth, "token", "token_env")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    api_key = _secret_value(auth, "api_key", "api_key_env")
    if api_key:
        header_name = str(resolve_profile_value(auth.get("api_key_header") or default_api_key_header or "X-API-Key"))
        headers[header_name] = api_key
    return headers


def profile_bool(section: str, key: str, default: bool) -> bool:
    value = profile_value(section, key, default)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() not in {"0", "false", "no", "off"}
    return bool(value)


def _secret_value(auth: dict[str, Any], value_key: str, env_key: str) -> str:
    env_name = str(auth.get(env_key) or "").strip()
    if env_name:
        return os.getenv(env_name, "").strip()
    return str(auth.get(value_key) or "").strip()
