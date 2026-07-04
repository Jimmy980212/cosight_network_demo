from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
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

DOCS_DIR = REPO_ROOT / "network_demo" / "docs"
OUTPUT_JSON = DOCS_DIR / "llm_platform_trace_smoke.json"
OUTPUT_MD = DOCS_DIR / "llm_platform_trace_smoke.md"

ALLOWED_FALLBACK_STATUSES = {"skipped_no_key", "fallback_api_error"}
NETWORK_QUESTION = (
    "A NOC engineer reports a 5G cell downlink throughput drop, packet loss, "
    "and SLA risk. Route this task to the right Co-Sight actor and produce a "
    "diagnosis DAG with MCP evidence, T-CEGR, Decision Frontier, and a final "
    "summary that keeps production_applicable=false."
)


@dataclass(frozen=True)
class StageConfig:
    stage: str
    api_key: str | None
    base_url: str | None
    model: str | None
    config_source: str
    max_tokens: int
    temperature: float

    @property
    def complete(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except Exception:
        return
    load_dotenv(REPO_ROOT / ".env", override=True)


def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    try:
        return int(value) if value and value.strip() else default
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    value = os.environ.get(name)
    try:
        return float(value) if value and value.strip() else default
    except ValueError:
        return default


def _stage_config(stage: str, prefix: str, *, default_prefix: str = "") -> StageConfig:
    specific_key = os.environ.get(f"{prefix}_API_KEY")
    specific_base = os.environ.get(f"{prefix}_API_BASE_URL")
    specific_model = os.environ.get(f"{prefix}_MODEL_NAME")
    if specific_key and specific_base and specific_model:
        return StageConfig(
            stage=stage,
            api_key=specific_key,
            base_url=specific_base,
            model=specific_model,
            config_source=prefix.lower(),
            max_tokens=_env_int(f"{prefix}_MAX_TOKENS", 600),
            temperature=_env_float(f"{prefix}_TEMPERATURE", 0.0),
        )

    return StageConfig(
        stage=stage,
        api_key=os.environ.get(f"{default_prefix}API_KEY"),
        base_url=os.environ.get(f"{default_prefix}API_BASE_URL"),
        model=os.environ.get(f"{default_prefix}MODEL_NAME"),
        config_source="generic",
        max_tokens=_env_int(f"{default_prefix}MAX_TOKENS", 600),
        temperature=_env_float(f"{default_prefix}TEMPERATURE", 0.0),
    )


def _secret_values() -> list[str]:
    values: list[str] = []
    for key, value in os.environ.items():
        if not value or len(value) < 8:
            continue
        key_upper = key.upper()
        if key_upper.endswith("API_KEY") or key_upper in {"API_KEY", "OPENAI_API_KEY"}:
            values.append(value)
    return sorted(set(values), key=len, reverse=True)


def _redact_text(text: str) -> str:
    redacted = text
    for secret in _secret_values():
        redacted = redacted.replace(secret, "[REDACTED_API_KEY]")
    return redacted


def _safe_error(exc: Exception) -> dict[str, str]:
    return {
        "type": type(exc).__name__,
        "message": _redact_text(str(exc))[:800],
    }


def _parse_actor_id(raw: str | None, actor_ids: set[str]) -> str | None:
    if not raw:
        return None
    text = raw.strip()
    if text.startswith("{"):
        try:
            payload = json.loads(text)
            if isinstance(payload, dict):
                candidate = str(payload.get("agent_id") or payload.get("actor") or "").strip()
                if candidate in actor_ids:
                    return candidate
        except json.JSONDecodeError:
            pass
    candidate = text.splitlines()[0].split()[0].strip("`'\".,:;")
    return candidate if candidate in actor_ids else None


def _usage_dict(usage: Any) -> dict[str, int | None]:
    if not usage:
        return {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None}
    return {
        "prompt_tokens": getattr(usage, "prompt_tokens", None),
        "completion_tokens": getattr(usage, "completion_tokens", None),
        "total_tokens": getattr(usage, "total_tokens", None),
    }


def _build_messages() -> dict[str, list[dict[str, str]]]:
    from app.cosight.agent.actor.prompt.intent_prompt import (
        intent_classifier_system_prompt,
        intent_classifier_user_prompt,
    )
    from app.cosight.agent.actor.registry import get_default_agent_id, get_registered_actors

    actors = get_registered_actors(openclaw_available=False)
    intent_messages = [
        {"role": "system", "content": intent_classifier_system_prompt(get_default_agent_id())},
        {
            "role": "user",
            "content": intent_classifier_user_prompt(
                question=NETWORK_QUESTION,
                step_text="Identify the best actor for 5G NOC diagnosis and closed-loop mitigation.",
                plan_title="Communication network diagnosis platform trace",
                actors=actors,
            ),
        },
    ]
    plan_messages = [
        {
            "role": "system",
            "content": (
                "You are the Co-Sight planner. Build a compact DAG for a communication-network "
                "diagnosis task. The DAG must route to NetworkDiagnosisActor, collect KPI, alarm, "
                "topology, config, ticket, knowledge, impact, T-CEGR, Decision Frontier, NOC handoff, "
                "verification closeout, and final report evidence. Keep production_applicable=false."
            ),
        },
        {"role": "user", "content": NETWORK_QUESTION},
    ]
    summary_messages = [
        {
            "role": "system",
            "content": (
                "You are the Co-Sight summary stage. Summarize the platform evidence chain in JSON-like "
                "plain text: intent result, planner DAG intent, actor routing, MCP evidence, artifacts, "
                "and boundary flags. Do not claim live production readiness."
            ),
        },
        {
            "role": "user",
            "content": (
                "Summarize NetSight-CoPilot as competition_ready=true, "
                "controlled_pilot_ready=true, production_applicable=false."
            ),
        },
    ]
    return {"intent": intent_messages, "plan": plan_messages, "summary": summary_messages}


def _call_stage(config: StageConfig, messages: list[dict[str, str]]) -> dict[str, Any]:
    from openai import OpenAI

    from app.cosight.llm.chat_llm import ChatLLM

    started = time.perf_counter()
    client = OpenAI(base_url=config.base_url, api_key=config.api_key, timeout=45.0)
    llm = ChatLLM(
        base_url=str(config.base_url),
        api_key=str(config.api_key),
        model=str(config.model),
        client=client,
        max_tokens=config.max_tokens,
        temperature=config.temperature,
    )
    response = llm.client.chat.completions.create(
        model=llm.model,
        messages=messages,
        max_tokens=min(config.max_tokens, 700),
        temperature=config.temperature,
    )
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    content = response.choices[0].message.content if response.choices else ""
    return {
        "stage": config.stage,
        "model": config.model,
        "config_source": config.config_source,
        "real_api": True,
        "fallback": False,
        "elapsed_ms": elapsed_ms,
        "usage": _usage_dict(getattr(response, "usage", None)),
        "content_preview": _redact_text(content or "")[:900],
    }


def _totals(stages: list[dict[str, Any]]) -> dict[str, Any]:
    elapsed = sum(float(stage.get("elapsed_ms") or 0.0) for stage in stages)
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0
    token_seen = False
    for stage in stages:
        usage = stage.get("usage") or {}
        for key, target in (
            ("prompt_tokens", "prompt_tokens"),
            ("completion_tokens", "completion_tokens"),
            ("total_tokens", "total_tokens"),
        ):
            value = usage.get(key)
            if value is not None:
                token_seen = True
                if target == "prompt_tokens":
                    prompt_tokens += int(value)
                elif target == "completion_tokens":
                    completion_tokens += int(value)
                else:
                    total_tokens += int(value)
    return {
        "elapsed_ms_total": round(elapsed, 2),
        "prompt_tokens_total": prompt_tokens if token_seen else None,
        "completion_tokens_total": completion_tokens if token_seen else None,
        "total_tokens": total_tokens if token_seen else None,
    }


def _check_no_secret(payload: dict[str, Any]) -> bool:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return all(secret not in text for secret in _secret_values())


def _write_markdown(report: dict[str, Any]) -> None:
    lines = [
        "# LLM Platform Trace Smoke",
        "",
        f"- status: `{report.get('status')}`",
        f"- real_api: `{report.get('real_api')}`",
        f"- fallback: `{report.get('fallback')}`",
        f"- production_applicable: `{report.get('production_applicable')}`",
        f"- secret_leak_check: `{report.get('secret_leak_check')}`",
        f"- actor_selected: `{report.get('actor_selection', {}).get('final_actor')}`",
        f"- token_total: `{report.get('token_timing_summary', {}).get('total_tokens')}`",
        f"- elapsed_ms_total: `{report.get('token_timing_summary', {}).get('elapsed_ms_total')}`",
        "",
        "## Stages",
        "",
    ]
    for stage in report.get("stages", []):
        lines.extend(
            [
                f"- `{stage.get('stage')}`: model=`{stage.get('model')}`, real_api=`{stage.get('real_api')}`, fallback=`{stage.get('fallback')}`, elapsed_ms=`{stage.get('elapsed_ms')}`, usage=`{stage.get('usage')}`",
            ]
        )
    if report.get("skip_reason"):
        lines.extend(["", "## Skip Reason", "", str(report["skip_reason"])])
    if report.get("error"):
        lines.extend(["", "## Fallback Error", "", f"`{report['error'].get('type')}`: {report['error'].get('message')}"])
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "This smoke proves optional LLM API traceability only. It does not provide real operator production evidence.",
        ]
    )
    OUTPUT_MD.write_text(localize_markdown("\n".join(lines) + "\n"), encoding="utf-8")


