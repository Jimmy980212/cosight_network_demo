from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from network_demo.adapters import load_dataset
    from network_demo.runtime_paths import runtime_data_dir
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from network_demo.adapters import load_dataset
    from network_demo.runtime_paths import runtime_data_dir


DATA_DIR = runtime_data_dir()
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
SOURCE_FIELD_NAMES = (
    "source_system",
    "source_mode",
    "source_dataset",
    "source_collection",
    "source_record_id",
    "source_endpoint",
    "source_fallback_used",
    "source_fallback_reason",
)


def load_json(filename: str) -> dict[str, Any]:
    return load_dataset(filename, DATA_DIR)


def dataset_metadata(filename: str) -> dict[str, Any]:
    return load_json(filename).get("_adapter_metadata", {})


def data_source(filename: str) -> dict[str, Any]:
    return dataset_metadata(filename)


def source_fields(record: dict[str, Any]) -> dict[str, Any]:
    return {
        key: record[key]
        for key in SOURCE_FIELD_NAMES
        if key in record and record[key] not in (None, "")
    }


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.strptime(value, TIME_FORMAT)


def in_time_range(timestamp: str, start_time: str | None = None, end_time: str | None = None) -> bool:
    current = parse_time(timestamp)
    start = parse_time(start_time)
    end = parse_time(end_time)
    if current is None:
        return False
    if start and current < start:
        return False
    if end and current > end:
        return False
    return True


def match_optional(record: dict[str, Any], **filters: str | None) -> bool:
    for key, expected in filters.items():
        if expected is None or expected == "":
            continue
        if str(record.get(key, "")) != str(expected):
            return False
    return True


def compact_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)
