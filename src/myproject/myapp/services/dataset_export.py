"""Unified single-document multi-format export service for OSP Campaign Atlas datasets.

Supports bundling Campaigns, Reports, and Exclusion Log into a single downloadable file
in multiple formats: XLSX (multi-sheet workbook), CSV (unified table), JSON, TSV,
JSONL (NDJSON), XML, YAML, and Markdown.
"""

from __future__ import annotations

import csv
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from django.utils import timezone

from myapp.models import Campaign, ExcludedCampaign, Report
from myapp.services.atlas_import import (
    verified_campaigns_qs,
    verified_excluded_qs,
    verified_reports_qs,
)

try:
    import yaml as _yaml_lib
except ImportError:  # pragma: no cover - optional fallback
    _yaml_lib = None


@dataclass(frozen=True)
class ExportFormatSpec:
    key: str
    label: str
    extension: str
    content_type: str
    description: str


SUPPORTED_EXPORT_FORMATS: tuple[ExportFormatSpec, ...] = (
    ExportFormatSpec(
        key="xlsx",
        label="Excel Workbook (.xlsx)",
        extension="xlsx",
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        description="Single multi-sheet workbook (Summary, Campaigns, Reports, Exclusion_Log)",
    ),
    ExportFormatSpec(
        key="csv",
        label="CSV (.csv)",
        extension="csv",
        content_type="text/csv; charset=utf-8",
        description="Single unified CSV table (UTF-8 BOM) with dataset_type discriminator",
    ),
    ExportFormatSpec(
        key="json",
        label="JSON (.json)",
        extension="json",
        content_type="application/json; charset=utf-8",
        description="Single structured JSON bundle following Atlas Schema V2.1",
    ),
    ExportFormatSpec(
        key="tsv",
        label="TSV (.tsv)",
        extension="tsv",
        content_type="text/tab-separated-values; charset=utf-8",
        description="Single tab-separated table for R, SPSS, Stata, or Pandas",
    ),
    ExportFormatSpec(
        key="jsonl",
        label="JSON Lines (.jsonl)",
        extension="jsonl",
        content_type="application/x-ndjson; charset=utf-8",
        description="Newline-delimited JSON stream (one record per line across all datasets)",
    ),
    ExportFormatSpec(
        key="xml",
        label="XML (.xml)",
        extension="xml",
        content_type="application/xml; charset=utf-8",
        description="Single structured XML document containing all datasets",
    ),
    ExportFormatSpec(
        key="yaml",
        label="YAML (.yaml)",
        extension="yaml",
        content_type="application/x-yaml; charset=utf-8",
        description="Single human-readable YAML bundle",
    ),
    ExportFormatSpec(
        key="md",
        label="Markdown (.md)",
        extension="md",
        content_type="text/markdown; charset=utf-8",
        description="Single Markdown document with summary and consolidated dataset tables",
    ),
)

EXPORT_FORMAT_MAP: dict[str, ExportFormatSpec] = {spec.key: spec for spec in SUPPORTED_EXPORT_FORMATS}

CAMPAIGN_COLUMNS: tuple[str, ...] = (
    "campaign_id",
    "campaign_name",
    "publisher",
    "publisher_type",
    "publication_date",
    "case_source_type",
    "campaign_specificity",
    "attack_classification",
    "targeting_evidence",
    "outcome",
    "target",
    "channels",
    "channel_transition",
    "tactics",
    "role_attacker",
    "role_impersonated",
    "role_victim",
    "request",
    "pretext",
    "persuasion_principles",
    "timing",
    "impact",
    "information_website",
    "coding_date",
    "coder",
    "license",
    "note_on_ambiguity",
    "agreement_rate",
    "verification_status",
)

REPORT_COLUMNS: tuple[str, ...] = (
    "report_id",
    "report_name",
    "report_type",
    "period_report",
    "report_year",
    "geographic_scope",
    "publisher",
    "publisher_type",
    "data_source",
    "incident_counts",
    "financial_loss",
    "information_website",
    "coding_date",
    "coder",
    "license",
    "note_on_ambiguity",
    "agreement_rate",
    "verification_status",
)

EXCLUDED_COLUMNS: tuple[str, ...] = (
    "excluded_id",
    "campaign_name",
    "publisher",
    "information_website",
    "rule_triggered",
    "exclusion_reason",
    "exclusion_date",
    "evaluator",
    "agreement_rate",
    "verification_status",
)

_INVALID_XML_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f]")


def _sanitize_xml_text(value: Any) -> str:
    text = "" if value is None else str(value)
    text = _INVALID_XML_CHAR_RE.sub("", text)
    if len(text) > 32760:
        text = text[:32757] + "..."
    return text


