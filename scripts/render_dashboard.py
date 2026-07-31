#!/usr/bin/env python3
"""Render two lightweight SVG boards and a filled Lark Doc XML report."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


COLORS = ["#2563EB", "#4F46E5", "#7C3AED", "#A855F7", "#C026D3"]
STATUS_COLORS = {
    "passed": "#16A34A",
    "failed": "#DC2626",
    "awaiting_feedback": "#F59E0B",
    "partial_feedback": "#FB923C",
    "conflict": "#BE123C",
    "future": "#0EA5E9",
    "in_progress": "#6366F1",
    "no_show": "#64748B",
    "cancelled": "#94A3B8",
}


def _escape(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _percent(value: Any) -> str:
    return "—" if value is None else f"{float(value):.1%}"


def _number(value: Any) -> str:
    return "—" if value is None else str(value)


def render_funnel_svg(analysis: dict[str, Any]) -> str:
    activity = analysis["activity"]
    stages = [
        ("新增投递", int(activity.get("applications_created") or 0)),
        ("简历评估动作", int(activity.get("resume_evaluations") or 0)),
        ("一面完成", int(activity.get("first_interviews_completed") or 0)),
        ("二面完成", int(activity.get("second_interviews_completed") or 0)),
        ("Offer 动作", int(activity.get("offers_created") or 0)),
    ]
    max_value = max([value for _, value in stages] + [1])
    width = 1080
    height = 620
    center = 510
    top = 120
    row_height = 78
    polygons = []
    for index, (label, value) in enumerate(stages):
        ratio = max(0.24, value / max_value)
        current_width = 210 + 570 * ratio
        next_value = stages[index + 1][1] if index + 1 < len(stages) else value
        next_ratio = max(0.20, next_value / max_value)
        next_width = 190 + 530 * next_ratio
        y = top + index * row_height
        points = (
            f"{center-current_width/2:.1f},{y} "
            f"{center+current_width/2:.1f},{y} "
            f"{center+next_width/2:.1f},{y+62} "
            f"{center-next_width/2:.1f},{y+62}"
        )
        polygons.append(
            f'<polygon points="{points}" fill="{COLORS[index]}" opacity="0.94"/>'
            f'<text x="{center}" y="{y+38}" text-anchor="middle" '
            f'font-size="21" font-weight="700" fill="#FFFFFF">'
            f'{_escape(label)} · {value}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="{width}" height="{height}" rx="28" fill="#0F172A"/>
<text x="54" y="55" font-size="28" font-weight="700" fill="#F8FAFC">{_escape(analysis["meta"]["job_name"])}｜周期动作量</text>
<text x="54" y="87" font-size="15" fill="#94A3B8">各节点可能不是同一批候选人，不作为严格转化率。</text>
{''.join(polygons)}
<rect x="820" y="126" width="220" height="246" rx="18" fill="#111C33" stroke="#334155"/>
<text x="846" y="165" font-size="18" font-weight="700" fill="#F8FAFC">覆盖口径</text>
<text x="846" y="210" font-size="14" fill="#94A3B8">面试阶段库存</text>
<text x="846" y="242" font-size="30" font-weight="700" fill="#60A5FA">{_escape(analysis["coverage"]["raw_interview_stage_candidates"])}</text>
<text x="846" y="287" font-size="14" fill="#94A3B8">明确通过证据</text>
<text x="846" y="319" font-size="30" font-weight="700" fill="#4ADE80">{_escape(_number(analysis["coverage"]["validated_candidates"]))}</text>
<text x="846" y="352" font-size="12" fill="#FCA5A5">两者不得互相替代</text>
<text x="54" y="585" font-size="13" fill="#64748B">周期：{_escape(analysis["meta"]["period_start"])} 至 {_escape(analysis["meta"]["period_end"])} · 快照：{_escape(analysis["meta"]["snapshot_at"])}</text>
</svg>"""


