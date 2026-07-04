from __future__ import annotations

import argparse
import json
import re
import sys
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

from network_demo.adapters.mock_real_api_server import DATASET_FILES


DEFAULT_AUDIT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_intake_audit.json"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_request_packet.json"
DEFAULT_OUTPUT_MD = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_request_packet.md"
DEFAULT_OWNER_DIR = REPO_ROOT / "network_demo" / "docs" / "operator_evidence_request_packet"
OPERATOR_MAPPING_BASE_PROFILE = "operator_variant_aliases"
OPERATOR_MAPPING_DRAFT_PROFILE = "operator_mapping_profile_draft"
OPERATOR_MAPPING_DRAFT_FILENAME = "operator_mapping_profile.draft.json"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _unique_strings(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = str(value)
        if not text or text in seen:
            continue
        result.append(text)
        seen.add(text)
    return result


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
    return slug or "operator_owner"


def _action_required_files(action: dict[str, Any], audit: dict[str, Any]) -> list[str]:
    category = str(action.get("category") or "")
    evidence = action.get("evidence")
    if category == "sample_payloads":
        files = _as_list(action.get("dataset_files"))
        return _unique_strings(files or list(DATASET_FILES))
    if category == "sample_redaction":
        sample_dir = audit.get("inputs", {}).get("sample_dir")
        return _unique_strings([str(Path(str(sample_dir)) / filename) for filename in DATASET_FILES])
    if category == "production_readiness_gate":
        inputs = audit.get("inputs", {})
        return _unique_strings([
            inputs.get("profile"),
            inputs.get("sample_dir"),
            inputs.get("receipt_sample_path"),
            inputs.get("expert_feedback_path"),
            inputs.get("pilot_authorization_path"),
        ])
    return _unique_strings([evidence] if evidence else [])


def _dataset_requests(action: dict[str, Any]) -> list[dict[str, Any]]:
    if action.get("category") != "sample_payloads":
        return []
    requests = []
    for item in _as_list(action.get("dataset_source_hints")):
        if not isinstance(item, dict):
            continue
        requests.append(
            {
                "file": item.get("file"),
                "source_hint": item.get("source_hint"),
                "open_items": item.get("open_items", []),
                "expected_candidates": item.get("expected_candidates", []),
            }
        )
    return requests


def _sample_mapping_profile_path(audit: dict[str, Any]) -> str:
    bundle_dir = audit.get("inputs", {}).get("bundle_dir")
    if bundle_dir:
        return str(Path(str(bundle_dir)) / OPERATOR_MAPPING_DRAFT_FILENAME)
    return "<operator-mapping-profile>"


def _sample_dir_placeholder(audit: dict[str, Any]) -> str:
    return str(audit.get("inputs", {}).get("sample_dir") or "<operator-samples>")


def _sample_mapping_template_command(audit: dict[str, Any]) -> str:
    return (
        "create_operator_mapping_profile_template.py "
        f"--sample-dir {_sample_dir_placeholder(audit)} "
        f"--base-profile {OPERATOR_MAPPING_BASE_PROFILE} "
        f"--draft-profile-name {OPERATOR_MAPPING_DRAFT_PROFILE} "
        f"--output-profile {_sample_mapping_profile_path(audit)}"
    )


def _sample_contract_check_command(audit: dict[str, Any]) -> str:
    return (
        "run_operator_data_contract_check.py "
        f"--sample-dir {_sample_dir_placeholder(audit)} "
        f"--mapping-profile {OPERATOR_MAPPING_DRAFT_PROFILE} "
        f"--mapping-path {_sample_mapping_profile_path(audit)} "
        "--require-redaction"
    )


def _action_validation_commands(action: dict[str, Any], audit: dict[str, Any]) -> list[str]:
    if action.get("category") == "sample_payloads":
        return _unique_strings([
            _sample_mapping_template_command(audit),
            _sample_contract_check_command(audit),
        ])
    return _unique_strings([action.get("recommended_validation")])


def _owner_requests(actions: list[dict[str, Any]], audit: dict[str, Any]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for action in actions:
        owner = str(action.get("owner") or action.get("owner_hint") or "operator pilot owner")
        bucket = grouped.setdefault(
            owner,
            {
                "owner": owner,
                "owner_hint": owner,
                "top_priority": action.get("priority"),
                "categories": [],
                "deliverables": [],
                "required_files": [],
                "open_items": [],
                "validation_commands": [],
                "dataset_requests": [],
                "actions": [],
            },
        )
        bucket["top_priority"] = min(
            int(bucket.get("top_priority") or action.get("priority") or 999),
            int(action.get("priority") or 999),
        )
        bucket["categories"].append(action.get("category"))
        bucket["deliverables"].append(action.get("deliverable"))
        bucket["required_files"].extend(_action_required_files(action, audit))
        bucket["open_items"].extend(_as_list(action.get("open_items")))
        bucket["validation_commands"].extend(_action_validation_commands(action, audit))
        bucket["dataset_requests"].extend(_dataset_requests(action))
        bucket["actions"].append(action)

    owners = []
    for bucket in grouped.values():
        bucket["categories"] = _unique_strings(bucket["categories"])
        bucket["deliverables"] = _unique_strings(bucket["deliverables"])
        bucket["required_files"] = _unique_strings(bucket["required_files"])
        bucket["open_items"] = _unique_strings(bucket["open_items"])
        bucket["validation_commands"] = _unique_strings(bucket["validation_commands"])
        bucket["action_count"] = len(bucket["actions"])
        owners.append(bucket)
    return sorted(owners, key=lambda item: int(item.get("top_priority") or 999))


def _request_artifacts(actions: list[dict[str, Any]], audit: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "priority": action.get("priority"),
            "category": action.get("category"),
            "owner": action.get("owner") or action.get("owner_hint"),
            "owner_hint": action.get("owner_hint"),
            "state": action.get("state"),
            "deliverable": action.get("deliverable"),
            "evidence": action.get("evidence"),
            "required_files": _action_required_files(action, audit),
            "open_items": action.get("open_items", []),
            "validation": _action_validation_commands(action, audit),
            "remediation": action.get("remediation"),
        }
        for action in actions
    ]


def _write_owner_markdown(packet: dict[str, Any], output_dir: Path) -> list[dict[str, str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[dict[str, str]] = []
    for owner in packet.get("owner_requests", []):
        owner_hint = str(owner.get("owner_hint"))
        filename = f"{int(owner.get('top_priority') or 999):02d}_{_slug(owner_hint)}.md"
        path = output_dir / filename
        lines = [
            f"# Operator Evidence Request: {owner_hint}",
            "",
            f"- packet_status: `{packet.get('status')}`",
            f"- production_applicable: `{packet.get('production_applicable')}`",
            f"- external_submission_allowed: `{packet.get('external_submission_allowed')}`",
            f"- top_priority: `{owner.get('top_priority')}`",
            f"- categories: `{owner.get('categories')}`",
            "",
            "## Requested Deliverables",
            "",
        ]
        lines.extend(f"- {item}" for item in owner.get("deliverables", []))
        lines.extend(["", "## Required Files Or Evidence", ""])
        lines.extend(f"- `{item}`" for item in owner.get("required_files", []))
        lines.extend(["", "## Open Items", ""])
        lines.extend(f"- `{item}`" for item in owner.get("open_items", []))
        if owner.get("dataset_requests"):
            lines.extend(
                [
                    "",
                    "## Dataset Requests",
                    "",
                    "| File | Source Hint | Open Items | Expected Candidates |",
                    "| --- | --- | --- | --- |",
                ]
            )
            for item in owner.get("dataset_requests", []):
                lines.append(
                    f"| `{item.get('file')}` | {item.get('source_hint')} | "
                    f"`{item.get('open_items')}` | `{item.get('expected_candidates')}` |"
                )
        lines.extend(["", "## Validation Commands", ""])
        for command in owner.get("validation_commands", []):
            lines.extend(["```powershell", str(command), "```", ""])
        lines.extend(
            [
                "## Safety Boundary",
                "",
                "- Do not include raw credentials, tokens, subscriber identifiers, staff contacts, public URLs, IP addresses, exact coordinates, or customer identifiers.",
                "- External submission remains blocked until strict production readiness, controlled pilot acceptance, and pilot authorization all pass.",
                "- High-risk actions must remain manual-only or automation dry-run only unless separately approved.",
            ]
        )
        path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")
        written.append({"owner_hint": owner_hint, "path": str(path)})
    return written


def _write_markdown(packet: dict[str, Any], output_path: Path) -> None:
    lines = [
        "# Operator Evidence Request Packet",
        "",
        f"- status: `{packet.get('status')}`",
        f"- production_applicable: `{packet.get('production_applicable')}`",
        f"- external_submission_allowed: `{packet.get('external_submission_allowed')}`",
        f"- action_count: `{packet.get('summary', {}).get('action_count')}`",
        f"- owner_count: `{packet.get('summary', {}).get('owner_count')}`",
        f"- dataset_request_count: `{packet.get('summary', {}).get('dataset_request_count')}`",
        f"- next_best_action: {packet.get('next_best_action')}",
        "",
        "## Go/No-Go Boundary",
        "",
        "This packet is an operator evidence request. It is not production evidence by itself.",
        "External submission stays blocked until the strict production gate and controlled pilot acceptance pass with real operator evidence.",
        "",
        "## Owner Requests",
        "",
        "| Priority | Owner | Categories | Deliverables | Open Items | Owner File |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    owner_files = {
        item.get("owner_hint"): item.get("path")
        for item in packet.get("owner_request_files", [])
        if isinstance(item, dict)
    }
    for owner in packet.get("owner_requests", []):
        lines.append(
            f"| `{owner.get('top_priority')}` | {owner.get('owner_hint')} | "
            f"`{owner.get('categories')}` | `{owner.get('deliverables')}` | "
            f"`{owner.get('open_items')}` | `{owner_files.get(owner.get('owner_hint'))}` |"
        )

    lines.extend(
        [
            "",
            "## Requested Artifacts",
            "",
            "| Priority | Category | Owner | Deliverable | Required Files | Validation |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for item in packet.get("request_artifacts", []):
        lines.append(
            f"| `{item.get('priority')}` | `{item.get('category')}` | {item.get('owner_hint')} | "
            f"{item.get('deliverable')} | `{item.get('required_files')}` | `{item.get('validation')}` |"
        )

    lines.extend(["", "## Validation Commands", ""])
    for item in packet.get("validation_commands", []):
        lines.extend([f"### {item.get('name')}", "", "```powershell", str(item.get("command")), "```", ""])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def build_packet(
    audit_json: Path = DEFAULT_AUDIT_JSON,
    output_json: Path | None = DEFAULT_OUTPUT_JSON,
    output_md: Path | None = DEFAULT_OUTPUT_MD,
    owner_dir: Path | None = DEFAULT_OWNER_DIR,
) -> dict[str, Any]:
    audit = _load_json(audit_json)
    actions = [
        item for item in _as_list(audit.get("owner_action_queue")) if isinstance(item, dict)
    ]
    owners = _owner_requests(actions, audit)
    dataset_request_count = sum(len(owner.get("dataset_requests", [])) for owner in owners)
    status = "operator_evidence_ready" if audit.get("ready") is True and not actions else "ready_for_operator_evidence_request"
    if not audit:
        status = "missing_operator_evidence_audit"
    packet = {
        "schema_version": "operator_evidence_request_packet.v1",
        "status": status,
        "audit_source": str(audit_json),
        "ready": audit.get("ready") is True,
        "production_applicable": audit.get("production_applicable") is True,
        "external_submission_allowed": audit.get("ready") is True and audit.get("production_applicable") is True,
        "next_best_action": audit.get("next_best_action")
        or "Run operator_evidence_intake_audit before requesting operator evidence.",
        "summary": {
            "action_count": len(actions),
            "owner_count": len(owners),
            "dataset_request_count": dataset_request_count,
            "blocking_item_count": len(_as_list(audit.get("blocking_items"))),
        },
        "inputs": audit.get("inputs", {}),
        "owner_requests": owners,
        "request_artifacts": _request_artifacts(actions, audit),
        "validation_commands": audit.get("validation_commands", []),
        "safety_boundary": {
            "no_raw_sensitive_data": True,
            "external_submission_blocked_until_production_gate": True,
            "high_risk_actions_require_manual_or_dry_run": True,
        },
    }
    if owner_dir:
        packet["owner_request_files"] = _write_owner_markdown(packet, owner_dir)
    else:
        packet["owner_request_files"] = []
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    if output_md:
        _write_markdown(packet, output_md)
    return packet


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create an operator-facing evidence request packet from the current evidence intake audit."
    )
    parser.add_argument("--audit-json", type=Path, default=DEFAULT_AUDIT_JSON)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    parser.add_argument("--owner-dir", type=Path, default=DEFAULT_OWNER_DIR)
    parser.add_argument("--no-owner-files", action="store_true")
    parser.add_argument("--no-output", action="store_true")
    args = parser.parse_args()
    packet = build_packet(
        audit_json=args.audit_json,
        output_json=None if args.no_output else args.output_json,
        output_md=None if args.no_output else args.output_md,
        owner_dir=None if args.no_output or args.no_owner_files else args.owner_dir,
    )
    print(json.dumps(packet, ensure_ascii=False, indent=2))
    return 0 if packet["status"] != "missing_operator_evidence_audit" else 1


if __name__ == "__main__":
    raise SystemExit(main())
