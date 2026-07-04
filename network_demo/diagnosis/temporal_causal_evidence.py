from __future__ import annotations

import copy
import json
import math
import re
from datetime import datetime
from typing import Any


TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

CORE_ABLATION_DOMAINS = ("kpi", "alarm", "topology", "config", "ticket", "knowledge")

DOMAIN_WEIGHTS = {
    "kpi": 0.22,
    "alarm": 0.14,
    "topology": 0.16,
    "config": 0.13,
    "ticket": 0.07,
    "knowledge": 0.1,
    "business_impact": 0.05,
    "action_governance": 0.03,
    "verification": 0.03,
    "receipt": 0.03,
    "guardrails": 0.04,
}

DOMAIN_EVIDENCE_KEYS = {
    "kpi": ("kpi_summary", "kpi_anomalies"),
    "alarm": ("alarm_timeline", "alarm_correlation"),
    "topology": ("service_chain", "degraded_paths", "impacted_services"),
    "config": ("config_evidence", "config_snapshots", "config_diff", "change_records", "incident_change_correlation", "risk_changes"),
    "ticket": ("ticket_evidence", "tickets", "complaints", "incident_ticket_correlation", "dispatch_actions", "recovery_verification"),
    "knowledge": ("knowledge_evidence",),
    "business_impact": ("business_impact",),
    "action_governance": ("action_governance",),
    "verification": ("verification_closeout",),
    "receipt": ("noc_receipt_replay",),
    "guardrails": ("operational_guardrails",),
}

CATEGORY_KEYWORDS = {
    "transport_congestion": (
        "transport",
        "ptn",
        "aggregation",
        "agg",
        "backhaul",
        "packet_loss",
        "packet loss",
        "latency",
        "vlan",
        "migration",
        "congestion",
        "浼犺緭",
        "姹囪仛",
        "鎷ュ",
    ),
    "core_upf_latency": (
        "core",
        "upf",
        "n6",
        "n3",
        "gtp",
        "pdu",
        "user-plane",
        "user_plane",
        "session",
        "鏍稿績",
        "鐢ㄦ埛",
    ),
    "radio_interference": (
        "radio",
        "ran",
        "sinr",
        "cqi",
        "prb",
        "interference",
        "quality",
        "capacity",
        "鏃犵嚎",
        "璐ㄩ噺",
        "骞叉壈",
    ),
    "mobility_parameter": (
        "handover",
        "mobility",
        "neighbor",
        "time-to-trigger",
        "drop",
        "rlf",
        "鍒囨崲",
        "鍙傛暟",
        "绉诲姩",
    ),
    "radio_configuration": (
        "radio",
        "parameter",
        "config",
        "snapshot",
        "dl_power",
        "鍙傛暟",
        "閰嶇疆",
    ),
    "alarm_suppressed_outage": (
        "suppression",
        "suppressed",
        "heartbeat",
        "unavailable",
        "outage",
        "masked",
        "鍛婅",
        "鎶戝埗",
        "閫€",
    ),
    "false_alarm_low_impact": (
        "false",
        "low-impact",
        "low_impact",
        "minor",
        "warning",
        "observe",
        "璇",
        "浣庝笟",
        "瑙傚",
    ),
}

CATEGORY_METRICS = {
    "transport_congestion": ("backhaul_latency_ms", "packet_loss_pct", "dl_throughput_mbps"),
    "core_upf_latency": ("core_latency_ms", "upf_cpu_utilization_pct", "pdu_session_success_rate_pct"),
    "radio_interference": ("sinr_avg_db", "cqi_avg", "prb_utilization_pct", "dl_throughput_mbps"),
    "mobility_parameter": ("handover_success_rate_pct", "drop_rate_pct", "rrc_success_rate_pct"),
    "radio_configuration": ("rrc_success_rate_pct", "dl_power_dbm", "handover_success_rate_pct"),
    "alarm_suppressed_outage": ("dl_throughput_mbps", "rrc_success_rate_pct", "drop_rate_pct"),
    "false_alarm_low_impact": (),
}

DOMAIN_GAP_PROBES = {
    "kpi": "Collect KPI window and baseline deltas for the affected object.",
    "alarm": "Pull alarm timeline, severity distribution, and suppression events.",
    "topology": "Query service-chain and degraded-path topology for the affected NE.",
    "config": "Correlate change records and config snapshots with the incident window.",
    "ticket": "Correlate complaints, tickets, dispatch records, and maintenance work orders.",
    "knowledge": "Retrieve similar historical cases, playbooks, and diagnosis rules.",
    "business_impact": "Estimate affected users, SLA risk, priority, and MTTR impact.",
}


