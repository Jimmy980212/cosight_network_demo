from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class DataSourceMetadata:
    mode: str
    source_system: str
    dataset: str
    source_path: str | None = None
    endpoint: str | None = None
    fallback_used: bool = False
    fallback_reason: str | None = None
    page_count: int | None = None
    request_attempts: int | None = None
    retry_count: int | None = None
    fetch_diagnostics: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {key: value for key, value in asdict(self).items() if value is not None}


class DataAdapter(Protocol):
    def load_dataset(self, filename: str, data_dir: Path) -> dict[str, Any]:
        """Load a network-demo dataset and attach source metadata."""
