"""Statistical pattern extraction, chart-series formatting, and downloadable summaries."""

from __future__ import annotations

from collections import Counter
from typing import Any

from myapp.services.atlas_import import (
    verified_campaigns_qs,
    verified_excluded_qs,
    verified_reports_qs,
)


def _counter_to_chart_series(counter: Counter, total: int, limit: int = 10) -> list[dict[str, Any]]:
    if not counter:
        return []
    items = counter.most_common(limit)
    max_count = max(count for _, count in items) or 1
    denom = total if total > 0 else 1
    series = []
    for label, count in items:
        series.append(
            {
                "label": str(label) if str(label).strip() else "Not specified",
                "count": count,
                "percentage": round((count / denom) * 100, 1),
                "bar_width": round((count / max_count) * 100, 1),
            }
        )
    return series


def _shorten_classification(value: str) -> str:
    text = (value or "").strip()
    if text.startswith("Hybrid Campaign"):
        return "Hybrid Campaign"
    if text.startswith("Pure BEC"):
        return "Pure BEC"
    if text.startswith("Pure Spear Phishing"):
        return "Pure Spear Phishing"
    return text or "Not specified"


def get_campaign_patterns(queryset=None) -> dict[str, Any]:
    qs = queryset if queryset is not None else verified_campaigns_qs()
    rows = list(qs)
    total = len(rows)

    classifications = Counter(_shorten_classification(r.attack_classification) for r in rows)
    transitions = Counter(r.channel_transition for r in rows)
    outcomes = Counter(r.outcome for r in rows)
    timings = Counter(r.timing for r in rows)
    publishers = Counter(r.publisher for r in rows)
    coders = Counter(r.coder for r in rows)
    years = Counter(str(r.publication_date.year) for r in rows if r.publication_date)

    tactics = Counter()
    persuasion = Counter()
    for row in rows:
        for t in row.tactics or []:
            if str(t).strip():
                tactics[str(t).strip()] += 1
        for p in row.persuasion_principles or []:
            if str(p).strip():
                persuasion[str(p).strip()] += 1

    return {
        "total": total,
        "attack_classification_chart": _counter_to_chart_series(classifications, total),
        "channel_transition_chart": _counter_to_chart_series(transitions, total),
        "outcome_chart": _counter_to_chart_series(outcomes, total),
        "timing_chart": _counter_to_chart_series(timings, total),
        "top_tactics_chart": _counter_to_chart_series(tactics, total, limit=8),
        "top_persuasion_chart": _counter_to_chart_series(persuasion, total, limit=8),
        "top_publishers_chart": _counter_to_chart_series(publishers, total, limit=8),
        "coder_provenance_chart": _counter_to_chart_series(coders, total),
        "publication_year_chart": _counter_to_chart_series(
            Counter(dict(sorted(years.items()))),
            total,
            limit=12,
        ),
    }


def get_report_patterns(queryset=None) -> dict[str, Any]:
    qs = queryset if queryset is not None else verified_reports_qs()
    rows = list(qs)
    total = len(rows)

    years = Counter(str(r.report_year) for r in rows)
    scopes = Counter(r.geographic_scope for r in rows)
    types = Counter(r.report_type for r in rows)
    sources = Counter(r.data_source for r in rows)
    publishers = Counter(r.publisher for r in rows)
    coders = Counter(r.coder for r in rows)

    return {
        "total": total,
        "report_year_chart": _counter_to_chart_series(years, total, limit=12),
        "geographic_scope_chart": _counter_to_chart_series(scopes, total),
        "report_type_chart": _counter_to_chart_series(types, total),
        "data_source_chart": _counter_to_chart_series(sources, total),
        "top_publishers_chart": _counter_to_chart_series(publishers, total, limit=8),
        "coder_provenance_chart": _counter_to_chart_series(coders, total),
    }