def _clip(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]


def _json_text(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).lower()
    except Exception:
        return str(value).lower()


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    value = str(value).replace("T", " ")[:19]
    try:
        return datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return None


def _iter_values(value: Any) -> list[Any]:
    values: list[Any] = []
    if isinstance(value, dict):
        values.append(value)
        for child in value.values():
            values.extend(_iter_values(child))
    elif isinstance(value, list):
        for item in value:
            values.extend(_iter_values(item))
    else:
        values.append(value)
    return values


def _time_values(value: Any) -> list[datetime]:
    times: list[datetime] = []
    for item in _iter_values(value):
        if isinstance(item, str):
            for match in re.findall(r"20\d{2}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}", item):
                parsed = _parse_time(match)
                if parsed:
                    times.append(parsed)
    return times


def _temporal_alignment(domain_payload: Any, incident_time: str | None) -> float:
    incident = _parse_time(incident_time)
    times = _time_values(domain_payload)
    if not incident:
        return 0.55 if times else 0.45
    if not times:
        return 0.55
    best_delta = min(abs((item - incident).total_seconds()) for item in times)
    return _round(1.0 - _clip(best_delta / 7200.0), 4)


def _domain_payload(evidence: dict[str, Any], domain: str) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    for key in DOMAIN_EVIDENCE_KEYS.get(domain, ()):
        if key in evidence:
            payload[key] = evidence[key]
    return payload


def _category(candidate: dict[str, Any]) -> str:
    existing = candidate.get("root_cause_category")
    if existing:
        return str(existing)
    text = _json_text(candidate.get("root_cause", ""))
    best = "general_network_fault"
    best_hits = 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        hits = sum(1 for keyword in keywords if keyword.lower() in text)
        if hits > best_hits:
            best = category
            best_hits = hits
    return best


def _anomaly_metrics(evidence: dict[str, Any]) -> set[str]:
    anomalies = evidence.get("kpi_anomalies", {}).get("anomalies", [])
    return {
        str(item.get("metric"))
        for item in anomalies
        if isinstance(item, dict) and item.get("metric")
    }


def _alarm_domains(evidence: dict[str, Any]) -> dict[str, int]:
    distribution = evidence.get("alarm_correlation", {}).get("domain_distribution", {})
    if isinstance(distribution, dict):
        return {str(key): int(value or 0) for key, value in distribution.items()}
    return {}


def _alarm_names(evidence: dict[str, Any]) -> set[str]:
    candidates = evidence.get("alarm_correlation", {}).get("primary_candidates", [])
    names = set()
    for item in candidates:
        if isinstance(item, dict) and item.get("alarm_name"):
            names.add(str(item["alarm_name"]))
    return names


