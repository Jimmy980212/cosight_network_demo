from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from network_demo.evaluation.runtime_cache import RuntimeScenarioCache, scenario_cache_key


def test_runtime_cache_hits_same_fingerprint_and_misses_on_changed_inputs() -> None:
    base_tmp = Path(__file__).resolve().parents[1] / "runtime_runs" / "_pytest_runtime_cache"
    base_tmp.mkdir(parents=True, exist_ok=True)
    tmp_path = Path(tempfile.mkdtemp(prefix="cache-", dir=base_tmp))
    try:
        _assert_runtime_cache_hits_same_fingerprint_and_misses_on_changed_inputs(tmp_path)
    finally:
        shutil.rmtree(tmp_path, ignore_errors=True)


def _assert_runtime_cache_hits_same_fingerprint_and_misses_on_changed_inputs(tmp_path: Path) -> None:
    data_root = tmp_path / "input"
    data_root.mkdir()
    (data_root / "scenario_catalog.json").write_text('{"scenarios":["CASE-CACHE-001"]}\n', encoding="utf-8")
    code_path = tmp_path / "algorithm.py"
    code_path.write_text("VERSION = 1\n", encoding="utf-8")
    scenario = {"scenario_id": "CASE-CACHE-001", "expected_root_cause_keywords": ["cache"]}
    params = {"workers": 3, "scenario_id": "CASE-CACHE-001"}

    cache = RuntimeScenarioCache("benchmark", tmp_path / "cache")
    key = scenario_cache_key(
        "benchmark",
        scenario,
        data_root=data_root,
        code_paths=[code_path],
        parameters=params,
    )
    result = {"scenario_id": "CASE-CACHE-001", "top1_keyword_pass": True}

    cache.write(key, result, metadata={"test": "same-fingerprint"})

    assert cache.read(key) == result
    assert cache.stats.cache_hit_count == 1

    (data_root / "scenario_catalog.json").write_text('{"scenarios":["CASE-CACHE-001"],"changed":true}\n', encoding="utf-8")
    data_changed_key = scenario_cache_key(
        "benchmark",
        scenario,
        data_root=data_root,
        code_paths=[code_path],
        parameters=params,
    )
    assert data_changed_key != key
    assert cache.read(data_changed_key) is None

    scenario_changed_key = scenario_cache_key(
        "benchmark",
        {**scenario, "expected_root_cause_keywords": ["different"]},
        data_root=data_root,
        code_paths=[code_path],
        parameters=params,
    )
    assert scenario_changed_key != key
    assert cache.read(scenario_changed_key) is None

    code_path.write_text("VERSION = 2\n", encoding="utf-8")
    code_changed_key = scenario_cache_key(
        "benchmark",
        scenario,
        data_root=data_root,
        code_paths=[code_path],
        parameters=params,
    )
    assert code_changed_key != key
    assert cache.read(code_changed_key) is None

    code_dir = tmp_path / "algorithm_dir"
    code_dir.mkdir()
    (code_dir / "scoring.py").write_text("VERSION = 1\n", encoding="utf-8")
    dir_key = scenario_cache_key(
        "benchmark",
        scenario,
        data_root=data_root,
        code_paths=[code_dir],
        parameters=params,
    )
    cache.write(dir_key, result, metadata={"test": "directory-fingerprint"})
    assert cache.read(dir_key) == result

    (code_dir / "scoring.py").write_text("VERSION = 2\n", encoding="utf-8")
    dir_changed_key = scenario_cache_key(
        "benchmark",
        scenario,
        data_root=data_root,
        code_paths=[code_dir],
        parameters=params,
    )
    assert dir_changed_key != dir_key
    assert cache.read(dir_changed_key) is None

    parameter_changed_key = scenario_cache_key(
        "benchmark",
        scenario,
        data_root=data_root,
        code_paths=[code_path],
        parameters={**params, "workers": 1},
    )
    assert parameter_changed_key != key
    assert cache.read(parameter_changed_key) is None
    assert cache.stats.cache_miss_count == 5
