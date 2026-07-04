from __future__ import annotations

import argparse
import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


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

from network_demo.adapters.integration_profile import (  # noqa: E402
    build_endpoint_url,
    profile_auth_headers,
    profile_endpoint_url,
    profile_value,
)


DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "integration_reachability_check.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "integration_reachability_check.md"
SECTIONS = ("data_sources", "handoff", "receipt")
DEFAULT_HEALTH_ROUTE = "/health"
DEFAULT_ACCEPTED_STATUS_CODES = {200, 204, 301, 302, 401, 403, 405}


@contextmanager
def temporary_profile(profile_path: Path | None):
    previous = os.environ.get("NETWORK_DEMO_INTEGRATION_PROFILE_PATH")
    if profile_path:
        os.environ["NETWORK_DEMO_INTEGRATION_PROFILE_PATH"] = str(_as_repo_path(profile_path))
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("NETWORK_DEMO_INTEGRATION_PROFILE_PATH", None)
        else:
            os.environ["NETWORK_DEMO_INTEGRATION_PROFILE_PATH"] = previous


def _as_repo_path(path: Path | str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def _accepted_status_codes(section: str) -> set[int]:
    configured = profile_value(section, "health_ok_statuses", None)
    if configured is None:
        configured = profile_value(section, "reachable_statuses", None)
    if not configured:
        return set(DEFAULT_ACCEPTED_STATUS_CODES)
    if not isinstance(configured, list):
        configured = [configured]
    result: set[int] = set()
    for item in configured:
        try:
            result.add(int(item))
        except (TypeError, ValueError):
            continue
    return result or set(DEFAULT_ACCEPTED_STATUS_CODES)


def _health_url(section: str) -> str | None:
    direct_url = str(profile_value(section, "health_url", "") or "").strip()
    if direct_url:
        base_url = str(profile_value(section, "base_url", "") or "").strip()
        return build_endpoint_url(direct_url, base_url)
    return profile_endpoint_url(section, "health", DEFAULT_HEALTH_ROUTE)


def _timeout(section: str, default_timeout: float) -> float:
    value = profile_value(section, "health_timeout_seconds", None)
    if value is None:
        value = profile_value(section, "timeout_seconds", default_timeout)
    try:
        return max(0.1, float(value))
    except (TypeError, ValueError):
        return default_timeout


def _redact_url(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return url
    path = parsed.path or "/"
    return f"{parsed.scheme}://<redacted>{path}"


def _check_section(section: str, default_timeout: float) -> dict[str, Any]:
    url = _health_url(section)
    accepted_status_codes = sorted(_accepted_status_codes(section))
    if not url:
        return {
            "ok": False,
            "section": section,
            "url": None,
            "method": "GET",
            "accepted_status_codes": accepted_status_codes,
            "error": "No health URL could be resolved from the integration profile.",
        }

    headers = profile_auth_headers(section)
    request = Request(url, method="GET", headers=headers)
    status_code: int | None = None
    error: str | None = None
    try:
        with urlopen(request, timeout=_timeout(section, default_timeout)) as response:
            status_code = int(response.getcode())
    except HTTPError as exc:
        status_code = int(exc.code)
    except (TimeoutError, URLError, OSError) as exc:
        error = str(exc)

    ok = status_code in set(accepted_status_codes) if status_code is not None else False
    return {
        "ok": ok,
        "section": section,
        "url": _redact_url(url),
        "url_redacted": True,
        "method": "GET",
        "status_code": status_code,
        "accepted_status_codes": accepted_status_codes,
        "auth_header_names": sorted(headers.keys()),
        "error": error,
    }


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Integration Reachability Check",
        "",
        f"- status: `{report.get('status')}`",
        f"- profile_path: `{report.get('profile_path')}`",
        f"- checked_sections: `{', '.join(report.get('checked_sections', []))}`",
        "",
        "| Section | OK | Status | URL | Error |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in report.get("checks", []):
        lines.append(
            f"| `{item.get('section')}` | `{item.get('ok')}` | `{item.get('status_code')}` | "
            f"`{item.get('url')}` | `{item.get('error') or ''}` |"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_check(
    profile_path: Path | None = None,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    resolved_profile = _as_repo_path(profile_path) if profile_path else None
    with temporary_profile(resolved_profile):
        checks = [_check_section(section, timeout_seconds) for section in SECTIONS]

    report = {
        "status": "ok" if all(item["ok"] for item in checks) else "failed",
        "profile_path": str(resolved_profile) if resolved_profile else os.getenv("NETWORK_DEMO_INTEGRATION_PROFILE_PATH"),
        "checked_sections": list(SECTIONS),
        "checks": checks,
        "failed_sections": [item["section"] for item in checks if not item["ok"]],
    }
    if output_json:
        _write_json(_as_repo_path(output_json), report)
    if output_md:
        _write_markdown(_as_repo_path(output_md), report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate NOC integration profile endpoint reachability.")
    parser.add_argument("--profile", type=Path, help="Integration profile path. Defaults to NETWORK_DEMO_INTEGRATION_PROFILE_PATH.")
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()

    report = run_check(
        profile_path=args.profile,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        timeout_seconds=args.timeout_seconds,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
