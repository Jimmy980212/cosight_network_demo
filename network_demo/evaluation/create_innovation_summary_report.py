"""Generate the NetSight-CoPilot innovation summary report.

The script produces a judge-facing Markdown source file and a polished PDF
from the current repository evidence artifacts. It intentionally keeps the
production boundary explicit: synthetic/replay evidence is not real operator
production proof.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.ttfonts import TTFError
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "network_demo" / "docs"
REPORT_MD = DOCS_DIR / "innovation_summary_report.md"
OUTPUT_PDF_DIR = REPO_ROOT / "output" / "pdf"
OUTPUT_PDF = OUTPUT_PDF_DIR / "netsight_copilot_innovation_summary_report.pdf"
TMP_PDF_DIR = REPO_ROOT / "tmp" / "pdfs" / "innovation_summary_report"

FONT_CANDIDATES = [
    REPO_ROOT / "cosight_server" / "sdk" / "common" / "SourceHanSansCN-Normal.otf",
    REPO_ROOT / "app" / "cosight" / "tool" / "simhei.ttf",
    REPO_ROOT / "app" / "cosight" / "HanSerif.ttf",
]
PDF_FONT_NAME = "NetSightCJK"


@dataclass(frozen=True)
class Metrics:
    scenario_count: int
    mcp_servers: int
    available_tool_count: int
    top1_accuracy: float
    top3_accuracy: float
    affected_users_total: int
    mttr_saved_minutes_total: int
    p1_scenario_count: int
    competition_ready: bool
    controlled_pilot_ready: bool
    production_applicable: bool
    gate_status: str
    gate_total_checks: int
    gate_passed: int
    gate_failed_errors: int
    gate_failed_warnings: int
    blockers: list[str]
    counter_evidence_coverage_rate: float
    ablation_top1_stability_rate: float
    missing_evidence_top1_stability_rate: float
    noise_top1_stability_rate: float
    active_probe_ready_rate: float
    mean_eig_information_gain: float
    mean_eig_expected_uncertainty_reduction: float
    decision_frontier_ready_rate: float
    baseline_misdispatch_risk_avg: float
    tcegr_misdispatch_risk_avg: float
    frontier_approval_hit_rate: float
    dataset_status: str
    dataset_field_coverage: float
    noc_receipt_status: str
    noc_receipt_scenarios: int


def load_json(relative_path: str) -> dict[str, Any]:
    path = REPO_ROOT / relative_path
    return json.loads(path.read_text(encoding="utf-8"))


def as_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    return float(value)


def collect_metrics() -> Metrics:
    scorecard = load_json("network_demo/docs/scorecard.json")
    gate = load_json("network_demo/docs/production_readiness_gate.json")
    tcegr = load_json("network_demo/docs/tcegr_algorithm_benchmark.json")
    dataset = load_json("network_demo/docs/dataset_realism_audit.json")
    noc_receipt = load_json("network_demo/docs/noc_receipt_multi_scenario_smoke.json")

    accuracy = scorecard.get("accuracy", {})
    efficiency = scorecard.get("execution_efficiency", {})
    business = scorecard.get("business_value", {})
    gate_summary = gate.get("summary", {})
    blockers = [check.get("name", "") for check in gate.get("checks", []) if not check.get("ok")]

    return Metrics(
        scenario_count=int(scorecard.get("scenario_count", 0)),
        mcp_servers=int(efficiency.get("mcp_servers", 0)),
        available_tool_count=int(efficiency.get("available_tool_count", 0)),
        top1_accuracy=as_float(accuracy.get("top1_accuracy")),
        top3_accuracy=as_float(accuracy.get("top3_accuracy")),
        affected_users_total=int(business.get("affected_users_total", 0)),
        mttr_saved_minutes_total=int(business.get("mttr_saved_minutes_total", 0)),
        p1_scenario_count=int(business.get("p1_scenario_count", 0)),
        competition_ready=bool(gate.get("competition_ready")),
        controlled_pilot_ready=bool(gate.get("controlled_pilot_ready")),
        production_applicable=bool(gate.get("production_applicable")),
        gate_status=str(gate.get("status", "unknown")),
        gate_total_checks=int(gate_summary.get("total_checks", 0)),
        gate_passed=int(gate_summary.get("passed", 0)),
        gate_failed_errors=int(gate_summary.get("failed_errors", 0)),
        gate_failed_warnings=int(gate_summary.get("failed_warnings", 0)),
        blockers=blockers,
        counter_evidence_coverage_rate=as_float(tcegr.get("counter_evidence_coverage_rate")),
        ablation_top1_stability_rate=as_float(tcegr.get("ablation_top1_stability_rate")),
        missing_evidence_top1_stability_rate=as_float(tcegr.get("missing_evidence_top1_stability_rate")),
        noise_top1_stability_rate=as_float(tcegr.get("noise_top1_stability_rate")),
        active_probe_ready_rate=as_float(tcegr.get("active_probe_ready_rate")),
        mean_eig_information_gain=as_float(tcegr.get("mean_eig_information_gain")),
        mean_eig_expected_uncertainty_reduction=as_float(
            tcegr.get("mean_eig_expected_uncertainty_reduction")
        ),
        decision_frontier_ready_rate=as_float(tcegr.get("decision_frontier_ready_rate")),
        baseline_misdispatch_risk_avg=as_float(tcegr.get("baseline_misdispatch_risk_avg")),
        tcegr_misdispatch_risk_avg=as_float(tcegr.get("tcegr_misdispatch_risk_avg")),
        frontier_approval_hit_rate=as_float(tcegr.get("frontier_approval_hit_rate")),
        dataset_status=str(dataset.get("status", "unknown")),
        dataset_field_coverage=as_float(dataset.get("average_field_coverage_rate")),
        noc_receipt_status=str(noc_receipt.get("status", "unknown")),
        noc_receipt_scenarios=int(noc_receipt.get("scenario_count", 0)),
    )


def fmt_bool(value: bool) -> str:
    return "true" if value else "false"


def fmt_rate(value: float) -> str:
    return f"{value:.4g}"


def markdown_report(metrics: Metrics) -> str:
    blockers = "\n".join(f"- `{item}`" for item in metrics.blockers)
    innovation_items = [
        "Co-Sight Actor + DAG + MCP 协同：以 `NetworkDiagnosisActor` 承接 NOC 任务，通过 DAG 把 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略和因果 MCP 组织成可复跑链路。",
        "T-CEGR 时序因果证据图：将根因候选、支持证据、反证、证据缺口、时间对齐和拓扑路径纳入同一张可审计图，而不是只输出一段诊断文本。",
        "Active Evidence Probe / EIG 主动取证：根据不确定性、证据缺口、业务风险和工具成本推荐下一步取证，减少人工反复讨论“还要查什么”。",
        "Decision Frontier 动作治理与 NOC 闭环：把动作风险、审批成本、可逆性、MTTR 收益、误派风险和回执复测放在同一决策面，支撑人审受控处置。",
        "显式生产边界与受控试点机制：把 `production_applicable=false` 和四项 blocker 写入 gate、cockpit 与报告，防止把比赛 synthetic/replay 证据误报为真实生产上线。",
    ]
    innovation = "\n".join(f"{idx}. {text}" for idx, text in enumerate(innovation_items, start=1))

    return f"""# NetSight-CoPilot 创新总结报告

