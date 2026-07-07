from __future__ import annotations

import os
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
NETWORK_DEMO_ROOT = REPO_ROOT / "network_demo"
REPO_DATA_DIR = NETWORK_DEMO_ROOT / "data"
REPO_DOCS_DIR = NETWORK_DEMO_ROOT / "docs"
REPO_WORKFLOWS_DIR = NETWORK_DEMO_ROOT / "workflows"


def _env_path(name: str) -> Path | None:
    value = os.getenv(name, "").strip()
    return Path(value) if value else None


def runtime_promote_to_docs() -> bool:
    return os.getenv("NETWORK_DEMO_RUNTIME_PROMOTE_TO_DOCS", "").strip().lower() == "true"


def runtime_input_root() -> Path:
    return _env_path("NETWORK_DEMO_RUNTIME_INPUT_DIR") or NETWORK_DEMO_ROOT


def runtime_artifacts_dir() -> Path:
    return _env_path("NETWORK_DEMO_RUNTIME_ARTIFACTS_DIR") or REPO_DOCS_DIR


def runtime_docs_dir() -> Path:
    if _env_path("NETWORK_DEMO_RUNTIME_INPUT_DIR") and not runtime_promote_to_docs():
        return runtime_artifacts_dir()
    return REPO_DOCS_DIR


def runtime_data_dir() -> Path:
    if _env_path("NETWORK_DEMO_RUNTIME_INPUT_DIR"):
        return runtime_input_root() / "data"
    return REPO_DATA_DIR


def runtime_scenario_catalog_path() -> Path:
    if _env_path("NETWORK_DEMO_RUNTIME_INPUT_DIR"):
        return runtime_input_root() / "scenario_catalog.json"
    return REPO_DATA_DIR / "scenario_catalog.json"


def runtime_workflows_dir() -> Path:
    input_workflows = runtime_input_root() / "workflows"
    if _env_path("NETWORK_DEMO_RUNTIME_INPUT_DIR") and input_workflows.exists():
        return input_workflows
    return REPO_WORKFLOWS_DIR


def runtime_or_repo_docs_path(name: str) -> Path:
    runtime_path = runtime_docs_dir() / name
    if runtime_path.exists():
        return runtime_path
    return REPO_DOCS_DIR / name
