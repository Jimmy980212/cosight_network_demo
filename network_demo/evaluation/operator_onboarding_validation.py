from __future__ import annotations

import json
import ipaddress
import re
from pathlib import Path
from typing import Any


SENSITIVE_KEY_RE = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|authorization|cookie|credential)",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
CN_MOBILE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
URL_RE = re.compile(r"https?://[^\s\"']+", re.IGNORECASE)
IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
IPV6_CANDIDATE_RE = re.compile(r"\b[0-9A-Fa-f:]{3,}\b")
MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")
INTERNAL_HOST_RE = re.compile(
    r"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\.(?:internal|corp|intranet|local|operator)\b",
    re.IGNORECASE,
)
SENSITIVE_IDENTIFIER_KEY_RE = re.compile(
    r"(imsi|imei|msisdn|iccid|subscriber|sim[_-]?card|id[_-]?card|身份证|手机号)",
    re.IGNORECASE,
)
RAW_SUBSCRIBER_ID_RE = re.compile(r"^\+?\d{10,20}$")
LOCATION_KEY_RE = re.compile(
    r"(^|[_.\-\[\]])"
    r"(lat|latitude|lon|lng|longitude|gps|geo|coordinate|coordinates|"
    r"address|addr|street|building|floor|room|位置|地址|经度|纬度)"
    r"([_.\-\[\]]|$)",
    re.IGNORECASE,
)
COORDINATE_PAIR_RE = re.compile(r"(?<!\d)-?\d{1,2}\.\d{3,}\s*,\s*-?\d{1,3}\.\d{3,}(?!\d)")
REDACTED_MARKERS = ("redacted", "masked", "<secret>", "<token>", "***")


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _is_redacted_value(value: Any) -> bool:
    text = str(value or "").strip().lower()
    return not text or any(marker in text for marker in REDACTED_MARKERS)


def _finding(path: str, kind: str, detail: str) -> dict[str, str]:
    return {"path": path, "kind": kind, "detail": detail}


def _contains_ipv6(value: str) -> bool:
    for candidate in IPV6_CANDIDATE_RE.findall(value):
        if ":" not in candidate:
            continue
        try:
            parsed = ipaddress.ip_address(candidate)
        except ValueError:
            continue
        if parsed.version == 6:
            return True
    return False


def _contains_raw_subscriber_identifier(path: str, value: str) -> bool:
    if not SENSITIVE_IDENTIFIER_KEY_RE.search(path):
        return False
    return bool(RAW_SUBSCRIBER_ID_RE.fullmatch(value.strip()))


def _location_key(path: str) -> bool:
    return bool(LOCATION_KEY_RE.search(path))


def _contains_coordinate_pair(value: str) -> bool:
    for match in COORDINATE_PAIR_RE.findall(value):
        parts = [part.strip() for part in match.split(",", 1)]
        if len(parts) != 2:
            continue
        try:
            lat = float(parts[0])
            lon = float(parts[1])
        except ValueError:
            continue
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return True
    return False


def _contains_raw_location(path: str, value: Any) -> bool:
    if not _location_key(path):
        return False
    if isinstance(value, (int, float)):
        return True
    if not isinstance(value, str) or _is_redacted_value(value):
        return False
    return bool(value.strip())


def _scan_payload(value: Any, path: str, findings: list[dict[str, str]]) -> None:
    if len(findings) >= 50:
        return
    if isinstance(value, dict):
        for key, item in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            if SENSITIVE_KEY_RE.search(str(key)) and not _is_redacted_value(item):
                findings.append(
                    _finding(child_path, "sensitive_key_value", "secret-like key has a non-redacted value")
                )
            _scan_payload(item, child_path, findings)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _scan_payload(item, f"{path}[{index}]", findings)
    elif isinstance(value, (int, float)) and _contains_raw_location(path, value):
        findings.append(
            _finding(
                path,
                "location_like_value",
                "sample contains a raw location, address, or coordinate value",
            )
        )
    elif isinstance(value, str) and not _is_redacted_value(value):
        if _contains_raw_location(path, value) or _contains_coordinate_pair(value):
            findings.append(
                _finding(
                    path,
                    "location_like_value",
                    "sample contains a raw location, address, or coordinate value",
                )
            )
        if EMAIL_RE.search(value):
            findings.append(_finding(path, "email_like_value", "sample contains an email-like value"))
        if CN_MOBILE_RE.search(value):
            findings.append(_finding(path, "phone_like_value", "sample contains a mobile-number-like value"))
        if URL_RE.search(value):
            findings.append(_finding(path, "url_like_value", "sample contains a raw URL"))
        if IPV4_RE.search(value):
            findings.append(_finding(path, "ip_like_value", "sample contains a raw IPv4 address"))
        if _contains_ipv6(value):
            findings.append(_finding(path, "ipv6_like_value", "sample contains a raw IPv6 address"))
        if MAC_RE.search(value):
            findings.append(_finding(path, "mac_like_value", "sample contains a raw MAC address"))
        if INTERNAL_HOST_RE.search(value):
            findings.append(_finding(path, "internal_host_like_value", "sample contains a raw internal hostname"))
        if _contains_raw_subscriber_identifier(path, value):
            findings.append(
                _finding(
                    path,
                    "subscriber_identifier_like_value",
                    "sample contains a raw subscriber/device identifier",
                )
            )


def scan_sample_redaction(sample_dir: Path | None, require_scan: bool) -> dict[str, Any]:
    if not sample_dir or not sample_dir.is_dir():
        return {
            "status": "missing" if require_scan else "skipped",
            "ready": not require_scan,
            "sample_dir": str(sample_dir) if sample_dir else None,
            "files_scanned": 0,
            "finding_count": 0,
            "findings": [],
            "errors": ["sample_dir_missing"] if require_scan else [],
        }

    findings: list[dict[str, str]] = []
    errors: list[str] = []
    files_scanned = 0
    for sample_path in sorted(sample_dir.glob("*.json")):
        files_scanned += 1
        try:
            payload = _load_json(sample_path)
        except Exception as exc:
            errors.append(f"{sample_path.name}: {exc}")
            continue
        _scan_payload(payload, sample_path.name, findings)

    ready = not findings and not errors
    return {
        "status": "ok" if ready else "failed",
        "ready": ready,
        "sample_dir": str(sample_dir),
        "files_scanned": files_scanned,
        "finding_count": len(findings),
        "findings": findings,
        "errors": errors,
    }