生成日期：{date.today().isoformat()}

## 摘要

NetSight-CoPilot 是面向运营商 NOC 的通信网络故障根因诊断与受控闭环处置智能体。当前版本定位为“全国赛交互展示与答辩闭环版”，以 Co-Sight 多智能体协同、DAG 编排、MCP 工具体系、T-CEGR 时序因果证据图、主动取证和 NOC 闭环为核心能力。

当前证据来自仓库内 synthetic/replay 数据与可复跑评测产物。最新口径为：`competition_ready={fmt_bool(metrics.competition_ready)}`、`controlled_pilot_ready={fmt_bool(metrics.controlled_pilot_ready)}`、`production_applicable={fmt_bool(metrics.production_applicable)}`。因此本报告可以说明比赛展示和受控试点准备完成，但不能表述为真实生产上线。

## 核心证据快照

| 指标 | 当前值 | 来源 |
| --- | ---: | --- |
| 覆盖场景 | {metrics.scenario_count} | `network_demo/docs/scorecard.json` |
| MCP server / 工具 | {metrics.mcp_servers} / {metrics.available_tool_count} | `network_demo/docs/scorecard.json` |
| Top1 / Top3 准确率 | {fmt_rate(metrics.top1_accuracy)} / {fmt_rate(metrics.top3_accuracy)} | `network_demo/docs/scorecard.json` |
| 反证据覆盖率 | {fmt_rate(metrics.counter_evidence_coverage_rate)} | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| 反事实消融 Top1 稳定率 | {fmt_rate(metrics.ablation_top1_stability_rate)} | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Active Evidence Probe 就绪率 | {fmt_rate(metrics.active_probe_ready_rate)} | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Mean EIG 信息增益 | {fmt_rate(metrics.mean_eig_information_gain)} | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| Decision Frontier 就绪率 | {fmt_rate(metrics.decision_frontier_ready_rate)} | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| baseline -> T-CEGR 误派风险 | {fmt_rate(metrics.baseline_misdispatch_risk_avg)} -> {fmt_rate(metrics.tcegr_misdispatch_risk_avg)} | `network_demo/docs/tcegr_algorithm_benchmark.json` |
| P1 场景 / 影响用户 / MTTR 节省 | {metrics.p1_scenario_count} / {metrics.affected_users_total} / {metrics.mttr_saved_minutes_total} 分钟 | `network_demo/docs/scorecard.json` |
| 生产门禁 | {metrics.gate_status}, {metrics.gate_passed}/{metrics.gate_total_checks} 通过, {metrics.gate_failed_warnings} warnings | `network_demo/docs/production_readiness_gate.json` |

