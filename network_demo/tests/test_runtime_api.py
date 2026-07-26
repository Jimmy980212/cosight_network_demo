from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from network_demo.runtime_api.manager import RuntimeManager
from network_demo.runtime_api.serve import create_http_server


TERMINAL_STATUSES = {"completed", "failed"}


class RuntimeApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo_root = Path(self.tmp.name)
        self.docs_dir = self.repo_root / "network_demo" / "docs"
        self.docs_dir.mkdir(parents=True)
        self.scorecard = self.docs_dir / "scorecard.json"
        self.scorecard.write_text('{"status":"original"}\n', encoding="utf-8")
        self.package_dir = self.repo_root / "minimal_package"
        self._write_minimal_package(self.package_dir)

        self.server = create_http_server(
            host="127.0.0.1",
            port=0,
            repo_root=self.repo_root,
            promote_to_docs=False,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.base_url = f"http://{host}:{port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmp.cleanup()

    def _write_minimal_package(self, root: Path) -> None:
        data_dir = root / "data"
        data_dir.mkdir(parents=True)
        scenario = {
            "scenario_id": "CASE-RUNTIME-001",
            "name": "Runtime API smoke scenario",
            "affected_object": "CELL-RUNTIME-001",
            "city": "Demo City",
            "district": "Demo District",
            "site_id": "SITE-RUNTIME",
            "ne_id": "NE-RUNTIME",
            "service": "5G",
            "incident_time": "2026-07-04T10:00:00+08:00",
            "start_time": "2026-07-04T09:30:00+08:00",
            "end_time": "2026-07-04T10:30:00+08:00",
            "diagnosis_pattern": "runtime_api_smoke",
            "expected_root_cause": "runtime input package accepted",
            "expected_root_cause_keywords": ["runtime", "package"],
        }
        files = {
            "manifest.json": {
                "schema_version": "netsight.data_package.v1",
                "package_id": "pkg-runtime-001",
                "name": "Minimal runtime package",
                "created_at": "2026-07-04T10:00:00+08:00",
                "data_boundary": "synthetic_or_sanitized_replay",
                "production_applicable": False,
            },
            "scenario_catalog.json": {"scenarios": [scenario]},
            "data/kpi_samples.json": {
                "records": [
                    {
                        "timestamp": "2026-07-04T09:45:00+08:00",
                        "city": "Demo City",
                        "district": "Demo District",
                        "site_id": "SITE-RUNTIME",
                        "cell_id": "CELL-RUNTIME-001",
                        "dl_throughput_mbps": 8.2,
                        "prb_utilization_pct": 91.5,
                        "backhaul_latency_ms": 65,
                        "packet_loss_pct": 2.3,
                    }
                ]
            },
            "data/alarm_events.json": {
                "records": [
                    {
                        "alarm_id": "ALM-RUNTIME-001",
                        "timestamp": "2026-07-04T09:48:00+08:00",
                        "severity": "major",
                        "domain": "transport",
                        "ne_id": "NE-RUNTIME",
                        "site_id": "SITE-RUNTIME",
                        "alarm_name": "Runtime demo alarm",
                        "probable_cause": "transport congestion",
                        "status": "active",
                    }
                ]
            },
            "data/topology.json": {
                "service_chains": [
                    {
                        "cell_id": "CELL-RUNTIME-001",
                        "service": "5G",
                        "service_vlan": "VLAN-100",
                        "path": ["gNodeB", "transport", "UPF"],
                    }
                ]
            },
            "data/config_snapshots.json": {
                "snapshots": [
                    {
                        "snapshot_id": "CFG-RUNTIME-001",
                        "timestamp": "2026-07-04T09:40:00+08:00",
                        "ne_id": "NE-RUNTIME",
                        "cell_id": "CELL-RUNTIME-001",
                        "parameters": {"qos_profile": "gold"},
                    }
                ],
                "change_records": [
                    {
                        "change_id": "CHG-RUNTIME-001",
                        "timestamp": "2026-07-04T09:35:00+08:00",
                        "domain": "transport",
                        "ne_id": "NE-RUNTIME",
                        "title": "QoS policy update",
                        "description": "Runtime smoke package config change",
                        "risk_level": "low",
                        "status": "completed",
                        "expected_impact": "none",
                    }
                ],
            },
            "data/tickets.json": {
                "records": [
                    {
                        "ticket_id": "TCK-RUNTIME-001",
                        "created_at": "2026-07-04T09:50:00+08:00",
                        "type": "incident",
                        "city": "Demo City",
                        "district": "Demo District",
                        "service": "5G",
                        "description": "Runtime API smoke ticket",
                        "status": "open",
                    }
                ]
            },
            "data/business_impact.json": {
                "records": [
                    {
                        "scenario_id": "CASE-RUNTIME-001",
                        "affected_users": 120,
                        "business_priority": "P2",
                        "sla_risk": 0.7,
                        "mttr_saved_minutes": 18,
                    }
                ]
            },
        }
        for relative, payload in files.items():
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _zip_package(self, source: Path) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(source.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(source).as_posix())
        return buffer.getvalue()

    def _request_json(self, method: str, path: str, payload: dict | None = None) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))

    def _wait_for_http_run(self, run_id: str, *, timeout: float = 10.0, min_event_count: int | None = None) -> dict:
        deadline = time.monotonic() + timeout
        last_payload: dict | None = None
        while time.monotonic() < deadline:
            last_payload = self._request_json("GET", f"/runs/{run_id}")
            events = self._request_json("GET", f"/runs/{run_id}/events")["events"]
            if last_payload["status"] in TERMINAL_STATUSES and (min_event_count is None or len(events) >= min_event_count):
                return last_payload
            time.sleep(0.05)
        self.fail(f"run {run_id} did not finish in {timeout}s; last={last_payload}")

    def _wait_for_event(self, run_id: str, event_name: str, *, timeout: float = 10.0) -> list[dict]:
        deadline = time.monotonic() + timeout
        last_events: list[dict] = []
        while time.monotonic() < deadline:
            last_events = self._request_json("GET", f"/runs/{run_id}/events")["events"]
            if any(item.get("event") == event_name for item in last_events):
                return last_events
            time.sleep(0.05)
        self.fail(f"run {run_id} did not emit {event_name}; events={last_events}")

    def _upload_zip(self, source: Path) -> dict:
        request = urllib.request.Request(
            f"{self.base_url}/packages/upload",
            data=self._zip_package(source),
            method="POST",
            headers={
                "Content-Type": "application/zip",
                "X-Package-Filename": "minimal-runtime-package.zip",
            },
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))

    def _write_adapter_stub(self, relative: str, *, exit_code: int = 0) -> None:
        script = self.repo_root / relative
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(
            "\n".join(
                [
                    "from __future__ import annotations",
                    "import json",
                    "import os",
                    "import sys",
                    "from pathlib import Path",
                    "artifact_dir = Path(os.environ['NETWORK_DEMO_RUNTIME_ARTIFACTS_DIR'])",
                    "input_dir = Path(os.environ['NETWORK_DEMO_RUNTIME_INPUT_DIR'])",
                    "catalog = json.loads((input_dir / 'scenario_catalog.json').read_text(encoding='utf-8'))",
                    "scenario_ids = [item['scenario_id'] for item in catalog.get('scenarios', [])]",
                    "artifact_dir.mkdir(parents=True, exist_ok=True)",
                    "marker = artifact_dir / 'adapter_invocations.jsonl'",
                    f"record = {{'script': {relative!r}, 'run_dir': os.environ.get('NETWORK_DEMO_RUNTIME_RUN_DIR'), 'scenario_ids': scenario_ids, 'argv': sys.argv[1:]}}",
                    "with marker.open('a', encoding='utf-8') as handle:",
                    "    handle.write(json.dumps(record, ensure_ascii=False) + '\\n')",
                    "print(json.dumps({'status': 'ok', 'script': record['script']}, ensure_ascii=False))",
                    f"raise SystemExit({exit_code})",
                ]
            ),
            encoding="utf-8",
        )

    def _write_adapter_report_stub(self, relative: str, report_name: str, report: dict, *, exit_code: int = 0) -> None:
        script = self.repo_root / relative
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(
            "\n".join(
                [
                    "from __future__ import annotations",
                    "import json",
                    "import os",
                    "from pathlib import Path",
                    "artifact_dir = Path(os.environ['NETWORK_DEMO_RUNTIME_ARTIFACTS_DIR'])",
                    "artifact_dir.mkdir(parents=True, exist_ok=True)",
                    f"(artifact_dir / {report_name!r}).write_text(json.dumps({report!r}, ensure_ascii=False, indent=2), encoding='utf-8')",
                    f"print(json.dumps({report!r}, ensure_ascii=False))",
                    f"raise SystemExit({exit_code})",
                ]
            ),
            encoding="utf-8",
        )

    def _new_manager(self, *, promote_to_docs: bool = False) -> RuntimeManager:
        return RuntimeManager(
            self.repo_root,
            promote_to_docs=promote_to_docs,
            python_executable=sys.executable,
            background_start_delay_seconds=0.01,
        )

    def test_register_full_demo_package_builds_complete_synthetic_runtime_input(self) -> None:
        source_data = Path(__file__).resolve().parents[1] / "data"
        source_workflow = Path(__file__).resolve().parents[1] / "workflows" / "network_diagnosis_workflow.json"
        shutil.copytree(source_data, self.repo_root / "network_demo" / "data")
        (self.repo_root / "network_demo" / "workflows").mkdir(parents=True)
        shutil.copy2(source_workflow, self.repo_root / "network_demo" / "workflows" / "network_diagnosis_workflow.json")
        manager = self._new_manager()

        record, zip_path = manager.register_full_demo_package()

        self.assertTrue(record.validation["valid"], record.validation)
        self.assertEqual(record.validation["scenario_count"], 10)
        self.assertFalse(record.validation["production_applicable"])
        self.assertFalse(record.validation["manifest"]["production_applicable"])
        self.assertEqual(record.validation["manifest"]["package_id"], "pkg-netsight-defense-full-demo")
        self.assertTrue((record.input_dir / "data" / "noc_receipts.json").is_file())
        self.assertTrue((record.input_dir / "data" / "noc_expert_feedback.json").is_file())
        self.assertTrue((record.input_dir / "data" / "action_policy.json").is_file())
        self.assertTrue((record.input_dir / "data" / "expert_labels.json").is_file())
        self.assertTrue((record.input_dir / "workflows" / "network_diagnosis_workflow.json").is_file())
        self.assertTrue(zip_path.is_file())
        expert_labels = json.loads((record.input_dir / "data" / "expert_labels.json").read_text(encoding="utf-8"))
        self.assertEqual(expert_labels["label_boundary"], "synthetic_from_scenario_catalog")
        self.assertEqual(len(expert_labels["labels"]), 10)

    def test_demo_full_endpoint_registers_package_without_overwriting_docs(self) -> None:
        source_data = Path(__file__).resolve().parents[1] / "data"
        source_workflow = Path(__file__).resolve().parents[1] / "workflows" / "network_diagnosis_workflow.json"
        shutil.copytree(source_data, self.repo_root / "network_demo" / "data")
        (self.repo_root / "network_demo" / "workflows").mkdir(parents=True)
        shutil.copy2(source_workflow, self.repo_root / "network_demo" / "workflows" / "network_diagnosis_workflow.json")
        before_scorecard = self.scorecard.read_text(encoding="utf-8")

        payload = self._request_json("POST", "/packages/demo-full")

        self.assertEqual(self.scorecard.read_text(encoding="utf-8"), before_scorecard)
        self.assertTrue(payload["validation"]["valid"], payload)
        self.assertEqual(payload["validation"]["scenario_count"], 10)
        self.assertFalse(payload["production_applicable"])
        self.assertTrue(Path(payload["zip_path"]).is_file())
        package_id = payload["package"]["package_id"]
        packages = self._request_json("GET", "/packages")
        self.assertIn(package_id, [item["package_id"] for item in packages["packages"]])

    def test_expected_production_gate_warning_completes_demo_run_with_warning_summary(self) -> None:
        warning_gate = {
            "status": "warning",
            "production_applicable": False,
            "competition_ready": True,
            "controlled_pilot_ready": True,
            "summary": {"failed_errors": 0, "failed_warnings": 4},
            "checks": [
                {"name": "real_operator_profile", "ok": False, "severity": "warning"},
                {"name": "operator_sample_mapping", "ok": False, "severity": "warning"},
                {"name": "noc_receipt_contract_check", "ok": False, "severity": "warning"},
                {"name": "noc_expert_feedback_production", "ok": False, "severity": "warning"},
            ],
        }
        final_report = {
            "status": "failed",
            "production_applicable": False,
            "competition_ready": True,
            "controlled_pilot_ready": True,
            "production_gate_status": "warning",
        }
        self._write_adapter_stub("network_demo/run_competition_demo.py")
        self._write_adapter_stub("network_demo/evaluation/run_tcegr_algorithm_benchmark.py")
        self._write_adapter_stub("network_demo/evaluation/run_benchmark.py")
        self._write_adapter_stub("network_demo/evaluation/run_dataset_realism_audit.py")
        self._write_adapter_report_stub(
            "network_demo/evaluation/run_production_readiness_gate.py",
            "production_readiness_gate.json",
            warning_gate,
            exit_code=0,
        )
        self._write_adapter_report_stub(
            "network_demo/evaluation/run_final_award_check.py",
            "final_award_check.json",
            final_report,
            exit_code=1,
        )
        manager = self._new_manager(promote_to_docs=False)
        package = manager.register_package_dir(self.package_dir, name="adapter-package")

        run = manager.start_run({"package_id": package.package_id, "dry_run": False})
        run = manager.wait_for_run(run.run_id, timeout=10)

        self.assertEqual(run.status, "completed")
        stage_status = {(item.get("stage"), item.get("details", {}).get("label")): item.get("status") for item in run.events if item.get("stage")}
        self.assertEqual(stage_status[("production_gate", "run_production_readiness_gate")], "completed")
        self.assertEqual(stage_status[("final_award_check", "run_final_award_check")], "completed")
        summary = json.loads((run.run_dir / "artifacts" / "run_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "completed")
        self.assertEqual(summary["acceptance_state"], "warning")
        self.assertTrue(summary["demo_ready"])
        self.assertEqual(summary["adapter_warning_labels"], ["run_production_readiness_gate", "run_final_award_check"])
        self.assertEqual(summary["boundary_blockers"], sorted(RuntimeManager.PRODUCTION_BOUNDARY_BLOCKERS))

    def test_non_boundary_benchmark_failure_still_fails_demo_run(self) -> None:
        self._write_adapter_stub("network_demo/run_competition_demo.py")
        self._write_adapter_stub("network_demo/evaluation/run_tcegr_algorithm_benchmark.py")
        self._write_adapter_report_stub(
            "network_demo/evaluation/run_benchmark.py",
            "benchmark_report.json",
            {"status": "needs_attention", "top1_accuracy": 0.2, "production_applicable": False},
            exit_code=1,
        )
        self._write_adapter_stub("network_demo/evaluation/run_dataset_realism_audit.py")
        self._write_adapter_stub("network_demo/evaluation/run_production_readiness_gate.py")
        self._write_adapter_stub("network_demo/evaluation/run_final_award_check.py")
        manager = self._new_manager(promote_to_docs=False)
        package = manager.register_package_dir(self.package_dir, name="adapter-package")

        run = manager.start_run({"package_id": package.package_id, "dry_run": False})
        run = manager.wait_for_run(run.run_id, timeout=10)

        self.assertEqual(run.status, "failed")
        summary = json.loads((run.run_dir / "artifacts" / "run_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["acceptance_state"], "fail")
        self.assertFalse(summary["demo_ready"])
        self.assertEqual(summary["adapter_failed_labels"], ["run_benchmark"])

    def test_health_reports_local_runtime_boundary(self) -> None:
        payload = self._request_json("GET", "/health")

        self.assertEqual(payload["status"], "ok")
        self.assertFalse(payload["production_applicable"])
        self.assertFalse(payload["promote_to_docs"])
        self.assertIn("network_demo/runtime_runs", payload["runtime_root"])

    def test_validate_accepts_directory_package_and_rejects_missing_required_files(self) -> None:
        valid = self._request_json("POST", "/packages/validate", {"package_path": str(self.package_dir)})

        self.assertTrue(valid["valid"], valid)
        self.assertEqual(valid["scenario_count"], 1)
        self.assertEqual(valid["scenarios"][0]["scenario_id"], "CASE-RUNTIME-001")
        self.assertFalse(valid["manifest"]["production_applicable"])
        optional_paths = {item["path"] for item in valid["optional_files"]}
        self.assertIn("data/expert_labels.json", optional_paths)

        broken = self.repo_root / "broken_package"
        shutil.copytree(self.package_dir, broken)
        (broken / "data" / "alarm_events.json").unlink()

        invalid = self._request_json("POST", "/packages/validate", {"package_path": str(broken)})

        self.assertFalse(invalid["valid"])
        self.assertIn("data/alarm_events.json", "\n".join(invalid["errors"]))

    def test_upload_run_events_and_artifacts_do_not_overwrite_docs_by_default(self) -> None:
        before_scorecard = self.scorecard.read_text(encoding="utf-8")
        uploaded = self._upload_zip(self.package_dir)

        self.assertTrue(uploaded["validation"]["valid"], uploaded)
        package_id = uploaded["package"]["package_id"]

        packages = self._request_json("GET", "/packages")
        self.assertEqual([item["package_id"] for item in packages["packages"]], [package_id])

        run = self._request_json(
            "POST",
            "/runs",
            {
                "package_id": package_id,
                "dry_run": True,
                "scenario_scope": "single",
                "scenario_id": "CASE-RUNTIME-001",
                "run_benchmark": True,
                "run_gate": True,
                "run_final_check": True,
            },
        )

        self.assertEqual(run["status"], "running")
        self.assertEqual(run["production_applicable"], False)
        self.assertEqual(run["events_url"], f"/runs/{run['run_id']}/events")
        self.assertEqual(run["artifacts_url"], f"/runs/{run['run_id']}/artifacts")
        run_id = run["run_id"]
        run_dir = self.repo_root / "network_demo" / "runtime_runs" / run_id
        self.assertTrue((run_dir / "input" / "manifest.json").is_file())
        early_events = self._request_json("GET", f"/runs/{run_id}/events")
        self.assertGreaterEqual(len(early_events["events"]), 1)
        self._wait_for_event(run_id, "package_validation")
        self._wait_for_http_run(run_id, min_event_count=5)
        self.assertTrue((run_dir / "artifacts" / "run_summary.json").is_file())
        self.assertEqual(self.scorecard.read_text(encoding="utf-8"), before_scorecard)

        status = self._request_json("GET", f"/runs/{run_id}")
        self.assertEqual(status["status"], "completed")
        self.assertTrue(status["config"]["run_benchmark"])

        events = self._request_json("GET", f"/runs/{run_id}/events")
        event_names = [item["event"] for item in events["events"]]
        stage_status = {item.get("stage"): item.get("status") for item in events["events"] if item.get("stage")}
        self.assertIn("package_validated", event_names)
        self.assertIn("dry_run_completed", event_names)
        self.assertEqual(stage_status["upload"], "completed")
        self.assertEqual(stage_status["package_validation"], "completed")
        self.assertEqual(stage_status["diagnosis"], "completed")
        self.assertEqual(stage_status["tcegr"], "completed")
        self.assertEqual(stage_status["benchmark"], "completed")
        self.assertEqual(stage_status["dataset_audit"], "completed")
        self.assertEqual(stage_status["production_gate"], "completed")
        self.assertEqual(stage_status["final_award_check"], "completed")
        self.assertEqual(stage_status["artifact_packaging"], "completed")
        self.assertEqual(stage_status["completed"], "completed")

        artifacts = self._request_json("GET", f"/runs/{run_id}/artifacts")
        artifact_names = {item["name"] for item in artifacts["artifacts"]}
        self.assertIn("run_summary.json", artifact_names)
        self.assertIn("run_summary.md", artifact_names)
        completed_sequence = next(
            item["sequence"] for item in events["events"] if item.get("stage") == "completed"
        )
        summary_sequence = next(
            item["sequence"]
            for item in events["events"]
            if item.get("stage") == "artifact_packaging" and item.get("status") == "completed"
        )
        self.assertGreater(completed_sequence, summary_sequence)

        artifact_id = next(item["artifact_id"] for item in artifacts["artifacts"] if item["name"] == "run_summary.json")
        artifact = self._request_json("GET", f"/artifacts/{artifact_id}")
        self.assertEqual(artifact["run_id"], run_id)
        self.assertEqual(artifact["summary"]["scenario_count"], 1)
        self.assertFalse(artifact["summary"]["production_applicable"])

    def test_promote_adapter_run_invokes_existing_python_scripts(self) -> None:
        expected_scripts = [
            "network_demo/run_competition_demo.py",
            "network_demo/evaluation/run_tcegr_algorithm_benchmark.py",
            "network_demo/evaluation/run_benchmark.py",
            "network_demo/evaluation/run_dataset_realism_audit.py",
            "network_demo/evaluation/run_production_readiness_gate.py",
            "network_demo/evaluation/run_final_award_check.py",
        ]
        for relative in expected_scripts:
            self._write_adapter_stub(relative)

        manager = self._new_manager(promote_to_docs=True)
        package = manager.register_package_dir(self.package_dir, name="adapter-package")
        run = manager.start_run(
            {
                "package_id": package.package_id,
                "dry_run": False,
                "scenario_scope": "single",
                "scenario_id": "CASE-RUNTIME-001",
                "run_benchmark": True,
                "run_gate": True,
                "run_final_check": True,
            }
        )

        self.assertEqual(run.status, "running")
        run = manager.wait_for_run(run.run_id, timeout=10)
        self.assertEqual(run.status, "completed")
        marker = run.run_dir / "artifacts" / "adapter_invocations.jsonl"
        self.assertTrue(marker.is_file())
        invocations = [
            json.loads(line)["script"]
            for line in marker.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(invocations, expected_scripts)
        events = [item["event"] for item in run.events]
        self.assertIn("python_adapter_completed", events)
        stage_events = [item for item in run.events if item.get("stage")]
        stage_names = {item["stage"] for item in stage_events}
        self.assertTrue(
            {
                "package_validation",
                "diagnosis",
                "tcegr",
                "benchmark",
                "dataset_audit",
                "production_gate",
                "final_award_check",
                "artifact_packaging",
                "completed",
            }.issubset(stage_names)
        )
        artifact_names = {item["name"] for item in run.artifacts}
        self.assertIn("adapter_run_competition_demo.json", artifact_names)
        self.assertIn("adapter_run_final_award_check.json", artifact_names)

    def test_non_dry_run_invokes_full_adapter_chain_without_promoting_docs(self) -> None:
        expected_scripts = [
            "network_demo/run_competition_demo.py",
            "network_demo/evaluation/run_tcegr_algorithm_benchmark.py",
            "network_demo/evaluation/run_benchmark.py",
            "network_demo/evaluation/run_dataset_realism_audit.py",
            "network_demo/evaluation/run_production_readiness_gate.py",
            "network_demo/evaluation/run_final_award_check.py",
        ]
        for relative in expected_scripts:
            self._write_adapter_stub(relative)

        before_scorecard = self.scorecard.read_text(encoding="utf-8")
        manager = self._new_manager(promote_to_docs=False)
        package = manager.register_package_dir(self.package_dir, name="adapter-package")
        run = manager.start_run(
            {
                "package_id": package.package_id,
                "dry_run": False,
                "scenario_scope": "single",
                "scenario_id": "CASE-RUNTIME-001",
                "run_benchmark": True,
                "run_gate": True,
                "run_final_check": True,
            }
        )

        self.assertEqual(run.status, "running")
        run = manager.wait_for_run(run.run_id, timeout=10)
        self.assertEqual(run.status, "completed")
        self.assertEqual(self.scorecard.read_text(encoding="utf-8"), before_scorecard)
        self.assertFalse(run.config["promote_to_docs"])
        self.assertFalse(run.config["dry_run"])
        event_names = [item["event"] for item in run.events]
        self.assertNotIn("diagnosis_dry_run", event_names)
        self.assertIn("python_adapter_chain_completed", event_names)
        marker = run.run_dir / "artifacts" / "adapter_invocations.jsonl"
        self.assertTrue(marker.is_file())
        invocations = [
            json.loads(line)
            for line in marker.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual([item["script"] for item in invocations], expected_scripts)
        self.assertTrue(all(item["scenario_ids"] == ["CASE-RUNTIME-001"] for item in invocations))
        invocation_by_script = {item["script"]: item for item in invocations}
        for script in (
            "network_demo/evaluation/run_tcegr_algorithm_benchmark.py",
            "network_demo/evaluation/run_benchmark.py",
        ):
            argv = invocation_by_script[script]["argv"]
            self.assertIn("--scenario-id", argv)
            self.assertIn("CASE-RUNTIME-001", argv)
        artifact_names = {item["name"] for item in run.artifacts}
        self.assertIn("adapter_run_competition_demo.stdout.log", artifact_names)
        self.assertIn("adapter_run_final_award_check.stdout.log", artifact_names)
        self.assertIn("run_summary.json", artifact_names)
        summary = json.loads((run.run_dir / "artifacts" / "run_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "completed")
        self.assertEqual(summary["adapter_mode"], "runtime_adapter_chain")
        self.assertFalse(summary["production_applicable"])

    def test_start_run_defaults_to_full_non_dry_adapter_chain_for_uploaded_package(self) -> None:
        expected_scripts = [
            "network_demo/run_competition_demo.py",
            "network_demo/evaluation/run_tcegr_algorithm_benchmark.py",
            "network_demo/evaluation/run_benchmark.py",
            "network_demo/evaluation/run_dataset_realism_audit.py",
            "network_demo/evaluation/run_production_readiness_gate.py",
            "network_demo/evaluation/run_final_award_check.py",
        ]
        for relative in expected_scripts:
            self._write_adapter_stub(relative)

        before_scorecard = self.scorecard.read_text(encoding="utf-8")
        manager = self._new_manager(promote_to_docs=False)
        package = manager.register_package_dir(self.package_dir, name="adapter-package")
        run = manager.start_run({"package_id": package.package_id})

        self.assertEqual(run.status, "running")
        run = manager.wait_for_run(run.run_id, timeout=10)
        self.assertEqual(run.status, "completed")
        self.assertFalse(run.config["dry_run"])
        self.assertEqual(run.config["scenario_scope"], "all")
        self.assertTrue(run.config["run_benchmark"])
        self.assertTrue(run.config["run_gate"])
        self.assertTrue(run.config["run_final_check"])
        self.assertEqual(self.scorecard.read_text(encoding="utf-8"), before_scorecard)
        event_names = [item["event"] for item in run.events]
        self.assertNotIn("diagnosis_dry_run", event_names)
        self.assertIn("python_adapter_chain_completed", event_names)
        marker = run.run_dir / "artifacts" / "adapter_invocations.jsonl"
        invocations = [
            json.loads(line)
            for line in marker.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual([item["script"] for item in invocations], expected_scripts)
        invocation_by_script = {item["script"]: item for item in invocations}
        for script in (
            "network_demo/evaluation/run_tcegr_algorithm_benchmark.py",
            "network_demo/evaluation/run_benchmark.py",
        ):
            argv = invocation_by_script[script]["argv"]
            self.assertIn("--workers", argv)
            workers_index = argv.index("--workers")
            self.assertEqual(argv[workers_index + 1], "3")
        artifact_names = {item["name"] for item in run.artifacts}
        self.assertIn("run_summary.json", artifact_names)
        self.assertIn("adapter_run_benchmark.stdout.log", artifact_names)
        self.assertIn("adapter_run_production_readiness_gate.stdout.log", artifact_names)
        self.assertIn("adapter_run_final_award_check.stdout.log", artifact_names)

    def test_non_dry_run_continues_after_adapter_failure_and_summarizes_truthfully(self) -> None:
        expected_scripts = [
            "network_demo/run_competition_demo.py",
            "network_demo/evaluation/run_tcegr_algorithm_benchmark.py",
            "network_demo/evaluation/run_benchmark.py",
            "network_demo/evaluation/run_dataset_realism_audit.py",
            "network_demo/evaluation/run_production_readiness_gate.py",
            "network_demo/evaluation/run_final_award_check.py",
        ]
        for relative in expected_scripts:
            self._write_adapter_stub(
                relative,
                exit_code=1 if relative.endswith("run_benchmark.py") else 0,
            )

        manager = self._new_manager(promote_to_docs=False)
        package = manager.register_package_dir(self.package_dir, name="adapter-package")
        run = manager.start_run(
            {
                "package_id": package.package_id,
                "dry_run": False,
                "scenario_scope": "single",
                "scenario_id": "CASE-RUNTIME-001",
                "run_benchmark": True,
                "run_gate": True,
                "run_final_check": True,
            }
        )

        self.assertEqual(run.status, "running")
        run = manager.wait_for_run(run.run_id, timeout=10)
        self.assertEqual(run.status, "failed")
        marker = run.run_dir / "artifacts" / "adapter_invocations.jsonl"
        invocations = [
            json.loads(line)["script"]
            for line in marker.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(invocations, expected_scripts)
        event_names = [item["event"] for item in run.events]
        self.assertIn("python_adapter_failed", event_names)
        self.assertIn("python_adapter_chain_completed", event_names)
        stage_status = {(item.get("stage"), item.get("details", {}).get("label")): item.get("status") for item in run.events if item.get("stage")}
        self.assertEqual(stage_status[("benchmark", "run_benchmark")], "failed")
        terminal_failures = [item for item in run.events if item.get("stage") == "failed"]
        self.assertEqual(terminal_failures[-1]["details"]["adapter_failed_labels"], ["run_benchmark"])
        artifact_names = {item["name"] for item in run.artifacts}
        self.assertIn("adapter_run_benchmark.stderr.log", artifact_names)
        self.assertIn("adapter_run_production_readiness_gate.stdout.log", artifact_names)
        self.assertIn("adapter_run_final_award_check.stdout.log", artifact_names)
        summary = json.loads((run.run_dir / "artifacts" / "run_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "failed")
        self.assertEqual(summary["adapter_failure_count"], 1)
        self.assertEqual(summary["adapter_failed_labels"], ["run_benchmark"])
        self.assertFalse(summary["competition_ready"])
        self.assertFalse(summary["controlled_pilot_ready"])
        self.assertFalse(summary["production_applicable"])

    def test_runtime_adapter_timeouts_allow_full_diagnosis_chain(self) -> None:
        manager = RuntimeManager(
            self.repo_root,
            promote_to_docs=False,
            python_executable=sys.executable,
        )

        self.assertEqual(manager._adapter_timeout_seconds("run_competition_demo"), 300)
        self.assertGreaterEqual(manager._adapter_timeout_seconds("run_tcegr_algorithm_benchmark"), 900)
        self.assertGreaterEqual(manager._adapter_timeout_seconds("run_benchmark"), 900)
        self.assertGreaterEqual(manager._adapter_timeout_seconds("run_production_readiness_gate"), 900)
        self.assertGreaterEqual(manager._adapter_timeout_seconds("run_final_award_check"), 900)

    def test_benchmark_summary_keeps_top_level_production_boundary_false(self) -> None:
        script = self.repo_root / "network_demo" / "evaluation" / "run_benchmark.py"
        script.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(__file__).resolve().parents[1] / "evaluation" / "run_benchmark.py", script)
        text = script.read_text(encoding="utf-8")

        self.assertIn('"production_applicable": False', text)

    def test_smoke_cli_exits_zero_against_temp_repo(self) -> None:
        script = Path(__file__).resolve().parents[1] / "runtime_api" / "serve.py"
        completed = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                str(script),
                "--smoke",
                "--repo-root",
                str(self.repo_root),
            ],
            cwd=Path(__file__).resolve().parents[2],
            capture_output=True,
            text=True,
            timeout=30,
            encoding="utf-8",
            errors="replace",
        )

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn('"status": "ok"', completed.stdout)
        self.assertIn('"production_applicable": false', completed.stdout)


if __name__ == "__main__":
    unittest.main()
