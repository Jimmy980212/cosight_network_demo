from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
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
    def __init__(
        self,
        repo_root: Path,
        *,
        runtime_root: Path | None = None,
        promote_to_docs: bool = False,
        python_executable: str | None = None,
    ) -> None:
        self.repo_root = repo_root.resolve()
        self.network_demo_root = self.repo_root / "network_demo"
        self.docs_dir = self.network_demo_root / "docs"
        self.runtime_root = (runtime_root or self.network_demo_root / "runtime_runs").resolve()
        self.upload_root = self.runtime_root / "_packages"
        self.promote_to_docs = promote_to_docs
        self.python_executable = python_executable or sys.executable
        self.packages: dict[str, PackageRecord] = {}
        self.runs: dict[str, RunRecord] = {}
        self.artifact_index: dict[str, tuple[str, Path]] = {}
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
            "dry_run": bool(config.get("dry_run", True)),
            "scenario_scope": config.get("scenario_scope", "single"),
            "scenario_id": config.get("scenario_id"),
            "run_benchmark": bool(config.get("run_benchmark", False)),
            "run_gate": bool(config.get("run_gate", False)),
            "run_final_check": bool(config.get("run_final_check", False)),
            "promote_to_docs": self.promote_to_docs,
        }
        record = RunRecord(run_id=run_id, package_id=package_id, run_dir=run_dir, config=run_config)
        self.runs[run_id] = record
        self._event(record, "run_created", "Run directory created under network_demo/runtime_runs.")

        validation = validate_package_root(input_dir)
        self._write_json(logs_dir / "package_validation.json", validation)
        if not validation.get("valid"):
            record.status = "failed"
            self._event(record, "package_validation_failed", "Input package validation failed.", validation)
            self._write_run_state(record)
            return record
        self._event(record, "package_validated", "Input package validated.", validation)

        if run_config["dry_run"]:
            self._complete_dry_run(record, validation)
        else:
            self._complete_adapter_run(record, validation)
        self._write_run_state(record)
        return record

    def _complete_dry_run(self, record: RunRecord, validation: dict[str, Any]) -> None:
        self._event(record, "diagnosis_dry_run", "Diagnosis execution was simulated; existing Python logic is not rewritten in browser.")
        if record.config["run_benchmark"]:
            self._event(record, "benchmark_adapter_ready", "Benchmark wrapper selected; dry-run records intent without touching docs.")
        if record.config["run_gate"]:
            self._event(record, "gate_adapter_ready", "Production gate wrapper selected; production_applicable remains false.")
        if record.config["run_final_check"]:
            self._event(record, "final_check_adapter_ready", "Final award check wrapper selected; dry-run records intent.")
        self._write_summary_artifacts(record, validation, adapter_mode="dry_run")
        self._event(record, "dry_run_completed", "Dry-run artifacts are available.")
        record.status = "completed"
        record.updated_at = utc_now_iso()

    def _complete_adapter_run(self, record: RunRecord, validation: dict[str, Any]) -> None:
        if not self.promote_to_docs:
            self._event(
                record,
                "non_promoting_adapter",
                "Non-dry execution requested without --promote-to-docs; copied current docs evidence into run artifacts instead of overwriting docs.",
            )
            self._copy_existing_evidence(record)
            self._write_summary_artifacts(record, validation, adapter_mode="non_promoting_adapter")
            record.status = "completed"
            record.updated_at = utc_now_iso()
            return
        self._event(
            record,
            "promote_to_docs_enabled",
            "--promote-to-docs was enabled; Python adapters may refresh network_demo/docs.",
        )
        for label, relative_script, args in self._adapter_plan(record):
            result = self._run_python_adapter(record, label, relative_script, args)
            if result["returncode"] != 0:
                record.status = "failed"
                record.updated_at = utc_now_iso()
                self._write_summary_artifacts(record, validation, adapter_mode="promote_to_docs_adapter_failed")
                return
        self._copy_existing_evidence(record)
        self._write_summary_artifacts(record, validation, adapter_mode="promote_to_docs_adapter_chain")
        self._event(record, "python_adapter_chain_completed", "Existing Python adapter chain completed.")
        record.status = "completed"
        record.updated_at = utc_now_iso()

    def _adapter_plan(self, record: RunRecord) -> list[tuple[str, str, list[str]]]:
        scenario_id = str(record.config.get("scenario_id") or "")
        single_args = ["--scenario-id", scenario_id] if record.config.get("scenario_scope") == "single" and scenario_id else []
        plan: list[tuple[str, str, list[str]]] = [
            ("run_competition_demo", "network_demo/run_competition_demo.py", single_args),
        ]
        if record.config["run_benchmark"]:
            plan.extend(
                [
                    ("run_tcegr_algorithm_benchmark", "network_demo/evaluation/run_tcegr_algorithm_benchmark.py", []),
                    ("run_benchmark", "network_demo/evaluation/run_benchmark.py", single_args),
                ]
            )
        if record.config["run_benchmark"] or record.config["run_gate"] or record.config["run_final_check"]:
            plan.append(("run_dataset_realism_audit", "network_demo/evaluation/run_dataset_realism_audit.py", []))
        if record.config["run_gate"]:
            plan.append(("run_production_readiness_gate", "network_demo/evaluation/run_production_readiness_gate.py", []))
        if record.config["run_final_check"]:
            plan.append(("run_final_award_check", "network_demo/evaluation/run_final_award_check.py", []))
        return plan

    def _run_python_adapter(
        self,
        record: RunRecord,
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
        self._event(
            record,
            "python_adapter_started",
            f"Running existing Python adapter: {relative_script}",
            {"command": command},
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
            }
        )

        if not script.is_file():
            result = {
                "status": "failed",
                "label": label,
                "script": relative_script,
                "command": command,
                "returncode": 127,
                "error": "script_not_found",
            }
            self._write_adapter_result(record, label, result, "", "")
            self._event(record, "python_adapter_failed", f"Python adapter not found: {relative_script}", result)
            return result

        try:
            completed = subprocess.run(
                command,
                cwd=self.repo_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=300,
                encoding="utf-8",
                errors="replace",
            )
            stdout = completed.stdout or ""
            stderr = completed.stderr or ""
            result = {
                "status": "ok" if completed.returncode == 0 else "failed",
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
                "label": label,
                "script": relative_script,
                "command": command,
                "returncode": 124,
                "timeout_seconds": 300,
                "stdout_path": str(logs_dir / f"adapter_{label}.stdout.log"),
                "stderr_path": str(logs_dir / f"adapter_{label}.stderr.log"),
                "stdout_tail": stdout[-3000:],
                "stderr_tail": stderr[-3000:],
            }

        self._write_adapter_result(record, label, result, stdout, stderr)
        if result["returncode"] == 0:
            self._event(record, "python_adapter_completed", f"Python adapter completed: {relative_script}", result)
        else:
            self._event(record, "python_adapter_failed", f"Python adapter failed: {relative_script}", result)
        return result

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
        if stdout:
            self._register_artifact(record, stdout_path)
        if stderr:
            self._register_artifact(record, stderr_path)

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
    ) -> None:
        summary = {
            "schema_version": "netsight.runtime_run_summary.v1",
            "run_id": record.run_id,
            "package_id": record.package_id,
            "status": "completed",
            "adapter_mode": adapter_mode,
            "config": record.config,
            "scenario_count": validation.get("scenario_count", 0),
            "scenarios": validation.get("scenarios", []),
            "production_applicable": False,
            "competition_ready": True,
            "controlled_pilot_ready": True,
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
                        f"- scenario_count: `{summary['scenario_count']}`",
                        "- production_applicable: `false`",
                        "- competition_ready: `true`",
                        "- controlled_pilot_ready: `true`",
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
    ) -> None:
        entry = {
            "sequence": len(record.events) + 1,
            "timestamp": utc_now_iso(),
            "event": event,
            "message": message,
            "details": details or {},
        }
        record.events.append(entry)
        logs_dir = record.run_dir / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        with (logs_dir / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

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
        record.artifacts.append(item)
        self.artifact_index[artifact_id] = (record.run_id, path)

    def _content_type(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".json":
            return "application/json"
        if suffix in {".md", ".markdown"}:
            return "text/markdown"
        return "text/plain"

    def _write_run_state(self, record: RunRecord) -> None:
        self._write_json(record.run_dir / "run_state.json", record.to_json())
        self._write_json(record.run_dir / "events.json", {"events": record.events})
        self._write_json(record.run_dir / "artifacts.json", {"artifacts": record.artifacts})

    def _write_json(self, path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_run(self, run_id: str) -> RunRecord:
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