## 1. 方案创新点提炼

{innovation}

## 2. 技术难点与解决方案

| 技术难点 | 解决方案 | 当前证据 |
| --- | --- | --- |
| 多源证据分散，人工跨系统查证慢 | 以 Co-Sight DAG 并发编排 KPI、告警、拓扑、配置、工单、知识库、业务影响和策略治理 MCP 工具，统一进入诊断工作流 | {metrics.mcp_servers} 个 MCP server / {metrics.available_tool_count} 个工具，平均 trace 调用链写入 `scorecard.json` |
| 根因排序容易变成不可审计文本 | T-CEGR 把候选根因、支持证据、反证、缺口、时间对齐和拓扑路径建模为 Incident Evidence Graph | Top1={fmt_rate(metrics.top1_accuracy)}、Top3={fmt_rate(metrics.top3_accuracy)}，反证据覆盖率={fmt_rate(metrics.counter_evidence_coverage_rate)} |
| 模型容易过度依赖单一证据或 happy path | 对 KPI、告警、拓扑、配置、工单、知识和业务影响等证据域做 counterfactual ablation，并补充缺失/噪声证据鲁棒性测试 | 消融 Top1 稳定率={fmt_rate(metrics.ablation_top1_stability_rate)}，缺失证据 Top1={fmt_rate(metrics.missing_evidence_top1_stability_rate)}，噪声证据 Top1={fmt_rate(metrics.noise_top1_stability_rate)} |
| 下一步排查依赖专家经验，沟通成本高 | Active Evidence Probe / EIG 按信息增益、期望不确定性降低、业务风险和 MCP 成本推荐下一步取证 | active_probe_ready_rate={fmt_rate(metrics.active_probe_ready_rate)}，mean_eig_information_gain={fmt_rate(metrics.mean_eig_information_gain)}，expected_uncertainty_reduction={fmt_rate(metrics.mean_eig_expected_uncertainty_reduction)} |
| 高风险动作不能由智能体直接执行 | Decision Frontier 只做动作排序和风险解释，保留审批、回退、hard stop 和人工接管，不授权生产自动改网 | Decision Frontier 就绪率={fmt_rate(metrics.decision_frontier_ready_rate)}，审批命中率={fmt_rate(metrics.frontier_approval_hit_rate)} |
| 演示闭环容易与真实生产混淆 | NOC handoff 和回执 replay 证明流程可复跑，同时 production readiness gate 固化四项生产 blocker | 门禁状态 `{metrics.gate_status}`，`production_applicable={fmt_bool(metrics.production_applicable)}`，{metrics.gate_failed_warnings} 项 warning 未清零 |

