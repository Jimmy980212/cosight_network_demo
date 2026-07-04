from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

from network_demo.adapters.base import DataSourceMetadata


ID_KEYS = (
    "source_record_id",
    "record_id",
    "alarm_id",
    "ticket_id",
    "change_id",
    "snapshot_id",
    "case_id",
    "rule_id",
    "policy_id",
    "chain_id",
    "link_id",
    "node_id",
    "cell_id",
    "ne_id",
)


def _record_id(record: dict[str, Any], dataset: str, index: int) -> str:
    if record.get("cell_id") and record.get("timestamp"):
        return f"{record['cell_id']}@{record['timestamp']}"
    if record.get("ticket_id") and record.get("created_at"):
        return f"{record['ticket_id']}@{record['created_at']}"
    for key in ID_KEYS:
        value = record.get(key)
        if value not in (None, ""):
            return str(value)
    return f"{dataset}:{index}"


def attach_source_metadata(payload: dict[str, Any], metadata: DataSourceMetadata) -> dict[str, Any]:
    stamped = deepcopy(payload)
    meta = metadata.to_dict()
    stamped["_adapter_metadata"] = meta

    for collection_name, value in list(stamped.items()):
        if not isinstance(value, list):
            continue
        for index, item in enumerate(value):
            if not isinstance(item, dict):
                continue
            item.setdefault("source_system", metadata.source_system)
            item.setdefault("source_mode", metadata.mode)
            item.setdefault("source_dataset", metadata.dataset)
            item.setdefault("source_collection", collection_name)
            item.setdefault("source_record_id", _record_id(item, metadata.dataset, index))
            if metadata.endpoint:
                item.setdefault("source_endpoint", metadata.endpoint)
            if metadata.fallback_used:
                item.setdefault("source_fallback_used", True)
                item.setdefault("source_fallback_reason", metadata.fallback_reason)
    return stamped


class SyntheticJsonAdapter:
    def load_dataset(
        self,
        filename: str,
        data_dir: Path,
        *,
        fallback_reason: str | None = None,
        requested_endpoint: str | None = None,
    ) -> dict[str, Any]:
        path = data_dir / filename
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        metadata = DataSourceMetadata(
            mode="synthetic",
            source_system=os.getenv("NETWORK_DEMO_SYNTHETIC_SOURCE_SYSTEM", "network_demo_json"),
            dataset=Path(filename).stem,
            source_path=str(path),
            endpoint=requested_endpoint,
            fallback_used=fallback_reason is not None,
            fallback_reason=fallback_reason,
        )
        return attach_source_metadata(payload, metadata)