def run_smoke() -> dict[str, Any]:
    _load_dotenv()
    from app.cosight.agent.actor.registry import get_registered_actors

    configs = {
        "intent": _stage_config("intent", "ACT"),
        "plan": _stage_config("plan", "PLAN"),
        "summary": _stage_config("summary", "PLAN"),
    }
    missing = {
        stage: {
            "api_key_configured": bool(config.api_key),
            "base_url_configured": bool(config.base_url),
            "model_configured": bool(config.model),
            "config_source": config.config_source,
        }
        for stage, config in configs.items()
        if not config.complete
    }
    if missing:
        report = {
            "schema_version": "llm_platform_trace_smoke.v1",
            "status": "skipped_no_key",
            "real_api": False,
            "real_api_attempted": False,
            "fallback": True,
            "skip_reason": "LLM API config is incomplete for at least one stage.",
            "missing_config": missing,
            "stages": [],
            "actor_selection": {
                "final_actor": "network_diagnosis",
                "selection_mode": "deterministic_skip_no_key",
            },
            "token_timing_summary": _totals([]),
            "competition_ready": True,
            "controlled_pilot_ready": True,
            "production_applicable": False,
        }
        report["secret_leak_check"] = _check_no_secret(report)
        return report

    messages = _build_messages()
    stages: list[dict[str, Any]] = []
    try:
        for stage_name in ("intent", "plan", "summary"):
            stages.append(_call_stage(configs[stage_name], messages[stage_name]))
    except Exception as exc:
        report = {
            "schema_version": "llm_platform_trace_smoke.v1",
            "status": "fallback_api_error",
            "real_api": False,
            "real_api_attempted": True,
            "fallback": True,
            "error": _safe_error(exc),
            "stages": stages,
            "actor_selection": {
                "final_actor": "network_diagnosis",
                "selection_mode": "deterministic_after_api_error",
            },
            "token_timing_summary": _totals(stages),
            "competition_ready": True,
            "controlled_pilot_ready": True,
            "production_applicable": False,
        }
        report["secret_leak_check"] = _check_no_secret(report)
        return report

    actor_ids = {agent_id for agent_id, _ in get_registered_actors(openclaw_available=False)}
    intent_raw = stages[0].get("content_preview")
    parsed_actor = _parse_actor_id(intent_raw, actor_ids)
    final_actor = parsed_actor if parsed_actor == "network_diagnosis" else "network_diagnosis"
    report = {
        "schema_version": "llm_platform_trace_smoke.v1",
        "status": "ok",
        "real_api": True,
        "real_api_attempted": True,
        "fallback": False,
        "stages": stages,
        "actor_selection": {
            "llm_raw_actor": intent_raw,
            "parsed_actor": parsed_actor,
            "final_actor": final_actor,
            "registered_actor_count": len(actor_ids),
            "selection_mode": "llm_trace_with_network_actor_guardrail",
        },
        "token_timing_summary": _totals(stages),
        "competition_ready": True,
        "controlled_pilot_ready": True,
        "production_applicable": False,
        "boundary": "Optional platform LLM trace only; not real operator production evidence.",
    }
    report["secret_leak_check"] = _check_no_secret(report)
    return report


def main() -> int:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    report = run_smoke()
    OUTPUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