## 3. 推广应用前景分析

NetSight-CoPilot 的价值不局限于单个 5G 小区或单个故障样例。它把 NOC 排障抽象为“事件归一化 -> 多域取证 -> 时序因果推理 -> 主动补证 -> 动作治理 -> 工单/审批/复测/回执 -> 审计材料”的可复用链路，因此具备跨网络域复制潜力。

可推广方向：

- 运营商 NOC：支撑跨无线、承载、核心网、工单和客户影响的统一根因诊断，减少跨专业拉通时间。
- 园区专网：用于局部覆盖、切片体验、切换参数、专网 SLA 抖动等场景的只读诊断与专家复核。
- 政企专线：围绕丢包、时延、城域承载拥塞和客户投诉，生成可审计工单草稿与验证计划。
- 核心网：扩展到 UPF/N6/GTP-U 时延、PDU session 成功率下降等核心网用户面问题。
- 无线网与传输网：覆盖干扰、邻区漏配、移动性参数异常、告警抑制、汇聚链路拥塞和割接后路径劣化。

商业化落地建议采用分阶段路线：

| 阶段 | 目标 | 边界 |
| --- | --- | --- |
| 比赛 demo | 用 synthetic/replay 数据展示 Co-Sight DAG、MCP、T-CEGR、EIG、Decision Frontier 和 NOC 闭环 | `production_applicable=false` |
| 受控试点 | 运营商提供 profile、脱敏样例、字段映射、回执契约和专家复核 | 仍为受控验证 |
| 只读辅助 | 接入真实 OSS/NMS/PM/alarm/ticket 只读接口，验证 Top1/Top3 与专家一致性 | 不自动改网 |
| 人审半自动 | 生成工单草稿、审批请求和验证计划，高风险动作必须人工确认 | 受限执行 |
| 合规生产接入 | 完成安全评审、权限控制、审计、真实回执、专家验收和门禁复跑 | 重新评估生产适用性 |

从当前 benchmark 看，系统已能在 {metrics.scenario_count} 个 synthetic/replay 场景中形成完整证据链，并量化 {metrics.affected_users_total} 累计影响用户、{metrics.mttr_saved_minutes_total} 分钟预计 MTTR 节省、{metrics.p1_scenario_count} 个 P1 场景覆盖。这些数字适合支撑比赛与试点价值假设，后续真实商业价值仍需运营商试点前后对照数据验证。

## 4. 团队协作经验分享

本项目的协作经验可以概括为“证据优先、低侵入迭代、门禁先行、不过度承诺”。

- 算法与诊断协作：T-CEGR、Active Evidence Probe 和 Decision Frontier 均以可复跑 Python 模块落地，并通过 JSON/Markdown benchmark 暴露指标，避免只停留在提示词或演示话术。
- MCP 与适配器协作：工具层围绕 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略和因果推理拆分职责，便于后续接入真实 OSS/NMS/CMDB/工单系统。
- 前端与材料协作：competition cockpit、submission index、product manual、benchmark summary 和 readiness matrix 共享同一批 JSON 证据，使现场演示、评委自查和答辩口径一致。
- 测试与验收协作：以 `scorecard.json`、`tcegr_algorithm_benchmark.json`、`production_readiness_gate.json`、`final_award_check.json` 作为收口证据，把“能跑、能讲、能验收、能说明边界”放在同一链路里。
- 安全边界协作：团队没有把 synthetic/replay 回执包装成真实生产证据，而是把 blocker 直接写入 gate、文档和 cockpit，让评审看到工程诚实性和受控试点路线。

