from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Any

from network_demo.adapters.base import DataSourceMetadata
from network_demo.adapters.field_mapping import normalize_real_api_payload
from network_demo.adapters.fallback_json_adapter import SyntheticJsonAdapter, attach_source_metadata
from network_demo.adapters.integration_profile import (
    build_endpoint_url,
    profile_auth_headers,
    profile_bool,
    profile_endpoint_url,
    profile_value,
)


class HttpJsonDataAdapter:
    def __init__(self) -> None:
        self.fallback = SyntheticJsonAdapter()

    def load_dataset(self, filename: str, data_dir: Path) -> dict[str, Any]:
        endpoint = self._endpoint_for(filename)
        if not endpoint:
            return self._fallback(filename, data_dir, "real_api endpoint is not configured.", None)

        try:
            raw_payload, fetch_diagnostics = self._fetch(endpoint)
            payload = normalize_real_api_payload(Path(filename).stem, raw_payload)
            metadata = DataSourceMetadata(
                mode="real_api",
                source_system=os.getenv("NETWORK_DEMO_REAL_API_SOURCE_SYSTEM", "").strip()
                or str(profile_value("data_sources", "source_system", "oss_nms_api")),
                dataset=Path(filename).stem,
                endpoint=endpoint,
                page_count=fetch_diagnostics.get("page_count"),
                request_attempts=fetch_diagnostics.get("request_attempts"),
                retry_count=fetch_diagnostics.get("retry_count"),
                fetch_diagnostics=fetch_diagnostics,
            )
            return attach_source_metadata(payload, metadata)
        except Exception as exc:
            if self._allow_fallback():
                return self._fallback(filename, data_dir, str(exc), endpoint)
            raise

    def _endpoint_for(self, filename: str) -> str | None:
        stem = Path(filename).stem
        env_key = "NETWORK_DEMO_" + re.sub(r"[^A-Z0-9]+", "_", stem.upper()) + "_URL"
        if os.getenv(env_key):
            return os.environ[env_key].strip()

        base_url = os.getenv("NETWORK_DEMO_REAL_API_BASE_URL", "").strip() or str(
            profile_value("data_sources", "base_url", "")
        ).strip()
        profile_endpoint = profile_endpoint_url("data_sources", stem)
        if profile_endpoint:
            return build_endpoint_url(profile_endpoint, base_url)
        profile_endpoint = profile_endpoint_url("data_sources", filename)
        if profile_endpoint:
            return build_endpoint_url(profile_endpoint, base_url)

        base_url = os.getenv("NETWORK_DEMO_REAL_API_BASE_URL", "").strip()
        if not base_url:
            base_url = str(profile_value("data_sources", "base_url", "")).strip()
        if not base_url:
            return None
        return f"{base_url.rstrip('/')}/datasets/{filename}"

    def _fetch(self, endpoint: str) -> tuple[dict[str, Any], dict[str, Any]]:
        pages: list[dict[str, Any]] = []
        next_url: str | None = endpoint
        max_pages = int(os.getenv("NETWORK_DEMO_REAL_API_MAX_PAGES", "").strip() or profile_value("data_sources", "max_pages", "20"))
        diagnostics: dict[str, Any] = {
            "start_endpoint": endpoint,
            "page_count": 0,
            "request_attempts": 0,
            "retry_count": 0,
            "pages": [],
        }

        while next_url:
            if len(pages) >= max_pages:
                raise RuntimeError(f"real_api pagination exceeded NETWORK_DEMO_REAL_API_MAX_PAGES={max_pages}.")
            payload, request_diagnostics = self._fetch_json(next_url)
            page_data, next_page = self._extract_page(payload, next_url)
            pages.append(page_data)
            diagnostics["request_attempts"] += int(request_diagnostics.get("attempts") or 0)
            diagnostics["retry_count"] += int(request_diagnostics.get("retries") or 0)
            diagnostics["pages"].append(
                {
                    "url": next_url,
                    "attempts": request_diagnostics.get("attempts"),
                    "retries": request_diagnostics.get("retries"),
                    "status_code": request_diagnostics.get("status_code"),
                    "next_page": next_page,
                }
            )
            next_url = next_page

        diagnostics["page_count"] = len(pages)
        return self._merge_pages(pages), diagnostics

    def _fetch_json(self, endpoint: str) -> tuple[dict[str, Any], dict[str, Any]]:
        timeout = float(
            os.getenv("NETWORK_DEMO_REAL_API_TIMEOUT_SECONDS", "").strip()
            or profile_value("data_sources", "timeout_seconds", "5")
        )
        max_retries = int(
            os.getenv("NETWORK_DEMO_REAL_API_MAX_RETRIES", "").strip()
            or profile_value("data_sources", "max_retries", "1")
        )
        retry_statuses = self._retry_statuses()
        errors: list[dict[str, Any]] = []
        for attempt in range(1, max_retries + 2):
            request = urllib.request.Request(endpoint)
            self._add_headers(request)
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                    status_code = getattr(response, "status", None)
                if not isinstance(payload, dict):
                    raise ValueError("real_api response must be a JSON object or an object with a data object.")
                return payload, {
                    "attempts": attempt,
                    "retries": attempt - 1,
                    "status_code": status_code,
                    "errors": errors,
                }
            except urllib.error.HTTPError as exc:
                errors.append(
                    {
                        "attempt": attempt,
                        "kind": "http_error",
                        "status_code": exc.code,
                        "reason": str(exc.reason),
                    }
                )
                if exc.code not in retry_statuses or attempt > max_retries:
                    raise RuntimeError(
                        f"real_api request failed after {attempt} attempt(s): HTTP {exc.code} {exc.reason}"
                    ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                errors.append(
                    {
                        "attempt": attempt,
                        "kind": type(exc).__name__,
                        "reason": str(exc),
                    }
                )
                if attempt > max_retries:
                    raise RuntimeError(
                        f"real_api request failed after {attempt} attempt(s): {exc}"
                    ) from exc
            except Exception as exc:
                errors.append(
                    {
                        "attempt": attempt,
                        "kind": type(exc).__name__,
                        "reason": str(exc),
                    }
                )
                raise
        raise RuntimeError(f"real_api request failed after {max_retries + 1} attempt(s).")

    def _retry_statuses(self) -> set[int]:
        configured = str(
            os.getenv("NETWORK_DEMO_REAL_API_RETRY_STATUS_CODES", "").strip()
            or profile_value("data_sources", "retry_status_codes", "408,429,500,502,503,504")
        )
        statuses: set[int] = set()
        for item in configured.split(","):
            item = item.strip()
            if not item:
                continue
            try:
                statuses.add(int(item))
            except ValueError:
                continue
        return statuses

    def _add_headers(self, request: urllib.request.Request) -> None:
        for key, value in profile_auth_headers("data_sources").items():
            request.add_header(key, value)
        token = os.getenv("NETWORK_DEMO_REAL_API_TOKEN", "").strip()
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        api_key = os.getenv("NETWORK_DEMO_REAL_API_API_KEY", "").strip()
        if api_key:
            header_name = os.getenv("NETWORK_DEMO_REAL_API_API_KEY_HEADER", "X-API-Key").strip() or "X-API-Key"
            request.add_header(header_name, api_key)
        custom_headers = os.getenv("NETWORK_DEMO_REAL_API_HEADERS_JSON", "").strip()
        if custom_headers:
            headers = json.loads(custom_headers)
            if not isinstance(headers, dict):
                raise ValueError("NETWORK_DEMO_REAL_API_HEADERS_JSON must be a JSON object.")
            for key, value in headers.items():
                if value is not None:
                    request.add_header(str(key), str(value))
        request.add_header("Accept", "application/json")

    def _extract_page(self, payload: dict[str, Any], current_url: str) -> tuple[dict[str, Any], str | None]:
        if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            page_data = payload["data"]
        else:
            page_data = {
                key: value
                for key, value in payload.items()
                if key not in {"next", "next_page", "next_url", "pagination", "links"}
            }
        next_page = self._next_page(payload)
        if next_page:
            next_page = urllib.parse.urljoin(current_url, str(next_page))
        return page_data, next_page

    def _next_page(self, payload: dict[str, Any]) -> str | None:
        for key in ("next_page", "next_url", "next"):
            value = payload.get(key)
            if value:
                return str(value)
        pagination = payload.get("pagination")
        if isinstance(pagination, dict):
            for key in ("next_page", "next_url", "next"):
                value = pagination.get(key)
                if value:
                    return str(value)
        links = payload.get("links")
        if isinstance(links, dict) and links.get("next"):
            return str(links["next"])
        return None

    def _merge_pages(self, pages: list[dict[str, Any]]) -> dict[str, Any]:
        if not pages:
            return {}
        merged = deepcopy(pages[0])
        for page in pages[1:]:
            self._merge_dicts(merged, page)
        return merged

    def _merge_dicts(self, target: dict[str, Any], update: dict[str, Any]) -> None:
        for key, value in update.items():
            if key not in target:
                target[key] = deepcopy(value)
                continue
            current = target[key]
            if isinstance(current, list) and isinstance(value, list):
                current.extend(deepcopy(value))
            elif isinstance(current, dict) and isinstance(value, dict):
                self._merge_dicts(current, value)
            elif current == value:
                continue
            else:
                conflicts = target.setdefault("_page_conflicts", [])
                if isinstance(conflicts, list):
                    conflicts.append({"key": key, "first_value": current, "later_value": value})

    def _fallback(self, filename: str, data_dir: Path, reason: str, endpoint: str | None) -> dict[str, Any]:
        if not self._allow_fallback():
            raise RuntimeError(reason)
        return self.fallback.load_dataset(
            filename,
            data_dir,
            fallback_reason=reason,
            requested_endpoint=endpoint,
        )

    def _allow_fallback(self) -> bool:
        configured = os.getenv("NETWORK_DEMO_ALLOW_SYNTHETIC_FALLBACK", "").strip()
        if not configured:
            return profile_bool("data_sources", "allow_synthetic_fallback", True)
        return configured.lower() not in {
            "0",
            "false",
            "no",
        }
