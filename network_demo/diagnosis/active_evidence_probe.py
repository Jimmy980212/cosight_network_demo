from __future__ import annotations

import json
import math
from typing import Any


DOMAIN_COSTS = {
    "kpi": 0.18,
    "alarm": 0.22,
    "topology": 0.30,
    "config": 0.28,
    "ticket": 0.20,
    "knowledge": 0.16,
    "business_impact": 0.24,
}

DOMAIN_TOOLS = {
    "kpi": {
        "mcp_server": "network_kpi_mcp",
        "mcp_tool": "detect_kpi_anomaly",
        "probe_template": "Collect KPI anomaly and baseline-delta evidence for the affected object.",
    },
    "alarm": {
        "mcp_server": "network_alarm_mcp",
        "mcp_tool": "correlate_alarms",
        "probe_template": "Correlate alarm severity, suppression, and domain timeline with the incident window.",
    },
    "topology": {
        "mcp_server": "network_topology_mcp",
        "mcp_tool": "find_degraded_paths",
        "probe_template": "Query degraded service-chain paths for the affected cell, NE, VLAN, or UPF path.",
    },
    "config": {
        "mcp_server": "network_config_mcp",
        "mcp_tool": "correlate_changes_with_incident",
        "probe_template": "Correlate config changes and snapshots with the current root-cause window.",
    },
    "ticket": {
        "mcp_server": "network_ticket_mcp",
        "mcp_tool": "correlate_tickets_with_incident",
        "probe_template": "Correlate complaints, tickets, dispatch records, and maintenance work orders.",
    },
    "knowledge": {
        "mcp_server": "network_knowledge_mcp",
        "mcp_tool": "retrieve_similar_fault_cases",
        "probe_template": "Retrieve similar historical cases, playbooks, and diagnosis rules.",
    },
    "business_impact": {
        "mcp_server": "network_impact_mcp",
        "mcp_tool": "estimate_sla_risk",
        "probe_template": "Refresh affected-user, SLA-risk, and priority evidence before action selection.",
    },
}

CATEGORY_DOMAIN_PRIOR = {
    "transport_congestion": ("topology", "config", "kpi", "alarm", "ticket", "knowledge"),
    "core_upf_latency": ("kpi", "topology", "alarm", "config", "business_impact", "knowledge"),
    "radio_interference": ("kpi", "alarm", "topology", "ticket", "knowledge"),
    "mobility_parameter": ("config", "kpi", "alarm", "topology", "knowledge"),
    "radio_configuration": ("config", "kpi", "alarm", "knowledge"),
    "alarm_suppressed_outage": ("alarm", "kpi", "topology", "ticket", "knowledge"),
    "false_alarm_low_impact": ("kpi", "alarm", "ticket", "topology", "business_impact"),
    "general_network_fault": ("kpi", "alarm", "topology", "config", "knowledge"),
}

PROBE_DOMAIN_KEYWORDS = {
    "kpi": ("kpi", "throughput", "latency", "packet", "loss", "sinr", "cqi", "prb", "handover", "drop"),
    "alarm": ("alarm", "severity", "suppression", "suppressed", "critical", "major"),
    "topology": ("topology", "path", "service-chain", "service chain", "vlan", "upf", "n6", "gtp", "link"),
    "config": ("config", "change", "snapshot", "rollback", "parameter", "neighbor", "migration", "protection"),
    "ticket": ("ticket", "complaint", "dispatch", "work order", "maintenance"),
    "knowledge": ("case", "historical", "playbook", "rule", "similar"),
    "business_impact": ("sla", "affected", "user", "impact", "priority", "mttr"),
}


def _clip(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, float(value)))


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _rankings_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []
    for path in (
        ("root_cause_ranking",),
        ("root_cause_analysis", "ranked_root_causes"),
        ("ranked_root_causes",),
    ):
        current: Any = payload
        for key in path:
            current = current.get(key, {}) if isinstance(current, dict) else {}
        if isinstance(current, list):
            return [item for item in current if isinstance(item, dict)]
    return []


def _entropy(rankings: list[dict[str, Any]]) -> float:
    weights = []
    for item in rankings[:5]:
        score = _safe_float(item.get("tcegr_score"), _safe_float(item.get("confidence"), 0.0))
        if score > 0:
            weights.append(score)
    total = sum(weights)
    if total <= 0 or len(weights) <= 1:
        return 0.0
    probs = [item / total for item in weights]
    raw = -sum(prob * math.log(prob, 2) for prob in probs if prob > 0)
    return _round(_clip(raw / math.log(len(probs), 2)))