def _join_list(value: Any) -> str:
    if isinstance(value, list):
        return "; ".join(str(item).strip() for item in value if str(item).strip())
    if value is None:
        return ""
    return str(value)


def _format_dt(value) -> str:
    if not value:
        return ""
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def collect_all_datasets_for_export(
    *,
    include_candidates: bool = False,
    exported_by: str = "",
) -> dict[str, Any]:
    """Collect Campaigns, Reports, and Exclusion Log in structured + flat tabular forms."""
    if include_candidates:
        campaigns_qs = Campaign.objects.exclude(
            verification_status=Campaign.VerificationStatus.REJECTED
        ).order_by("campaign_id")
        reports_qs = Report.objects.exclude(
            verification_status=Report.VerificationStatus.REJECTED
        ).order_by("-report_year", "report_id")
        excluded_qs = ExcludedCampaign.objects.exclude(
            verification_status=Campaign.VerificationStatus.REJECTED
        ).order_by("excluded_id")
    else:
        campaigns_qs = verified_campaigns_qs().order_by("campaign_id")
        reports_qs = verified_reports_qs().order_by("-report_year", "report_id")
        excluded_qs = verified_excluded_qs().order_by("excluded_id")

    campaigns_struct: list[dict[str, Any]] = []
    campaigns_flat: list[dict[str, Any]] = []
    for item in campaigns_qs:
        struct_row = {
            "campaign_id": item.campaign_id,
            "campaign_name": item.campaign_name,
            "publisher": item.publisher,
            "publisher_type": item.publisher_type,
            "publication_date": item.publication_date.isoformat(),
            "case_source_type": item.case_source_type,
            "campaign_specificity": item.campaign_specificity,
            "attack_classification": item.attack_classification,
            "targeting_evidence": item.targeting_evidence,
            "outcome": item.outcome,
            "target": item.target,
            "channels": item.channels,
            "channel_transition": item.channel_transition,
            "tactics": list(item.tactics or []),
            "roles": {
                "role_attacker": item.role_attacker,
                "role_impersonated": item.role_impersonated,
                "role_victim": item.role_victim,
            },
            "request": item.request,
            "pretext": item.pretext,
            "persuasion_principles": list(item.persuasion_principles or []),
            "timing": item.timing,
            "impact": item.impact,
            "information_website": item.information_website,
            "coding_date": _format_dt(item.coding_date),
            "coder": item.coder,
            "license": item.license,
            "note_on_ambiguity": item.note_on_ambiguity,
            "agreement_rate": item.agreement_rate or "N/A",
            "verification_status": item.verification_status,
        }
        campaigns_struct.append(struct_row)

        flat_row = {
            **{k: v for k, v in struct_row.items() if k not in ("roles", "tactics", "persuasion_principles")},
            "tactics": _join_list(item.tactics),
            "role_attacker": item.role_attacker,
            "role_impersonated": item.role_impersonated,
            "role_victim": item.role_victim,
            "persuasion_principles": _join_list(item.persuasion_principles),
        }
        campaigns_flat.append(flat_row)

    reports_struct: list[dict[str, Any]] = []
    reports_flat: list[dict[str, Any]] = []
    for item in reports_qs:
        row = {
            "report_id": item.report_id,
            "report_name": item.report_name,
            "report_type": item.report_type,
            "period_report": item.period_report,
            "report_year": item.report_year,
            "geographic_scope": item.geographic_scope,
            "publisher": item.publisher,
            "publisher_type": item.publisher_type,
            "data_source": item.data_source,
            "incident_counts": item.incident_counts,
            "financial_loss": item.financial_loss,
            "information_website": item.information_website,
            "coding_date": _format_dt(item.coding_date),
            "coder": item.coder,
            "license": item.license,
            "note_on_ambiguity": item.note_on_ambiguity,
            "agreement_rate": item.agreement_rate or "N/A",
            "verification_status": item.verification_status,
        }
        reports_struct.append({**row, "report_year": str(item.report_year)})
        reports_flat.append(row)

    excluded_struct: list[dict[str, Any]] = []
    excluded_flat: list[dict[str, Any]] = []
    for item in excluded_qs:
        row = {
            "excluded_id": item.excluded_id,
            "campaign_name": item.campaign_name,
            "publisher": item.publisher,
            "information_website": item.information_website,
            "rule_triggered": item.rule_triggered,
            "exclusion_reason": item.exclusion_reason,
            "exclusion_date": _format_dt(item.exclusion_date),
            "evaluator": item.evaluator,
            "agreement_rate": item.agreement_rate or "N/A",
            "verification_status": item.verification_status,
        }
        excluded_struct.append(row)
        excluded_flat.append(row)

    unified_columns: list[str] = ["dataset_type", "record_id"]
    for col_group in (CAMPAIGN_COLUMNS, REPORT_COLUMNS, EXCLUDED_COLUMNS):
        for col in col_group:
            if col not in unified_columns:
                unified_columns.append(col)

    unified_rows: list[dict[str, Any]] = []
    for row in campaigns_flat:
        unified_rows.append({"dataset_type": "campaign", "record_id": row["campaign_id"], **row})
    for row in reports_flat:
        unified_rows.append({"dataset_type": "report", "record_id": row["report_id"], **row})
    for row in excluded_flat:
        unified_rows.append({"dataset_type": "exclusion_log", "record_id": row["excluded_id"], **row})

    metadata = {
        "project": "OSP Campaign Atlas",
        "schema_version": "2.1",
        "exported_at_utc": timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "exported_by": exported_by or "system",
        "include_candidates": bool(include_candidates),
        "counts": {
            "campaigns": len(campaigns_struct),
            "reports": len(reports_struct),
            "exclusion_log": len(excluded_struct),
            "total_records": len(campaigns_struct) + len(reports_struct) + len(excluded_struct),
        },
    }

    return {
        "metadata": metadata,
        "campaigns_struct": campaigns_struct,
        "reports_struct": reports_struct,
        "excluded_struct": excluded_struct,
        "campaigns_flat": campaigns_flat,
        "reports_flat": reports_flat,
        "excluded_flat": excluded_flat,
        "unified_columns": unified_columns,
        "unified_rows": unified_rows,
    }


