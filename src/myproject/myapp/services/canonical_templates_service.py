"""Bridge service integrating the frozen V2.1 canonical template analysis into Django.

Loads analysis/canonical_analysis.py and analysis/freeze_dataset.py dynamically so
counting rules, signature homologation, and read-only frozen CSV checks remain in one
single source of truth at the repository root.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import os
import re
from pathlib import Path
from typing import Any

from django.conf import settings as django_settings
from django.utils.html import escape
from django.utils.safestring import mark_safe

REPO_ROOT = Path(django_settings.REPO_ROOT)
ANALYSIS_SCRIPT_PATH = Path(django_settings.ATLAS_ANALYSIS_DIR) / "canonical_analysis.py"
FREEZE_SCRIPT_PATH = Path(django_settings.ATLAS_ANALYSIS_DIR) / "freeze_dataset.py"
FROZEN_CSV_PATH = Path(django_settings.ATLAS_FROZEN_CSV_PATH)
OUTPUTS_DIR = Path(django_settings.ATLAS_ANALYSIS_OUTPUTS_DIR)
SUMMARY_JSON_PATH = OUTPUTS_DIR / "week11_summary.json"
OUTLIERS_CSV_PATH = OUTPUTS_DIR / "outliers_non_template_campaigns.csv"
FIGURES_DIR = Path(django_settings.ATLAS_FIGURES_DIR)
TEMPLATES_DOC_DIR = Path(django_settings.ATLAS_TEMPLATES_DOC_DIR)
WRITING_DRAFT_PATH = Path(django_settings.ATLAS_WRITING_DIR) / "week11_canonical_patterns_draft.md"
DECISION_LOG_PATH = Path(django_settings.ATLAS_DECISION_LOG_PATH)

_DASHBOARD_CACHE: dict[str, Any] = {"key": None, "payload": None}


def invalidate_canonical_cache() -> None:
    _DASHBOARD_CACHE["key"] = None
    _DASHBOARD_CACHE["payload"] = None


def _file_mtime_ns(path: Path) -> int | None:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None

ALLOWED_FIGURES: dict[str, tuple[str, str]] = {
    "fig1_attack_classifications.svg": (
        "Figure 1 — Attack Classification Distribution (N=69)",
        "fig1_attack_classifications.svg",
    ),
    "fig2_tactics_persuasion_exploded.svg": (
        "Figure 2 — Exploded Tactics & Persuasion Principles (>100%)",
        "fig2_tactics_persuasion_exploded.svg",
    ),
    "fig3_canonical_templates_coverage.svg": (
        "Figure 3 — Canonical Templates (n >= 3) vs. Non-Template Campaigns",
        "fig3_canonical_templates_coverage.svg",
    ),
}

ALLOWED_ARTIFACTS: dict[str, tuple[Path, str, str]] = {
    "frozen_csv": (
        FROZEN_CSV_PATH,
        "text/csv; charset=utf-8",
        "dataset_v1_FROZEN.csv",
    ),
    "summary_json": (
        SUMMARY_JSON_PATH,
        "application/json; charset=utf-8",
        "canonical_analysis_summary.json",
    ),
    "basic_counts_csv": (
        OUTPUTS_DIR / "basic_counts.csv",
        "text/csv; charset=utf-8",
        "basic_counts.csv",
    ),
    "multivalue_counts_csv": (
        OUTPUTS_DIR / "multivalue_counts.csv",
        "text/csv; charset=utf-8",
        "multivalue_counts.csv",
    ),
    "rq1_persuasion_csv": (
        OUTPUTS_DIR / "rq1_persuasion_by_classification.csv",
        "text/csv; charset=utf-8",
        "rq1_persuasion_by_classification.csv",
    ),
    "rq2_tactics_csv": (
        OUTPUTS_DIR / "rq2_tactic_combinations.csv",
        "text/csv; charset=utf-8",
        "rq2_tactic_combinations.csv",
    ),
    "signatures_raw_csv": (
        OUTPUTS_DIR / "signature_frequencies_raw.csv",
        "text/csv; charset=utf-8",
        "signature_frequencies_raw.csv",
    ),
    "signatures_homologated_csv": (
        OUTPUTS_DIR / "signature_frequencies_homologated.csv",
        "text/csv; charset=utf-8",
        "signature_frequencies_homologated.csv",
    ),
    "campaigns_signatures_csv": (
        OUTPUTS_DIR / "campaigns_with_signatures.csv",
        "text/csv; charset=utf-8",
        "campaigns_with_signatures.csv",
    ),
    "outliers_csv": (
        OUTLIERS_CSV_PATH,
        "text/csv; charset=utf-8",
        "outliers_non_template_campaigns.csv",
    ),
    "basic_counts_md": (
        OUTPUTS_DIR / "01_basic_counts_summary.md",
        "text/markdown; charset=utf-8",
        "01_basic_counts_summary.md",
    ),
    "signatures_md": (
        OUTPUTS_DIR / "02_signatures_and_grouping.md",
        "text/markdown; charset=utf-8",
        "02_signatures_and_grouping.md",
    ),
    "decision_log_md": (
        DECISION_LOG_PATH,
        "text/markdown; charset=utf-8",
        "decision_log.md",
    ),
    "templates_readme_md": (
        TEMPLATES_DOC_DIR / "README.md",
        "text/markdown; charset=utf-8",
        "templates_README.md",
    ),
    "writing_draft_md": (
        WRITING_DRAFT_PATH,
        "text/markdown; charset=utf-8",
        "canonical_patterns_draft.md",
    ),
}

ARTIFACT_BUTTONS: tuple[dict[str, str], ...] = (
    {"key": "signatures_homologated_csv", "label": "Homologated Signatures (.csv)"},
    {"key": "campaigns_signatures_csv", "label": "Campaigns + Signatures (.csv)"},
    {"key": "rq1_persuasion_csv", "label": "RQ1 Persuasion x Class (.csv)"},
    {"key": "rq2_tactics_csv", "label": "RQ2 Tactic Combinations (.csv)"},
    {"key": "basic_counts_csv", "label": "Basic Counts (.csv)"},
    {"key": "multivalue_counts_csv", "label": "Exploded Multi-Value (.csv)"},
    {"key": "outliers_csv", "label": "Outliers List (.csv)"},
    {"key": "summary_json", "label": "Full Summary (.json)"},
    {"key": "decision_log_md", "label": "Decision Log (.md)"},
    {"key": "writing_draft_md", "label": "Analysis Draft (.md)"},
    {"key": "frozen_csv", "label": "Frozen Dataset V1 (.csv)"},
)

_TEMPLATE_ID_RE = re.compile(r"^T\d{1,2}$")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def _load_module(module_name: str, path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Required analysis module not found: {path}")
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create module spec for {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _format_inline_markdown(raw_text: str) -> str:
    """Safely format inline bold, code spans, and internal links from escaped text."""
    placeholders: dict[str, str] = {}

    def _stash(html_fragment: str) -> str:
        token = f"\x00MD{len(placeholders)}\x00"
        placeholders[token] = html_fragment
        return token

    def _replace_code(match: re.Match[str]) -> str:
        return _stash(f"<code>{escape(match.group(1))}</code>")

    def _replace_link(match: re.Match[str]) -> str:
        label = escape(match.group(1))
        href = match.group(2).strip()
        if href.startswith(("http://", "https://", "/")):
            return _stash(f'<a href="{escape(href)}" target="_blank" rel="noopener">{label}</a>')
        return label

    working = _INLINE_CODE_RE.sub(_replace_code, raw_text)
    working = _MD_LINK_RE.sub(_replace_link, working)
    escaped = escape(working)
    escaped = _BOLD_RE.sub(r"<strong>\1</strong>", escaped)

    for token, html_fragment in placeholders.items():
        escaped = escaped.replace(token, html_fragment)
    return escaped


def render_safe_markdown(md_text: str) -> str:
    """Convert defensive Markdown notes/logs into clean escaped HTML without dependencies."""
    lines = (md_text or "").replace("\r\n", "\n").split("\n")
    html_parts: list[str] = []
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        stripped = line.strip()

        if not stripped:
            idx += 1
            continue

        if stripped.startswith("!["):
            # Skip local file:// image embeds cleanly; charts are rendered directly via SVG view
            idx += 1
            continue

        if stripped == "---":
            html_parts.append("<hr>")
            idx += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            html_parts.append(f"<h{level}>{_format_inline_markdown(heading_match.group(2))}</h{level}>")
            idx += 1
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while idx < len(lines) and lines[idx].strip().startswith(">"):
                quote_lines.append(_format_inline_markdown(lines[idx].strip().lstrip(">").strip()))
                idx += 1
            html_parts.append(f'<blockquote class="alert info">{"<br>".join(quote_lines)}</blockquote>')
            continue

        # Markdown pipe table
        if (
            stripped.startswith("|")
            and idx + 1 < len(lines)
            and lines[idx + 1].strip().startswith("|")
            and "---" in lines[idx + 1]
        ):
            headers = [cell.strip() for cell in stripped.strip("|").split("|")]
            idx += 2
            body_rows: list[list[str]] = []
            while idx < len(lines) and lines[idx].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[idx].strip().strip("|").split("|")]
                body_rows.append(cells)
                idx += 1
            thead = "".join(f"<th>{_format_inline_markdown(h)}</th>" for h in headers)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{_format_inline_markdown(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            )
            html_parts.append(
                f'<div class="table-container"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>'
            )
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while idx < len(lines) and re.match(r"^\s*[-*]\s+", lines[idx]):
                item_text = re.sub(r"^\s*[-*]\s+", "", lines[idx]).strip()
                items.append(f"<li>{_format_inline_markdown(item_text)}</li>")
                idx += 1
            html_parts.append(f"<ul>{''.join(items)}</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while idx < len(lines) and re.match(r"^\s*\d+\.\s+", lines[idx]):
                item_text = re.sub(r"^\s*\d+\.\s+", "", lines[idx]).strip()
                items.append(f"<li>{_format_inline_markdown(item_text)}</li>")
                idx += 1
            html_parts.append(f"<ol>{''.join(items)}</ol>")
            continue

        para_lines: list[str] = []
        while idx < len(lines):
            cur = lines[idx].strip()
            if (
                not cur
                or cur == "---"
                or cur.startswith(("#", ">", "!["))
                or cur.startswith("|")
                or re.match(r"^([-*]|\d+\.)\s+", cur)
            ):
                break
            para_lines.append(_format_inline_markdown(cur))
            idx += 1
        html_parts.append(f"<p>{' '.join(para_lines)}</p>")

    return mark_safe("\n".join(html_parts))


def _find_template_markdown_path(template_id: str) -> Path | None:
    if not _TEMPLATE_ID_RE.match(template_id) or not TEMPLATES_DOC_DIR.is_dir():
        return None
    matches = sorted(TEMPLATES_DOC_DIR.glob(f"{template_id}_*.md"))
    return matches[0] if matches else None


def run_canonical_pipeline(*, refreeze: bool = False) -> dict[str, Any]:
    """Execute freeze_dataset (when missing or requested) followed by canonical_analysis.run_analysis()."""
    if refreeze or not FROZEN_CSV_PATH.is_file():
        freeze_mod = _load_module("atlas_freeze_dataset", FREEZE_SCRIPT_PATH)
        freeze_mod.freeze_dataset(force=refreeze, frozen_csv_path=FROZEN_CSV_PATH)

    analysis_mod = _load_module("atlas_canonical_analysis", ANALYSIS_SCRIPT_PATH)
    analysis_mod.FROZEN_CSV_PATH = FROZEN_CSV_PATH
    analysis_mod.OUTPUTS_DIR = OUTPUTS_DIR
    analysis_mod.FIGURES_DIR = FIGURES_DIR
    analysis_mod.TEMPLATE_THRESHOLD = max(1, int(getattr(django_settings, "ATLAS_TEMPLATE_THRESHOLD", 3)))
    result = analysis_mod.run_analysis()
    invalidate_canonical_cache()
    return result


def _load_or_build_summary() -> dict[str, Any] | None:
    if SUMMARY_JSON_PATH.is_file():
        try:
            return json.loads(SUMMARY_JSON_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    if FROZEN_CSV_PATH.is_file() and ANALYSIS_SCRIPT_PATH.is_file():
        return run_canonical_pipeline(refreeze=False)
    return None


def get_canonical_dashboard_data() -> dict[str, Any]:
    """Build context payload describing canonical templates, counts, frozen snapshot, and figures."""
    cache_key = (
        _file_mtime_ns(SUMMARY_JSON_PATH),
        _file_mtime_ns(FROZEN_CSV_PATH),
    )
    if _DASHBOARD_CACHE["key"] == cache_key and _DASHBOARD_CACHE["payload"] is not None:
        return _DASHBOARD_CACHE["payload"]

    summary = _load_or_build_summary()
    if summary is None:
        payload = {
            "available": False,
            "frozen_exists": FROZEN_CSV_PATH.is_file(),
            "frozen_readonly": FROZEN_CSV_PATH.is_file() and not os.access(FROZEN_CSV_PATH, os.W_OK),
        }
        _DASHBOARD_CACHE["key"] = cache_key
        _DASHBOARD_CACHE["payload"] = payload
        return payload

    templates_list: list[dict[str, Any]] = []
    for tpl in summary.get("templates", []):
        tid = str(tpl.get("template_id", "")).strip()
        sheet_path = _find_template_markdown_path(tid)
        templates_list.append(
            {
                **tpl,
                "has_sheet": sheet_path is not None,
                "sheet_filename": sheet_path.name if sheet_path else "",
            }
        )

    figures_list = [
        {
            "filename": fname,
            "title": label,
            "available": (FIGURES_DIR / fname).is_file(),
        }
        for fname, (label, _rel) in ALLOWED_FIGURES.items()
    ]

    near_miss_groups = summary.get("near_miss_n2_groups", [])
    near_miss_campaign_count = sum(int(g.get("count", 0)) for g in near_miss_groups)
    outliers_count = int(summary.get("outliers_count", 0))
    singletons_count = max(0, outliers_count - near_miss_campaign_count)

    multival = summary.get("multivalue_counts", {})
    tactics_grouped = multival.get("tactics_grouped", {})
    persuasion_grouped = multival.get("persuasion_principles_grouped", {})

    sha = str(summary.get("frozen_sha256", ""))
    payload = {
        "available": True,
        "frozen_exists": FROZEN_CSV_PATH.is_file(),
        "frozen_readonly": FROZEN_CSV_PATH.is_file() and not os.access(FROZEN_CSV_PATH, os.W_OK),
        "frozen_sha256": sha,
        "frozen_sha256_short": f"{sha[:16]}...{sha[-8:]}" if len(sha) >= 24 else sha,
        "scope_check": summary.get("scope_check", {}),
        "threshold": summary.get("threshold", 3),
        "raw_unique_signatures": summary.get("raw_unique_signatures", 0),
        "homologated_unique_signatures": summary.get("homologated_unique_signatures", 0),
        "canonical_templates_count": summary.get("canonical_templates_count", len(templates_list)),
        "canonical_covered_campaigns": summary.get("canonical_covered_campaigns", 0),
        "canonical_coverage_pct": summary.get("canonical_coverage_pct", 0.0),
        "outliers_count": outliers_count,
        "outliers_pct": summary.get("outliers_pct", 0.0),
        "near_miss_pair_count": len(near_miss_groups),
        "near_miss_campaign_count": near_miss_campaign_count,
        "singletons_count": singletons_count,
        "templates": templates_list,
        "tactics_avg_per_campaign": tactics_grouped.get("avg_per_campaign", 0.0),
        "tactics_pct_sum": tactics_grouped.get("sum_of_percentages", 0.0),
        "top_tactics": tactics_grouped.get("items", [])[:6],
        "persuasion_avg_per_campaign": persuasion_grouped.get("avg_per_campaign", 0.0),
        "persuasion_pct_sum": persuasion_grouped.get("sum_of_percentages", 0.0),
        "top_persuasion": persuasion_grouped.get("items", [])[:5],
        "rq1_persuasion_by_classification": summary.get("rq1_persuasion_by_classification", []),
        "rq1_persuasion_combinations": summary.get("rq1_persuasion_combinations", [])[:6],
        "rq2_multi_tactic_campaigns": summary.get("rq2_multi_tactic_campaigns", 0),
        "rq2_multi_tactic_pct": summary.get("rq2_multi_tactic_pct", 0.0),
        "rq2_tactics_per_campaign": summary.get("rq2_tactics_per_campaign", []),
        "rq2_tactics_by_classification": summary.get("rq2_tactics_by_classification", []),
        "rq2_top_tactic_pairs": summary.get("rq2_top_tactic_pairs", [])[:8],
        "rq2_top_tactic_triples": summary.get("rq2_top_tactic_triples", [])[:5],
        "figures": figures_list,
        "artifacts": [
            {
                **item,
                "available": ALLOWED_ARTIFACTS[item["key"]][0].is_file(),
            }
            for item in ARTIFACT_BUTTONS
        ],
    }
    _DASHBOARD_CACHE["key"] = (
        _file_mtime_ns(SUMMARY_JSON_PATH),
        _file_mtime_ns(FROZEN_CSV_PATH),
    )
    _DASHBOARD_CACHE["payload"] = payload
    return payload


def get_canonical_template_sheet(template_id: str) -> dict[str, Any] | None:
    """Return metadata and safely rendered defensive Markdown for template T1..T6."""
    tid = (template_id or "").strip().upper()
    if not _TEMPLATE_ID_RE.match(tid):
        return None

    summary = _load_or_build_summary()
    if summary is None:
        return None

    matched_meta = None
    for tpl in summary.get("templates", []):
        if str(tpl.get("template_id", "")).upper() == tid:
            matched_meta = tpl
            break
    if matched_meta is None:
        return None

    sheet_path = _find_template_markdown_path(tid)
    raw_md = sheet_path.read_text(encoding="utf-8") if sheet_path and sheet_path.is_file() else ""
    return {
        "template_id": tid,
        "meta": matched_meta,
        "scope_n": summary.get("scope_check", {}).get("total_n", 69),
        "threshold": summary.get("threshold", 3),
        "frozen_sha256": summary.get("frozen_sha256", ""),
        "sheet_path": sheet_path,
        "sheet_filename": sheet_path.name if sheet_path else f"{tid}.md",
        "raw_markdown": raw_md,
        "rendered_html": render_safe_markdown(raw_md) if raw_md else "",
    }


def get_outliers_and_log_data() -> dict[str, Any]:
    """Return near-miss clusters, singleton outliers, Decision Log HTML, and Week 11 draft HTML."""
    dashboard_data = get_canonical_dashboard_data()
    summary = _load_or_build_summary() or {}

    outlier_rows: list[dict[str, str]] = []
    if OUTLIERS_CSV_PATH.is_file():
        with OUTLIERS_CSV_PATH.open("r", encoding="utf-8-sig", newline="") as fh:
            outlier_rows = list(csv.DictReader(fh))

    decision_log_raw = (
        DECISION_LOG_PATH.read_text(encoding="utf-8") if DECISION_LOG_PATH.is_file() else ""
    )
    writing_draft_raw = (
        WRITING_DRAFT_PATH.read_text(encoding="utf-8") if WRITING_DRAFT_PATH.is_file() else ""
    )

    return {
        "summary_data": dashboard_data,
        "near_miss_groups": summary.get("near_miss_n2_groups", []),
        "outlier_rows": outlier_rows,
        "decision_log_html": render_safe_markdown(decision_log_raw) if decision_log_raw else "",
        "writing_draft_html": render_safe_markdown(writing_draft_raw) if writing_draft_raw else "",
    }