def _business_risk_score(business_impact: dict[str, Any] | None, candidate: dict[str, Any]) -> float:
    business = business_impact or {}
    affected = _safe_float(
        business.get("affected_users", {}).get("affected_users")
        if isinstance(business.get("affected_users"), dict)
        else business.get("affected_users"),
        0.0,
    )
    priority = ""
    priority_payload = business.get("business_priority", {})
    if isinstance(priority_payload, dict):
        priority = str(priority_payload.get("priority") or "")
        sla_risk = _safe_float(priority_payload.get("sla_risk"), 0.0)
    else:
        sla_risk = _safe_float(business.get("sla_risk"), 0.0)
    priority_bonus = {"P0": 0.22, "P1": 0.18, "P2": 0.10, "P3": 0.03}.get(priority, 0.06)
    candidate_business = _safe_float(candidate.get("business_impact_score"), 0.0)
    return _round(_clip(min(affected / 1800.0, 0.38) + 0.34 * sla_risk + priority_bonus + 0.18 * candidate_business))


def _domain_from_probe(probe_text: str, fallback_domain: str) -> str:
    text = probe_text.lower()
    best_domain = fallback_domain
    best_hits = 0
    for domain, keywords in PROBE_DOMAIN_KEYWORDS.items():
        hits = sum(1 for keyword in keywords if keyword in text)
        if hits > best_hits:
            best_domain = domain
            best_hits = hits
    return best_domain


def _missing_domains(candidate: dict[str, Any], category: str) -> list[str]:
    contributions = candidate.get("domain_contribution", {})
    if not isinstance(contributions, dict):
        contributions = {}
    priority_domains = CATEGORY_DOMAIN_PRIOR.get(category, CATEGORY_DOMAIN_PRIOR["general_network_fault"])
    missing = [
        domain
        for domain in priority_domains
        if _safe_float(contributions.get(domain), 0.0) < 0.02
    ]
    return missing[:4]


def _candidate_probe_rows(candidate: dict[str, Any], rank_index: int) -> list[tuple[str, str]]:
    category = str(candidate.get("root_cause_category") or "general_network_fault")
    rows: list[tuple[str, str]] = []
    for probe in _as_list(candidate.get("next_probes"))[:5]:
        probe_text = str(probe)
        domain = _domain_from_probe(probe_text, CATEGORY_DOMAIN_PRIOR.get(category, ("kpi",))[0])
        rows.append((domain, probe_text))
    for domain in _missing_domains(candidate, category):
        rows.append((domain, DOMAIN_TOOLS[domain]["probe_template"]))
    if not rows:
        for domain in CATEGORY_DOMAIN_PRIOR.get(category, CATEGORY_DOMAIN_PRIOR["general_network_fault"])[:3]:
            rows.append((domain, DOMAIN_TOOLS[domain]["probe_template"]))

    deduped: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for domain, probe_text in rows:
        key = (domain, probe_text.lower())
        if domain not in DOMAIN_TOOLS or key in seen:
            continue
        seen.add(key)
        deduped.append((domain, probe_text))
    return deduped[: 5 if rank_index == 1 else 3]


