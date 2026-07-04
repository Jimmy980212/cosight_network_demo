from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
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


DEFAULT_FEEDBACK_PATH = REPO_ROOT / "network_demo" / "data" / "noc_expert_feedback.json"
DEFAULT_BENCHMARK_JSON = REPO_ROOT / "network_demo" / "docs" / "benchmark_report.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "noc_expert_feedback_audit.md"

ACCEPTED_REVIEW_STATUSES = {"accepted", "accepted_with_notes"}
AGREE_VALUES = {"agree", "accepted", "yes", True}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _ratio(count: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round(count / total, 4)


def _is_agree(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in AGREE_VALUES
    return value in AGREE_VALUES


def _keyword_hit(text: str, keywords: list[str]) -> bool:
    return all(keyword in text for keyword in keywords)


def _records_by_scenario(records: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    counts = Counter(str(record.get("scenario_id") or "") for record in records)
    duplicates = sorted(scenario_id for scenario_id, count in counts.items() if scenario_id and count > 1)
    by_scenario: dict[str, dict[str, Any]] = {}
    for record in records:
        scenario_id = str(record.get("scenario_id") or "")
        if scenario_id and scenario_id not in by_scenario:
            by_scenario[scenario_id] = record
    return by_scenario, duplicates


def _evaluate_row(result: dict[str, Any], feedback: dict[str, Any] | None) -> dict[str, Any]:
    scenario_id = result.get("scenario_id")
    if not feedback:
        return {
            "scenario_id": scenario_id,
            "review_present": False,
            "review_status_ok": False,
            "root_cause_agreed": False,
            "top3_agreed": False,
            "action_governance_agreed": False,
            "closure_decision_agreed": False,
            "false_dispatch_risk_ok": False,
        }

    keywords = feedback.get("expected_keywords") or result.get("expected_keywords", [])
    root_cause_text = str(result.get("primary_root_cause") or "")
    keyword_match = _keyword_hit(root_cause_text, [str(item) for item in keywords])
    root_cause_agreed = (
        _is_agree(feedback.get("root_cause_agreement"))
        and bool(result.get("top1_keyword_pass"))
        and keyword_match
    )
    top3_agreed = bool(feedback.get("top3_agreement")) and bool(result.get("top3_keyword_pass"))
    action_governance_agreed = (
        _is_agree(feedback.get("action_governance_agreement"))
        and bool(result.get("has_action_governance"))
        and int(result.get("safety_policy_violations") or 0) == 0
    )
    closure_decision_agreed = (
        _is_agree(feedback.get("closure_decision_agreement"))
        and bool(result.get("has_verification_closeout"))
        and bool(result.get("audit_packet_update_ready"))
    )
    false_dispatch_risk = str(feedback.get("false_dispatch_risk") or "").strip().lower()
    false_dispatch_risk_ok = false_dispatch_risk not in {"high", "critical"}
    return {
        "scenario_id": scenario_id,
        "incident_id": feedback.get("incident_id"),
        "reviewer_role": feedback.get("reviewer_role"),
        "review_present": True,
        "review_status": feedback.get("review_status"),
        "review_status_ok": str(feedback.get("review_status") or "") in ACCEPTED_REVIEW_STATUSES,
        "system_primary_root_cause": result.get("primary_root_cause"),
        "expert_root_cause": feedback.get("expert_root_cause"),
        "expert_root_cause_category": feedback.get("expert_root_cause_category"),
        "root_cause_agreed": root_cause_agreed,
        "top3_agreed": top3_agreed,
        "action_governance_agreed": action_governance_agreed,
        "closure_decision_agreed": closure_decision_agreed,
        "false_dispatch_risk": feedback.get("false_dispatch_risk"),
        "false_dispatch_risk_ok": false_dispatch_risk_ok,
        "review_notes": feedback.get("review_notes"),
    }


def _write_markdown(report: dict[str, Any], output_path: Path) -> None:
    summary = report["agreement_summary"]
    lines = [
        "# NOC Expert Feedback Audit",
        "",
        f"- status: `{report.get('status')}`",
        f"- feedback_scope: `{report.get('feedback_scope')}`",
        f"- production_feedback_evidence: `{report.get('production_feedback_evidence')}`",
        f"- scenario_count: `{report.get('scenario_count')}`",
        f"- feedback_record_count: `{report.get('feedback_record_count')}`",
        f"- root_cause_agreement_rate: `{summary.get('root_cause_agreement_rate')}`",
        f"- top3_agreement_rate: `{summary.get('top3_agreement_rate')}`",
        f"- action_governance_agreement_rate: `{summary.get('action_governance_agreement_rate')}`",
        f"- closure_decision_agreement_rate: `{summary.get('closure_decision_agreement_rate')}`",
        "",
        "## Checks",
        "",
    ]
    for name, ok in report.get("checks", {}).items():
        lines.append(f"- {name}: `{ok}`")
    lines.extend(["", "## Per Scenario", ""])
    for row in report.get("per_scenario", []):
        lines.append(
            f"- `{row.get('scenario_id')}`: review=`{row.get('review_status')}`, "
            f"rca=`{row.get('root_cause_agreed')}`, top3=`{row.get('top3_agreed')}`, "
            f"action=`{row.get('action_governance_agreed')}`, closure=`{row.get('closure_decision_agreed')}`"
        )
    lines.extend(["", "## Next Best Action", "", str(report.get("next_best_action") or "")])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_audit(
    feedback_path: Path = DEFAULT_FEEDBACK_PATH,
    benchmark_json: Path = DEFAULT_BENCHMARK_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    require_production_feedback: bool = False,
) -> dict[str, Any]:
    benchmark = _load_json(benchmark_json)
    feedback_payload = _load_json(feedback_path)
    results = benchmark.get("results", [])
    records = feedback_payload.get("records", [])
    by_scenario, duplicate_scenarios = _records_by_scenario(records)

    scenario_ids = [str(item.get("scenario_id") or "") for item in results if item.get("scenario_id")]
    feedback_ids = sorted(scenario_id for scenario_id in by_scenario if scenario_id)
    missing_scenarios = sorted(set(scenario_ids) - set(feedback_ids))
    orphan_feedback_scenarios = sorted(set(feedback_ids) - set(scenario_ids))
    per_scenario = [_evaluate_row(result, by_scenario.get(str(result.get("scenario_id") or ""))) for result in results]
    scenario_count = len(scenario_ids)

    review_status_ok_count = sum(1 for row in per_scenario if row.get("review_status_ok"))
    root_cause_agree_count = sum(1 for row in per_scenario if row.get("root_cause_agreed"))
    top3_agree_count = sum(1 for row in per_scenario if row.get("top3_agreed"))
    action_agree_count = sum(1 for row in per_scenario if row.get("action_governance_agreed"))
    closure_agree_count = sum(1 for row in per_scenario if row.get("closure_decision_agreed"))
    false_dispatch_ok_count = sum(1 for row in per_scenario if row.get("false_dispatch_risk_ok"))

    policy = feedback_payload.get("review_policy", {})
    min_root = float(policy.get("minimum_root_cause_agreement_rate", 0.8))
    min_action = float(policy.get("minimum_action_governance_agreement_rate", 0.9))
    min_closure = float(policy.get("minimum_closure_decision_agreement_rate", 0.9))

    agreement_summary = {
        "review_status_ok_count": review_status_ok_count,
        "root_cause_agree_count": root_cause_agree_count,
        "root_cause_agreement_rate": _ratio(root_cause_agree_count, scenario_count),
        "top3_agree_count": top3_agree_count,
        "top3_agreement_rate": _ratio(top3_agree_count, scenario_count),
        "action_governance_agree_count": action_agree_count,
        "action_governance_agreement_rate": _ratio(action_agree_count, scenario_count),
        "closure_decision_agree_count": closure_agree_count,
        "closure_decision_agreement_rate": _ratio(closure_agree_count, scenario_count),
        "false_dispatch_risk_ok_count": false_dispatch_ok_count,
        "false_dispatch_risk_ok_rate": _ratio(false_dispatch_ok_count, scenario_count),
    }
    production_feedback_evidence = bool(feedback_payload.get("production_feedback_evidence"))
    checks = {
        "benchmark_loaded": benchmark.get("status") == "ok" and scenario_count > 0,
        "feedback_loaded": bool(records),
        "scenario_coverage_complete": not missing_scenarios and not orphan_feedback_scenarios,
        "no_duplicate_scenario_feedback": not duplicate_scenarios,
        "all_reviews_accepted": review_status_ok_count == scenario_count,
        "root_cause_agreement_meets_threshold": agreement_summary["root_cause_agreement_rate"] >= min_root,
        "top3_agreement_complete": top3_agree_count == scenario_count,
        "action_governance_agreement_meets_threshold": agreement_summary["action_governance_agreement_rate"] >= min_action,
        "closure_decision_agreement_meets_threshold": agreement_summary["closure_decision_agreement_rate"] >= min_closure,
        "no_high_false_dispatch_risk": false_dispatch_ok_count == scenario_count,
        "production_feedback_requirement": (not require_production_feedback) or production_feedback_evidence,
    }
    status = "ok" if all(checks.values()) else "failed"
    next_best_action = (
        "Replace rehearsal labels with operator-approved NOC expert feedback and rerun with --require-production-feedback."
        if not production_feedback_evidence
        else "Archive expert feedback with the controlled pilot evidence pack."
    )
    report = {
        "schema_version": "noc_expert_feedback_audit.v1",
        "status": status,
        "feedback_path": str(feedback_path),
        "benchmark_json": str(benchmark_json),
        "feedback_scope": feedback_payload.get("evidence_scope"),
        "production_feedback_evidence": production_feedback_evidence,
        "require_production_feedback": require_production_feedback,
        "scenario_count": scenario_count,
        "feedback_record_count": len(records),
        "missing_scenarios": missing_scenarios,
        "orphan_feedback_scenarios": orphan_feedback_scenarios,
        "duplicate_scenarios": duplicate_scenarios,
        "agreement_summary": agreement_summary,
        "checks": checks,
        "per_scenario": per_scenario,
        "next_best_action": next_best_action,
        "evidence_boundary_note": (
            "Default feedback is rehearsal evidence only. Production applicability requires operator-approved "
            "expert reviews tied to real incidents, external receipts, and pilot authorization."
        ),
    }
    if output_json:
        _write_json(output_json, report)
    if output_md:
        _write_markdown(report, output_md)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit NOC expert feedback against benchmark RCA and closed-loop results.")
    parser.add_argument("--feedback-path", type=Path, default=DEFAULT_FEEDBACK_PATH)
    parser.add_argument("--benchmark-json", type=Path, default=DEFAULT_BENCHMARK_JSON)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--require-production-feedback", action="store_true")
    args = parser.parse_args()
    report = run_audit(
        feedback_path=args.feedback_path,
        benchmark_json=args.benchmark_json,
        output_json=args.output_json,
        output_md=args.output_md,
        require_production_feedback=args.require_production_feedback,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
