from __future__ import annotations

from typing import Any


def _metric_set(kpi_anomalies: dict[str, Any]) -> set[str]:
    return {item.get("metric", "") for item in kpi_anomalies.get("anomalies", [])}


def _has_change(config_evidence: dict[str, Any], keyword: str) -> bool:
    text = str(config_evidence).lower()
    return keyword.lower() in text


def _ticket_count(ticket_evidence: dict[str, Any], key: str) -> int:
    value = ticket_evidence.get(key, {})
    if isinstance(value, dict):
        return int(value.get("count", value.get("correlated_count", value.get("correlated_ticket_count", 0))) or 0)
    return 0


def _link_text(link: dict[str, Any]) -> str:
    fields = [
        link.get("source", ""),
        link.get("target", ""),
        link.get("type", ""),
        link.get("service_vlan", ""),
        link.get("description", ""),
    ]
    return " ".join(str(field) for field in fields if field).lower()


def _is_core_link(link: dict[str, Any]) -> bool:
    text = _link_text(link)
    return any(token in text for token in ("upf", "core", "n3", "n6", "gtp", "user_plane", "user-plane"))


def _is_ran_link(link: dict[str, Any]) -> bool:
    text = _link_text(link)
    return any(token in text for token in ("ran", "gnb", "cell", "cu_du", "served_by", "radio"))


def _is_transport_link(link: dict[str, Any]) -> bool:
    text = _link_text(link)
    if any(token in text for token in ("transport", "ptn", "backhaul", "fronthaul", "aggregation", "agg", "ring")):
        return True
    if _is_core_link(link) or _is_ran_link(link):
        return False
    return False


def _knowledge_support(knowledge_evidence: dict[str, Any]) -> dict[str, dict[str, Any]]:
    support: dict[str, dict[str, Any]] = {}
    similar_cases = knowledge_evidence.get("similar_fault_cases", {}).get("similar_cases", [])
    for case in similar_cases:
        category = case.get("root_cause_category")
        if not category:
            continue
        bucket = support.setdefault(category, {"score": 0.0, "evidence": []})
        similarity = float(case.get("similarity_score", 0.0) or 0.0)
        bucket["score"] = max(bucket["score"], min(similarity * 0.08, 0.08))
        bucket["evidence"].append(
            f"历史案例 {case.get('case_id')} 与当前症状相似，根因为 {case.get('root_cause')}，相似度 {similarity}"
        )
    playbooks = knowledge_evidence.get("fault_playbook", {}).get("playbooks", [])
    for playbook in playbooks:
        category = playbook.get("root_cause_category")
        if not category:
            continue
        bucket = support.setdefault(category, {"score": 0.0, "evidence": []})
        if playbook.get("playbook"):
            bucket["score"] = max(bucket["score"], 0.04)
            bucket["evidence"].append(f"知识库存在 {category} 的标准处置剧本和回退方案")
    return support


