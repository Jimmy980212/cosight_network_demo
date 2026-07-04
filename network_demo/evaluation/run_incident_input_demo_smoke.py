from __future__ import annotations

import json
import os
import subprocess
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


OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "incident_input_demo_smoke.json"
OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "incident_input_demo_smoke.md"
TMP_DIR = REPO_ROOT / "network_demo" / "docs" / "incident_input_smoke"
INCIDENT_JSON = TMP_DIR / "noc_incident_input.json"
MANIFEST_JSON = TMP_DIR / "incident_input_demo_manifest.json"
BAD_MANIFEST_JSON = TMP_DIR / "incident_input_bad_manifest.json"


def _write_incident() -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "incident_id": "NOC-20260623-DEMO-001",
        "city": "南京",
        "district": "建邺区",
        "cell_id": "NJ-JY-010-5G-01",
        "site_id": "NJ-JY-010",
        "ne_id": "UPF-NJ-MEC-03",
        "service": "5G enterprise private network",
        "incident_time": "2026-06-17 21:00:00",
        "description": "政企切片 SLA 抖动，N6/GTP-U 时延升高，需要根因定位和受控闭环处置。",
    }
    INCIDENT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _run_demo() -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "network_demo/run_competition_demo.py",
            "--incident-json",
            str(INCIDENT_JSON),
            "--strict-incident-input",
            "--manifest-json",
            str(MANIFEST_JSON),
            "--handoff-mode",
            "local_json",
        ],
        cwd=REPO_ROOT,
        env=env,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=180,
        check=False,
    )


def _run_bad_strict_input() -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "network_demo/run_competition_demo.py",
            "--incident-text",
            "请帮我看看网络体验不好，先给一个排障建议。",
            "--strict-incident-input",
            "--manifest-json",
            str(BAD_MANIFEST_JSON),
            "--handoff-mode",
            "disabled",
        ],
        cwd=REPO_ROOT,
        env=env,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )


def _write_markdown(payload: dict[str, Any]) -> None:
    lines = [
        "# Incident Input Demo Smoke",
        "",
        f"- status: `{payload['status']}`",
        f"- command_exit_code: `{payload['command_exit_code']}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in payload.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    manifest = payload.get("manifest", {})
    if isinstance(manifest, dict):
        lines.extend(["", "## Manifest Snapshot", ""])
        lines.append(f"- scenario_id: `{manifest.get('scenario_id')}`")
        incident = manifest.get("incident", {})
        if isinstance(incident, dict):
            lines.append(f"- incident_id: `{incident.get('incident_id')}`")
            lines.append(f"- cell_id: `{incident.get('cell_id')}`")
            lines.append(f"- ne_id: `{incident.get('ne_id')}`")
            lines.append(f"- window: `{incident.get('window')}`")
        lines.append(f"- artifacts: `{json.dumps(manifest.get('artifacts', {}), ensure_ascii=False)}`")
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines)), encoding="utf-8")


def main() -> int:
    _write_incident()
    if BAD_MANIFEST_JSON.exists():
        BAD_MANIFEST_JSON.unlink()
    result = _run_demo()
    bad_result = _run_bad_strict_input()
    manifest: dict[str, Any] = {}
    if MANIFEST_JSON.exists():
        manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
    incident = manifest.get("incident", {}) if isinstance(manifest, dict) else {}
    artifacts = manifest.get("artifacts", {}) if isinstance(manifest, dict) else {}
    input_metadata = incident.get("input_metadata", {}) if isinstance(incident, dict) else {}
    noc_handoff = manifest.get("noc_handoff", {}) if isinstance(manifest, dict) else {}
    checks = {
        "command_succeeded": result.returncode == 0,
        "manifest_written": MANIFEST_JSON.exists(),
        "incident_id_preserved": incident.get("incident_id") == "NOC-20260623-DEMO-001",
        "scenario_matched": manifest.get("scenario_id") == "CASE-ENTERPRISE-SLA-010",
        "cell_id_preserved": incident.get("cell_id") == "NJ-JY-010-5G-01",
        "ne_id_preserved": incident.get("ne_id") == "UPF-NJ-MEC-03",
        "time_window_derived": incident.get("window") == ["2026-06-17 20:30:00", "2026-06-17 21:30:00"],
        "input_metadata_recorded": input_metadata.get("schema") == "noc_event_input_v1",
        "pilot_readiness_recorded": input_metadata.get("pilot_readiness", {}).get("ready") is True,
        "bad_strict_input_blocked": bad_result.returncode != 0,
        "bad_strict_input_error_explains_gate": "Strict NOC incident input validation failed" in bad_result.stderr,
        "bad_strict_input_no_manifest": not BAD_MANIFEST_JSON.exists(),
        "handoff_generated": int(noc_handoff.get("work_orders") or 0) > 0,
        "report_artifacts_exist": all(Path(path).exists() for path in artifacts.values() if isinstance(path, str)),
    }
    payload = {
        "status": "ok" if all(checks.values()) else "failed",
        "command_exit_code": result.returncode,
        "incident_json": str(INCIDENT_JSON),
        "manifest_json": str(MANIFEST_JSON),
        "checks": checks,
        "manifest": manifest,
        "stdout_tail": result.stdout[-3000:],
        "stderr_tail": result.stderr[-3000:],
        "bad_strict_stdout_tail": bad_result.stdout[-1000:],
        "bad_strict_stderr_tail": bad_result.stderr[-2000:],
    }
    OUTPUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