def _weekly_secondary(analysis: dict[str, Any]) -> str:
    first = analysis.get("rounds", {}).get("1", {})
    statuses = [
        ("明确通过", int(first.get("passed") or 0), "passed"),
        ("明确不通过", int(first.get("failed") or 0), "failed"),
        ("待评价", int(first.get("awaiting_feedback") or 0), "awaiting_feedback"),
        ("部分评价", int(first.get("partial_feedback") or 0), "partial_feedback"),
        ("冲突", int(first.get("conflict") or 0), "conflict"),
        ("未来安排", int(first.get("future") or 0), "future"),
        ("进行中", int(first.get("in_progress") or 0), "in_progress"),
        ("爽约", int(first.get("no_show") or 0), "no_show"),
        ("取消", int(first.get("cancelled") or 0), "cancelled"),
    ]
    total = max(1, int(first.get("arranged") or 0))
    y = 132
    bars = []
    for label, value, color_key in statuses:
        bar_width = 650 * value / total
        bars.append(
            f'<text x="64" y="{y+19}" font-size="16" fill="#334155">{_escape(label)}</text>'
            f'<rect x="210" y="{y}" width="650" height="28" rx="8" fill="#E2E8F0"/>'
            f'<rect x="210" y="{y}" width="{bar_width:.1f}" height="28" rx="8" fill="{STATUS_COLORS[color_key]}"/>'
            f'<text x="884" y="{y+20}" font-size="15" font-weight="700" fill="#0F172A">{value} · {value/total:.1%}</text>'
        )
        y += 57
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="760" viewBox="0 0 1080 760">
<rect width="1080" height="760" rx="28" fill="#F8FAFC"/>
<text x="54" y="58" font-size="28" font-weight="700" fill="#0F172A">一面状态拆分</text>
<text x="54" y="92" font-size="15" fill="#64748B">按候选人去重；通过率分母仅含明确通过与明确不通过。</text>
{''.join(bars)}
<text x="54" y="704" font-size="14" fill="#475569">结果闭环率：{_percent(first.get("closure_rate"))} · 明确结果通过率：{_percent(first.get("pass_rate"))}</text>
<text x="54" y="730" font-size="14" fill="#475569">出席率：{_percent(first.get("attendance_rate"))} · 下一轮安排率：{_percent(first.get("next_round_arrangement_rate"))}</text>
</svg>"""


def _trend_secondary(analysis: dict[str, Any]) -> str:
    buckets = analysis.get("activity", {}).get("buckets", [])
    if not buckets:
        buckets = [{"label": "无数据", "applications": 0, "interviews": 0, "offers": 0, "days": 1}]
    series = [
        ("新增投递", "applications", "#2563EB"),
        ("完成面试", "interviews", "#7C3AED"),
        ("Offer", "offers", "#16A34A"),
    ]
    biweekly = analysis["meta"].get("period_mode") == "biweekly"

    def value_for(bucket: dict[str, Any], field: str) -> float:
        if biweekly:
            return float(
                bucket.get("per_7_days", {}).get(field) or 0
            )
        return float(bucket.get(field) or 0)

    max_value = max(
        [value_for(bucket, field) for bucket in buckets for _, field, _ in series]
        + [1]
    )
    chart_left, chart_top, chart_width, chart_height = 110, 135, 850, 320
    x_step = chart_width / max(1, len(buckets) - 1)
    grid = []
    for tick in range(5):
        value = max_value * tick / 4
        y = chart_top + chart_height - chart_height * tick / 4
        grid.append(
            f'<line x1="{chart_left}" y1="{y:.1f}" x2="{chart_left+chart_width}" y2="{y:.1f}" stroke="#E2E8F0"/>'
            f'<text x="{chart_left-18}" y="{y+5:.1f}" text-anchor="end" font-size="12" fill="#64748B">{value:.1f}</text>'
        )
    paths = []
    for label, field, color in series:
        points = []
        dots = []
        for index, bucket in enumerate(buckets):
            value = value_for(bucket, field)
            x = chart_left + index * x_step
            y = chart_top + chart_height - chart_height * value / max_value
            points.append(f"{x:.1f},{y:.1f}")
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}"/>')
        paths.append(
            f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round"/>'
            + "".join(dots)
        )
    labels = []
    for index, bucket in enumerate(buckets):
        x = chart_left + index * x_step
        labels.append(
            f'<text x="{x:.1f}" y="{chart_top+chart_height+30}" text-anchor="middle" font-size="12" fill="#475569">{_escape(bucket["label"])}</text>'
        )
    legend = []
    for index, (label, _, color) in enumerate(series):
        x = 600 + index * 145
        legend.append(
            f'<circle cx="{x}" cy="76" r="6" fill="{color}"/>'
            f'<text x="{x+12}" y="81" font-size="13" fill="#475569">{_escape(label)}</text>'
        )
    health_summary = "｜".join(
        (
            f"{bucket.get('label')} {bucket.get('days')}天："
            f"闭环{_percent(bucket.get('interview_closure_rate'))}，"
            f"评价超期{bucket.get('feedback_overdue', 0)}"
        )
        for bucket in buckets
    )
    subtitle = (
        "前后区间按每7天标准化；闭环率仍使用真实分子与分母。"
        if biweekly
        else "末尾不足完整周期的分桶只作提示，不与完整周期直接比较。"
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="590" viewBox="0 0 1080 590">
<rect width="1080" height="590" rx="28" fill="#F8FAFC"/>
<text x="54" y="58" font-size="28" font-weight="700" fill="#0F172A">{'双周每7天标准化对比' if biweekly else '周期动作趋势'}</text>
<text x="54" y="92" font-size="15" fill="#64748B">{_escape(subtitle)}</text>
{''.join(legend)}
{''.join(grid)}
{''.join(paths)}
{''.join(labels)}
<text x="54" y="526" font-size="13" fill="#475569">{_escape(health_summary)}</text>
<text x="54" y="552" font-size="14" fill="#64748B">分析模式：{_escape(analysis["meta"]["period_mode"])}</text>
</svg>"""