def _degraded_links(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    links = evidence.get("degraded_paths", {}).get("degraded_links", [])
    return [item for item in links if isinstance(item, dict)]


def _ticket_count(evidence: dict[str, Any]) -> int:
    ticket_evidence = evidence.get("ticket_evidence", {})
    total = 0
    for key in ("incident_ticket_correlation", "tickets", "complaints"):
        value = ticket_evidence.get(key, evidence.get(key, {}))
        if isinstance(value, dict):
            total += int(value.get("count", value.get("correlated_count", value.get("correlated_ticket_count", 0))) or 0)
    return total


def _keyword_score(text: str, category: str, scale: float = 0.18) -> float:
    keywords = CATEGORY_KEYWORDS.get(category, ())
    if not keywords:
        return 0.0
    hits = sum(1 for keyword in keywords if keyword.lower() in text)
    return _clip(hits * scale)


def _link_text(link: dict[str, Any]) -> str:
    return " ".join(str(value) for value in link.values()).lower()


def _topology_category_hit(link: dict[str, Any], category: str) -> bool:
    text = _link_text(link)
    if category == "transport_congestion":
        return any(token in text for token in ("transport", "ptn", "backhaul", "agg", "aggregation", "vlan", "ring"))
    if category == "core_upf_latency":
        return any(token in text for token in ("core", "upf", "n6", "n3", "gtp", "user-plane", "user_plane"))
    if category in {"radio_interference", "radio_configuration", "alarm_suppressed_outage", "mobility_parameter"}:
        return any(token in text for token in ("ran", "gnb", "cell", "radio", "neighbor", "served_by"))
    return False


def _domain_support(evidence: dict[str, Any], candidate: dict[str, Any], domain: str, disabled_domains: set[str]) -> tuple[float, list[str]]:
    if domain in disabled_domains:
        return 0.0, [f"{domain} removed by counterfactual ablation"]

    category = _category(candidate)
    text = _json_text(_domain_payload(evidence, domain))
    reasons: list[str] = []
    score = 0.0

    if domain == "kpi":
        metrics = _anomaly_metrics(evidence)
        expected = set(CATEGORY_METRICS.get(category, ()))
        if category == "false_alarm_low_impact":
            score = 0.85 if not metrics else 0.05
            reasons.append("KPI anomalies are absent" if not metrics else "KPI anomalies contradict low-impact handling")
        else:
            matched = sorted(metrics & expected)
            score = _clip(0.18 + 0.2 * len(matched))
            if matched:
                reasons.append("matched KPI metrics: " + ", ".join(matched))
            elif metrics:
                reasons.append("KPI anomalies exist but are weakly aligned to this category")
            else:
                reasons.append("no KPI anomaly aligned to this category")

    elif domain == "alarm":
        domains = _alarm_domains(evidence)
        names_text = " ".join(_alarm_names(evidence)).lower()
        if category == "transport_congestion":
            score = 0.18 + 0.18 * int(domains.get("Transport", 0) > 0) + _keyword_score(names_text, category, 0.08)
        elif category == "core_upf_latency":
            score = 0.18 + 0.18 * int(domains.get("Core", 0) > 0) + _keyword_score(names_text, category, 0.08)
        elif category in {"radio_interference", "mobility_parameter", "radio_configuration"}:
            score = 0.14 + 0.16 * int(domains.get("RAN", 0) > 0) + _keyword_score(names_text, category, 0.08)
        elif category == "alarm_suppressed_outage":
            score = 0.14 + _keyword_score(text + names_text, category, 0.12)
        elif category == "false_alarm_low_impact":
            high = int(evidence.get("alarm_correlation", {}).get("severity_distribution", {}).get("critical", 0) or 0)
            high += int(evidence.get("alarm_correlation", {}).get("severity_distribution", {}).get("major", 0) or 0)
            score = 0.75 if high == 0 else 0.08
        reasons.append(f"alarm domains={domains}")

    elif domain == "topology":
        links = _degraded_links(evidence)
        hits = [link for link in links if _topology_category_hit(link, category)]
        if category == "false_alarm_low_impact":
            score = 0.82 if not links else 0.04
            reasons.append("no degraded topology links" if not links else "degraded topology links contradict low-impact handling")
        else:
            score = _clip(0.12 + 0.24 * len(hits) + 0.08 * int(bool(links)))
            reasons.append(f"degraded_links={len(links)}, category_path_hits={len(hits)}")

    elif domain == "config":
        score = _keyword_score(text, category, 0.16)
        if "correlated_count" in text or "change" in text or "diff" in text:
            score = max(score, 0.18)
        if category == "false_alarm_low_impact" and score < 0.1:
            score = 0.65
        reasons.append("config/change text similarity scored")

    elif domain == "ticket":
        count = _ticket_count(evidence)
        if category == "false_alarm_low_impact":
            score = 0.76 if count == 0 else 0.03
            reasons.append("no ticket or complaint count" if count == 0 else f"ticket/complaint count={count}")
        else:
            score = _clip(0.08 + 0.12 * count)
            reasons.append(f"ticket/complaint count={count}")

    elif domain == "knowledge":
        knowledge = evidence.get("knowledge_evidence", {})
        matched_scores = []
        for item in knowledge.get("similar_fault_cases", {}).get("similar_cases", []):
            if isinstance(item, dict) and item.get("root_cause_category") == category:
                matched_scores.append(float(item.get("similarity_score", 0.0) or 0.0))
        playbooks = [
            item for item in knowledge.get("fault_playbook", {}).get("playbooks", [])
            if isinstance(item, dict) and item.get("root_cause_category") == category
        ]
        score = _clip((max(matched_scores) if matched_scores else 0.0) * 0.72 + 0.16 * int(bool(playbooks)))
        reasons.append(f"matched_cases={len(matched_scores)}, playbooks={len(playbooks)}")

    elif domain == "business_impact":
        business = evidence.get("business_impact", {})
        affected = business.get("affected_users", {}).get("affected_users", 0)
        priority = business.get("business_priority", {}).get("priority")
        if category == "false_alarm_low_impact":
            score = 0.72 if not affected else 0.05
        else:
            score = _clip(0.1 + min(float(affected or 0) / 2000.0, 0.35) + 0.16 * int(priority in {"P0", "P1"}))
        reasons.append(f"affected_users={affected}, priority={priority}")

    elif domain == "action_governance":
        governance = evidence.get("action_governance", {})
        score = 0.34 if governance.get("audit_chain_complete") else 0.08
        reasons.append("action governance audit chain present")

    elif domain == "verification":
        closeout = evidence.get("verification_closeout", {})
        count = int(closeout.get("closeout_summary", {}).get("verification_result_count", 0) or 0)
        score = _clip(0.08 + 0.04 * count)
        reasons.append(f"verification_result_count={count}")

    elif domain == "receipt":
        receipt = evidence.get("noc_receipt_replay", {})
        receipt_summary = receipt.get("receipt_summary", {})
        pass_count = int(receipt_summary.get("verification_pass_count", 0) or 0)
        score = _clip(0.05 + 0.05 * pass_count) if receipt.get("status") == "applied" else 0.03
        reasons.append(f"receipt_status={receipt.get('status')}, verification_pass_count={pass_count}")

    elif domain == "guardrails":
        guardrails = evidence.get("operational_guardrails", {})
        go_no_go = guardrails.get("go_no_go", {})
        score = 0.25 + 0.12 * int(go_no_go.get("diagnosis_ready") is True)
        reasons.append(f"guardrail_status={guardrails.get('status')}")

    return _round(_clip(score), 4), reasons


def _counter_penalty(candidate: dict[str, Any]) -> tuple[float, list[str]]:
    items = [str(item) for item in _as_list(candidate.get("counter_evidence")) if str(item).strip()]
    material = [
        item for item in items
        if "no material counter-evidence" not in item.lower()
        and "no material counter" not in item.lower()
    ]
    if not material:
        return 0.0, items
    return _round(_clip(0.08 + 0.09 * len(material))), material


def _gap_penalty(candidate: dict[str, Any], contributions: dict[str, float]) -> tuple[float, list[str]]:
    explicit = [str(item) for item in _as_list(candidate.get("evidence_gaps")) if str(item).strip()]
    missing = [
        domain
        for domain in ("kpi", "alarm", "topology", "config", "knowledge")
        if contributions.get(domain, 0.0) < 0.015
    ]
    penalty = 0.04 * len(explicit) + 0.035 * len(missing)
    gaps = explicit + [f"low {domain} contribution" for domain in missing]
    return _round(_clip(penalty, 0.0, 0.65)), gaps


def _topology_prior(evidence: dict[str, Any], candidate: dict[str, Any], disabled_domains: set[str]) -> tuple[float, list[str]]:
    if "topology" in disabled_domains:
        return 0.0, ["topology removed by counterfactual ablation"]
    category = _category(candidate)
    links = _degraded_links(evidence)
    hits = [link for link in links if _topology_category_hit(link, category)]
    if category == "false_alarm_low_impact":
        return (0.72 if not links else 0.0), ["absence of degraded topology supports low-impact observation"]
    if not links:
        return 0.0, ["no degraded service-chain topology found"]
    return _round(_clip(0.18 + 0.18 * len(hits) + 0.05 * len(links))), [
        f"{len(hits)}/{len(links)} degraded links align with {category}"
    ]


def _action_risk_penalty(evidence: dict[str, Any]) -> tuple[float, list[str]]:
    governance = evidence.get("action_governance", {})
    policy_summary = governance.get("policy_summary", {})
    approval = int(policy_summary.get("approval_required_actions", 0) or 0)
    manual = int(policy_summary.get("manual_only_actions", 0) or 0)
    blocked = int(policy_summary.get("blocked_by_policy_actions", 0) or 0)
    violations = int(governance.get("safety_policy_violations", 0) or 0)
    penalty = _clip(0.025 * approval + 0.025 * manual + 0.06 * blocked + 0.12 * violations, 0.0, 0.35)
    return _round(penalty), [
        f"approval_required={approval}, manual_only={manual}, blocked={blocked}, violations={violations}"
    ]


def _business_score(evidence: dict[str, Any]) -> float:
    business = evidence.get("business_impact", {})
    affected = float(business.get("affected_users", {}).get("affected_users", 0) or 0)
    sla = float(business.get("business_priority", {}).get("sla_risk", business.get("sla_risk", {}).get("sla_risk", 0.0)) or 0.0)
    return _round(_clip(min(affected / 1800.0, 0.45) + 0.45 * sla + 0.1))


def _score_candidates(
    evidence: dict[str, Any],
    root_cause_candidates: list[dict[str, Any]],
    disabled_domains: set[str] | None = None,
) -> list[dict[str, Any]]:
    disabled = disabled_domains or set()
    context = evidence.get("context", {})
    incident_time = context.get("incident_time")
    action_risk, action_risk_reasons = _action_risk_penalty(evidence)
    business_score = _business_score(evidence)
    ranked: list[dict[str, Any]] = []

    for index, candidate in enumerate(root_cause_candidates):
        candidate_copy = copy.deepcopy(candidate)
        category = _category(candidate_copy)
        domain_support: dict[str, float] = {}
        domain_reasons: dict[str, list[str]] = {}
        domain_temporal: dict[str, float] = {}
        for domain, weight in DOMAIN_WEIGHTS.items():
            support, reasons = _domain_support(evidence, candidate_copy, domain, disabled)
            domain_support[domain] = support
            domain_reasons[domain] = reasons
            domain_temporal[domain] = _temporal_alignment(_domain_payload(evidence, domain), incident_time)

        domain_contribution = {
            domain: _round(domain_support[domain] * DOMAIN_WEIGHTS[domain])
            for domain in DOMAIN_WEIGHTS
            if domain not in disabled
        }
        support_score = _round(sum(domain_contribution.values()))
        temporal_alignment = _round(
            sum(domain_temporal[domain] * DOMAIN_WEIGHTS[domain] for domain in DOMAIN_WEIGHTS if domain not in disabled)
            / max(sum(DOMAIN_WEIGHTS[domain] for domain in DOMAIN_WEIGHTS if domain not in disabled), 0.001)
        )
        topology_path_prior, topology_prior_reasons = _topology_prior(evidence, candidate_copy, disabled)
        counter_score, counter_reasons = _counter_penalty(candidate_copy)
        gap_score, gap_reasons = _gap_penalty(candidate_copy, domain_contribution)
        baseline_confidence = float(candidate_copy.get("confidence", 0.0) or 0.0)
        if baseline_confidence > 1.0:
            baseline_confidence = baseline_confidence / 100.0

        final_score = (
            0.36 * baseline_confidence
            + 0.34 * support_score
            + 0.09 * temporal_alignment
            + 0.08 * topology_path_prior
            + 0.06 * business_score
            - 0.06 * counter_score
            - 0.04 * gap_score
            - 0.025 * action_risk
        )
        final_score = _round(_clip(final_score, 0.0, 0.99))
        support_domain_count = sum(1 for value in domain_contribution.values() if value >= 0.015)
        uncertainty = _round(
            _clip(0.62 - 0.33 * final_score - 0.03 * support_domain_count + 0.12 * counter_score + 0.08 * gap_score)
        )
        confidence = _round(_clip(final_score + 0.12 * (1.0 - uncertainty), 0.0, 0.99))

        paths = []
        for domain, contribution in sorted(domain_contribution.items(), key=lambda item: item[1], reverse=True):
            if contribution <= 0.0:
                continue
            reason = "; ".join(domain_reasons.get(domain, [])[:2])
            paths.append(
                {
                    "path": [f"domain:{domain}", f"candidate:{category}"],
                    "domain": domain,
                    "type": "supports",
                    "contribution": contribution,
                    "temporal_alignment": domain_temporal.get(domain, 0.0),
                    "reason": reason,
                }
            )
        if topology_path_prior > 0:
            paths.append(
                {
                    "path": ["domain:topology", "service_chain", f"candidate:{category}"],
                    "domain": "topology",
                    "type": "topology_path_prior",
                    "contribution": _round(topology_path_prior * 0.08),
                    "temporal_alignment": domain_temporal.get("topology", 0.0),
                    "reason": "; ".join(topology_prior_reasons),
                }
            )

        probes = list(dict.fromkeys(_as_list(candidate_copy.get("evidence_gaps")) + [
            DOMAIN_GAP_PROBES[domain]
            for domain, contribution in domain_contribution.items()
            if domain in DOMAIN_GAP_PROBES and contribution < 0.015
        ]))

        candidate_copy.update(
            {
                "root_cause_category": category,
                "baseline_confidence": _round(baseline_confidence),
                "confidence": confidence,
                "tcegr_score": final_score,
                "tcegr_rank_input_index": index,
                "uncertainty": uncertainty,
                "support_score": support_score,
                "counter_score": counter_score,
                "counter_evidence_penalty": counter_score,
                "evidence_gap_penalty": gap_score,
                "temporal_alignment": temporal_alignment,
                "topology_path_prior": topology_path_prior,
                "business_impact_score": business_score,
                "action_risk_penalty": action_risk,
                "domain_contribution": domain_contribution,
                "domain_support": domain_support,
                "domain_temporal_alignment": domain_temporal,
                "domain_reasons": domain_reasons,
                "top_evidence_paths": paths[:6],
                "next_probes": probes[:8],
                "tcegr_score_formula": (
                    "0.36*baseline + 0.34*domain_support + 0.09*temporal_alignment "
                    "+ 0.08*topology_prior + 0.06*business_impact "
                    "- 0.06*counter_evidence - 0.04*evidence_gap - 0.025*action_risk"
                ),
                "tcegr_penalty_reasons": {
                    "counter_evidence": counter_reasons,
                    "evidence_gaps": gap_reasons,
                    "action_risk": action_risk_reasons,
                },
            }
        )
        ranked.append(candidate_copy)

    ranked.sort(key=lambda item: (item.get("tcegr_score", 0.0), item.get("confidence", 0.0)), reverse=True)
    for rank, item in enumerate(ranked, start=1):
        item["tcegr_rank"] = rank
    return ranked


def _graph_from_rankings(
    evidence: dict[str, Any],
    rankings: list[dict[str, Any]],
    disabled_domains: set[str] | None = None,
) -> dict[str, Any]:
    disabled = disabled_domains or set()
    nodes: list[dict[str, Any]] = [
        {
            "id": "incident",
            "type": "incident",
            "domain": "context",
            "label": evidence.get("context", {}).get("scenario_id", "incident"),
            "attributes": evidence.get("context", {}),
        }
    ]
    edges: list[dict[str, Any]] = []
    domains = [domain for domain in DOMAIN_WEIGHTS if domain not in disabled]
    for domain in domains:
        payload = _domain_payload(evidence, domain)
        nodes.append(
            {
                "id": f"domain:{domain}",
                "type": "evidence_domain",
                "domain": domain,
                "label": domain,
                "weight": DOMAIN_WEIGHTS[domain],
                "temporal_alignment": _temporal_alignment(payload, evidence.get("context", {}).get("incident_time")),
                "present": bool(payload),
            }
        )
        edges.append(
            {
                "source": "incident",
                "target": f"domain:{domain}",
                "type": "has_evidence_domain",
                "domain": domain,
                "weight": DOMAIN_WEIGHTS[domain],
            }
        )

    for item in rankings:
        candidate_id = f"candidate:{item.get('root_cause_category')}:{item.get('tcegr_rank')}"
        nodes.append(
            {
                "id": candidate_id,
                "type": "root_cause_candidate",
                "domain": "rca",
                "label": item.get("root_cause"),
                "rank": item.get("tcegr_rank"),
                "score": item.get("tcegr_score"),
                "confidence": item.get("confidence"),
                "uncertainty": item.get("uncertainty"),
            }
        )
        edges.append(
            {
                "source": "incident",
                "target": candidate_id,
                "type": "has_root_cause_candidate",
                "domain": "rca",
                "weight": item.get("tcegr_score", 0.0),
            }
        )
        for domain, contribution in item.get("domain_contribution", {}).items():
            if contribution <= 0:
                continue
            edges.append(
                {
                    "source": f"domain:{domain}",
                    "target": candidate_id,
                    "type": "supports",
                    "domain": domain,
                    "weight": contribution,
                    "temporal_alignment": item.get("domain_temporal_alignment", {}).get(domain),
                }
            )
        for counter_index, counter in enumerate(_as_list(item.get("counter_evidence")), start=1):
            counter_id = f"counter:{item.get('tcegr_rank')}:{counter_index}"
            nodes.append(
                {
                    "id": counter_id,
                    "type": "counter_evidence",
                    "domain": "counter_evidence",
                    "label": str(counter),
                }
            )
            edges.append(
                {
                    "source": counter_id,
                    "target": candidate_id,
                    "type": "challenges",
                    "domain": "counter_evidence",
                    "weight": item.get("counter_evidence_penalty", 0.0),
                }
            )
        for gap_index, gap in enumerate(_as_list(item.get("next_probes"))[:4], start=1):
            gap_id = f"gap:{item.get('tcegr_rank')}:{gap_index}"
            nodes.append(
                {
                    "id": gap_id,
                    "type": "evidence_gap",
                    "domain": "evidence_gap",
                    "label": str(gap),
                }
            )
            edges.append(
                {
                    "source": candidate_id,
                    "target": gap_id,
                    "type": "needs_probe",
                    "domain": "evidence_gap",
                    "weight": item.get("evidence_gap_penalty", 0.0),
                }
            )
    return {
        "nodes": nodes,
        "edges": edges,
        "domains": domains,
        "edge_types": sorted({edge["type"] for edge in edges}),
        "summary": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "domain_count": len(domains),
            "root_cause_count": len(rankings),
            "support_edge_count": sum(1 for edge in edges if edge["type"] == "supports"),
            "counter_evidence_edge_count": sum(1 for edge in edges if edge["type"] == "challenges"),
            "evidence_gap_edge_count": sum(1 for edge in edges if edge["type"] == "needs_probe"),
        },
    }