def _col_letter(index_zero_based: int) -> str:
    """Convert 0-based column index to Excel column name (0 -> A, 26 -> AA)."""
    letters: list[str] = []
    n = index_zero_based + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters.append(chr(65 + rem))
    return "".join(reversed(letters))


def _build_worksheet_xml(headers: list[str], rows: list[list[Any]]) -> str:
    col_widths = [max(len(str(h)) + 3, 12) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            if idx < len(col_widths):
                cell_len = len(_sanitize_xml_text(cell))
                col_widths[idx] = min(max(col_widths[idx], min(cell_len + 2, 48)), 48)

    cols_xml = "".join(
        f'<col min="{idx + 1}" max="{idx + 1}" width="{width:.1f}" customWidth="1"/>'
        for idx, width in enumerate(col_widths)
    )

    row_xml_parts: list[str] = []

    def _render_row(row_num: int, values: list[Any], style_id: int) -> str:
        cells: list[str] = []
        for c_idx, val in enumerate(values):
            ref = f"{_col_letter(c_idx)}{row_num}"
            if isinstance(val, (int, float)) and not isinstance(val, bool) and style_id == 0:
                cells.append(f'<c r="{ref}" s="{style_id}"><v>{val}</v></c>')
            else:
                text = xml_escape(_sanitize_xml_text(val))
                cells.append(
                    f'<c r="{ref}" t="inlineStr" s="{style_id}"><is><t xml:space="preserve">{text}</t></is></c>'
                )
        return f'<row r="{row_num}">{"".join(cells)}</row>'

    row_xml_parts.append(_render_row(1, headers, style_id=1))
    for r_offset, row_values in enumerate(rows, start=2):
        row_xml_parts.append(_render_row(r_offset, row_values, style_id=0))

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        "</sheetView></sheetViews>"
        '<sheetFormatPr defaultRowHeight="18"/>'
        f"<cols>{cols_xml}</cols>"
        f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
        "</worksheet>"
    )