def score_root_causes(evidence: dict[str, Any]) -> dict[str, Any]:
    """Fuse KPI, alarm, topology, config, and ticket evidence into ranked root causes."""
    kpi_anomalies = evidence.get("kpi_anomalies", {})
    alarm_correlation = evidence.get("alarm_correlation", {})
    degraded_paths = evidence.get("degraded_paths", {})
    impacted_services = evidence.get("impacted_services", {})
    config_evidence = evidence.get("config_evidence", {})
    ticket_evidence = evidence.get("ticket_evidence", {})
    knowledge_evidence = evidence.get("knowledge_evidence", {})
    context = evidence.get("context", {})

    anomaly_metrics = _metric_set(kpi_anomalies)
    alarm_domains = alarm_correlation.get("domain_distribution", {})
    alarm_names = {
        item.get("alarm_name", "")
        for item in alarm_correlation.get("primary_candidates", [])
        if item.get("alarm_name")
    }
    severity_distribution = alarm_correlation.get("severity_distribution", {})
    matched_alarm_count = int(alarm_correlation.get("matched_alarm_count", len(alarm_names)) or 0)
    high_severity_alarm_count = int(severity_distribution.get("critical", 0) or 0) + int(
        severity_distribution.get("major", 0) or 0
    )
    degraded_links = degraded_paths.get("degraded_links", [])
    degraded_link_count = int(degraded_paths.get("degraded_link_count", len(degraded_links)) or 0)
    core_degraded_links = [link for link in degraded_links if _is_core_link(link)]
    transport_degraded_links = [link for link in degraded_links if _is_transport_link(link)]
    ran_degraded_links = [link for link in degraded_links if _is_ran_link(link)]
    core_degraded_link_count = len(core_degraded_links)
    transport_degraded_link_count = len(transport_degraded_links)
    ran_degraded_link_count = len(ran_degraded_links)
    impacted_count = int(impacted_services.get("impacted_count", 0) or 0)
    change_correlation = config_evidence.get("incident_change_correlation", {})
    config_change_count = int(change_correlation.get("correlated_count", change_correlation.get("candidate_count", 0)) or 0)
    ticket_count = _ticket_count(ticket_evidence, "incident_ticket_correlation")
    complaint_count = _ticket_count(ticket_evidence, "complaints")
    has_alarm_suppression_signal = (
        any("SUPPRESSION" in name.upper() or "SUPPRESSED" in name.upper() for name in alarm_names)
        or _has_change(config_evidence, "suppressed")
        or _has_change(config_evidence, "alarm_escalation_profile")
        or _has_change(config_evidence, "heartbeat_alarm_enabled")
    )
    has_transport_signal = (
        alarm_domains.get("Transport", 0) > 0
        or transport_degraded_link_count > 0
        or _has_change(config_evidence, "traffic migration")
        or _has_change(config_evidence, "vlan 5101")
        or str(context.get("ne_id", "")).startswith("PTN")
    )
    has_core_alarm = alarm_domains.get("Core", 0) > 0 or any(
        any(token in name.upper() for token in ("UPF", "N6", "GTP", "SESSION"))
        for name in alarm_names
    )
    has_core_signal = (
        bool({"core_latency_ms", "upf_cpu_utilization_pct", "pdu_session_success_rate_pct"} & anomaly_metrics)
        or has_core_alarm
        or core_degraded_link_count > 0
        or _has_change(config_evidence, "upf")
        or _has_change(config_evidence, "n6")
        or _has_change(config_evidence, "gtp")
        or str(context.get("ne_id", "")).upper().startswith("UPF")
    )
    has_radio_quality_signal = (
        bool({"cqi_avg", "sinr_avg_db"} & anomaly_metrics)
        or any("SINR" in name or "Interference" in name for name in alarm_names)
    )
    has_mobility_change = _has_change(config_evidence, "handover") or _has_change(config_evidence, "time-to-trigger")
    knowledge_support = _knowledge_support(knowledge_evidence)
    service_chains = evidence.get("service_chain", {}).get("service_chains", [])
    primary_chain = service_chains[0] if service_chains else {}
    service_vlan = primary_chain.get("service_vlan")
    for link in degraded_links:
        service_vlan = service_vlan or link.get("service_vlan")

    transport_ne = context.get("ne_id") if str(context.get("ne_id", "")).startswith("PTN") else None
    for link in degraded_links:
        endpoints = [link.get("source", ""), link.get("target", "")]
        for endpoint in endpoints:
            if "AGG" in endpoint:
                transport_ne = transport_ne or endpoint
        for endpoint in endpoints:
            if str(endpoint).startswith("PTN"):
                transport_ne = transport_ne or endpoint
    transport_ne = transport_ne or "PTN-NJ-GL-AGG-01"
    service_vlan = service_vlan or "5101"

    transport_score = 0.2
    transport_evidence = []
    if {"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics:
        transport_score += 0.28
        transport_evidence.append("KPI 同窗出现 backhaul_latency_ms 与 packet_loss_pct 显著升高")
    if alarm_domains.get("Transport", 0) >= 2:
        transport_score += 0.2
        transport_evidence.append("同窗口命中传输丢包与时延告警")
    if transport_degraded_link_count > 0:
        transport_score += 0.16
        transport_evidence.append("拓扑服务链存在 degraded/congested 传输链路")
    if config_change_count > 0 or _has_change(config_evidence, "migration"):
        transport_score += 0.14
        transport_evidence.append(f"配置/变更记录显示业务 VLAN {service_vlan} 存在临时迁移或路径调整")
    if impacted_count > 0 and has_transport_signal:
        transport_score += 0.06
        transport_evidence.append(f"受影响服务链经过 {context.get('ne_id', '目标网元')}")
    if ticket_count > 0 and has_transport_signal:
        transport_score += 0.04
        transport_evidence.append("工单时间与故障窗口对齐")
    if not has_transport_signal:
        transport_evidence.append("未命中传输告警、劣化链路或传输变更证据")
    transport_score += knowledge_support.get("transport_congestion", {}).get("score", 0.0)
    transport_evidence.extend(knowledge_support.get("transport_congestion", {}).get("evidence", []))

    core_ne = context.get("ne_id") if str(context.get("ne_id", "")).upper().startswith("UPF") else None
    for link in core_degraded_links:
        for endpoint in (link.get("source", ""), link.get("target", "")):
            if str(endpoint).upper().startswith("UPF"):
                core_ne = core_ne or endpoint
    core_ne = core_ne or "UPF-NJ-MEC-02"

    core_score = 0.16
    core_evidence = []
    core_metrics = {"core_latency_ms", "upf_cpu_utilization_pct", "pdu_session_success_rate_pct"} & anomaly_metrics
    if {"core_latency_ms", "upf_cpu_utilization_pct"} & anomaly_metrics:
        core_score += 0.26
        core_evidence.append("核心网用户面时延或 UPF CPU 指标在同一窗口显著升高")
    if "pdu_session_success_rate_pct" in anomaly_metrics:
        core_score += 0.14
        core_evidence.append("PDU 会话成功率低于基线，指向用户面或会话处理压力")
    if has_core_alarm:
        core_score += 0.2
        core_evidence.append("同窗口命中 Core/UPF/N6/GTP-U 相关告警")
    if core_degraded_link_count > 0:
        core_score += 0.18
        core_evidence.append("拓扑服务链存在 N6/GTP-U 或 UPF 用户面 degraded/congested 链路")
    if _has_change(config_evidence, "upf") or _has_change(config_evidence, "n6") or _has_change(config_evidence, "gtp"):
        core_score += 0.12
        core_evidence.append("配置/变更记录显示 UPF、N6 或 GTP-U 策略调整与故障窗口相关")
    if impacted_count > 0 and has_core_signal:
        core_score += 0.06
        core_evidence.append(f"受影响业务链经过 {core_ne}，具备跨小区用户面影响风险")
    if ticket_count > 0 and has_core_signal:
        core_score += 0.04
        core_evidence.append("工单或投诉时间窗与核心网用户面异常一致")
    if core_metrics and not ({"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics):
        core_score += 0.05
        core_evidence.append("传输回传时延和丢包未显著劣化，核心网用户面证据更集中")
    if not has_core_signal:
        core_evidence.append("未命中核心网 KPI、UPF 告警、N6/GTP-U 劣化链路或核心网变更证据")
    core_score += knowledge_support.get("core_upf_latency", {}).get("score", 0.0)
    core_evidence.extend(knowledge_support.get("core_upf_latency", {}).get("evidence", []))

    radio_score = 0.18
    radio_evidence = []
    if "prb_utilization_pct" in anomaly_metrics:
        radio_score += 0.18
        radio_evidence.append("PRB 利用率异常升高")
    if {"cqi_avg", "sinr_avg_db"} & anomaly_metrics:
        radio_score += 0.14
        radio_evidence.append("CQI/SINR 下滑，存在无线质量劣化信号")
    if alarm_domains.get("RAN", 0) >= 1:
        radio_score += 0.1
        radio_evidence.append("存在 RAN 侧 PRB/CQI 告警")
    if complaint_count > 0:
        radio_score += 0.04
        radio_evidence.append("用户投诉感知与无线小区对象匹配")
    if transport_degraded_link_count > 0 or core_degraded_link_count > 0:
        radio_score -= 0.08
        radio_evidence.append("但传输链路证据更强，纯无线根因优先级下调")
    if has_radio_quality_signal and not has_transport_signal:
        radio_score += 0.12
        radio_evidence.append("传输时延/丢包未显著异常，SINR/CQI 或干扰告警指向无线质量问题")
    radio_score += knowledge_support.get("radio_interference", {}).get("score", 0.0)
    radio_evidence.extend(knowledge_support.get("radio_interference", {}).get("evidence", []))

    config_score = 0.12
    config_evidence_list = []
    if config_change_count > 0:
        config_score += 0.24
        config_evidence_list.append("故障窗口内存在变更记录")
    if _has_change(config_evidence, "traffic") or _has_change(config_evidence, "vlan 5101"):
        config_score += 0.18
        config_evidence_list.append("变更内容涉及流量迁移或 VLAN 5101")
    if has_mobility_change:
        config_score += 0.22
        config_evidence_list.append("配置快照或变更记录显示切换/移动性参数调整")
    elif "dl_power_dbm" not in str(config_evidence):
        config_score -= 0.02
        config_evidence_list.append("无线参数快照未显示关键参数变更")
    else:
        config_evidence_list.append("无线功率等基础参数未出现异常变化")

    mobility_score = 0.12
    mobility_evidence = []
    if "handover_success_rate_pct" in anomaly_metrics:
        mobility_score += 0.3
        mobility_evidence.append("切换成功率相对基线显著下降")
    if "drop_rate_pct" in anomaly_metrics:
        mobility_score += 0.12
        mobility_evidence.append("掉线率在同一窗口显著升高")
    if any("Handover" in name or "Radio Link Failure" in name for name in alarm_names):
        mobility_score += 0.14
        mobility_evidence.append("告警命中切换成功率低或无线链路失败")
    if has_mobility_change:
        mobility_score += 0.28
        mobility_evidence.append("故障前存在切换参数或 time-to-trigger 调整")
    if transport_degraded_link_count > 0 or core_degraded_link_count > 0:
        mobility_score -= 0.12
        mobility_evidence.append("存在传输劣化证据，移动性根因优先级下调")
    mobility_score += knowledge_support.get("mobility_parameter", {}).get("score", 0.0)
    mobility_evidence.extend(knowledge_support.get("mobility_parameter", {}).get("evidence", []))

    false_alarm_score = 0.12
    false_alarm_evidence = []
    if matched_alarm_count > 0 and high_severity_alarm_count == 0:
        false_alarm_score += 0.18
        false_alarm_evidence.append("告警仅为 minor/warning 级别，未出现 critical 或 major 告警")
    if not anomaly_metrics:
        false_alarm_score += 0.24
        false_alarm_evidence.append("KPI 与基线相比未出现显著劣化")
    if degraded_link_count == 0:
        false_alarm_score += 0.12
        false_alarm_evidence.append("拓扑服务链未发现 degraded、congested 或 down 链路")
    if config_change_count == 0 and not has_mobility_change:
        false_alarm_score += 0.1
        false_alarm_evidence.append("故障窗口内未关联配置变更或参数调整")
    if ticket_count == 0 and complaint_count == 0:
        false_alarm_score += 0.12
        false_alarm_evidence.append("未发现匹配工单或客户投诉，暂无用户感知影响")
    if alarm_domains and set(alarm_domains.keys()) <= {"RAN"}:
        false_alarm_score += 0.04
        false_alarm_evidence.append("告警域集中在单小区 RAN 侧，缺少跨域或跨链路佐证")
    if anomaly_metrics or degraded_link_count > 0 or config_change_count > 0 or complaint_count > 0 or high_severity_alarm_count > 0:
        false_alarm_score -= 0.18
        false_alarm_evidence.append("存在实质性劣化、变更、投诉或高等级告警时不得判为误告警")
    false_alarm_score += knowledge_support.get("false_alarm_low_impact", {}).get("score", 0.0)
    false_alarm_evidence.extend(knowledge_support.get("false_alarm_low_impact", {}).get("evidence", []))

    alarm_suppressed_score = 0.14
    alarm_suppressed_evidence = []
    hard_access_metrics = {"dl_throughput_mbps", "ul_throughput_mbps", "rrc_success_rate_pct", "drop_rate_pct"} & anomaly_metrics
    if {"dl_throughput_mbps", "rrc_success_rate_pct"} <= anomaly_metrics or len(hard_access_metrics) >= 3:
        alarm_suppressed_score += 0.24
        alarm_suppressed_evidence.append("下行吞吐、RRC 接入或掉线指标出现硬劣化，符合小区退服/准退服症状")
    if has_alarm_suppression_signal:
        alarm_suppressed_score += 0.28
        alarm_suppressed_evidence.append("配置或告警事件显示告警抑制/维护抑制策略在故障窗口内生效")
    if matched_alarm_count > 0 and high_severity_alarm_count == 0 and hard_access_metrics:
        alarm_suppressed_score += 0.1
        alarm_suppressed_evidence.append("仅看到低等级或抑制事件，缺少与硬劣化匹配的 major/critical 服务告警")
    if ran_degraded_link_count > 0:
        alarm_suppressed_score += 0.12
        alarm_suppressed_evidence.append("拓扑服务链显示 RAN 小区状态异常或退服链路")
    if config_change_count > 0 and has_alarm_suppression_signal:
        alarm_suppressed_score += 0.08
        alarm_suppressed_evidence.append("故障窗口内存在告警抑制或心跳告警关闭相关变更")
    if complaint_count > 0:
        alarm_suppressed_score += 0.06
        alarm_suppressed_evidence.append("客户投诉证明该事件已有用户感知影响，不能按低影响告警处理")
    if not has_alarm_suppression_signal:
        alarm_suppressed_evidence.append("未发现告警抑制、心跳告警关闭或维护抑制配置证据")
    alarm_suppressed_score += knowledge_support.get("alarm_suppressed_outage", {}).get("score", 0.0)
    alarm_suppressed_evidence.extend(knowledge_support.get("alarm_suppressed_outage", {}).get("evidence", []))

    candidates = [
        {
            "root_cause": "核心网 UPF 用户面时延升高或 N6/GTP-U 拥塞",
            "confidence": round(min(max(core_score, 0.0), 0.96), 2),
            "evidence_strength": "strong" if core_score >= 0.72 else "medium" if core_score >= 0.48 else "weak",
            "affected_scope": {
                "primary_ne": core_ne,
                "service_vlan": service_vlan,
                "impacted_services": impacted_count,
                "cell_id": evidence.get("context", {}).get("cell_id"),
            },
            "evidence": core_evidence,
            "recommended_action": f"优先核查 {core_ne} 的用户面 CPU、N6/GTP-U 队列、PDU 会话成功率和 UPF 到数据网路径，必要时执行容量泄载或策略回退审批。",
            "rollback": "如故障前存在 N6 QoS、UPF 选择或用户面路由策略变更，先保留会话、CPU、N6 队列和 GTP-U 丢包快照，再按审批回退到上一个健康策略。",
            "verification_kpis": [
                "core_latency_ms < 15",
                "upf_cpu_utilization_pct < 75",
                "pdu_session_success_rate_pct > 98.5",
                "dl_throughput_mbps > 220",
            ],
        },
        {
            "root_cause": "传输汇聚链路拥塞，诱因为临时流量迁移/割接变更",
            "confidence": round(min(max(transport_score, 0.0), 0.98), 2),
            "evidence_strength": "strong",
            "affected_scope": {
                "primary_ne": transport_ne,
                "service_vlan": service_vlan,
                "impacted_services": impacted_count,
                "cell_id": evidence.get("context", {}).get("cell_id"),
            },
            "evidence": transport_evidence,
            "recommended_action": f"优先回滚或重平衡 {transport_ne} 上 VLAN {service_vlan} 的临时迁移流量，必要时切换保护路径或扩容。",
            "rollback": "若临时迁移策略仍在执行，按维护窗口回退相邻接入环流量；回退前保留当前链路负载、告警和丢包快照。",
            "verification_kpis": [
                "packet_loss_pct < 0.1",
                "backhaul_latency_ms < 10",
                "dl_throughput_mbps > 250",
            ],
        },
        {
            "root_cause": "无线干扰或无线质量劣化",
            "confidence": round(min(max(radio_score, 0.0), 0.85), 2),
            "evidence_strength": "medium",
            "affected_scope": {
                "primary_ne": "gNB-NJ-GL-001",
                "cell_id": evidence.get("context", {}).get("cell_id"),
            },
            "evidence": radio_evidence,
            "recommended_action": "传输侧恢复后复核无线侧；若 KPI 仍异常，再执行负载均衡、干扰排查和邻区参数核查。",
            "rollback": "无线侧临时优化动作需保留参数快照，若吞吐和接入指标未改善，恢复原参数。",
            "verification_kpis": [
                "prb_utilization_pct < 75",
                "sinr_avg_db > 15",
                "cqi_avg > 9",
            ],
        },
        {
            "root_cause": "切换参数变更导致移动性指标劣化",
            "confidence": round(min(max(mobility_score, 0.0), 0.9), 2),
            "evidence_strength": "strong" if mobility_score >= 0.7 else "medium" if mobility_score >= 0.45 else "weak",
            "affected_scope": {
                "primary_ne": context.get("ne_id") or "gNB",
                "cell_id": context.get("cell_id"),
            },
            "evidence": mobility_evidence or ["未形成明确移动性根因证据"],
            "recommended_action": "核查并回滚最近的切换参数调整，重点复核 handover_margin、time-to-trigger、A3 offset 与邻区关系。",
            "rollback": "按变更单恢复故障前切换参数快照，回滚后连续两个采样周期观察切换成功率和掉线率。",
            "verification_kpis": [
                "handover_success_rate_pct > 97.5",
                "drop_rate_pct < 0.4",
                "rrc_success_rate_pct > 98.5",
            ],
        },
        {
            "root_cause": "无线参数配置异常",
            "confidence": round(min(max(config_score, 0.0), 0.75), 2),
            "evidence_strength": "weak" if config_score < 0.45 else "medium",
            "affected_scope": {
                "primary_ne": "gNB-NJ-GL-001",
                "cell_id": evidence.get("context", {}).get("cell_id"),
            },
            "evidence": config_evidence_list,
            "recommended_action": "当前不建议优先改无线参数；仅在传输侧恢复后仍异常时进入参数核查流程。",
            "rollback": "所有无线参数调整必须基于快照回滚。",
            "verification_kpis": [
                "rrc_success_rate_pct > 98.5",
                "handover_success_rate_pct > 97.5",
            ],
        },
        {
            "root_cause": "告警抑制导致小区退服漏告警",
            "confidence": round(min(max(alarm_suppressed_score, 0.0), 0.94), 2),
            "evidence_strength": "strong"
            if alarm_suppressed_score >= 0.72
            else "medium"
            if alarm_suppressed_score >= 0.48
            else "weak",
            "affected_scope": {
                "primary_ne": context.get("ne_id") or context.get("cell_id"),
                "cell_id": context.get("cell_id"),
                "impacted_services": impacted_count,
            },
            "evidence": alarm_suppressed_evidence,
            "recommended_action": "优先恢复标准告警升级和心跳告警策略，保留抑制配置、KPI、拓扑和投诉证据，并派无线维护 owner 复核小区服务状态。",
            "rollback": "按审批恢复告警抑制前的 alarm_escalation_profile 与 heartbeat_alarm_enabled 配置；退服处理或基站重启动作只生成派单，不自动执行。",
            "verification_kpis": [
                "rrc_success_rate_pct > 98",
                "dl_throughput_mbps > 220",
                "cell_oper_state == enabled",
                "no suppressed service-impacting alarm",
            ],
        },
        {
            "root_cause": "误告警或低业务影响，建议观察不升级",
            "confidence": round(min(max(false_alarm_score, 0.0), 0.88), 2),
            "evidence_strength": "strong" if false_alarm_score >= 0.72 else "medium" if false_alarm_score >= 0.48 else "weak",
            "affected_scope": {
                "primary_ne": context.get("ne_id") or context.get("cell_id"),
                "cell_id": context.get("cell_id"),
                "impacted_services": impacted_count,
            },
            "evidence": false_alarm_evidence or ["未形成可升级处置的实质性网络劣化证据"],
            "recommended_action": "暂不升级为故障工单或改网处置，保留告警、KPI、拓扑和工单快照，观察 15 分钟并等待复现或用户投诉。",
            "rollback": "不执行配置回滚、路由调整或现场派单；若后续出现 KPI 劣化、major/critical 告警或投诉，再按对应根因重新进入闭环。",
            "verification_kpis": [
                "no critical_or_major_alarm for 15 minutes",
                "dl_throughput_mbps within 10% of baseline",
                "packet_loss_pct < 0.1",
                "complaint_count == 0",
            ],
        },
    ]

    candidate_diagnostics = [
        (
            "core_upf_latency",
            [
                "No core latency, UPF CPU, or PDU session KPI anomaly was observed."
                if not {"core_latency_ms", "upf_cpu_utilization_pct", "pdu_session_success_rate_pct"} & anomaly_metrics
                else "",
                "No Core/UPF/N6/GTP-U alarm was correlated in the incident window."
                if not has_core_alarm
                else "",
                "No degraded N6/GTP-U or UPF user-plane link was found in the service-chain topology."
                if core_degraded_link_count == 0
                else "",
                "Transport packet-loss or backhaul-latency evidence is stronger than core user-plane evidence."
                if (transport_degraded_link_count > 0 or {"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics)
                and not core_metrics
                else "",
            ],
            [
                "Collect UPF CPU, N6 queue, GTP-U packet-loss, and PDU session success metrics.",
                "Confirm whether an UPF selection, N6 QoS, or user-plane routing change is active.",
            ],
        ),
        (
            "transport_congestion",
            [
                "No backhaul latency or packet-loss KPI anomaly was observed."
                if not ({"backhaul_latency_ms", "packet_loss_pct"} & anomaly_metrics)
                else "",
                "No Transport-domain alarm was correlated in the incident window."
                if alarm_domains.get("Transport", 0) == 0
                else "",
                "No degraded transport link was found in the service-chain topology."
                if transport_degraded_link_count == 0
                else "",
                "No traffic-migration or VLAN change was correlated with the incident window."
                if config_change_count == 0 and not _has_change(config_evidence, "migration")
                else "",
            ],
            [
                "Collect post-remediation packet loss, latency, and throughput for the same service VLAN.",
                "Confirm whether temporary traffic migration or protection switching is still active.",
            ],
        ),
        (
            "radio_interference",
            [
                "SINR/CQI degradation evidence is absent or weaker than transport-path evidence."
                if not has_radio_quality_signal
                else "",
                "No RAN-domain alarm was correlated in the incident window."
                if alarm_domains.get("RAN", 0) == 0
                else "",
                "Transport path degradation is present, so pure radio interference is demoted."
                if transport_degraded_link_count > 0 or core_degraded_link_count > 0
                else "",
                "A mobility-parameter change offers a more direct explanation for handover/drop symptoms."
                if has_mobility_change
                else "",
            ],
            [
                "If transport recovery does not restore KPIs, collect interference sweep and neighbor-cell load.",
                "Compare SINR/CQI recovery against user complaints after the primary action.",
            ],
        ),
        (
            "mobility_parameter",
            [
                "Handover success-rate or drop-rate anomaly is not dominant in the current KPI set."
                if not ({"handover_success_rate_pct", "drop_rate_pct"} & anomaly_metrics)
                else "",
                "No handover or radio-link-failure alarm was correlated in the incident window."
                if not any("Handover" in name or "Radio Link Failure" in name for name in alarm_names)
                else "",
                "No handover/time-to-trigger parameter change was correlated with the incident window."
                if not has_mobility_change
                else "",
                "Transport evidence is stronger and explains throughput, packet-loss, and latency together."
                if transport_degraded_link_count > 0 or core_degraded_link_count > 0
                else "",
            ],
            [
                "Review neighbor relation and handover parameter snapshots if mobility KPIs remain abnormal.",
                "Verify handover success rate over at least two sampling windows after remediation.",
            ],
        ),
        (
            "radio_configuration",
            [
                "No strong radio-parameter snapshot delta was found in the incident window."
                if config_change_count == 0
                else "",
                "The correlated change is traffic or transport related, not a radio tuning change."
                if (_has_change(config_evidence, "traffic") or _has_change(config_evidence, "vlan 5101"))
                and not has_mobility_change
                else "",
                "Radio configuration evidence is weaker than KPI, alarm, topology, and ticket correlation."
                if has_transport_signal or has_radio_quality_signal or has_mobility_change
                else "",
            ],
            [
                "Keep the last-known-good parameter snapshot available for rollback comparison.",
                "Only enter radio-parameter remediation after the higher-ranked root cause is disproved.",
            ],
        ),
        (
            "alarm_suppressed_outage",
            [
                "No hard access KPI collapse was observed, so outage masking is not supported."
                if not hard_access_metrics
                else "",
                "No alarm suppression profile, heartbeat disablement, or suppression event was found."
                if not has_alarm_suppression_signal
                else "",
                "No RAN-side unavailable/degraded topology evidence was found."
                if ran_degraded_link_count == 0
                else "",
                "No customer complaint or matched ticket confirms user-visible impact."
                if ticket_count == 0 and complaint_count == 0
                else "",
            ],
            [
                "Restore or verify the standard alarm escalation profile after preserving evidence.",
                "Confirm cell operational state, heartbeat alarm status, RRC success rate, and repeated complaints.",
            ],
        ),
        (
            "false_alarm_low_impact",
            [
                "Material KPI degradation exists, so this should not be handled as a low-impact alarm."
                if anomaly_metrics
                else "",
                "High-severity or multi-domain alarms were correlated with the incident window."
                if high_severity_alarm_count > 0 or len(alarm_domains) > 1
                else "",
                "A degraded service-chain path or correlated change record exists."
                if degraded_link_count > 0 or config_change_count > 0
                else "",
                "Customer complaints or matched incident tickets indicate user-visible impact."
                if ticket_count > 0 or complaint_count > 0
                else "",
            ],
            [
                "Continue short-window KPI and alarm observation before creating owner work orders.",
                "Escalate only if KPI degradation, major/critical alarms, degraded paths, or complaints appear.",
            ],
        ),
    ]
    for candidate, (category, counter_evidence, evidence_gaps) in zip(candidates, candidate_diagnostics, strict=True):
        material_counter_evidence = [item for item in counter_evidence if item]
        candidate["root_cause_category"] = category
        candidate["supporting_evidence_count"] = len(candidate.get("evidence", []))
        candidate["counter_evidence"] = material_counter_evidence or [
            "No material counter-evidence found after KPI, alarm, topology, config, ticket, and knowledge fusion."
        ]
        candidate["counter_evidence_count"] = len(candidate["counter_evidence"])
        candidate["evidence_gaps"] = evidence_gaps
        candidate["explainability_summary"] = (
            f"{candidate['supporting_evidence_count']} supporting signals, "
            f"{candidate['counter_evidence_count']} counter-evidence items, "
            f"{len(evidence_gaps)} follow-up probes."
        )

    ranked_candidates = sorted(candidates, key=lambda item: item["confidence"], reverse=True)
    primary_root_cause = ranked_candidates[0]["root_cause"]
    if primary_root_cause.startswith("告警抑制") or "漏告警" in primary_root_cause:
        conflict_resolution = [
            "KPI 出现硬劣化且客户已有感知，但告警侧只看到低等级/抑制事件，说明缺失的告警本身就是关键证据。",
            "配置快照和变更记录显示告警抑制或心跳告警关闭在故障窗口内生效，因此优先恢复监控升级链路并派无线 owner 复核退服状态。",
            "该场景不能按误告警或低业务影响观察处理，必须进入工单、审批、复测和审计闭环。",
        ]
    elif primary_root_cause.startswith("误告警") or "低业务影响" in primary_root_cause:
        conflict_resolution = [
            "当前只有低等级告警，KPI、拓扑、配置、工单和投诉未形成实质性劣化证据。",
            "因此不触发改网、回滚、现场派单或跨专业升级，只保留审计快照并进入短周期观察。",
            "若后续出现 KPI 劣化、major/critical 告警、投诉或链路劣化，再按对应根因重新排序并升级。",
        ]
    elif "UPF" in primary_root_cause or "核心网" in primary_root_cause:
        conflict_resolution = [
            "核心网用户面 KPI、UPF/核心网告警、N6/GTP-U 拓扑链路和变更证据在时间窗内同时命中。",
            "传输回传时延和丢包未形成同等级证据时，将 UPF 用户面时延排在传输汇聚拥塞之前。",
            "无线侧 PRB/CQI/SINR 异常作为用户面拥塞后的次生表现保留，待 UPF/N6 恢复后再复核。",
        ]
    elif primary_root_cause.startswith("传输"):
        conflict_resolution = [
            "RAN 告警和 PRB/CQI 异常存在，但传输告警、传输 KPI、拓扑链路状态、变更记录在时间和对象上同时命中。",
            "因此将传输汇聚链路拥塞排在无线质量、移动性或参数问题之前。",
            "无线侧作为次级候选保留，用于传输恢复后的二次复核。",
        ]
    elif primary_root_cause.startswith("无线"):
        conflict_resolution = [
            "SINR/CQI 或干扰告警与用户投诉同窗口命中，且传输时延、丢包、拓扑劣化和变更证据不足。",
            "因此将无线干扰或无线质量劣化排在传输拥塞之前。",
            "若现场干扰排查后 KPI 未恢复，再复核容量、邻区和参数配置。",
        ]
    elif primary_root_cause.startswith("切换"):
        conflict_resolution = [
            "移动性 KPI、RAN 告警和参数变更记录在对象与时间上同时命中。",
            "传输链路未出现对应劣化证据，因此切换参数变更优先于传输或容量类根因。",
            "回滚参数后需要连续观察切换成功率、掉线率和投诉变化。",
        ]
    else:
        conflict_resolution = [
            "多域证据未形成单一强根因，按置信度保留候选排序。",
            "优先处理与时间窗、对象和用户感知同时匹配的候选。",
        ]

    return {
        "ranked_root_causes": ranked_candidates,
        "conflict_resolution": conflict_resolution,
        "scoring_inputs": {
            "anomaly_metrics": sorted(metric for metric in anomaly_metrics if metric),
            "alarm_domains": alarm_domains,
            "alarm_names": sorted(alarm_names),
            "alarm_severity_distribution": severity_distribution,
            "high_severity_alarm_count": high_severity_alarm_count,
            "degraded_link_count": degraded_link_count,
            "transport_degraded_link_count": transport_degraded_link_count,
            "core_degraded_link_count": core_degraded_link_count,
            "ran_degraded_link_count": ran_degraded_link_count,
            "config_change_count": config_change_count,
            "ticket_count": ticket_count,
            "complaint_count": complaint_count,
            "has_transport_signal": has_transport_signal,
            "has_core_signal": has_core_signal,
            "has_alarm_suppression_signal": has_alarm_suppression_signal,
            "knowledge_categories": sorted(knowledge_support.keys()),
        },
    }