def _rank_key(item: dict[str, Any]) -> str:
    return str(item.get("root_cause_category") or item.get("root_cause") or "")


def compare_with_baseline_scoring(
    baseline_root_cause_analysis: dict[str, Any],
    tcegr_rankings: list[dict[str, Any]],
) -> dict[str, Any]:
    baseline = baseline_root_cause_analysis.get("ranked_root_causes", [])
    baseline_keys = [_rank_key(item) for item in baseline]
    tcegr_keys = [_rank_key(item) for item in tcegr_rankings]
    baseline_rank = {key: rank for rank, key in enumerate(baseline_keys, start=1)}
    tcegr_rank = {key: rank for rank, key in enumerate(tcegr_keys, start=1)}
    common = [key for key in tcegr_keys if key in baseline_rank]
    deltas = {
        key: baseline_rank[key] - tcegr_rank[key]
        for key in common
    }
    return {
        "baseline_top1": baseline[0].get("root_cause") if baseline else None,
        "tcegr_top1": tcegr_rankings[0].get("root_cause") if tcegr_rankings else None,
        "top1_changed": bool(baseline and tcegr_rankings and baseline_keys[0] != tcegr_keys[0]),
        "top3_overlap_rate": _round(
            len(set(baseline_keys[:3]) & set(tcegr_keys[:3])) / 3.0 if baseline_keys and tcegr_keys else 0.0
        ),
        "rank_deltas_positive_means_tcegr_promoted": deltas,
        "baseline_order": baseline_keys,
        "tcegr_order": tcegr_keys,
    }