这种协作方式的好处是：每个角色都有独立产物，但最终都汇入同一条证据链。算法负责解释性和鲁棒性，工具负责可取证，前端负责可展示，评测负责可复跑，文档负责可交付，门禁负责不越界。

## 5. 证据边界与后续工作

当前最终口径必须保持：

- `competition_ready={fmt_bool(metrics.competition_ready)}`
- `controlled_pilot_ready={fmt_bool(metrics.controlled_pilot_ready)}`
- `production_applicable={fmt_bool(metrics.production_applicable)}`

仍未清零的生产 blocker：

{blockers}

因此，本项目可以表述为“比赛展示与受控试点准备完成”，不能表述为“已接入真实运营商生产系统”“已自动执行高风险改网动作”或“本地回执 replay 等同于外部 NOC 生产关单”。后续若要进入生产或准生产，应补齐真实 operator profile、脱敏样例映射、外部 NOC 回执契约和专家复核，然后重新运行 production readiness gate 与最终验收链路。
"""


def register_chinese_font() -> str:
    errors: list[str] = []
    for font_path in FONT_CANDIDATES:
        if font_path.exists():
            try:
                pdfmetrics.registerFont(TTFont(PDF_FONT_NAME, str(font_path)))
                return PDF_FONT_NAME
            except TTFError as exc:
                errors.append(f"{font_path}: {exc}")
    details = "\n".join(errors) if errors else "No candidate files existed."
    raise FileNotFoundError(f"No compatible Chinese TTF font found.\n{details}")


def make_styles(font_name: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Title"],
            fontName=font_name,
            fontSize=25,
            leading=34,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17324D"),
            wordWrap="CJK",
            spaceAfter=20,
        ),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle",
            parent=base["Normal"],
            fontName=font_name,
            fontSize=12,
            leading=18,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#536878"),
            wordWrap="CJK",
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName=font_name,
            fontSize=15,
            leading=22,
            textColor=colors.HexColor("#17324D"),
            spaceBefore=4,
            spaceAfter=9,
            wordWrap="CJK",
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName=font_name,
            fontSize=12,
            leading=18,
            textColor=colors.HexColor("#24577A"),
            spaceBefore=7,
            spaceAfter=5,
            wordWrap="CJK",
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=9.2,
            leading=14.2,
            alignment=TA_JUSTIFY,
            textColor=colors.HexColor("#1F2933"),
            wordWrap="CJK",
            spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#465A69"),
            wordWrap="CJK",
        ),
        "table": ParagraphStyle(
            "table",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=7.4,
            leading=10.5,
            textColor=colors.HexColor("#1F2933"),
            alignment=TA_LEFT,
            wordWrap="CJK",
        ),
        "table_header": ParagraphStyle(
            "table_header",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=7.6,
            leading=10.6,
            textColor=colors.white,
            alignment=TA_CENTER,
            wordWrap="CJK",
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), style)


def raw_p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def table_cell(text: Any, style: ParagraphStyle) -> Paragraph:
    return p(str(text), style)


def build_table(
    rows: list[list[Any]],
    col_widths: list[float],
    styles: dict[str, ParagraphStyle],
    header: bool = True,
) -> Table:
    table_rows: list[list[Paragraph]] = []
    for row_index, row in enumerate(rows):
        style_name = "table_header" if header and row_index == 0 else "table"
        table_rows.append([table_cell(cell, styles[style_name]) for cell in row])
    table = Table(table_rows, colWidths=col_widths, hAlign="LEFT", repeatRows=1 if header else 0)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24577A") if header else colors.white),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white if header else colors.HexColor("#1F2933")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5DD")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F9FB")]),
            ]
        )
    )
    return table


def draw_footer(canvas, doc) -> None:  # type: ignore[no-untyped-def]
    canvas.saveState()
    canvas.setFont(PDF_FONT_NAME, 7.5)
    canvas.setFillColor(colors.HexColor("#667785"))
    footer_text = "NetSight-CoPilot 创新总结报告 - synthetic/replay evidence, production_applicable=false"
    canvas.drawString(18 * mm, 11 * mm, footer_text)
    canvas.drawRightString(A4[0] - 18 * mm, 11 * mm, f"{doc.page}")
    canvas.restoreState()


def pdf_story(metrics: Metrics, styles: dict[str, ParagraphStyle]) -> list[Any]:
    body = styles["body"]
    h1 = styles["h1"]
    h2 = styles["h2"]
    small = styles["small"]

    flow: list[Any] = [
        Spacer(1, 52 * mm),
        p("NetSight-CoPilot 创新总结报告", styles["cover_title"]),
        p("评审提交版 - PDF 与 Markdown 源稿同步生成", styles["cover_subtitle"]),
        Spacer(1, 10 * mm),
        p(f"生成日期：{date.today().isoformat()}", styles["cover_subtitle"]),
        Spacer(1, 18 * mm),
        raw_p(
            f"<b>最终口径：</b>competition_ready={fmt_bool(metrics.competition_ready)}；"
            f"controlled_pilot_ready={fmt_bool(metrics.controlled_pilot_ready)}；"
            f"production_applicable={fmt_bool(metrics.production_applicable)}。",
            body,
        ),
        p(
            "本报告总结当前仓库可复跑证据下的方案创新、技术难点、推广前景与协作经验。"
            "所有生产相关表述均保留受控试点边界，不把 synthetic/replay 证据扩大为真实生产上线证明。",
            body,
        ),
        PageBreak(),
    ]

    metric_rows = [
        ["指标", "当前值", "证据来源"],
        ["覆盖场景", metrics.scenario_count, "scorecard.json"],
        ["MCP server / 工具", f"{metrics.mcp_servers} / {metrics.available_tool_count}", "scorecard.json"],
        ["Top1 / Top3", f"{fmt_rate(metrics.top1_accuracy)} / {fmt_rate(metrics.top3_accuracy)}", "scorecard.json"],
        ["Active Evidence Probe 就绪率", fmt_rate(metrics.active_probe_ready_rate), "tcegr_algorithm_benchmark.json"],
        ["baseline -> T-CEGR 误派风险", f"{fmt_rate(metrics.baseline_misdispatch_risk_avg)} -> {fmt_rate(metrics.tcegr_misdispatch_risk_avg)}", "tcegr_algorithm_benchmark.json"],
        ["影响用户 / MTTR 节省", f"{metrics.affected_users_total} / {metrics.mttr_saved_minutes_total} 分钟", "scorecard.json"],
        ["生产门禁", f"{metrics.gate_status}, {metrics.gate_passed}/{metrics.gate_total_checks} 通过", "production_readiness_gate.json"],
    ]
    flow += [
        p("摘要与核心证据", h1),
        p(
            "NetSight-CoPilot 是面向运营商 NOC 的通信网络故障根因诊断与受控闭环处置智能体。"
            "它以 Co-Sight 多智能体协同、DAG 编排、MCP 工具体系、T-CEGR 时序因果证据图、主动取证和 NOC 闭环为核心能力。",
            body,
        ),
        build_table(metric_rows, [38 * mm, 48 * mm, 72 * mm], styles),
        Spacer(1, 5 * mm),
        p("1. 方案创新点提炼", h1),
    ]

    innovation_items = [
        "Co-Sight Actor + DAG + MCP 协同：把多域取证和角色协作组织为可复跑链路。",
        "T-CEGR 时序因果证据图：让根因、证据、反证、缺口和时间对齐可审计。",
        "Active Evidence Probe / EIG 主动取证：用信息增益推荐下一步 MCP 取证。",
        "Decision Frontier 动作治理与 NOC 闭环：把风险、审批、MTTR 收益和回执复测并列决策。",
        "显式生产边界：保留 production_applicable=false 和四项 blocker，避免过度承诺。",
    ]
    for index, item in enumerate(innovation_items, start=1):
        flow.append(raw_p(f"<b>{index}. </b>{item}", body))
    flow.append(PageBreak())

    tech_rows = [
        ["技术难点", "解决方案", "证据"],
        ["多源证据分散", "Co-Sight DAG 并发编排 KPI、告警、拓扑、配置、工单、知识库、业务影响和策略 MCP。", f"{metrics.mcp_servers} 个 server / {metrics.available_tool_count} 个工具"],
        ["根因排序不可审计", "T-CEGR 构建 Incident Evidence Graph，保留支持证据、反证、缺口、时间对齐和拓扑路径。", f"Top1={fmt_rate(metrics.top1_accuracy)}, Top3={fmt_rate(metrics.top3_accuracy)}"],
        ["过度依赖单一证据", "用 counterfactual ablation 和缺失/噪声证据测试检查鲁棒性。", f"消融稳定率={fmt_rate(metrics.ablation_top1_stability_rate)}"],
        ["下一步排查不确定", "Active Evidence Probe / EIG 按信息增益、业务风险和 MCP 成本推荐补证。", f"EIG={fmt_rate(metrics.mean_eig_information_gain)}"],
        ["高风险动作治理", "Decision Frontier 做多目标排序，保留审批、回退、hard stop 和人工接管。", f"审批命中率={fmt_rate(metrics.frontier_approval_hit_rate)}"],
        ["演示闭环与生产边界混淆", "NOC 回执 replay 证明流程可复跑，production gate 固化生产 blocker。", f"{metrics.gate_failed_warnings} 项 warning 未清零"],
    ]
    flow += [
        p("2. 技术难点与解决方案", h1),
        p(
            "技术深度集中在可复跑工程链路，而不是单次问答文本。系统将取证、推理、补证、动作治理和验收材料串成同一证据链。",
            body,
        ),
        build_table(tech_rows, [38 * mm, 75 * mm, 45 * mm], styles),
        PageBreak(),
    ]

    application_rows = [
        ["推广方向", "典型价值"],
        ["运营商 NOC", "跨无线、承载、核心网、工单和客户影响的统一根因诊断。"],
        ["园区专网", "局部覆盖、切片体验、切换参数和专网 SLA 抖动的只读诊断。"],
        ["政企专线", "丢包、时延、城域承载拥塞和客户投诉的审计化工单草稿。"],
        ["核心网", "UPF/N6/GTP-U 时延和 PDU session 成功率下降的用户面分析。"],
        ["无线网与传输网", "干扰、邻区漏配、告警抑制、汇聚链路拥塞和割接后路径劣化。"],
    ]
    roadmap_rows = [
        ["阶段", "目标", "边界"],
        ["比赛 demo", "展示 DAG、MCP、T-CEGR、EIG、Decision Frontier 和 NOC 闭环", "production_applicable=false"],
        ["受控试点", "补齐 profile、脱敏样例、字段映射、回执契约和专家复核", "受控验证"],
        ["只读辅助", "接入真实只读接口并验证专家一致性", "不自动改网"],
        ["人审半自动", "生成工单草稿、审批请求和验证计划", "高风险动作人审"],
        ["合规生产接入", "完成安全评审、权限、审计、真实回执、专家验收和门禁复跑", "重新评估"],
    ]
    flow += [
        p("3. 推广应用前景分析", h1),
        p(
            f"当前系统已在 {metrics.scenario_count} 个 synthetic/replay 场景形成完整证据链，并量化 "
            f"{metrics.affected_users_total} 累计影响用户、{metrics.mttr_saved_minutes_total} 分钟预计 MTTR 节省。"
            "这些数字适合支撑比赛与试点价值假设，真实商业价值仍需运营商试点前后对照验证。",
            body,
        ),
        build_table(application_rows, [42 * mm, 116 * mm], styles),
        Spacer(1, 5 * mm),
        build_table(roadmap_rows, [30 * mm, 84 * mm, 44 * mm], styles),
        PageBreak(),
    ]

    flow += [
        p("4. 团队协作经验分享", h1),
        p("本项目的协作经验可以概括为：证据优先、低侵入迭代、门禁先行、不过度承诺。", body),
        raw_p("<b>算法与诊断协作：</b>T-CEGR、Active Evidence Probe 和 Decision Frontier 均以可复跑 Python 模块落地，并用 benchmark 暴露指标。", body),
        raw_p("<b>MCP 与适配器协作：</b>工具层围绕 KPI、告警、拓扑、配置、工单、知识库、业务影响、策略和因果推理拆分职责。", body),
        raw_p("<b>前端与材料协作：</b>competition cockpit、submission index、product manual、benchmark summary 和 readiness matrix 共享同一批 JSON 证据。", body),
        raw_p("<b>测试与验收协作：</b>以 scorecard、T-CEGR benchmark、production gate 和 final award check 作为收口证据。", body),
        raw_p("<b>安全边界协作：</b>团队没有把 synthetic/replay 回执包装成真实生产证据，而是把 blocker 写入 gate、文档和 cockpit。", body),
        Spacer(1, 4 * mm),
        p("5. 证据边界与后续工作", h1),
        p(
            f"当前最终口径必须保持：competition_ready={fmt_bool(metrics.competition_ready)}；"
            f"controlled_pilot_ready={fmt_bool(metrics.controlled_pilot_ready)}；"
            f"production_applicable={fmt_bool(metrics.production_applicable)}。",
            body,
        ),
        p("仍未清零的生产 blocker：", h2),
    ]
    for blocker in metrics.blockers:
        flow.append(p(f"- {blocker}", body))
    flow += [
        p(
            "因此，本项目可以表述为比赛展示与受控试点准备完成，不能表述为已接入真实运营商生产系统、"
            "已自动执行高风险改网动作，或本地回执 replay 等同于外部 NOC 生产关单。",
            body,
        ),
        p(
            "后续若要进入生产或准生产，应补齐真实 operator profile、脱敏样例映射、外部 NOC 回执契约和专家复核，"
            "然后重新运行 production readiness gate 与最终验收链路。",
            small,
        ),
    ]
    return flow


def build_pdf(metrics: Metrics) -> None:
    OUTPUT_PDF_DIR.mkdir(parents=True, exist_ok=True)
    TMP_PDF_DIR.mkdir(parents=True, exist_ok=True)
    font_name = register_chinese_font()
    styles = make_styles(font_name)

    margin_x = 18 * mm
    margin_top = 17 * mm
    margin_bottom = 18 * mm
    doc = BaseDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=margin_x,
        rightMargin=margin_x,
        topMargin=margin_top,
        bottomMargin=margin_bottom,
        title="NetSight-CoPilot 创新总结报告",
        author="NetSight-CoPilot",
    )
    frame = Frame(
        doc.leftMargin,
        doc.bottomMargin + 5 * mm,
        doc.width,
        doc.height - 5 * mm,
        id="normal",
    )
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=draw_footer)])
    doc.build(pdf_story(metrics, styles))


def main() -> int:
    metrics = collect_metrics()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_PDF_DIR.mkdir(parents=True, exist_ok=True)
    TMP_PDF_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_MD.write_text(markdown_report(metrics), encoding="utf-8", newline="\n")
    build_pdf(metrics)
    print(f"Markdown: {REPORT_MD}")
    print(f"PDF: {OUTPUT_PDF}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
