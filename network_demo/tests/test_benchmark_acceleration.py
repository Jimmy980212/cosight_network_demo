from __future__ import annotations

import asyncio
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from network_demo.evaluation import run_benchmark, run_tcegr_algorithm_benchmark
from network_demo.evaluation.runtime_cache import RuntimeScenarioCache


def _scenarios() -> list[dict]:
    return [
        {"scenario_id": "CASE-ORDER-001", "name": "First"},
        {"scenario_id": "CASE-ORDER-002", "name": "Second"},
        {"scenario_id": "CASE-ORDER-003", "name": "Third"},
    ]


class BenchmarkAccelerationTest(unittest.TestCase):
    def test_benchmark_workers_preserve_order_and_metrics(self) -> None:
        async def fake_run_one(scenario: dict) -> dict:
            delays = {"CASE-ORDER-001": 0.03, "CASE-ORDER-002": 0.01, "CASE-ORDER-003": 0.02}
            await asyncio.sleep(delays[scenario["scenario_id"]])
            return {
                "scenario_id": scenario["scenario_id"],
                "top1_keyword_pass": True,
                "top3_keyword_pass": True,
                "trace_success_rate": 1.0,
            }

        with patch.object(run_benchmark, "_run_one", side_effect=fake_run_one):
            serial_results, serial_stats = asyncio.run(
                run_benchmark._run_scenarios(_scenarios(), workers=1, cache=None, parameters={"suite": "test"})
            )
        with patch.object(run_benchmark, "_run_one", side_effect=fake_run_one):
            parallel_results, parallel_stats = asyncio.run(
                run_benchmark._run_scenarios(_scenarios(), workers=3, cache=None, parameters={"suite": "test"})
            )

        self.assertEqual([item["scenario_id"] for item in serial_results], [item["scenario_id"] for item in _scenarios()])
        self.assertEqual([item["scenario_id"] for item in parallel_results], [item["scenario_id"] for item in _scenarios()])
        self.assertEqual(serial_results, parallel_results)
        self.assertEqual(serial_stats.cache_hit_count, 0)
        self.assertEqual(parallel_stats.cache_miss_count, 3)

    def test_tcegr_workers_preserve_order_and_metrics(self) -> None:
        async def fake_run_one(scenario: dict) -> dict:
            delays = {"CASE-ORDER-001": 0.03, "CASE-ORDER-002": 0.01, "CASE-ORDER-003": 0.02}
            await asyncio.sleep(delays[scenario["scenario_id"]])
            return {
                "scenario_id": scenario["scenario_id"],
                "top1_keyword_pass": True,
                "top3_keyword_pass": True,
                "go_no_go": {
                    "algorithm_ready": True,
                    "causal_graph_ready": True,
                    "counterfactual_ablation_ready": True,
                    "explainability_ready": True,
                    "production_applicable": False,
                },
            }

        with patch.object(run_tcegr_algorithm_benchmark, "_run_one", side_effect=fake_run_one):
            serial_results, serial_stats = asyncio.run(
                run_tcegr_algorithm_benchmark._run_scenarios(
                    _scenarios(),
                    workers=1,
                    cache=None,
                    parameters={"suite": "test"},
                )
            )
        with patch.object(run_tcegr_algorithm_benchmark, "_run_one", side_effect=fake_run_one):
            parallel_results, parallel_stats = asyncio.run(
                run_tcegr_algorithm_benchmark._run_scenarios(
                    _scenarios(),
                    workers=3,
                    cache=None,
                    parameters={"suite": "test"},
                )
            )

        self.assertEqual([item["scenario_id"] for item in serial_results], [item["scenario_id"] for item in _scenarios()])
        self.assertEqual([item["scenario_id"] for item in parallel_results], [item["scenario_id"] for item in _scenarios()])
        self.assertEqual(serial_results, parallel_results)
        self.assertEqual(serial_stats.cache_hit_count, 0)
        self.assertEqual(parallel_stats.cache_miss_count, 3)

    def test_benchmark_result_cache_misses_when_parameters_change(self) -> None:
        base_tmp = Path(__file__).resolve().parents[1] / "runtime_runs" / "_pytest_runtime_cache"
        base_tmp.mkdir(parents=True, exist_ok=True)
        tmp_path = Path(tempfile.mkdtemp(prefix="bench-params-", dir=base_tmp))
        try:
            scenario = {"scenario_id": "CASE-ORDER-001", "name": "First"}
            cache = RuntimeScenarioCache(run_benchmark.RESULT_CACHE_NAMESPACE, tmp_path / "cache")
            first_key = run_benchmark._result_cache_key(
                scenario,
                {
                    "script": run_benchmark.RESULT_CACHE_NAMESPACE,
                    "input_scope": "repo",
                    "selected_scenario_ids": ["CASE-ORDER-001"],
                    "workers": 1,
                },
            )
            cache.write(first_key, {"scenario_id": "CASE-ORDER-001"})

            changed_worker_key = run_benchmark._result_cache_key(
                scenario,
                {
                    "script": run_benchmark.RESULT_CACHE_NAMESPACE,
                    "input_scope": "repo",
                    "selected_scenario_ids": ["CASE-ORDER-001"],
                    "workers": 3,
                },
            )
            changed_selection_key = run_benchmark._result_cache_key(
                scenario,
                {
                    "script": run_benchmark.RESULT_CACHE_NAMESPACE,
                    "input_scope": "repo",
                    "selected_scenario_ids": ["CASE-ORDER-001", "CASE-ORDER-002"],
                    "workers": 1,
                },
            )

            self.assertNotEqual(changed_worker_key, first_key)
            self.assertIsNone(cache.read(changed_worker_key))
            self.assertEqual(changed_selection_key, first_key)
            self.assertEqual(cache.read(changed_selection_key), {"scenario_id": "CASE-ORDER-001"})
        finally:
            shutil.rmtree(tmp_path, ignore_errors=True)

    def test_benchmark_cli_passes_workers_into_cache_parameters(self) -> None:
        async def fake_run_scenarios(scenarios, *, workers, cache, diagnosis_cache=None, parameters=None):
            self.assertEqual(workers, 3)
            self.assertIsNotNone(parameters)
            self.assertEqual(parameters["workers"], 3)
            return (
                [
                    {
                        "scenario_id": "CASE-ORDER-001",
                        "top1_keyword_pass": True,
                        "top3_keyword_pass": True,
                        "trace_success_rate": 1.0,
                        "has_counter_evidence": True,
                        "has_knowledge_cases": True,
                        "has_fault_playbook": True,
                        "has_business_impact": True,
                        "has_action_governance": True,
                        "has_tcegr_analysis": True,
                        "tcegr_causal_graph_ready": True,
                        "tcegr_counterfactual_ablation_ready": True,
                        "tcegr_explainability_ready": True,
                        "tcegr_production_applicable": False,
                        "has_noc_handoff": True,
                        "has_handoff_submission": True,
                        "has_verification_closeout": True,
                        "customer_update_ready": True,
                        "audit_packet_ready": True,
                        "audit_packet_update_ready": True,
                        "audit_chain_complete": True,
                        "has_operational_guardrails": True,
                        "has_incident_evidence_graph": True,
                        "evidence_graph_closed_loop_ready": True,
                        "evidence_graph_rca_explainability_ready": True,
                        "guardrail_hard_stop_count": 6,
                    }
                ],
                run_benchmark.RuntimeCacheStats(),
            )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            with (
                patch.object(sys, "argv", ["run_benchmark.py", "--scenario-id", "CASE-ORDER-001", "--workers", "3"]),
                patch.object(run_benchmark, "get_scenario", return_value={"scenario_id": "CASE-ORDER-001", "name": "First"}),
                patch.object(run_benchmark, "OUTPUT_JSON", output_dir / "benchmark_report.json"),
                patch.object(run_benchmark, "OUTPUT_MD", output_dir / "benchmark_report.md"),
                patch.object(run_benchmark, "SCORECARD_JSON", output_dir / "scorecard.json"),
                patch.object(run_benchmark, "SCORECARD_MD", output_dir / "scorecard.md"),
                patch.object(run_benchmark, "_run_scenarios", side_effect=fake_run_scenarios),
                patch.object(run_benchmark, "_write_markdown"),
                patch.object(run_benchmark, "_build_scorecard", return_value={"status": "ok"}),
                patch.object(run_benchmark, "_write_scorecard_markdown"),
            ):
                self.assertEqual(asyncio.run(run_benchmark.main()), 0)

    def test_benchmark_reuses_tcegr_diagnosis_cache_namespace(self) -> None:
        base_tmp = Path(__file__).resolve().parents[1] / "runtime_runs" / "_pytest_runtime_cache"
        base_tmp.mkdir(parents=True, exist_ok=True)
        tmp_path = Path(tempfile.mkdtemp(prefix="diagnosis-reuse-", dir=base_tmp))
        try:
            scenario = {"scenario_id": "CASE-ORDER-001", "name": "First"}
            parameters = {"engine": "DiagnosisWorkflow", "input_scope": "repo"}
            tcegr_key = run_tcegr_algorithm_benchmark._diagnosis_cache_key(scenario, parameters)
            benchmark_key = run_benchmark._diagnosis_cache_key(scenario, parameters)
            self.assertEqual(tcegr_key, benchmark_key)

            cache = RuntimeScenarioCache(run_benchmark.DIAGNOSIS_CACHE_NAMESPACE, tmp_path / "cache")
            report = {
                "root_cause_analysis": {"ranked_root_causes": [{"root_cause": "transport congestion"}]},
                "trace": [],
                "acceptance_metrics": {},
            }
            cache.write(tcegr_key, report, metadata={"producer": run_tcegr_algorithm_benchmark.RESULT_CACHE_NAMESPACE})
            self.assertEqual(cache.read(benchmark_key), report)
        finally:
            shutil.rmtree(tmp_path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