def recommend_active_evidence_probes(
    evidence: dict[str, Any] | None,
    tcegr_rankings: list[dict[str, Any]] | dict[str, Any],
    business_impact: dict[str, Any] | None = None,
    max_items: int = 6,
) -> dict[str, Any]:
    """Rank the next MCP evidence probes by deterministic expected information gain.

    The score is intentionally reproducible: it combines current root-cause
    uncertainty, ranking entropy, evidence-gap pressure, business risk, and
    normalized MCP probe cost. It recommends evidence gathering only; it never
    authorizes production execution or ticket closure.
    """
    rankings = _rankings_from_payload(tcegr_rankings)
    if business_impact is None and isinstance(evidence, dict):
        value = evidence.get("business_impact")
        business_impact = value if isinstance(value, dict) else {}
    entropy = _entropy(rankings)
    active_probes: list[dict[str, Any]] = []

    for rank_index, candidate in enumerate(rankings[:4], start=1):
        category = str(candidate.get("root_cause_category") or "general_network_fault")
        uncertainty = _safe_float(candidate.get("uncertainty"), 1.0 - _safe_float(candidate.get("confidence"), 0.0))
        uncertainty = _clip(uncertainty)
        evidence_gap = _clip(
            _safe_float(candidate.get("evidence_gap_penalty"), 0.0)
            + 0.06 * len(_as_list(candidate.get("next_probes")))
            + 0.05 * len(_missing_domains(candidate, category))
        )
        business_risk = _business_risk_score(business_impact, candidate)
        rank_discount = 1.0 / rank_index

        for domain, probe_text in _candidate_probe_rows(candidate, rank_index):
            tool = DOMAIN_TOOLS[domain]
            cost = DOMAIN_COSTS[domain]
            domain_priority = CATEGORY_DOMAIN_PRIOR.get(category, CATEGORY_DOMAIN_PRIOR["general_network_fault"])
            domain_fit = 1.0 - min(domain_priority.index(domain), 4) * 0.08 if domain in domain_priority else 0.62
            information_gain = _clip(
                uncertainty
                * (
                    0.38 * evidence_gap
                    + 0.24 * entropy
                    + 0.23 * business_risk
                    + 0.15 * rank_discount
                )
                * domain_fit
            )
            expected_uncertainty_reduction = _clip(information_gain * (1.0 - 0.35 * cost))
            net_value = _clip(information_gain + 0.25 * business_risk - 0.38 * cost)
            active_probes.append(
                {
                    "probe_id": f"EIG-{rank_index}-{domain}-{len(active_probes) + 1:02d}",
                    "root_cause_category": category,
                    "root_cause": candidate.get("root_cause"),
                    "tcegr_rank": candidate.get("tcegr_rank", rank_index),
                    "probe": probe_text,
                    "evidence_domain": domain,
                    "mcp_server": tool["mcp_server"],
                    "mcp_tool": tool["mcp_tool"],
                    "information_gain": _round(information_gain),
                    "cost": _round(cost),
                    "expected_uncertainty_reduction": _round(expected_uncertainty_reduction),
                    "business_risk_score": _round(business_risk),
                    "evidence_gap_score": _round(evidence_gap),
                    "current_uncertainty": _round(uncertainty),
                    "ranking_entropy": entropy,
                    "net_value": _round(net_value),
                    "rationale": (
                        f"EIG balances uncertainty={_round(uncertainty)}, gap={_round(evidence_gap)}, "
                        f"business_risk={_round(business_risk)}, entropy={entropy}, cost={_round(cost)}."
                    ),
                }
            )

    active_probes.sort(
        key=lambda item: (
            item["net_value"],
            item["information_gain"],
            -item["cost"],
            -int(item.get("tcegr_rank") or 99),
        ),
        reverse=True,
    )
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for item in active_probes:
        key = (str(item["root_cause_category"]), str(item["mcp_tool"]), str(item["probe"]).lower())
        if key in seen:
            continue
        seen.add(key)
        item["priority"] = len(deduped) + 1
        deduped.append(item)
        if len(deduped) >= max_items:
            break

    avg_gain = sum(item["information_gain"] for item in deduped) / len(deduped) if deduped else 0.0
    avg_reduction = (
        sum(item["expected_uncertainty_reduction"] for item in deduped) / len(deduped) if deduped else 0.0
    )
    return {
        "schema_version": "active_evidence_probe.v1",
        "algorithm": "Active Evidence Probe",
        "algorithm_name": "Active Evidence Probe / Expected Information Gain",
        "formula": (
            "information_gain = uncertainty * (0.38*evidence_gap + 0.24*ranking_entropy "
            "+ 0.23*business_risk + 0.15*rank_discount) * domain_fit; "
            "net_value = information_gain + 0.25*business_risk - 0.38*mcp_cost"
        ),
        "summary": {
            "probe_count": len(deduped),
            "ranking_entropy": entropy,
            "avg_information_gain": _round(avg_gain),
            "avg_expected_uncertainty_reduction": _round(avg_reduction),
            "top_probe_id": deduped[0]["probe_id"] if deduped else None,
            "top_mcp_tool": deduped[0]["mcp_tool"] if deduped else None,
            "top_information_gain": deduped[0]["information_gain"] if deduped else 0.0,
            "top_expected_uncertainty_reduction": (
                deduped[0]["expected_uncertainty_reduction"] if deduped else 0.0
            ),
        },
        "active_probes": deduped,
        "go_no_go": {
            "algorithm_ready": bool(deduped),
            "expected_information_gain_ready": bool(deduped),
            "production_applicable": False,
            "production_boundary": (
                "Active Evidence Probe/EIG ranks next MCP evidence collection only. "
                "It is validated on synthetic/replay evidence and cannot make production claims "
                "without a real operator profile, sanitized samples, external NOC receipts, "
                "and operator expert feedback."
            ),
        },
    }


def active_probe_to_json(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, sort_keys=True, default=str)
