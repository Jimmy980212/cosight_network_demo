from __future__ import annotations

import copy
import hashlib
import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from network_demo.runtime_paths import NETWORK_DEMO_ROOT


CACHE_SCHEMA_VERSION = "netsight.runtime_cache.v1"
_SKIPPED_DIR_NAMES = {
    ".cache",
    ".git",
    ".runtime_cache",
    "__pycache__",
    "_runtime_cache",
    "node_modules",
    "playwright-report",
    "runtime_runs",
    "test-results",
}


@dataclass
class RuntimeCacheStats:
    cache_hit_count: int = 0
    cache_miss_count: int = 0
    diagnosis_cache_hit_count: int = 0
    diagnosis_cache_miss_count: int = 0

    def to_json(self) -> dict[str, int]:
        return {
            "cache_hit_count": self.cache_hit_count,
            "cache_miss_count": self.cache_miss_count,
            "diagnosis_cache_hit_count": self.diagnosis_cache_hit_count,
            "diagnosis_cache_miss_count": self.diagnosis_cache_miss_count,
        }


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def file_digest(path: Path) -> dict[str, Any]:
    hasher = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            size += len(chunk)
            hasher.update(chunk)
    return {
        "path": str(path),
        "size_bytes": size,
        "sha256": hasher.hexdigest(),
    }


def directory_digest(root: Path) -> dict[str, Any]:
    root = root.resolve()
    files: list[dict[str, Any]] = []
    if not root.exists():
        return {"exists": False, "files": [], "sha256": _sha256_text("missing")}
    if root.is_file():
        item = file_digest(root)
        return {"exists": True, "files": [{"sha256": item["sha256"]}], "sha256": item["sha256"]}

    for path in sorted(root.rglob("*")):
        if any(part in _SKIPPED_DIR_NAMES for part in path.relative_to(root).parts):
            continue
        if not path.is_file():
            continue
        digest = file_digest(path)
        digest["relative_path"] = path.relative_to(root).as_posix()
        files.append(digest)
    payload = {
        "exists": True,
        "files": [{"relative_path": item["relative_path"], "sha256": item["sha256"]} for item in files],
    }
    return {**payload, "sha256": _sha256_text(_json_dumps(payload))}


def scenario_cache_fingerprint(
    namespace: str,
    scenario: dict[str, Any],
    *,
    data_root: Path | None,
    code_paths: Iterable[Path] = (),
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    code_fingerprints = []
    for path in sorted((Path(item) for item in code_paths), key=lambda item: str(item)):
        if path.is_file():
            code_fingerprints.append(file_digest(path))
        elif path.is_dir():
            digest = directory_digest(path)
            code_fingerprints.append(
                {
                    "path": str(path),
                    "type": "directory",
                    "exists": digest["exists"],
                    "sha256": digest["sha256"],
                    "files": digest.get("files", []),
                }
            )
        else:
            code_fingerprints.append({"path": str(path), "exists": False, "sha256": _sha256_text("missing")})
    return {
        "schema_version": CACHE_SCHEMA_VERSION,
        "namespace": namespace,
        "scenario": scenario,
        "data_root": directory_digest(data_root) if data_root is not None else None,
        "code_paths": code_fingerprints,
        "parameters": parameters or {},
    }


def scenario_cache_key(
    namespace: str,
    scenario: dict[str, Any],
    *,
    data_root: Path | None,
    code_paths: Iterable[Path] = (),
    parameters: dict[str, Any] | None = None,
) -> str:
    return _sha256_text(
        _json_dumps(
            scenario_cache_fingerprint(
                namespace,
                scenario,
                data_root=data_root,
                code_paths=code_paths,
                parameters=parameters,
            )
        )
    )


def default_cache_dirs() -> list[Path]:
    dirs: list[Path] = []
    runtime_artifacts_dir = os.getenv("NETWORK_DEMO_RUNTIME_ARTIFACTS_DIR", "").strip()
    if runtime_artifacts_dir:
        dirs.append(Path(runtime_artifacts_dir) / ".runtime_cache")
    dirs.append(NETWORK_DEMO_ROOT / "runtime_runs" / "_runtime_cache")
    return dirs


class RuntimeScenarioCache:
    def __init__(self, namespace: str, cache_dirs: Path | Iterable[Path] | None = None) -> None:
        self.namespace = namespace
        if cache_dirs is None:
            dirs = default_cache_dirs()
        elif isinstance(cache_dirs, Path):
            dirs = [cache_dirs]
        else:
            dirs = list(cache_dirs)
        self.cache_dirs = [Path(item) for item in dirs]
        self.stats = RuntimeCacheStats()

    def _entry_path(self, cache_dir: Path, cache_key: str) -> Path:
        return cache_dir / self.namespace / cache_key[:2] / f"{cache_key}.json"

    def read(self, cache_key: str) -> dict[str, Any] | None:
        for cache_dir in self.cache_dirs:
            path = self._entry_path(cache_dir, cache_key)
            if not path.is_file():
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if (
                payload.get("schema_version") != CACHE_SCHEMA_VERSION
                or payload.get("namespace") != self.namespace
                or payload.get("cache_key") != cache_key
                or "result" not in payload
            ):
                continue
            self.stats.cache_hit_count += 1
            return copy.deepcopy(payload["result"])
        self.stats.cache_miss_count += 1
        return None

    def write(
        self,
        cache_key: str,
        result: dict[str, Any],
        *,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        payload = {
            "schema_version": CACHE_SCHEMA_VERSION,
            "namespace": self.namespace,
            "cache_key": cache_key,
            "metadata": metadata or {},
            "result": result,
        }
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        for cache_dir in self.cache_dirs:
            path = self._entry_path(cache_dir, cache_key)
            path.parent.mkdir(parents=True, exist_ok=True)
            temp_path = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
            temp_path.write_text(text, encoding="utf-8")
            temp_path.replace(path)
