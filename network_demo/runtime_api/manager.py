from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from network_demo.markdown_localization import localize_markdown
except ModuleNotFoundError:
    import sys as _localize_sys
    from pathlib import Path as _LocalizePath

    for _localize_parent in _LocalizePath(__file__).resolve().parents:
        if (_localize_parent / "network_demo" / "markdown_localization.py").is_file():
            _localize_sys.path.insert(0, str(_localize_parent))
            break
    from network_demo.markdown_localization import localize_markdown

from .package_format import normalize_extracted_root, validate_package_root, validate_package_path


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def safe_slug(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value)
    cleaned = "-".join(part for part in cleaned.split("-") if part)
    return cleaned[:48] or "package"


@dataclass
class PackageRecord:
    package_id: str
    name: str
    input_dir: Path
    validation: dict[str, Any]
    uploaded_at: str = field(default_factory=utc_now_iso)

    def to_json(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "name": self.name,
            "input_dir": str(self.input_dir),
            "uploaded_at": self.uploaded_at,
            "valid": self.validation.get("valid", False),
            "scenario_count": self.validation.get("scenario_count", 0),
            "scenarios": self.validation.get("scenarios", []),
        }


@dataclass
class RunRecord:
    run_id: str
    package_id: str
    run_dir: Path
    config: dict[str, Any]
    status: str = "created"
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    events: list[dict[str, Any]] = field(default_factory=list)
    artifacts: list[dict[str, Any]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "package_id": self.package_id,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "run_dir": str(self.run_dir),
            "config": self.config,
            "production_applicable": False,
            "events_url": f"/runs/{self.run_id}/events",
            "artifacts_url": f"/runs/{self.run_id}/artifacts",
        }