def _build_xlsx_bytes(bundle: dict[str, Any]) -> bytes:
    meta = bundle["metadata"]
    summary_headers = ["Metric", "Value"]
    summary_rows = [
        ["Project", meta["project"]],
        ["Schema Version", meta["schema_version"]],
        ["Exported At (UTC)", meta["exported_at_utc"]],
        ["Exported By", meta["exported_by"]],
        ["Includes Pending Candidates", "Yes" if meta["include_candidates"] else "No (Verified only)"],
        ["Campaigns Count", meta["counts"]["campaigns"]],
        ["Reports Count", meta["counts"]["reports"]],
        ["Exclusion Log Count", meta["counts"]["exclusion_log"]],
        ["Total Bundled Records", meta["counts"]["total_records"]],
    ]

    sheets: list[tuple[str, list[str], list[list[Any]]]] = [
        ("Summary", summary_headers, summary_rows),
        (
            "Campaigns",
            list(CAMPAIGN_COLUMNS),
            [[row.get(col, "") for col in CAMPAIGN_COLUMNS] for row in bundle["campaigns_flat"]],
        ),
        (
            "Reports",
            list(REPORT_COLUMNS),
            [[row.get(col, "") for col in REPORT_COLUMNS] for row in bundle["reports_flat"]],
        ),
        (
            "Exclusion_Log",
            list(EXCLUDED_COLUMNS),
            [[row.get(col, "") for col in EXCLUDED_COLUMNS] for row in bundle["excluded_flat"]],
        ),
    ]

    content_types_overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        f"{content_types_overrides}"
        "</Types>"
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )

    workbook_sheets_xml = "".join(
        f'<sheet name="{xml_escape(name)}" sheetId="{idx}" r:id="rId{idx}"/>'
        for idx, (name, _headers, _rows) in enumerate(sheets, start=1)
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f"<sheets>{workbook_sheets_xml}</sheets>"
        "</workbook>"
    )

    wb_rels_parts = [
        f'<Relationship Id="rId{idx}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        f'Target="worksheets/sheet{idx}.xml"/>'
        for idx in range(1, len(sheets) + 1)
    ]
    wb_rels_parts.append(
        f'<Relationship Id="rId{len(sheets) + 1}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
    )
    workbook_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(wb_rels_parts)}'
        "</Relationships>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="11"/><color rgb="FF172033"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="3">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF172033"/><bgColor indexed="64"/></patternFill></fill>'
        "</fills>"
        '<borders count="2">'
        "<border><left/><right/><top/><bottom/><diagonal/></border>"
        '<border><left/><right/><top/><bottom style="thin"><color rgb="FFCBD5E1"/></bottom><diagonal/></border>'
        "</borders>"
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyAlignment="1" applyBorder="1">'
        '<alignment vertical="top" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyAlignment="1" applyBorder="1">'
        '<alignment vertical="center" wrapText="1"/></xf>'
        "</cellXfs>"
        "</styleSheet>"
    )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml.encode("utf-8"))
        zf.writestr("_rels/.rels", root_rels_xml.encode("utf-8"))
        zf.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml.encode("utf-8"))
        zf.writestr("xl/styles.xml", styles_xml.encode("utf-8"))
        for idx, (_name, headers, rows) in enumerate(sheets, start=1):
            sheet_xml = _build_worksheet_xml(headers, rows)
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", sheet_xml.encode("utf-8"))

    return buffer.getvalue()


def _build_delimited_bytes(bundle: dict[str, Any], *, delimiter: str, bom: bool) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=bundle["unified_columns"],
        delimiter=delimiter,
        extrasaction="ignore",
        restval="",
        lineterminator="\n",
    )
    writer.writeheader()
    for row in bundle["unified_rows"]:
        writer.writerow(row)
    text = buf.getvalue()
    encoding = "utf-8-sig" if bom else "utf-8"
    return text.encode(encoding)


def _build_json_bytes(bundle: dict[str, Any]) -> bytes:
    document = {
        "export_metadata": bundle["metadata"],
        "campaigns": bundle["campaigns_struct"],
        "reports": bundle["reports_struct"],
        "exclusion_log": bundle["excluded_struct"],
    }
    return json.dumps(document, indent=2, ensure_ascii=False).encode("utf-8")


def _build_jsonl_bytes(bundle: dict[str, Any]) -> bytes:
    lines: list[str] = []
    for row in bundle["campaigns_struct"]:
        lines.append(
            json.dumps({"dataset_type": "campaign", "record_id": row["campaign_id"], **row}, ensure_ascii=False)
        )
    for row in bundle["reports_struct"]:
        lines.append(
            json.dumps({"dataset_type": "report", "record_id": row["report_id"], **row}, ensure_ascii=False)
        )
    for row in bundle["excluded_struct"]:
        lines.append(
            json.dumps({"dataset_type": "exclusion_log", "record_id": row["excluded_id"], **row}, ensure_ascii=False)
        )
    return ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")


def _append_xml_value(parent: ET.Element, tag: str, value: Any) -> None:
    elem = ET.SubElement(parent, tag)
    if isinstance(value, dict):
        for k, v in value.items():
            _append_xml_value(elem, str(k), v)
    elif isinstance(value, list):
        for item in value:
            item_el = ET.SubElement(elem, "item")
            item_el.text = _sanitize_xml_text(item)
    else:
        elem.text = _sanitize_xml_text(value)


