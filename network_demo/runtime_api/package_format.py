from __future__ import annotations

import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any


REQUIRED_FILES = (
    "manifest.json",
    "scenario_catalog.json",
    "data/kpi_samples.json",
    "data/alarm_events.json",
    "data/topology.json",
    "data/config_snapshots.json",
    "data/tickets.json",
    "data/business_impact.json",
)

OPTIONAL_FILES = (
    "data/noc_receipts.json",
    "data/noc_expert_feedback.json",
    "data/expert_labels.json",
    "data/action_policy.json",
    "workflows/network_diagnosis_workflow.json",
)

REQUIRED_SCENARIO_FIELDS = (
    "scenario_id",
    "name",
    "affected_object",
    "city",
    "district",
    "site_id",
    "ne_id",
    "service",
    "incident_time",
    "start_time",
    "end_time",
    "diagnosis_pattern",
    "expected_root_cause",
    "expected_root_cause_keywords",
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _scenario_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("scenarios", [])
    else:
        rows = []
    return [item for item in rows if isinstance(item, dict)]


def validate_package_root(package_root: Path) -> dict[str, Any]:
    root = package_root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    required = []
    optional = []

    for relative in REQUIRED_FILES:
        path = root / relative
        present = path.is_file()
        required.append({"path": relative, "present": present})
        if not present:
            errors.append(f"missing required file: {relative}")

    for relative in OPTIONAL_FILES:
        optional.append({"path": relative, "present": (root / relative).is_file()})

    manifest: dict[str, Any] = {}
    scenarios: list[dict[str, Any]] = []
    if (root / "manifest.json").is_file():
        try:
            loaded = load_json(root / "manifest.json")
            if isinstance(loaded, dict):
                manifest = loaded
            else:
                errors.append("manifest.json root must be an object")
        except Exception as exc:
            errors.append(f"manifest.json is not valid JSON: {exc}")

    if manifest.get("production_applicable") is not False:
        errors.append("manifest.json must set production_applicable to false")
    if manifest.get("data_boundary") not in (None, "synthetic_or_sanitized_replay", "synthetic", "sanitized_replay"):
        warnings.append("manifest data_boundary should declare synthetic or sanitized replay evidence")

    if (root / "scenario_catalog.json").is_file():
        try:
            scenarios = _scenario_rows(load_json(root / "scenario_catalog.json"))
        except Exception as exc:
            errors.append(f"scenario_catalog.json is not valid JSON: {exc}")
    if not scenarios:
        errors.append("scenario_catalog.json must include at least one scenario")

    scenario_summaries: list[dict[str, Any]] = []
    for index, scenario in enumerate(scenarios, start=1):
        missing = [field for field in REQUIRED_SCENARIO_FIELDS if scenario.get(field) in (None, "", [])]
        if missing:
            errors.append(
                f"scenario_catalog.json scenario #{index} missing fields: {', '.join(missing)}"
            )
        scenario_summaries.append(
            {
                "scenario_id": str(scenario.get("scenario_id", "")),
                "name": str(scenario.get("name", "")),
                "expected_root_cause": scenario.get("expected_root_cause"),
                "missing_fields": missing,
            }
        )

    for relative in REQUIRED_FILES[2:]:
        path = root / relative
        if not path.is_file():
            continue
        try:
            load_json(path)
        except Exception as exc:
            errors.append(f"{relative} is not valid JSON: {exc}")

    return {
        "schema_version": "netsight.data_package.validation.v1",
        "package_root": str(root),
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "manifest": manifest,
        "required_files": required,
        "optional_files": optional,
        "scenario_count": len(scenario_summaries),
        "scenarios": scenario_summaries,
        "production_applicable": False,
    }


def validate_package_path(path: Path) -> dict[str, Any]:
    source = path.resolve()
    if source.is_dir():
        return validate_package_root(source)
    if source.is_file() and source.suffix.lower() == ".zip":
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "package"
            root.mkdir()
            with zipfile.ZipFile(source) as archive:
                archive.extractall(root)
            normalized = normalize_extracted_root(root)
            return validate_package_root(normalized)
    return {
        "schema_version": "netsight.data_package.validation.v1",
        "package_root": str(source),
        "valid": False,
        "errors": ["package_path must be a directory or .zip file"],
        "warnings": [],
        "manifest": {},
        "required_files": [{"path": item, "present": False} for item in REQUIRED_FILES],
        "optional_files": [{"path": item, "present": False} for item in OPTIONAL_FILES],
        "scenario_count": 0,
        "scenarios": [],
        "production_applicable": False,
    }


def normalize_extracted_root(root: Path) -> Path:
    if (root / "manifest.json").is_file():
        return root
    children = [item for item in root.iterdir() if item.name not in {"__MACOSX"}]
    dirs = [item for item in children if item.is_dir()]
    files = [item for item in children if item.is_file()]
    if not files and len(dirs) == 1 and (dirs[0] / "manifest.json").is_file():
        return dirs[0]
    return root