class RuntimeManager:
    DEFAULT_BENCHMARK_WORKERS = 3
    DEMO_PACKAGE_MANIFEST_ID = "pkg-netsight-defense-full-demo"
    PRODUCTION_BOUNDARY_BLOCKERS = {
        "real_operator_profile",
        "operator_sample_mapping",
        "noc_receipt_contract_check",
        "noc_expert_feedback_production",
    }
    ADAPTER_TIMEOUT_SECONDS = {
        "run_competition_demo": 300,
        "run_tcegr_algorithm_benchmark": 900,
        "run_benchmark": 900,
        "run_dataset_realism_audit": 300,
        "run_production_readiness_gate": 900,
        "run_final_award_check": 900,
    }

    def __init__(
        self,
        repo_root: Path,
        *,
        runtime_root: Path | None = None,
        promote_to_docs: bool = False,
        python_executable: str | None = None,
        background_start_delay_seconds: float = 0.05,
    ) -> None:
        self.repo_root = repo_root.resolve()
        self.network_demo_root = self.repo_root / "network_demo"
        self.docs_dir = self.network_demo_root / "docs"
        self.runtime_root = (runtime_root or self.network_demo_root / "runtime_runs").resolve()
        self.upload_root = self.runtime_root / "_packages"
        self.promote_to_docs = promote_to_docs
        self.python_executable = python_executable or sys.executable
        self.background_start_delay_seconds = background_start_delay_seconds
        self.packages: dict[str, PackageRecord] = {}
        self.runs: dict[str, RunRecord] = {}
        self.artifact_index: dict[str, tuple[str, Path]] = {}
        self._lock = threading.RLock()
        self._threads: dict[str, threading.Thread] = {}
        self.runtime_root.mkdir(parents=True, exist_ok=True)
        self.upload_root.mkdir(parents=True, exist_ok=True)

    def health(self) -> dict[str, Any]:
        def web_path(path: Path) -> str:
            return str(path).replace("\\", "/")

        return {
            "status": "ok",
            "service": "netsight-runtime-api",
            "schema_version": "netsight.runtime_api.v1",
            "repo_root": web_path(self.repo_root),
            "runtime_root": web_path(self.runtime_root),
            "promote_to_docs": self.promote_to_docs,
            "production_applicable": False,
            "docs_dir": web_path(self.docs_dir),
        }

    def validate_path(self, package_path: Path) -> dict[str, Any]:
        return validate_package_path(package_path)

    def _new_package_id(self, name: str) -> str:
        return f"pkg-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{safe_slug(name)}-{uuid.uuid4().hex[:8]}"

    def _new_run_id(self) -> str:
        return f"run-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"

    def _build_synthetic_expert_labels(self, scenarios: list[Any]) -> dict[str, Any]:
        labels = []
        for scenario in scenarios:
            if not isinstance(scenario, dict):
                continue
            labels.append(
                {
                    "scenario_id": scenario.get("scenario_id"),
                    "root_cause": scenario.get("expected_root_cause"),
                    "root_cause_keywords": scenario.get("expected_root_cause_keywords", []),
                    "source": "scenario_catalog.expected_root_cause",
                    "production_applicable": False,
                }
            )
        return {
            "schema_version": "netsight.synthetic_expert_labels.v1",
            "label_boundary": "synthetic_from_scenario_catalog",
            "production_applicable": False,
            "labels": labels,
        }

    def register_package_dir(self, package_dir: Path, *, name: str | None = None) -> PackageRecord:
        validation = validate_package_root(package_dir)
        package_id = self._new_package_id(name or package_dir.name)
        target = self.upload_root / package_id / "input"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(package_dir, target)
        record = PackageRecord(
            package_id=package_id,
            name=name or package_dir.name,
            input_dir=target,
            validation=validate_package_root(target),
        )
        if not validation.get("valid"):
            record.validation = validation
        self.packages[package_id] = record
        return record

    def upload_zip_bytes(self, data: bytes, *, filename: str = "package.zip") -> PackageRecord:
        package_id = self._new_package_id(Path(filename).stem)
        base = self.upload_root / package_id
        raw = base / "raw" / filename
        input_dir = base / "input"
        raw.parent.mkdir(parents=True, exist_ok=True)
        input_dir.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(data)
        try:
            with zipfile.ZipFile(raw) as archive:
                for member in archive.infolist():
                    target = (input_dir / member.filename).resolve()
                    if not str(target).startswith(str(input_dir.resolve())):
                        raise ValueError(f"unsafe zip member path: {member.filename}")
                archive.extractall(input_dir)
        except zipfile.BadZipFile as exc:
            validation = {
                "schema_version": "netsight.data_package.validation.v1",
                "package_root": str(input_dir),
                "valid": False,
                "errors": [f"uploaded file is not a valid zip package: {exc}"],
                "warnings": [],
                "manifest": {},
                "required_files": [],
                "optional_files": [],
                "scenario_count": 0,
                "scenarios": [],
                "production_applicable": False,
            }
            record = PackageRecord(package_id=package_id, name=filename, input_dir=input_dir, validation=validation)
            self.packages[package_id] = record
            return record

        normalized = normalize_extracted_root(input_dir)
        if normalized != input_dir:
            temp_normalized = base / "_normalized"
            shutil.move(str(normalized), str(temp_normalized))
            shutil.rmtree(input_dir)
            shutil.move(str(temp_normalized), str(input_dir))

        record = PackageRecord(
            package_id=package_id,
            name=filename,
            input_dir=input_dir,
            validation=validate_package_root(input_dir),
        )
        self.packages[package_id] = record
        return record

    def register_full_demo_package(self) -> tuple[PackageRecord, Path]:
        package_id = self._new_package_id("defense-full-demo")
        base = self.upload_root / package_id
        input_dir = base / "input"
        if input_dir.exists():
            shutil.rmtree(input_dir)
        input_dir.mkdir(parents=True, exist_ok=True)

        data_source = self.network_demo_root / "data"
        workflow_source = self.network_demo_root / "workflows" / "network_diagnosis_workflow.json"
        if not data_source.is_dir():
            raise FileNotFoundError(f"demo data directory not found: {data_source}")
        scenario_source = data_source / "scenario_catalog.json"
        if not scenario_source.is_file():
            raise FileNotFoundError(f"demo scenario catalog not found: {scenario_source}")

        shutil.copytree(data_source, input_dir / "data", dirs_exist_ok=True)
        shutil.copy2(scenario_source, input_dir / "scenario_catalog.json")
        if workflow_source.is_file():
            workflow_target = input_dir / "workflows" / "network_diagnosis_workflow.json"
            workflow_target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(workflow_source, workflow_target)

        scenarios_payload = json.loads(scenario_source.read_text(encoding="utf-8"))
        scenarios = scenarios_payload.get("scenarios", []) if isinstance(scenarios_payload, dict) else []
        manifest = {
            "schema_version": "netsight.data_package.v1",
            "package_id": self.DEMO_PACKAGE_MANIFEST_ID,
            "name": "NetSight defense full demo package",
            "created_at": utc_now_iso(),
            "data_boundary": "synthetic_or_sanitized_replay",
            "production_applicable": False,
            "source": "network_demo/data baseline copied for defense demonstration",
        }
        self._write_json(input_dir / "manifest.json", manifest)
        self._write_json(input_dir / "data" / "expert_labels.json", self._build_synthetic_expert_labels(scenarios))

        zip_path = base / f"{self.DEMO_PACKAGE_MANIFEST_ID}.zip"
        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(input_dir.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(input_dir).as_posix())

        record = PackageRecord(
            package_id=package_id,
            name="NetSight defense full demo package",
            input_dir=input_dir,
            validation=validate_package_root(input_dir),
        )
        self.packages[package_id] = record
        return record, zip_path

    def list_packages(self) -> list[dict[str, Any]]:
        return [record.to_json() for record in self.packages.values()]

    def start_run(self, config: dict[str, Any]) -> RunRecord:
        package_id = str(config.get("package_id") or "")
        if package_id not in self.packages:
            raise KeyError(f"unknown package_id: {package_id}")
        package = self.packages[package_id]
        run_id = self._new_run_id()
        run_dir = self.runtime_root / run_id
        input_dir = run_dir / "input"
        artifacts_dir = run_dir / "artifacts"
        logs_dir = run_dir / "logs"
        input_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(package.input_dir, input_dir)
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        logs_dir.mkdir(parents=True, exist_ok=True)

        run_config = {
            "dry_run": bool(config.get("dry_run", False)),
            "scenario_scope": config.get("scenario_scope", "all"),
            "scenario_id": config.get("scenario_id"),
            "run_benchmark": bool(config.get("run_benchmark", True)),
            "run_gate": bool(config.get("run_gate", True)),
            "run_final_check": bool(config.get("run_final_check", True)),
            "promote_to_docs": self.promote_to_docs,
        }
        record = RunRecord(run_id=run_id, package_id=package_id, run_dir=run_dir, config=run_config, status="running")
        with self._lock:
            self.runs[run_id] = record
        self._event(record, "run_created", "Run directory created under network_demo/runtime_runs.")
        self._stage_event(
            record,
            "upload",
            "completed",
            "Runtime package was uploaded or registered and copied into this run.",
            {"package_id": package_id, "input_dir": str(input_dir)},
        )
        self._write_run_state(record)

        thread = threading.Thread(target=self._execute_run_after_handoff, args=(run_id,), daemon=True)
        with self._lock:
            self._threads[run_id] = thread
        thread.start()
        return record

    def _execute_run_after_handoff(self, run_id: str) -> None:
        if self.background_start_delay_seconds > 0:
            time.sleep(self.background_start_delay_seconds)
        self._execute_run(run_id)

    def wait_for_run(self, run_id: str, timeout: float = 30.0) -> RunRecord:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                thread = self._threads.get(run_id)
            if thread is None or not thread.is_alive():
                return self.get_run(run_id)
            thread.join(timeout=0.05)
        raise TimeoutError(f"run did not finish within {timeout:.1f}s: {run_id}")

    def _execute_run(self, run_id: str) -> None:
        record = self.get_run(run_id)
        input_dir = record.run_dir / "input"
        logs_dir = record.run_dir / "logs"

        validation = validate_package_root(input_dir)
        self._write_json(logs_dir / "package_validation.json", validation)
        self._register_artifact(record, logs_dir / "package_validation.json")
        if not validation.get("valid"):
            record.status = "failed"
            record.updated_at = utc_now_iso()
            self._stage_event(record, "package_validation", "failed", "Input package validation failed.", validation)
            self._event(record, "package_validation_failed", "Input package validation failed.", validation)
            self._stage_event(record, "failed", "failed", "Run failed during package validation.", {"failed_stage": "package_validation"})
            self._write_run_state(record)
            return
        self._stage_event(record, "package_validation", "completed", "Input package validated.", validation)
        self._event(record, "package_validated", "Input package validated.", validation)

        if record.config["dry_run"]:
            self._complete_dry_run(record, validation)
        else:
            self._complete_adapter_run(record, validation)
        self._write_run_state(record)

    def _complete_dry_run(self, record: RunRecord, validation: dict[str, Any]) -> None:
        self._stage_event(
            record,
            "diagnosis",
            "completed",
            "Diagnosis execution was simulated for dry-run; Python adapters were not invoked.",
            {"dry_run": True},
        )
        self._event(record, "diagnosis_dry_run", "Diagnosis execution was simulated; existing Python logic is not rewritten in browser.")
        if record.config["run_benchmark"]:
            self._stage_event(record, "tcegr", "completed", "T-CEGR benchmark intent recorded for dry-run.", {"dry_run": True})
            self._stage_event(record, "benchmark", "completed", "Benchmark adapter intent recorded for dry-run.", {"dry_run": True})
            self._stage_event(record, "dataset_audit", "completed", "Dataset audit adapter intent recorded for dry-run.", {"dry_run": True})
            self._event(record, "benchmark_adapter_ready", "Benchmark wrapper selected; dry-run records intent without touching docs.")
        if record.config["run_gate"]:
            self._stage_event(record, "production_gate", "completed", "Production gate adapter intent recorded for dry-run.", {"dry_run": True})
            self._event(record, "gate_adapter_ready", "Production gate wrapper selected; production_applicable remains false.")
        if record.config["run_final_check"]:
            self._stage_event(record, "final_award_check", "completed", "Final award check adapter intent recorded for dry-run.", {"dry_run": True})
            self._event(record, "final_check_adapter_ready", "Final award check wrapper selected; dry-run records intent.")
        self._stage_event(record, "artifact_packaging", "started", "Packaging dry-run artifacts.")
        self._write_summary_artifacts(record, validation, adapter_mode="dry_run", summary_status="completed")
        record.status = "completed"
        record.updated_at = utc_now_iso()
        self._stage_event(record, "artifact_packaging", "completed", "Dry-run artifacts are packaged.", {"artifact_count": len(record.artifacts)})
        self._event(record, "dry_run_completed", "Dry-run artifacts are available.")
        self._stage_event(record, "completed", "completed", "Dry-run completed successfully.", {"status": record.status})

    def _complete_adapter_run(self, record: RunRecord, validation: dict[str, Any]) -> None:
        adapter_mode = "promote_to_docs_adapter_chain" if self.promote_to_docs else "runtime_adapter_chain"
        if self.promote_to_docs:
            self._event(
                record,
                "promote_to_docs_enabled",
                "--promote-to-docs was enabled; Python adapters may refresh network_demo/docs.",
            )
        else:
            self._copy_docs_baseline(record)
            self._event(
                record,
                "runtime_adapter_chain_started",
                "Non-dry execution will run the full Python adapter chain against this run input and write outputs to run artifacts.",
            )
        adapter_results: list[dict[str, Any]] = []
        for stage, label, relative_script, args in self._adapter_plan(record):
            result = self._run_python_adapter(record, stage, label, relative_script, args)
            adapter_results.append(result)
        if self.promote_to_docs:
            self._copy_existing_evidence(record)
        self._stage_event(record, "artifact_packaging", "started", "Packaging runtime artifacts.")
        self._register_runtime_artifacts(record)
        acceptance = self._adapter_acceptance_summary(adapter_results)
        failed_results = acceptance["failed_results"]
        warning_results = acceptance["warning_results"]
        if failed_results:
            final_status = "failed"
            adapter_mode = "promote_to_docs_adapter_failed" if self.promote_to_docs else "runtime_adapter_failed"
            message = "Existing Python adapter chain completed with failures."
        else:
            final_status = "completed"
            message = (
                "Existing Python adapter chain completed with expected production-boundary warnings."
                if warning_results
                else "Existing Python adapter chain completed."
            )
        self._write_summary_artifacts(
            record,
            validation,
            adapter_mode=adapter_mode,
            adapter_results=adapter_results,
            summary_status=final_status,
        )
        record.status = final_status
        record.updated_at = utc_now_iso()
        self._stage_event(
            record,
            "artifact_packaging",
            "completed",
            "Runtime artifacts are packaged.",
            {"artifact_count": len(record.artifacts)},
        )
        self._event(
            record,
            "python_adapter_chain_completed",
            message,
            {
                "status": record.status,
                "adapter_total_count": len(adapter_results),
                "adapter_failure_count": len(failed_results),
                "adapter_failed_labels": [str(result.get("label")) for result in failed_results],
                "adapter_warning_count": len(warning_results),
                "adapter_warning_labels": [str(result.get("label")) for result in warning_results],
                "acceptance_state": acceptance["acceptance_state"],
                "boundary_blockers": acceptance["boundary_blockers"],
            },
        )
        terminal_event = "completed" if record.status == "completed" else "failed"
        self._stage_event(
            record,
            terminal_event,
            record.status,
            message if record.status == "completed" else "Run completed with adapter failures.",
            {
                "status": record.status,
                "adapter_failure_count": len(failed_results),
                "adapter_failed_labels": [str(result.get("label")) for result in failed_results],
                "adapter_warning_count": len(warning_results),
                "adapter_warning_labels": [str(result.get("label")) for result in warning_results],
                "failed_stages": [str(result.get("stage")) for result in failed_results],
                "acceptance_state": acceptance["acceptance_state"],
                "boundary_blockers": acceptance["boundary_blockers"],
            },
        )

    def _adapter_plan(self, record: RunRecord) -> list[tuple[str, str, str, list[str]]]:
        scenario_id = str(record.config.get("scenario_id") or "")
        single_args = ["--scenario-id", scenario_id] if record.config.get("scenario_scope") == "single" and scenario_id else []
        worker_args = ["--workers", str(self.DEFAULT_BENCHMARK_WORKERS)]
        benchmark_args = [*single_args, *worker_args]
        plan: list[tuple[str, str, str, list[str]]] = [
            ("diagnosis", "run_competition_demo", "network_demo/run_competition_demo.py", single_args),
        ]
        if record.config["run_benchmark"]:
            plan.extend(
                [
                    ("tcegr", "run_tcegr_algorithm_benchmark", "network_demo/evaluation/run_tcegr_algorithm_benchmark.py", benchmark_args),
                    ("benchmark", "run_benchmark", "network_demo/evaluation/run_benchmark.py", benchmark_args),
                ]
            )
        if record.config["run_benchmark"] or record.config["run_gate"] or record.config["run_final_check"]:
            plan.append(("dataset_audit", "run_dataset_realism_audit", "network_demo/evaluation/run_dataset_realism_audit.py", []))
        if record.config["run_gate"]:
            plan.append(("production_gate", "run_production_readiness_gate", "network_demo/evaluation/run_production_readiness_gate.py", []))
        if record.config["run_final_check"]:
            plan.append(("final_award_check", "run_final_award_check", "network_demo/evaluation/run_final_award_check.py", ["--skip-cockpit"]))
        return plan

    def _adapter_timeout_seconds(self, label: str) -> int:
        return self.ADAPTER_TIMEOUT_SECONDS.get(label, 300)

    def _run_python_adapter(
        self,
        record: RunRecord,
        stage: str,
        label: str,
        relative_script: str,
        args: list[str],
    ) -> dict[str, Any]:
        script = self.repo_root / relative_script
        logs_dir = record.run_dir / "logs"
        artifacts_dir = record.run_dir / "artifacts"
        logs_dir.mkdir(parents=True, exist_ok=True)
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        command = [self.python_executable, "-X", "utf8", str(script), *args]
        timeout_seconds = self._adapter_timeout_seconds(label)
        self._stage_event(
            record,
            stage,
            "started",
            f"Running existing Python adapter: {relative_script}",
            {"label": label, "script": relative_script, "command": command, "timeout_seconds": timeout_seconds},
        )
        self._event(
            record,
            "python_adapter_started",
            f"Running existing Python adapter: {relative_script}",
            {"command": command, "timeout_seconds": timeout_seconds},
        )

        env = os.environ.copy()
        env.update(
            {
                "NETWORK_DEMO_RUNTIME_RUN_DIR": str(record.run_dir),
                "NETWORK_DEMO_RUNTIME_INPUT_DIR": str(record.run_dir / "input"),
                "NETWORK_DEMO_RUNTIME_LOGS_DIR": str(logs_dir),
                "NETWORK_DEMO_RUNTIME_ARTIFACTS_DIR": str(artifacts_dir),
                "NETWORK_DEMO_RUNTIME_PACKAGE_ID": record.package_id,
                "NETWORK_DEMO_RUNTIME_SCENARIO_SCOPE": str(record.config.get("scenario_scope") or ""),
                "NETWORK_DEMO_RUNTIME_SCENARIO_ID": str(record.config.get("scenario_id") or ""),
                "NETWORK_DEMO_RUNTIME_PROMOTE_TO_DOCS": str(self.promote_to_docs).lower(),
                "NETWORK_DEMO_HANDOFF_OUTBOX_DIR": str(artifacts_dir / "noc_handoff_outbox"),
            }
        )
        receipt_path = record.run_dir / "input" / "data" / "noc_receipts.json"
        if receipt_path.is_file():
            env.setdefault("NETWORK_DEMO_RECEIPT_PATH", str(receipt_path))

        if not script.is_file():
            result = {
                "status": "failed",
                "stage": stage,
                "label": label,
                "script": relative_script,
                "command": command,
                "returncode": 127,
                "error": "script_not_found",
            }
            self._annotate_adapter_acceptance(result, artifacts_dir)
            self._write_adapter_result(record, label, result, "", "")
            self._stage_event(record, stage, "failed", f"Python adapter not found: {relative_script}", result)
            self._event(record, "python_adapter_failed", f"Python adapter not found: {relative_script}", result)
            return result

        try:
            completed = subprocess.run(
                command,
                cwd=self.repo_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                encoding="utf-8",
                errors="replace",
            )
            stdout = completed.stdout or ""
            stderr = completed.stderr or ""
            result = {
                "status": "ok" if completed.returncode == 0 else "failed",
                "stage": stage,
                "label": label,
                "script": relative_script,
                "command": command,
                "returncode": completed.returncode,
                "stdout_path": str(logs_dir / f"adapter_{label}.stdout.log"),
                "stderr_path": str(logs_dir / f"adapter_{label}.stderr.log"),
                "stdout_tail": stdout[-3000:],
                "stderr_tail": stderr[-3000:],
            }
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", errors="replace")
            stderr = exc.stderr if isinstance(exc.stderr, str) else (exc.stderr or b"").decode("utf-8", errors="replace")
            result = {
                "status": "timeout",
                "stage": stage,
                "label": label,
                "script": relative_script,
                "command": command,
                "returncode": 124,
                "timeout_seconds": timeout_seconds,
                "stdout_path": str(logs_dir / f"adapter_{label}.stdout.log"),
                "stderr_path": str(logs_dir / f"adapter_{label}.stderr.log"),
                "stdout_tail": stdout[-3000:],
                "stderr_tail": stderr[-3000:],
            }

        self._annotate_adapter_acceptance(result, artifacts_dir)
        self._write_adapter_result(record, label, result, stdout, stderr)
        presentation_status = str(result.get("presentation_status") or result.get("status"))
        acceptance_state = str(result.get("acceptance_state") or "")
        if presentation_status == "completed":
            message = (
                f"Python adapter completed with expected warning: {relative_script}"
                if acceptance_state == "warning"
                else f"Python adapter completed: {relative_script}"
            )
            self._stage_event(record, stage, "completed", message, result)
            self._event(record, "python_adapter_completed", message, result)
        else:
            self._stage_event(record, stage, "failed", f"Python adapter failed: {relative_script}", result)
            self._event(record, "python_adapter_failed", f"Python adapter failed: {relative_script}", result)
        return result

    def _annotate_adapter_acceptance(self, result: dict[str, Any], artifacts_dir: Path) -> None:
        label = str(result.get("label") or "")
        report = self._adapter_report(label, artifacts_dir)
        acceptance_state = "pass" if result.get("returncode") == 0 else "fail"
        presentation_status = "completed" if acceptance_state == "pass" else "failed"
        boundary_blockers: list[str] = []

        if label == "run_production_readiness_gate" and report:
            gate_boundary = self._production_gate_boundary_state(report)
            if gate_boundary["expected_warning"]:
                acceptance_state = "warning"
                presentation_status = "completed"
                boundary_blockers = gate_boundary["boundary_blockers"]
            elif report.get("status") == "ok" and report.get("production_applicable") is False:
                acceptance_state = "pass"
                presentation_status = "completed"
        elif label == "run_final_award_check" and report:
            if self._final_award_demo_ready(report):
                acceptance_state = "warning" if report.get("status") != "ok" else "pass"
                presentation_status = "completed"
                boundary_blockers = self._report_boundary_blockers(report)

        result["acceptance_state"] = acceptance_state
        result["presentation_status"] = presentation_status
        result["boundary_blockers"] = boundary_blockers

    def _adapter_report(self, label: str, artifacts_dir: Path) -> dict[str, Any]:
        report_names = {
            "run_production_readiness_gate": "production_readiness_gate.json",
            "run_final_award_check": "final_award_check.json",
            "run_benchmark": "benchmark_report.json",
            "run_tcegr_algorithm_benchmark": "tcegr_algorithm_benchmark.json",
            "run_dataset_realism_audit": "dataset_realism_audit.json",
            "run_competition_demo": "competition_demo_report.json",
        }
        report_name = report_names.get(label)
        if not report_name:
            return {}
        path = artifacts_dir / report_name
        if not path.is_file():
            return {}
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
        return payload if isinstance(payload, dict) else {}

    def _production_gate_boundary_state(self, report: dict[str, Any]) -> dict[str, Any]:
        summary = report.get("summary", {}) if isinstance(report.get("summary"), dict) else {}
        failed_errors = int(summary.get("failed_errors") or 0)
        failed_items = [
            item
            for item in report.get("checks", [])
            if isinstance(item, dict) and item.get("ok") is not True
        ]
        failed_names = {str(item.get("name")) for item in failed_items}
        warning_only = all(str(item.get("severity")) == "warning" for item in failed_items)
        expected = (
            report.get("status") == "warning"
            and report.get("competition_ready") is True
            and report.get("controlled_pilot_ready") is True
            and report.get("production_applicable") is False
            and failed_errors == 0
            and warning_only
            and failed_names
            and failed_names.issubset(self.PRODUCTION_BOUNDARY_BLOCKERS)
        )
        return {
            "expected_warning": bool(expected),
            "boundary_blockers": sorted(failed_names.intersection(self.PRODUCTION_BOUNDARY_BLOCKERS)),
        }

    def _final_award_demo_ready(self, report: dict[str, Any]) -> bool:
        return (
            report.get("competition_ready") is True
            and report.get("controlled_pilot_ready") is True
            and report.get("production_applicable") is False
        )

    def _report_boundary_blockers(self, report: dict[str, Any]) -> list[str]:
        blockers = report.get("production_blockers")
        if isinstance(blockers, list):
            names = {str(item) for item in blockers}
        else:
            names = set()
        return sorted(names.intersection(self.PRODUCTION_BOUNDARY_BLOCKERS) or self.PRODUCTION_BOUNDARY_BLOCKERS)

    def _adapter_acceptance_summary(self, adapter_results: list[dict[str, Any]]) -> dict[str, Any]:
        failed_results = [result for result in adapter_results if result.get("acceptance_state") == "fail"]
        warning_results = [result for result in adapter_results if result.get("acceptance_state") == "warning"]
        boundary_blockers = sorted(
            {
                str(blocker)
                for result in warning_results
                for blocker in result.get("boundary_blockers", [])
                if blocker
            }
            or (self.PRODUCTION_BOUNDARY_BLOCKERS if warning_results else set())
        )
        acceptance_state = "fail" if failed_results else ("warning" if warning_results else "pass")
        return {
            "acceptance_state": acceptance_state,
            "failed_results": failed_results,
            "warning_results": warning_results,
            "boundary_blockers": boundary_blockers,
        }

    def _write_adapter_result(
        self,
        record: RunRecord,
        label: str,
        result: dict[str, Any],
        stdout: str,
        stderr: str,
    ) -> None:
        logs_dir = record.run_dir / "logs"
        artifacts_dir = record.run_dir / "artifacts"
        stdout_path = logs_dir / f"adapter_{label}.stdout.log"
        stderr_path = logs_dir / f"adapter_{label}.stderr.log"
        stdout_path.write_text(stdout, encoding="utf-8")
        stderr_path.write_text(stderr, encoding="utf-8")
        result_path = artifacts_dir / f"adapter_{label}.json"
        self._write_json(result_path, result)
        self._register_artifact(record, result_path)
        self._register_artifact(record, stdout_path)
        self._register_artifact(record, stderr_path)

    def _copy_docs_baseline(self, record: RunRecord) -> None:
        artifacts_dir = record.run_dir / "artifacts"
        if not self.docs_dir.is_dir():
            return
        ignore = shutil.ignore_patterns(
            "node_modules",
            "test-results",
            "playwright-report",
            ".cache",
            "__pycache__",
        )
        for source in self.docs_dir.iterdir():
            target = artifacts_dir / source.name
            if source.is_dir():
                if target.exists():
                    continue
                shutil.copytree(source, target, ignore=ignore)
            elif source.is_file() and not target.exists():
                shutil.copy2(source, target)

    def _register_runtime_artifacts(self, record: RunRecord) -> None:
        artifacts_dir = record.run_dir / "artifacts"
        logs_dir = record.run_dir / "logs"
        existing = {Path(item["path"]).resolve() for item in record.artifacts}
        for root in (artifacts_dir, logs_dir):
            if not root.exists():
                continue
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.resolve() not in existing:
                    self._register_artifact(record, path)
                    existing.add(path.resolve())

    def _copy_existing_evidence(self, record: RunRecord) -> None:
        artifacts_dir = record.run_dir / "artifacts"
        for name in (
            "competition_demo_report.json",
            "tcegr_algorithm_benchmark.json",
            "dataset_realism_audit.json",
            "production_readiness_gate.json",
            "final_award_check.json",
            "scorecard.json",
        ):
            source = self.docs_dir / name
            if source.is_file():
                target = artifacts_dir / f"current_docs_{name}"
                shutil.copy2(source, target)
                self._register_artifact(record, target)

    def _write_summary_artifacts(
        self,
        record: RunRecord,
        validation: dict[str, Any],
        *,
        adapter_mode: str,
        adapter_results: list[dict[str, Any]] | None = None,
        summary_status: str | None = None,
    ) -> None:
        adapter_results = adapter_results or []
        acceptance = self._adapter_acceptance_summary(adapter_results)
        failed_results = acceptance["failed_results"]
        warning_results = acceptance["warning_results"]
        adapter_failed_labels = [str(result.get("label")) for result in failed_results]
        adapter_warning_labels = [str(result.get("label")) for result in warning_results]
        effective_status = summary_status or record.status
        run_completed = effective_status == "completed"
        summary = {
            "schema_version": "netsight.runtime_run_summary.v1",
            "run_id": record.run_id,
            "package_id": record.package_id,
            "status": effective_status,
            "adapter_mode": adapter_mode,
            "adapter_total_count": len(adapter_results),
            "adapter_success_count": len(adapter_results) - len(failed_results),
            "adapter_failure_count": len(failed_results),
            "adapter_failed_labels": adapter_failed_labels,
            "adapter_warning_count": len(warning_results),
            "adapter_warning_labels": adapter_warning_labels,
            "adapter_nonzero_returncode_count": sum(1 for result in adapter_results if result.get("returncode") != 0),
            "acceptance_state": acceptance["acceptance_state"],
            "adapter_results": adapter_results,
            "config": record.config,
            "scenario_count": validation.get("scenario_count", 0),
            "scenarios": validation.get("scenarios", []),
            "production_applicable": False,
            "competition_ready": run_completed,
            "controlled_pilot_ready": run_completed,
            "demo_ready": run_completed and acceptance["acceptance_state"] in {"pass", "warning"},
            "boundary_blockers": acceptance["boundary_blockers"],
            "input_dir": str(record.run_dir / "input"),
            "artifacts_dir": str(record.run_dir / "artifacts"),
            "logs_dir": str(record.run_dir / "logs"),
            "boundary": (
                "Local runtime API provides one-stop frontend operation. Core diagnosis, T-CEGR, MCP, "
                "NOC receipts, benchmark, gate, and final checks remain Python-backed adapters."
            ),
        }
        json_path = record.run_dir / "artifacts" / "run_summary.json"
        md_path = record.run_dir / "artifacts" / "run_summary.md"
        self._write_json(json_path, summary)
        md_path.write_text(
            localize_markdown(
                "\n".join(
                    [
                        "# Runtime Run Summary",
                        "",
                        f"- run_id: `{record.run_id}`",
                        f"- package_id: `{record.package_id}`",
                        f"- status: `{summary['status']}`",
                        f"- adapter_mode: `{adapter_mode}`",
                        f"- adapter_total_count: `{summary['adapter_total_count']}`",
                        f"- adapter_failure_count: `{summary['adapter_failure_count']}`",
                        f"- adapter_warning_count: `{summary['adapter_warning_count']}`",
                        f"- acceptance_state: `{summary['acceptance_state']}`",
                        f"- scenario_count: `{summary['scenario_count']}`",
                        "- production_applicable: `false`",
                        f"- competition_ready: `{summary['competition_ready']}`",
                        f"- controlled_pilot_ready: `{summary['controlled_pilot_ready']}`",
                        f"- demo_ready: `{summary['demo_ready']}`",
                        "",
                        "This run is front-end one-stop operation backed by local Python runtime adapters, not pure browser offline computation.",
                        "",
                    ]
                )
            ),
            encoding="utf-8",
        )
        self._register_artifact(record, json_path)
        self._register_artifact(record, md_path)

    def _event(
        self,
        record: RunRecord,
        event: str,
        message: str,
        details: dict[str, Any] | None = None,
        *,
        stage: str | None = None,
        status: str | None = None,
    ) -> None:
        with self._lock:
            entry = {
                "sequence": len(record.events) + 1,
                "timestamp": utc_now_iso(),
                "event": event,
                "message": message,
                "details": details or {},
            }
            if stage:
                entry["stage"] = stage
            if status:
                entry["status"] = status
            record.events.append(entry)
            record.updated_at = entry["timestamp"]
        logs_dir = record.run_dir / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        with (logs_dir / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._write_run_state(record)

    def _stage_event(
        self,
        record: RunRecord,
        stage: str,
        status: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        payload = {"stage": stage, "status": status, **(details or {})}
        self._event(record, stage, message, payload, stage=stage, status=status)

    def _register_artifact(self, record: RunRecord, path: Path) -> None:
        artifact_id = f"artifact-{uuid.uuid4().hex[:12]}"
        item = {
            "artifact_id": artifact_id,
            "run_id": record.run_id,
            "name": path.name,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "content_type": self._content_type(path),
        }
        with self._lock:
            existing_paths = {Path(artifact["path"]).resolve() for artifact in record.artifacts}
            if path.resolve() in existing_paths:
                return
            record.artifacts.append(item)
            self.artifact_index[artifact_id] = (record.run_id, path)
        self._write_run_state(record)

    def _content_type(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".json":
            return "application/json"
        if suffix in {".md", ".markdown"}:
            return "text/markdown"
        return "text/plain"

    def _write_run_state(self, record: RunRecord) -> None:
        with self._lock:
            payload = record.to_json()
            events = list(record.events)
            artifacts = list(record.artifacts)
        self._write_json(record.run_dir / "run_state.json", payload)
        self._write_json(record.run_dir / "events.json", {"events": events})
        self._write_json(record.run_dir / "artifacts.json", {"artifacts": artifacts})

    def _write_json(self, path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_run(self, run_id: str) -> RunRecord:
        with self._lock:
            if run_id not in self.runs:
                raise KeyError(f"unknown run_id: {run_id}")
            return self.runs[run_id]

    def artifact_payload(self, artifact_id: str) -> dict[str, Any]:
        if artifact_id not in self.artifact_index:
            raise KeyError(f"unknown artifact_id: {artifact_id}")
        run_id, path = self.artifact_index[artifact_id]
        item = next(
            artifact for artifact in self.runs[run_id].artifacts if artifact["artifact_id"] == artifact_id
        )
        if path.suffix.lower() == ".json":
            content = json.loads(path.read_text(encoding="utf-8"))
            return {**item, "summary": content}
        return {**item, "text": path.read_text(encoding="utf-8")}
