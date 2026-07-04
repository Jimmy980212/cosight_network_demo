from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from network_demo.adapters.fallback_json_adapter import SyntheticJsonAdapter
from network_demo.adapters.integration_profile import profile_value
from network_demo.adapters.real_api_adapter import HttpJsonDataAdapter


def get_data_mode() -> str:
    configured = os.getenv("NETWORK_DEMO_DATA_MODE", "").strip().lower()
    if configured:
        return configured
    return str(profile_value("data_sources", "mode", "synthetic")).strip().lower() or "synthetic"


def get_data_adapter() -> SyntheticJsonAdapter | HttpJsonDataAdapter:
    mode = get_data_mode()
    if mode in {"synthetic", "json", "local"}:
        return SyntheticJsonAdapter()
    if mode in {"real", "real_api", "api", "http"}:
        return HttpJsonDataAdapter()
    raise ValueError(
        "Unsupported NETWORK_DEMO_DATA_MODE. Use synthetic or real_api."
    )


def load_dataset(filename: str, data_dir: Path) -> dict[str, Any]:
    return get_data_adapter().load_dataset(filename, data_dir)