def get_excluded_patterns(queryset=None) -> dict[str, Any]:
    qs = queryset if queryset is not None else verified_excluded_qs()
    rows = list(qs)
    total = len(rows)

    rules = Counter(r.rule_triggered for r in rows)
    publishers = Counter(r.publisher for r in rows)
    evaluators = Counter(r.evaluator for r in rows)
    eval_series = _counter_to_chart_series(evaluators, total, limit=8)

    return {
        "total": total,
        "rule_triggered_chart": _counter_to_chart_series(rules, total),
        "top_publishers_chart": _counter_to_chart_series(publishers, total, limit=8),
        "evaluator_chart": eval_series,
        "coder_provenance_chart": _counter_to_chart_series(evaluators, total),
    }


def get_all_patterns_summary() -> dict[str, Any]:
    campaigns = get_campaign_patterns()
    reports = get_report_patterns()
    excluded = get_excluded_patterns()

    total_records = campaigns["total"] + reports["total"] + excluded["total"]
    all_coders = Counter()
    for section in (campaigns, reports, excluded):
        for item in section["coder_provenance_chart"]:
            all_coders[item["label"]] += item["count"]

    return {
        "total_records": total_records,
        "global_coder_provenance_chart": _counter_to_chart_series(all_coders, total_records),
        "campaigns": campaigns,
        "reports": reports,
        "excluded_campaigns": excluded,
    }


def _append_chart_markdown(lines: list[str], heading: str, series: list[dict[str, Any]]) -> None:
    lines.append(f"### {heading}")
    if not series:
        lines.append("- No data available.\n")
        return
    lines.append("| Category | Count | Share |")
    lines.append("| --- | ---: | ---: |")
    for item in series:
        lines.append(f"| {item['label']} | {item['count']} | {item['percentage']}% |")
    lines.append("")


def render_patterns_markdown(summary: dict[str, Any], scope: str = "all") -> str:
    lines: list[str] = [
        "# OSP Campaign Atlas — Patterns Summary",
        "",
    ]
    if scope == "all":
        lines.append(f"- **Total Verified Atlas Records:** {summary['total_records']}")
        lines.append(f"- **Campaigns:** {summary['campaigns']['total']}")
        lines.append(f"- **Aggregate Reports:** {summary['reports']['total']}")
        lines.append(f"- **Excluded Campaigns:** {summary['excluded_campaigns']['total']}")
        lines.append("")
        _append_chart_markdown(
            lines,
            "Global Provenance Distribution",
            summary["global_coder_provenance_chart"],
        )

    if scope in ("all", "campaigns"):
        c = summary["campaigns"]
        lines.append(f"## Campaigns Patterns (Total: {c['total']})")
        lines.append("")
        _append_chart_markdown(lines, "Attack Classification", c["attack_classification_chart"])
        _append_chart_markdown(lines, "Channel Transition", c["channel_transition_chart"])
        _append_chart_markdown(lines, "Outcome", c["outcome_chart"])
        _append_chart_markdown(lines, "Top Tactics", c["top_tactics_chart"])
        _append_chart_markdown(lines, "Top Persuasion Principles", c["top_persuasion_chart"])
        _append_chart_markdown(lines, "Top Publishers", c["top_publishers_chart"])
        _append_chart_markdown(lines, "Timing", c["timing_chart"])

    if scope in ("all", "reports"):
        r = summary["reports"]
        lines.append(f"## Reports Patterns (Total: {r['total']})")
        lines.append("")
        _append_chart_markdown(lines, "Report Years", r["report_year_chart"])
        _append_chart_markdown(lines, "Geographic Scope", r["geographic_scope_chart"])
        _append_chart_markdown(lines, "Report Types", r["report_type_chart"])
        _append_chart_markdown(lines, "Data Sources", r["data_source_chart"])
        _append_chart_markdown(lines, "Top Publishers", r["top_publishers_chart"])

    if scope in ("all", "excluded"):
        e = summary["excluded_campaigns"]
        lines.append(f"## Excluded Campaigns Patterns (Total: {e['total']})")
        lines.append("")
        _append_chart_markdown(lines, "Rules Triggered", e["rule_triggered_chart"])
        _append_chart_markdown(lines, "Top Publishers", e["top_publishers_chart"])
        _append_chart_markdown(lines, "Evaluators", e["evaluator_chart"])

    return "\n".join(lines)