def render_period_svg(analysis: dict[str, Any]) -> str:
    if analysis["meta"].get("period_mode") == "weekly":
        return _weekly_secondary(analysis)
    return _trend_secondary(analysis)


def _table_rows(rows: list[list[Any]]) -> str:
    return "".join(
        "<tr>" + "".join(f"<td>{_escape(cell)}</td>" for cell in row) + "</tr>"
        for row in rows
    )


def _round_rows(analysis: dict[str, Any]) -> str:
    def fraction(
        numerator: int,
        denominator: int,
        rate: Any,
    ) -> str:
        if not denominator or rate is None:
            return "—"
        return f"{numerator}/{denominator} ({_percent(rate)})"

    rows = []
    for round_number, values in analysis.get("rounds", {}).items():
        rows.append(
            [
                f"{round_number}面",
                values.get("arranged", 0),
                values.get("elapsed", 0),
                values.get("explicit_results", 0),
                values.get("passed", 0),
                fraction(
                    int(values.get("explicit_results") or 0),
                    int(values.get("elapsed") or 0),
                    values.get("closure_rate"),
                ),
                fraction(
                    int(values.get("passed") or 0),
                    int(values.get("explicit_results") or 0),
                    values.get("pass_rate"),
                ),
                fraction(
                    int(values.get("elapsed") or 0)
                    - int(values.get("no_show") or 0),
                    int(values.get("elapsed") or 0),
                    values.get("attendance_rate"),
                ),
                fraction(
                    int(values.get("next_round_arranged") or 0),
                    max(
                        0,
                        int(values.get("passed") or 0)
                        - int(
                            values.get(
                                "next_round_visibility_unknown"
                            )
                            or 0
                        ),
                    ),
                    values.get("next_round_arrangement_rate"),
                ),
            ]
        )
    return _table_rows(
        rows
        or [["暂无面试数据", "—", "—", "—", "—", "—", "—", "—", "—"]]
    )


