from __future__ import annotations

import json
import sys
import tempfile
from copy import deepcopy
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
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from network_demo.evaluation.run_noc_expert_feedback_audit import (
    DEFAULT_BENCHMARK_JSON,
    DEFAULT_FEEDBACK_PATH,
    DEFAULT_OUTPUT_JSON,
    DEFAULT_OUTPUT_MD,
    run_audit,
)


DEFAULT_SMOKE_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit_smoke.json"
DEFAULT_SMOKE_MD = REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit_smoke.md"


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _run_with_payload(payload: dict[str, Any], require_production_feedback: bool = False) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="network_demo_expert_feedback_") as temp_dir:
        feedback_path = Path(temp_dir) / "noc_expert_feedback.json"
        _write(feedback_path, payload)
        return run_audit(
            feedback_path=feedback_path,
            benchmark_json=DEFAULT_BENCHMARK_JSON,
            output_json=None,
            output_md=None,
            require_production_feedback=require_production_feedback,
        )


def _case_default() -> dict[str, Any]:
    return run_audit(
        feedback_path=DEFAULT_FEEDBACK_PATH,
        benchmark_json=DEFAULT_BENCHMARK_JSON,
        output_json=DEFAULT_OUTPUT_JSON,
        output_md=DEFAULT_OUTPUT_MD,
    )


def _case_missing_feedback(base_payload: dict[str, Any]) -> dict[str, Any]:
    payload = deepcopy(base_payload)
    payload["records"] = payload.get("records", [])[:-1]
    return _run_with_payload(payload)


def _case_disagreement(base_payload: dict[str, Any]) -> dict[str, Any]:
    payload = deepcopy(base_payload)
    record = payload["records"][0]
    record["root_cause_agreement"] = "disagree"
    record["top3_agreement"] = False
    record["action_governance_agreement"] = "disagree"
    record["closure_decision_agreement"] = "disagree"
    record["false_dispatch_risk"] = "high"
    return _run_with_payload(payload)


def _case_require_production(base_payload: dict[str, Any]) -> dict[str, Any]:
    return _run_with_payload(deepcopy(base_payload), require_production_feedback=True)


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# NOC Expert Feedback Audit Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- case_count: `{report.get('case_count')}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in report.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    lines.extend(["", "## Cases", ""])
    for case in report.get("cases", []):
        lines.append(
            f"- `{case.get('name')}`: status=`{case.get('status')}`, "
            f"root_cause_rate=`{case.get('root_cause_agreement_rate')}`, "
            f"production_feedback=`{case.get('production_feedback_evidence')}`"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke(
    output_json: Path | None = DEFAULT_SMOKE_JSON,
    output_md: Path | None = DEFAULT_SMOKE_MD,
) -> dict[str, Any]:
    base_payload = _load(DEFAULT_FEEDBACK_PATH)
    default = _case_default()
    missing = _case_missing_feedback(base_payload)
    disagreement = _case_disagreement(base_payload)
    production_required = _case_require_production(base_payload)

    cases = [
        {
            "name": "default_rehearsal_feedback_passes",
            "status": default.get("status"),
            "scenario_count": default.get("scenario_count"),
            "feedback_record_count": default.get("feedback_record_count"),
            "production_feedback_evidence": default.get("production_feedback_evidence"),
            "root_cause_agreement_rate": default.get("agreement_summary", {}).get("root_cause_agreement_rate"),
        },
        {
            "name": "missing_scenario_feedback_blocks",
            "status": missing.get("status"),
            "missing_scenarios": missing.get("missing_scenarios"),
            "checks": missing.get("checks"),
        },
        {
            "name": "expert_disagreement_blocks",
            "status": disagreement.get("status"),
            "agreement_summary": disagreement.get("agreement_summary"),
            "checks": disagreement.get("checks"),
        },
        {
            "name": "production_requirement_blocks_rehearsal_feedback",
            "status": production_required.get("status"),
            "production_feedback_evidence": production_required.get("production_feedback_evidence"),
            "checks": production_required.get("checks"),
        },
    ]
    checks = {
        "default_rehearsal_feedback_passes": default.get("status") == "ok"
        and default.get("scenario_count") == 10
        and default.get("feedback_record_count") == 10
        and default.get("production_feedback_evidence") is False
        and default.get("agreement_summary", {}).get("root_cause_agreement_rate") == 1.0,
        "missing_scenario_feedback_blocks": missing.get("status") == "failed"
        and bool(missing.get("missing_scenarios"))
        and missing.get("checks", {}).get("scenario_coverage_complete") is False,
        "expert_disagreement_blocks": disagreement.get("status") == "failed"
        and disagreement.get("checks", {}).get("top3_agreement_complete") is False
        and disagreement.get("checks", {}).get("no_high_false_dispatch_risk") is False,
        "production_requirement_blocks_rehearsal_feedback": production_required.get("status") == "failed"
        and production_required.get("checks", {}).get("production_feedback_requirement") is False,
        "default_audit_artifacts_written": DEFAULT_OUTPUT_JSON.exists() and DEFAULT_OUTPUT_MD.exists(),
    }
    report = {
        "schema_version": "noc_expert_feedback_audit_smoke.v1",
        "status": "ok" if all(checks.values()) else "failed",
        "case_count": len(cases),
        "checks": checks,
        "cases": cases,
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    report = run_smoke()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