def _build_xml_bytes(bundle: dict[str, Any]) -> bytes:
    root = ET.Element("osp_campaign_atlas_export", attrib={"schema_version": bundle["metadata"]["schema_version"]})
    _append_xml_value(root, "export_metadata", bundle["metadata"])

    for section_tag, item_tag, records in (
        ("campaigns", "campaign", bundle["campaigns_struct"]),
        ("reports", "report", bundle["reports_struct"]),
        ("exclusion_log", "excluded_campaign", bundle["excluded_struct"]),
    ):
        section_el = ET.SubElement(root, section_tag, attrib={"count": str(len(records))})
        for record in records:
            item_el = ET.SubElement(section_el, item_tag)
            for key, val in record.items():
                _append_xml_value(item_el, str(key), val)

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _build_yaml_bytes(bundle: dict[str, Any]) -> bytes:
    document = {
        "export_metadata": bundle["metadata"],
        "campaigns": bundle["campaigns_struct"],
        "reports": bundle["reports_struct"],
        "exclusion_log": bundle["excluded_struct"],
    }
    if _yaml_lib is not None:
        rendered = _yaml_lib.safe_dump(
            document,
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
        )
        return rendered.encode("utf-8")
    return json.dumps(document, indent=2, ensure_ascii=False).encode("utf-8")


def _md_escape(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\r\n", " ").replace("\n", " ").strip() or "—"


def _render_md_table(columns: tuple[str, ...], rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return ["_No records available._", ""]
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_md_escape(row.get(col, "")) for col in columns) + " |")
    lines.append("")
    return lines


def _build_markdown_bytes(bundle: dict[str, Any]) -> bytes:
    meta = bundle["metadata"]
    lines = [
        "# OSP Campaign Atlas — Consolidated Datasets Export",
        "",
        f"- **Schema Version:** {meta['schema_version']}",
        f"- **Exported At (UTC):** {meta['exported_at_utc']}",
        f"- **Exported By:** {meta['exported_by']}",
        f"- **Includes Pending Candidates:** {'Yes' if meta['include_candidates'] else 'No (Verified only)'}",
        f"- **Total Records:** {meta['counts']['total_records']} "
        f"({meta['counts']['campaigns']} campaigns, {meta['counts']['reports']} reports, "
        f"{meta['counts']['exclusion_log']} exclusion log entries)",
        "",
        "## 1. Campaigns Dataset",
        "",
        *_render_md_table(CAMPAIGN_COLUMNS, bundle["campaigns_flat"]),
        "## 2. Reports Dataset",
        "",
        *_render_md_table(REPORT_COLUMNS, bundle["reports_flat"]),
        "## 3. Exclusion Log Dataset",
        "",
        *_render_md_table(EXCLUDED_COLUMNS, bundle["excluded_flat"]),
    ]
    return "\n".join(lines).encode("utf-8")


def generate_unified_dataset_export(
    *,
    export_format: str,
    include_candidates: bool = False,
    exported_by: str = "",
) -> tuple[bytes, str, str, dict[str, Any]]:
    """Generate a single-file export of all Atlas datasets in the requested format.

    Returns `(content_bytes, content_type, filename, metadata)`.
    """
    fmt_key = (export_format or "xlsx").strip().lower()
    if fmt_key not in EXPORT_FORMAT_MAP:
        allowed = ", ".join(EXPORT_FORMAT_MAP.keys())
        raise ValueError(f"Unsupported export format '{fmt_key}'. Supported formats: {allowed}.")

    spec = EXPORT_FORMAT_MAP[fmt_key]
    bundle = collect_all_datasets_for_export(
        include_candidates=include_candidates,
        exported_by=exported_by,
    )

    if fmt_key == "xlsx":
        payload_bytes = _build_xlsx_bytes(bundle)
    elif fmt_key == "csv":
        payload_bytes = _build_delimited_bytes(bundle, delimiter=",", bom=True)
    elif fmt_key == "tsv":
        payload_bytes = _build_delimited_bytes(bundle, delimiter="\t", bom=False)
    elif fmt_key == "json":
        payload_bytes = _build_json_bytes(bundle)
    elif fmt_key == "jsonl":
        payload_bytes = _build_jsonl_bytes(bundle)
    elif fmt_key == "xml":
        payload_bytes = _build_xml_bytes(bundle)
    elif fmt_key == "yaml":
        payload_bytes = _build_yaml_bytes(bundle)
    else:
        payload_bytes = _build_markdown_bytes(bundle)

    date_stamp = timezone.now().strftime("%Y%m%d")
    suffix = "-with-candidates" if include_candidates else ""
    filename = f"osp-campaign-atlas-all-datasets{suffix}-{date_stamp}.{spec.extension}"
    return payload_bytes, spec.content_type, filename, bundle["metadata"]