def _exception_rows(analysis: dict[str, Any]) -> str:
    rows = [
        [
            item.get("severity"),
            item.get("candidate_name"),
            item.get("type"),
            item.get("creator_name"),
            item.get("age_hours"),
            item.get("action"),
        ]
        for item in analysis.get("exceptions", [])
    ]
    return _table_rows(rows or [["—", "无", "当前无异常", "—", "—", "无需动作"]])


def _attribution_rows(analysis: dict[str, Any]) -> str:
    rows = [
        [
            item.get("creator_name"),
            item.get("candidate_count"),
            item.get("overdue_count"),
            _percent(item.get("overdue_rate")),
            item.get("median_stage_age_hours"),
            item.get("sample_note"),
        ]
        for item in analysis.get("attribution", {}).get("creators", [])
    ]
    return _table_rows(rows or [["未知", 0, 0, "—", "—", "无可归因数据"]])


def _interviewer_rows(analysis: dict[str, Any]) -> str:
    rows = [
        [
            item.get("interviewer_name"),
            item.get("assigned_count"),
            item.get("submitted_count"),
            item.get("overdue_feedback_count"),
            item.get("conflict_count"),
        ]
        for item in analysis.get("attribution", {}).get("interviewers", [])
    ]
    return _table_rows(rows or [["未知", 0, 0, 0, 0]])


def _responsibility_rows(analysis: dict[str, Any]) -> str:
    rows = [
        [
            item.get("role"),
            item.get("exception_count"),
            item.get("primary_action"),
        ]
        for item in analysis.get("attribution", {}).get(
            "responsible_parties",
            [],
        )
    ]
    return _table_rows(rows or [["待确认", 0, "当前无异常待办"]])


def _period_rows(analysis: dict[str, Any]) -> str:
    activity = analysis.get("activity", {})
    buckets = activity.get("detail_buckets") or activity.get("buckets") or []
    rows = []
    for bucket in buckets:
        per_7 = bucket.get("per_7_days", {})
        normalized = (
            f"投递{per_7.get('applications')} / 面试{per_7.get('interviews')} / Offer{per_7.get('offers')}"
            if per_7
            else "—"
        )
        elapsed = int(bucket.get("interview_elapsed") or 0)
        explicit = int(bucket.get("interview_explicit_results") or 0)
        closure = (
            f"{explicit}/{elapsed} ({_percent(bucket.get('interview_closure_rate'))})"
            if elapsed
            else "—"
        )
        rows.append(
            [
                bucket.get("label"),
                bucket.get("days"),
                "是" if bucket.get("partial") else "否",
                bucket.get("applications", 0),
                bucket.get("interviews", 0),
                bucket.get("offers", 0),
                normalized,
                closure,
                bucket.get("feedback_overdue", 0),
            ]
        )
    return _table_rows(
        rows
        or [["无周期数据", "—", "—", 0, 0, 0, "—", "—", 0]]
    )


def _insight_blocks(analysis: dict[str, Any]) -> str:
    blocks = []
    for index, insight in enumerate(analysis.get("insights", []), start=1):
        blocks.append(
            f"<h3>洞见 {index}｜{_escape(insight.get('phenomenon'))}</h3>"
            f"<p><b>数据与分母：</b>{_escape(insight.get('evidence'))}</p>"
            f"<p><b>假设：</b>{_escape(insight.get('hypothesis'))}</p>"
            f"<p><b>验证：</b>{_escape(insight.get('verification'))}</p>"
            f"<p><b>行动：</b>{_escape(insight.get('action'))}</p>"
            f"<p><b>样本量与置信度：</b>n={_escape(insight.get('sample_size', '未提供'))}；{_escape(insight.get('confidence'))}</p>"
        )
    return "".join(blocks) or "<p>当前样本不足，暂不形成方向性洞见。</p>"