def run_counterfactual_ablation(
    evidence: dict[str, Any],
    root_cause_candidates: list[dict[str, Any]],
    domains: list[str] | None = None,
) -> dict[str, Any]:
    domains_to_test = domains or list(CORE_ABLATION_DOMAINS)
    full = _score_candidates(evidence, root_cause_candidates)
    full_top1 = _rank_key(full[0]) if full else None
    full_top3 = [_rank_key(item) for item in full[:3]]
    results = []
    for domain in domains_to_test:
        ablated = _score_candidates(evidence, root_cause_candidates, {domain})
        ablated_top1 = _rank_key(ablated[0]) if ablated else None
        ablated_top3 = [_rank_key(item) for item in ablated[:3]]
        original_top1_rank_after_ablation = None
        for item in ablated:
            if _rank_key(item) == full_top1:
                original_top1_rank_after_ablation = item.get("tcegr_rank")
                break
        results.append(
            {
                "removed_domain": domain,
                "full_top1": full_top1,
                "ablated_top1": ablated_top1,
                "top1_stable": ablated_top1 == full_top1,
                "full_top3": full_top3,
                "ablated_top3": ablated_top3,
                "top3_overlap_rate": _round(len(set(full_top3) & set(ablated_top3)) / 3.0 if full_top3 else 0.0),
                "original_top1_rank_after_ablation": original_top1_rank_after_ablation,
                "ablated_scores": [
                    {
                        "root_cause_category": item.get("root_cause_category"),
                        "rank": item.get("tcegr_rank"),
                        "score": item.get("tcegr_score"),
                        "confidence": item.get("confidence"),
                    }
                    for item in ablated[:5]
                ],
            }
        )
    return {
        "full_top1": full_top1,
        "full_top3": full_top3,
        "domain_results": results,
        "top1_stability_rate": _round(sum(1 for item in results if item["top1_stable"]) / len(results) if results else 0.0),
        "avg_top3_overlap_rate": _round(sum(item["top3_overlap_rate"] for item in results) / len(results) if results else 0.0),
        "stable": all(item["top3_overlap_rate"] >= 0.67 for item in results),
    }