def fill_report_template(template: str, analysis: dict[str, Any]) -> str:
    first = analysis.get("rounds", {}).get("1", {})
    quality = analysis.get("quality", {})
    replacements = {
        "TITLE": f"{analysis['meta']['job_name']}招聘漏斗与流程健康看板",
        "PERIOD": (
            f"{analysis['meta']['period_start']} 至 {analysis['meta']['period_end']}"
            f"（{analysis['meta']['period_days']}天，{analysis['meta']['period_mode']}）"
        ),
        "SCOPE": analysis["meta"].get("scope_label", "岗位整体"),
        "SNAPSHOT": analysis["meta"].get("snapshot_at", ""),
        "KPI_RAW_COVERAGE": analysis["coverage"].get("raw_interview_stage_candidates", 0),
        "KPI_VALIDATED": _number(
            analysis["coverage"].get("validated_candidates")
        ),
        "KPI_HC": _number(analysis["coverage"].get("hc")),
        "KPI_RAW_RATIO": (
            "—"
            if analysis["coverage"].get("raw_coverage_per_hc") is None
            else f"{analysis['coverage']['raw_coverage_per_hc']}:1"
        ),
        "KPI_VALIDATED_RATIO": (
            "—"
            if analysis["coverage"].get("validated_coverage_per_hc") is None
            else f"{analysis['coverage']['validated_coverage_per_hc']}:1"
        ),
        "KPI_CLOSURE": (
            "—"
            if not first.get("elapsed")
            else (
                f"{first.get('explicit_results', 0)}/{first.get('elapsed', 0)} "
                f"({_percent(first.get('closure_rate'))})"
            )
        ),
        "KPI_EXCEPTIONS": len(analysis.get("exceptions", [])),
        "FUNNEL_ROWS": _table_rows(
            [
                ["新增投递", analysis["activity"].get("applications_created", 0), "周期动作"],
                ["简历评估", analysis["activity"].get("resume_evaluations", 0), "周期动作"],
                ["一面完成", analysis["activity"].get("first_interviews_completed", 0), "周期动作"],
                ["二面完成", analysis["activity"].get("second_interviews_completed", 0), "周期动作"],
                ["Offer", analysis["activity"].get("offers_created", 0), "周期动作"],
            ]
        ),
        "ROUND_ROWS": _round_rows(analysis),
        "INVENTORY_ROWS": _table_rows(
            [[name, count] for name, count in analysis.get("inventory", {}).items()]
        ),
        "EXCEPTION_ROWS": _exception_rows(analysis),
        "ATTRIBUTION_ROWS": _attribution_rows(analysis),
        "INTERVIEWER_ROWS": _interviewer_rows(analysis),
        "RESPONSIBILITY_ROWS": _responsibility_rows(analysis),
        "PERIOD_ROWS": _period_rows(analysis),
        "INSIGHT_BLOCKS": _insight_blocks(analysis),
        "DATA_QUALITY": (
            f"缺失字段：{', '.join(quality.get('missing_fields', [])) or '无'}；"
            f"警告：{'；'.join(quality.get('warnings', [])) or '无'}。"
        ),
    }
    report = template
    for key, value in replacements.items():
        report = report.replace(f"{{{{{key}}}}}", str(value))
    return report


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Render Lark Hire dashboard assets.")
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    analysis = json.loads(args.analysis.read_text(encoding="utf-8"))
    template = args.template.read_text(encoding="utf-8")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "funnel.svg").write_text(
        render_funnel_svg(analysis),
        encoding="utf-8",
    )
    (args.output_dir / "period.svg").write_text(
        render_period_svg(analysis),
        encoding="utf-8",
    )
    (args.output_dir / "report.xml").write_text(
        fill_report_template(template, analysis),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "ok": True,
                "files": ["funnel.svg", "period.svg", "report.xml"],
                "output_dir": str(args.output_dir),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