def recommend_next_probes(
    tcegr_rankings: list[dict[str, Any]],
    max_items: int = 6,
) -> list[dict[str, Any]]:
    probes: list[dict[str, Any]] = []
    for item in tcegr_rankings[:3]:
        for probe in item.get("next_probes", [])[:3]:
            probes.append(
                {
                    "root_cause_category": item.get("root_cause_category"),
                    "root_cause": item.get("root_cause"),
                    "priority": item.get("tcegr_rank"),
                    "probe": probe,
                    "reason": "Reduce evidence-gap penalty or resolve counter-evidence before NOC action.",
                }
            )
    deduped = []
    seen = set()
    for probe in probes:
        key = (probe["root_cause_category"], probe["probe"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(probe)
    return deduped[:max_items]


def build_temporal_causal_graph(
    evidence: dict[str, Any],
    root_cause_candidates: list[dict[str, Any]],
    disabled_domains: set[str] | None = None,
) -> dict[str, Any]:
    rankings = _score_candidates(evidence, root_cause_candidates, disabled_domains)
    return _graph_from_rankings(evidence, rankings, disabled_domains)


def rank_root_causes_tcegr(
    evidence: dict[str, Any],
    root_cause_candidates: list[dict[str, Any]],
    baseline_root_cause_analysis: dict[str, Any] | None = None,
    disabled_domains: set[str] | None = None,
) -> dict[str, Any]:
    baseline = baseline_root_cause_analysis or {"ranked_root_causes": root_cause_candidates}
    rankings = _score_candidates(evidence, root_cause_candidates, disabled_domains)
    graph = _graph_from_rankings(evidence, rankings, disabled_domains)
    ablation = run_counterfactual_ablation(evidence, root_cause_candidates)
    baseline_comparison = compare_with_baseline_scoring(baseline, rankings)
    next_probes = recommend_next_probes(rankings)
    score_gap = 0.0
    if len(rankings) >= 2:
        score_gap = _round(float(rankings[0].get("tcegr_score", 0.0)) - float(rankings[1].get("tcegr_score", 0.0)))
    conflict_resolution = list(baseline.get("conflict_resolution", []))
    conflict_resolution.append(
        "T-CEGR re-ranked candidates with temporal alignment, topology path prior, counter-evidence, evidence-gap, business-impact, and action-risk factors."
    )
    root_cause_analysis = {
        **{key: value for key, value in baseline.items() if key != "ranked_root_causes"},
        "ranked_root_causes": rankings,
        "conflict_resolution": conflict_resolution,
        "baseline_scoring": baseline,
        "tcegr_summary": {
            "algorithm": "T-CEGR",
            "algorithm_name": "Temporal Causal Evidence Graph Reasoner",
            "schema_version": "tcegr.v1",
            "top1": rankings[0].get("root_cause") if rankings else None,
            "top1_category": rankings[0].get("root_cause_category") if rankings else None,
            "top1_confidence": rankings[0].get("confidence") if rankings else None,
            "score_gap_top1_top2": score_gap,
            "ablation_top1_stability_rate": ablation.get("top1_stability_rate"),
            "ablation_avg_top3_overlap_rate": ablation.get("avg_top3_overlap_rate"),
            "baseline_top1_changed": baseline_comparison.get("top1_changed"),
        },
    }
    return {
        "schema_version": "tcegr.v1",
        "algorithm": "T-CEGR",
        "algorithm_name": "Temporal Causal Evidence Graph Reasoner",
        "formula": (
            "score = 0.36*baseline + 0.34*domain_support + 0.09*temporal_alignment "
            "+ 0.08*topology_prior + 0.06*business_impact "
            "- 0.06*counter_evidence - 0.04*evidence_gap - 0.025*action_risk"
        ),
        "domain_weights": DOMAIN_WEIGHTS,
        "graph": graph,
        "root_cause_ranking": rankings,
        "root_cause_analysis": root_cause_analysis,
        "counterfactual_ablation": ablation,
        "baseline_comparison": baseline_comparison,
        "next_probes": next_probes,
        "go_no_go": {
            "algorithm_ready": bool(rankings and graph.get("nodes")),
            "causal_graph_ready": graph.get("summary", {}).get("node_count", 0) > 0,
            "counterfactual_ablation_ready": bool(ablation.get("domain_results")),
            "explainability_ready": all(item.get("top_evidence_paths") for item in rankings[:3]),
            "production_applicable": False,
            "production_boundary": (
                "T-CEGR is validated on synthetic/replay evidence only unless real operator profile, "
                "sanitized samples, external NOC receipts, and NOC expert review are provided."
            ),
        },
    }
