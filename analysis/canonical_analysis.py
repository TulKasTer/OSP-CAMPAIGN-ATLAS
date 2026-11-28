"""Week 11 Reproducible Analysis: Basic Counts, Signature Extraction, Canonical Templates (T1..T6), and Figures.

Reads data/dataset_v1_FROZEN.csv strictly in read-only mode ('r') and produces:
- analysis/outputs/basic_counts.csv
- analysis/outputs/multivalue_counts.csv
- analysis/outputs/01_basic_counts_summary.md
- analysis/outputs/signature_frequencies_raw.csv
- analysis/outputs/signature_frequencies_homologated.csv
- analysis/outputs/campaigns_with_signatures.csv
- analysis/outputs/outliers_non_template_campaigns.csv
- analysis/outputs/02_signatures_and_grouping.md
- analysis/outputs/week11_summary.json
- figures/fig1_attack_classifications.svg
- figures/fig2_tactics_persuasion_exploded.svg
- figures/fig3_canonical_templates_coverage.svg
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
import itertools
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

REPO_ROOT = Path(__file__).resolve().parent.parent
FROZEN_CSV_PATH = Path(
    os.getenv("ATLAS_FROZEN_CSV_PATH") or (REPO_ROOT / "data" / "dataset_v1_FROZEN.csv")
)
EXCLUSION_JSON_PATH = REPO_ROOT / "data" / "dataset" / "exclusion-log.json"
OUTPUTS_DIR = REPO_ROOT / "analysis" / "outputs"
FIGURES_DIR = REPO_ROOT / "figures"

MULTI_VALUE_SEP = " | "
try:
    TEMPLATE_THRESHOLD = max(1, int(os.getenv("ATLAS_TEMPLATE_THRESHOLD", "3")))
except ValueError:
    TEMPLATE_THRESHOLD = 3


def _portable_rel_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
ALLOWED_CASE_SOURCE_TYPES = {
    "Standalone campaign report",
    "Illustrative case within aggregate report",
}

TEMPLATE_TITLES = {
    "T1": "Vendor / Partner Invoice & Banking Redirection (Single-Channel BEC)",
    "T2": "Internal Executive Payroll / Direct Deposit Redirection",
    "T3": "Dual-Persona (Executive + Vendor) Forwarded Invoice Fraud",
    "T4": "Authority Consultation / Event Quishing (QR-to-Portal Session/Credential Capture)",
    "T5": "Vendor Shared-Document Lure to Fake Login / AiTM Credential Harvest",
    "T6": "Diplomatic / Policy Consultation Lure to Fake Login / AiTM Credential Harvest",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_frozen_campaigns() -> tuple[list[dict[str, str]], str]:
    if not FROZEN_CSV_PATH.is_file():
        raise FileNotFoundError(
            f"Frozen dataset not found at {FROZEN_CSV_PATH}. Run analysis/freeze_dataset.py first."
        )
    digest = sha256_file(FROZEN_CSV_PATH)
    with FROZEN_CSV_PATH.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return rows, digest


def verify_in_scope(rows: list[dict[str, str]]) -> dict[str, Any]:
    excluded_ids: set[str] = set()
    if EXCLUSION_JSON_PATH.is_file():
        with EXCLUSION_JSON_PATH.open("r", encoding="utf-8") as fh:
            excluded_ids = {
                str(item.get("excluded_id", "")).strip()
                for item in json.load(fh).get("exclusion_log", [])
            }

    seen: set[str] = set()
    for row in rows:
        cid = row["campaign_id"].strip()
        if cid in seen:
            raise ValueError(f"Duplicate campaign_id in frozen CSV: {cid}")
        seen.add(cid)
        if cid in excluded_ids:
            raise ValueError(f"Excluded ID {cid} leaked into frozen CSV.")
        if row["campaign_specificity"].strip() != "Single campaign":
            raise ValueError(f"Out-of-scope specificity in {cid}: {row['campaign_specificity']}")
        if row["case_source_type"].strip() not in ALLOWED_CASE_SOURCE_TYPES:
            raise ValueError(f"Out-of-scope case_source_type in {cid}: {row['case_source_type']}")

    return {
        "total_n": len(rows),
        "excluded_overlap": 0,
        "all_single_campaign": True,
        "all_valid_case_source_type": True,
    }


def _has_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pat, text, re.IGNORECASE) for pat in patterns)


def split_multivalue(raw_value: str) -> list[str]:
    parts = [p.strip() for p in (raw_value or "").split(MULTI_VALUE_SEP) if p.strip()]
    return parts if parts else ["Not specified in the report"]


def normalize_tactic(tactic: str) -> str:
    low = tactic.strip().lower()
    if not low.startswith("other (specify)"):
        return tactic.strip()
    if "multi-persona" in low or "(mpi)" in low:
        return "Other - Multi-persona impersonation (MPI)"
    if "qr" in low or "quishing" in low:
        return "Other - Quishing (QR code phishing)"
    if "clickfix" in low or "fake captcha" in low or "manual command" in low:
        return "Other - ClickFix / Fake CAPTCHA command execution"
    if "purely text-based" in low:
        return "Other - Purely text-based social engineering (BEC)"
    if "remote template injection" in low:
        return "Other - Remote Template Injection"
    if "abuse of legitimate cloud" in low:
        return "Other - Abuse of legitimate cloud services"
    return "Other - Specialized evasion / delivery technique"


def normalize_persuasion(principle: str) -> str:
    low = principle.strip().lower()
    if not low.startswith("other (specify)"):
        return principle.strip()
    if "curiosity" in low or "greed" in low:
        return "Other - Curiosity / Financial incentive"
    if "reason" in low or "justification" in low:
        return "Other - Reason / Justification"
    if "technical deception" in low:
        return "Other - Technical deception"
    return "Other (specify)"


def explode_multivalue(
    rows: list[dict[str, str]],
    field: str,
    normalizer=None,
) -> list[dict[str, str]]:
    """Expand pipe-delimited multi-value cells into one row per campaign-label mention."""
    exploded: list[dict[str, str]] = []
    for row in rows:
        seen_for_row: set[str] = set()
        for item in split_multivalue(row.get(field, "")):
            label = normalizer(item) if normalizer else item
            # Deduplicate identical normalized labels within the same campaign so campaign % stays accurate
            if label in seen_for_row and normalizer is not None:
                continue
            seen_for_row.add(label)
            exploded.append(
                {
                    "campaign_id": row["campaign_id"],
                    "raw_value": item,
                    "label": label,
                }
            )
    return exploded


def attack_classification_family(val: str) -> str:
    if val.startswith("Hybrid Campaign"):
        return "Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM)"
    return val


def timing_grouped(val: str) -> str:
    if val.startswith("Other (specify)"):
        return "Other specific operational/event window"
    return val


def parse_channels_homologated(channels: str, channel_transition: str, tactics: str) -> tuple[str, str]:
    """Extract canonical (initial_channel, next_channels) pair per V2.1 coding semantics."""
    parts = [p.strip() for p in channels.split(">")]
    init_raw = parts[0]

    if _has_any(init_raw, [r"\bsearch engine\b", r"\bseo\b", r"\bmalvertising\b"]):
        init = "Search engine / Malvertising"
    elif _has_any(init_raw, [r"\bwebform\b"]):
        init = "Webform"
    elif _has_any(init_raw, [r"\bmessaging app\b"]):
        init = "Messaging app"
    elif _has_any(init_raw, [r"\bsms\b", r"\btext message\b"]):
        init = "SMS / Text"
    elif _has_any(init_raw, [r"\bnetwork edge\b", r"\bcaptive portal\b"]):
        init = "Network edge / Captive portal"
    elif _has_any(init_raw, [r"\bemail\b"]):
        init = "Email"
    else:
        init = init_raw

    if channel_transition == "None (single channel throughout)":
        return init, "None (single channel)"
    if channel_transition == "Different email thread/domain":
        return init, "Email (different thread/domain)"

    rest = " > ".join(parts[1:])
    if not rest:
        return init, "None (single channel)"

    if _has_any(rest, [r"\bqr\b", r"\bmobile device\b", r"\bwhatsapp web\b"]) or _has_any(
        tactics, [r"\bquishing\b", r"\bqr code\b"]
    ):
        return init, "Mobile / QR code -> Web portal"
    if _has_any(rest, [r"\bclickfix\b", r"\bwindows run\b", r"\bmshta\b"]) or _has_any(
        tactics, [r"\bclickfix\b"]
    ):
        return init, "Web lure -> Local OS command (ClickFix)"
    if _has_any(rest, [r"\bgithub\b", r"\bide\b", r"\bvisual studio\b"]):
        return init, "Code repository / IDE"
    if _has_any(rest, [r"\bhr saas\b", r"\bworkday\b"]):
        return init, "HR SaaS portal"
    if _has_any(
        rest,
        [
            r"\bfake login\b",
            r"\bcredential",
            r"\bspoofed\b",
            r"\baitm\b",
            r"\bsign-in\b",
            r"\bsalesforce\b",
            r"\bgoogle docs\b",
            r"\bdropbox\b",
            r"\bcanva\b",
        ],
    ):
        return init, "Web / Cloud lure -> Fake login page"
    if _has_any(
        rest,
        [
            r"\bzip\b",
            r"\brar\b",
            r"\blnk\b",
            r"\bmsi\b",
            r"\bmacro\b",
            r"\bchm\b",
            r"\bexecutable\b",
            r"\bpayload\b",
            r"\bxls\b",
            r"\bdocsend\b",
            r"\bcaptive portal\b",
            r"\bcommand prompt\b",
        ],
    ):
        return init, "Attachment / Download -> Local payload"
    if _has_any(rest, [r"\bcorporate email\b"]):
        return init, "Corporate email"
    return init, rest


def homologate_role(role_impersonated: str) -> str:
    s = role_impersonated.strip()
    if s.lower() == "not specified in the report":
        return "Not specified"

    # Explicit dual impersonation: internal executive + external vendor (exclude "vendor executives" like CMP-0035)
    is_vendor_internal_exec = _has_any(s, [r"\bvendor'?s?\b.*\bexecutives?\b", r"\bvendor executives?\b"])
    if (
        not is_vendor_internal_exec
        and _has_any(s, [r"\bexecutive\b", r"\bceo\b", r"\bcfo\b"])
        and _has_any(s, [r"\bvendor\b", r"\blinkedin\b", r"\bzoominfo\b", r"\beversheds\b"])
    ):
        return "Internal executive + External vendor (dual)"

    if _has_any(
        s,
        [
            r"\bvendor\b",
            r"\bsupplier\b",
            r"\bmanufactur",
            r"\bconstruction equipment\b",
            r"\bplusmy\b",
            r"\bbaker & mckenzie\b",
            r"\bbyron epp\b",
            r"\bpkoh\b",
            r"\bduffy\b",
            r"\btrusted partner\b",
            r"\bsales manager\b",
            r"\bdirector of operations\b",
            r"\bdirector of business development\b",
            r"\btrusted organization\b",
            r"\baccounts receivable\b",
        ],
    ):
        return "External vendor / Business partner"

    if _has_any(
        s,
        [
            r"\bhr\b",
            r"\bhuman resources\b",
            r"\bpayroll\b",
            r"\bsalary\b",
            r"\buniversity president\b",
            r"\binternal administrative\b",
        ],
    ):
        return "Internal HR / Payroll / Admin"

    if _has_any(s, [r"\bexecutive\b", r"\bceo\b", r"\bcfo\b", r"\bsenior vice president\b"]):
        return "Internal executive (C-suite / VP)"

    if _has_any(
        s,
        [
            r"\bit\b",
            r"\bservice desk\b",
            r"\brelay tracking\b",
            r"\bsystem coordinator\b",
            r"\bpassword administrator\b",
            r"\binternal automated system\b",
        ],
    ):
        return "Internal IT / Automated system"

    if _has_any(s, [r"\baccounting\b"]):
        return "Internal finance / Accounting"

    if _has_any(
        s,
        [
            r"\bgovernment\b",
            r"\bembassy\b",
            r"\bforeign advisor\b",
            r"\bdiplomat\b",
            r"\bsbu\b",
            r"\bpublic safety\b",
            r"\bwhite house\b",
            r"\bworld bank\b",
            r"\bambassador\b",
            r"\bsecond secretary\b",
            r"\bdirector of research\b",
            r"\bfpri\b",
            r"\bpew\b",
            r"\bphysicist\b",
            r"\bisw\b",
            r"\bthink tank\b",
            r"\bcardiothoracic\b",
            r"\bnature biotechnology\b",
            r"\banthropic\b",
            r"\bprominent person\b",
        ],
    ):
        return "Government / Diplomatic / Policy-Academic authority"

    if s.lower() == "employee":
        return "Internal employee"

    return "External brand / Service / Organization"


def homologate_pretext(pretext: str) -> str:
    s = pretext.strip()
    if s.lower() == "not specified in the report":
        return "Not specified"

    if _has_any(s, [r"\baging report\b", r"\ba/r data\b", r"\bfinancial statements\b"]):
        return "Financial report / Accounting review"

    if _has_any(
        s,
        [
            r"\bdirect deposit\b",
            r"\bpayroll\b",
            r"\bpay stub",
            r"\bpay slip",
            r"\bsalary\b",
            r"\bwage arrears\b",
            r"\bpayday\b",
            r"\bpay date\b",
            r"\bchanged bank",
            r"\bnew banking package\b",
            r"\bemployment has been immediately terminated\b",
            r"\bcompensation and benefits\b",
        ],
    ):
        if _has_any(s, [r"\bdirect deposit\b", r"\bchanged bank", r"\bnew banking package\b", r"\bpay stub", r"\bformer bank\b"]):
            return "Payroll / Direct deposit bank update"
        return "HR / Compensation / Employment notice"

    if _has_any(
        s,
        [
            r"\binvoice",
            r"\bfinal bill\b",
            r"\bpayoff\b",
            r"\boverdue\b",
            r"\bunpaid\b",
            r"\bbanking information\b",
            r"\bbanking details\b",
            r"\bbank account\b",
            r"\bbanking operations\b",
            r"\bcheck payments\b",
            r"\bphysical checks\b",
            r"\bach payment\b",
            r"\bbilling experience\b",
            r"\bpay a foreign vendor\b",
            r"\bpnd\b",
            r"\bpost no debit\b",
        ],
    ):
        if _has_any(s, [r"\bnew ach payment has been sent\b"]):
            return "Incoming payment / Financial notice"
        return "Invoice payment / Vendor banking change"

    if _has_any(s, [r"\bgift card"]):
        return "Executive gift card request"

    if _has_any(s, [r"\bcovid-19\b", r"\bvaccination\b", r"\bhealth advisories\b"]):
        return "Health / Compliance notice"

    if _has_any(s, [r"\bevacuation\b", r"\bartillery\b", r"\bshelling\b"]):
        return "Public safety / Crisis emergency notice"

    if _has_any(
        s,
        [
            r"\bit incident\b",
            r"\bticket\b",
            r"\bpassword has expired\b",
            r"\bserver error\b",
            r"\brestricted\b",
            r"\bpermits must be approved\b",
            r"\bsoftware update\b",
            r"\bmissing plugin\b",
            r"\bzero trust\b",
        ],
    ):
        return "IT / Security / System notification"

    if _has_any(
        s,
        [
            r"\bsharepoint\b",
            r"\bproposal\b",
            r"\bnda\b",
            r"\bfax document\b",
            r"\brfq\b",
            r"\bimportant documents\b",
            r"\binfrastructure development\b",
        ],
    ):
        return "Shared business document / Proposal / RFQ"

    if _has_any(
        s,
        [
            r"\barticle\b",
            r"\bpodcast\b",
            r"\bconference\b",
            r"\bsummit\b",
            r"\badvisory committee\b",
            r"\bwhatsapp group\b",
            r"\bquestionnaire\b",
            r"\bcollaboration\b",
            r"\bfeedback\b",
            r"\bmeeting\b",
            r"\bonline event\b",
            r"\bexpertise\b",
            r"\bnuclear weapons\b",
            r"\bhuman rights\b",
        ],
    ):
        return "Policy / Academic / Event consultation"

    if _has_any(s, [r"\bjob opportunity\b", r"\btechnical assessment\b"]):
        return "Recruitment / Technical assessment"

    if _has_any(s, [r"\bfree trial\b", r"\bsubscription\b", r"\bbooking\.com\b", r"\bguest review"]):
        return "Commercial / Booking / Subscription alert"

    raise ValueError(f"Unclassified pretext encountered: {s}")


def homologate_request(request_text: str, tactics_text: str) -> str:
    req = request_text.strip()

    if _has_any(req, [r"\bdirect deposit\b", r"\bpay stubs\b"]) and not _has_any(
        req, [r"\bcredential", r"\blogin\b", r"\bmfa\b"]
    ):
        return "Update payroll / direct deposit details"

    if _has_any(req, [r"\bgift card"]):
        return "Purchase gift cards & send codes"

    if _has_any(req, [r"\boutstanding payment information\b"]) and not _has_any(
        req, [r"\blogin\b", r"\blink\b"]
    ):
        return "Send sensitive financial / invoice data"

    if _has_any(
        req,
        [
            r"\bwire\b",
            r"\bach\b",
            r"\bremit\b",
            r"\bbanking details\b",
            r"\bbanking information\b",
            r"\bbank account\b",
            r"\bprocess payment\b",
            r"\bprocess a .*payment\b",
            r"\bprocess a payment\b",
            r"\bprocess and reroute\b",
            r"\bprocess the attached invoice\b",
            r"\bpay overdue invoices\b",
            r"\burgent payment\b",
            r"\bupdate internal records\b",
            r"\bensure a payment\b",
        ],
    ) and not _has_any(req, [r"\blogin\b", r"\bcredential", r"\bhtml file\b"]):
        return "Redirect / execute B2B payment or bank update"

    if _has_any(
        req,
        [
            r"\bclickfix\b",
            r"\bwindows run\b",
            r"\bcopy and paste\b",
            r"\bcopying and executing\b",
            r"\bpasting a malicious command\b",
        ],
    ) or _has_any(tactics_text, [r"\bclickfix\b"]):
        return "Execute manual command (ClickFix malware)"

    if _has_any(req, [r"\bqr code\b"]) or _has_any(tactics_text, [r"\bquishing\b", r"\bqr code\b"]):
        return "Scan QR code (credential / session capture)"

    if _has_any(req, [r"\bdevice code\b"]):
        return "Enter device code (session hijacking)"

    if _has_any(req, [r"\.exe\b", r"\badobeplugins\b"]):
        return "Open attachment / link delivering malware"

    if _has_any(
        req,
        [
            r"\bcredential",
            r"\blogin\b",
            r"\bsign-in\b",
            r"\bauthenticate\b",
            r"\bmfa\b",
            r"\bkeep current password\b",
            r"\brecover messages\b",
            r"\bfake microsoft\b",
            r"\bcredential-stealing html\b",
        ],
    ) or _has_any(tactics_text, [r"\bfake login\b", r"\badversary-in-the-middle\b"]):
        return "Open link / HTML & enter credentials (phishing/AiTM)"

    if _has_any(
        req,
        [
            r"\bmalware\b",
            r"\bmacro",
            r"\brdp\b",
            r"\blnk\b",
            r"\bzip\b",
            r"\brar\b",
            r"\barchive",
            r"\bchm\b",
            r"\bexcel\b",
            r"\btemplate injection\b",
            r"\bclone\b",
            r"\bexecute\b",
            r"\bdownload\b",
            r"\bclick the provided link\b",
            r"\bclick a malicious url\b",
            r"\bpassword-protected url\b",
            r"\bcontract form\b",
        ],
    ):
        return "Open attachment / link delivering malware"

    if _has_any(req, [r"\banswer intelligence\b", r"\bzoom meeting\b"]):
        return "Engage in conversation / elicit intelligence"

    raise ValueError(f"Unclassified request encountered: {req}")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _render_horizontal_bar_svg(
    *,
    title: str,
    subtitle: str,
    items: list[tuple[str, int, str]],
    denominator_n: int,
    output_path: Path,
    bar_color: str = "#2563eb",
    highlight_color: str = "#059669",
) -> None:
    width = 980
    left_margin = 370
    right_margin = 140
    top_margin = 84
    row_height = 38
    bottom_margin = 44
    height = top_margin + max(len(items), 1) * row_height + bottom_margin
    chart_w = width - left_margin - right_margin
    max_val = max((val for _label, val, _kind in items), default=1)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>'
        'text { font-family: "Segoe UI", Arial, sans-serif; fill: #172033; }'
        '.title { font-size: 18px; font-weight: 700; }'
        '.subtitle { font-size: 12px; fill: #475569; }'
        '.label { font-size: 12px; font-weight: 500; }'
        '.val { font-size: 12px; font-weight: 600; fill: #0f172a; }'
        '.axis { stroke: #cbd5e1; stroke-width: 1; }'
        '</style>',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="24" y="34" class="title">{xml_escape(title)}</text>',
        f'<text x="24" y="56" class="subtitle">{xml_escape(subtitle)}</text>',
        f'<line x1="{left_margin}" y1="{top_margin - 10}" x2="{left_margin}" y2="{height - bottom_margin + 6}" class="axis"/>',
    ]

    for idx, (label, val, kind) in enumerate(items):
        y = top_margin + idx * row_height
        pct = (val / denominator_n) * 100.0
        bar_w = max(2.0, (val / max_val) * chart_w)
        fill = highlight_color if kind == "highlight" else bar_color
        short_label = label if len(label) <= 52 else label[:49] + "..."
        lines.append(
            f'<text x="{left_margin - 12}" y="{y + 17}" text-anchor="end" class="label">{xml_escape(short_label)}</text>'
        )
        lines.append(
            f'<rect x="{left_margin}" y="{y + 3}" width="{bar_w:.1f}" height="22" rx="4" fill="{fill}"/>'
        )
        lines.append(
            f'<text x="{left_margin + bar_w + 8:.1f}" y="{y + 18}" class="val">{val}/{denominator_n} ({pct:.1f}%)</text>'
        )

    lines.append(
        f'<text x="24" y="{height - 14}" class="subtitle">Denominator: N = {denominator_n} frozen in-scope campaigns (OSP Campaign Atlas V2.1)</text>'
    )
    lines.append("</svg>")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def run_analysis() -> dict[str, Any]:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    rows, frozen_sha256 = load_frozen_campaigns()
    scope_check = verify_in_scope(rows)
    n_total = len(rows)

    # 1. Single-value basic counts (always keeping N visible)
    univariate_specs = [
        ("attack_classification_family", lambda r: attack_classification_family(r["attack_classification"])),
        ("attack_classification_detailed", lambda r: r["attack_classification"]),
        ("channel_transition", lambda r: r["channel_transition"]),
        ("case_source_type", lambda r: r["case_source_type"]),
        ("campaign_specificity", lambda r: r["campaign_specificity"]),
        ("publisher", lambda r: r["publisher"]),
        ("publisher_type", lambda r: r["publisher_type"]),
        ("outcome", lambda r: r["outcome"]),
        ("timing_grouped", lambda r: timing_grouped(r["timing"])),
        ("timing_detailed", lambda r: r["timing"]),
        ("coder", lambda r: r["coder"]),
        ("publication_year", lambda r: r["publication_date"][:4]),
    ]

    basic_count_rows: list[dict[str, Any]] = []
    basic_counts_by_var: dict[str, list[dict[str, Any]]] = {}
    for var_name, extractor in univariate_specs:
        counts = Counter(extractor(r) for r in rows)
        ordered = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
        var_list: list[dict[str, Any]] = []
        for cat, cnt in ordered:
            pct = round((cnt / n_total) * 100.0, 1)
            entry = {
                "variable": var_name,
                "category": cat,
                "count": cnt,
                "denominator_n": n_total,
                "percentage": pct,
            }
            basic_count_rows.append(entry)
            var_list.append(entry)
        basic_counts_by_var[var_name] = var_list

    _write_csv(
        OUTPUTS_DIR / "basic_counts.csv",
        ["variable", "category", "count", "denominator_n", "percentage"],
        basic_count_rows,
    )

    # 2. Multi-value counts via explode_multivalue()
    multi_specs = [
        ("tactics_grouped", "tactics", normalize_tactic),
        ("tactics_detailed", "tactics", None),
        ("persuasion_principles_grouped", "persuasion_principles", normalize_persuasion),
        ("persuasion_principles_detailed", "persuasion_principles", None),
    ]

    multivalue_rows: list[dict[str, Any]] = []
    multi_counts_by_var: dict[str, dict[str, Any]] = {}
    for var_name, source_col, normalizer in multi_specs:
        exploded = explode_multivalue(rows, source_col, normalizer=normalizer)
        counts = Counter(item["label"] for item in exploded)
        ordered = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
        sum_pct = round(sum((cnt / n_total) * 100.0 for _, cnt in ordered), 1)
        items_list: list[dict[str, Any]] = []
        for label, cnt in ordered:
            pct = round((cnt / n_total) * 100.0, 1)
            entry = {
                "variable": var_name,
                "category": label,
                "campaign_mentions": cnt,
                "denominator_n": n_total,
                "pct_of_campaigns": pct,
                "total_exploded_rows": len(exploded),
            }
            multivalue_rows.append(entry)
            items_list.append(entry)
        multi_counts_by_var[var_name] = {
            "total_mentions": len(exploded),
            "avg_per_campaign": round(len(exploded) / n_total, 2),
            "sum_of_percentages": sum_pct,
            "items": items_list,
        }

    _write_csv(
        OUTPUTS_DIR / "multivalue_counts.csv",
        [
            "variable",
            "category",
            "campaign_mentions",
            "denominator_n",
            "pct_of_campaigns",
            "total_exploded_rows",
        ],
        multivalue_rows,
    )

    # 2b. Explicit RQ1 & RQ2 Synthesis:
    # RQ1: Which persuasion principles predominate in OSP campaigns, and how do they vary by classification?
    # RQ2: Which tactics appear most frequently, and how do they combine within a single campaign?
    class_order = [
        "Pure BEC (Impersonation + Fraud)",
        "Pure Spear Phishing (Targeted lure + Impersonation)",
        "Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM)",
    ]
    rows_by_class: dict[str, list[dict[str, str]]] = {cls: [] for cls in class_order}
    for r in rows:
        cls_fam = attack_classification_family(r["attack_classification"])
        rows_by_class.setdefault(cls_fam, []).append(r)

    class_pers_counters: dict[str, Counter[str]] = {}
    for cls_fam, cls_rows in rows_by_class.items():
        exp_cls = explode_multivalue(cls_rows, "persuasion_principles", normalizer=normalize_persuasion)
        class_pers_counters[cls_fam] = Counter(item["label"] for item in exp_cls)

    n_bec = len(rows_by_class[class_order[0]])
    n_sp = len(rows_by_class[class_order[1]])
    n_hyb = len(rows_by_class[class_order[2]])

    rq1_by_class_rows: list[dict[str, Any]] = []
    for item in multi_counts_by_var["persuasion_principles_grouped"]["items"]:
        principle = item["category"]
        g_cnt = item["campaign_mentions"]
        g_pct = item["pct_of_campaigns"]
        bec_cnt = class_pers_counters[class_order[0]].get(principle, 0)
        sp_cnt = class_pers_counters[class_order[1]].get(principle, 0)
        hyb_cnt = class_pers_counters[class_order[2]].get(principle, 0)
        rq1_by_class_rows.append(
            {
                "persuasion_principle": principle,
                "global_count": g_cnt,
                "global_n": n_total,
                "global_pct": g_pct,
                "pure_bec_count": bec_cnt,
                "pure_bec_n": n_bec,
                "pure_bec_pct": round((bec_cnt / n_bec) * 100.0, 1) if n_bec else 0.0,
                "pure_spear_phishing_count": sp_cnt,
                "pure_spear_phishing_n": n_sp,
                "pure_spear_phishing_pct": round((sp_cnt / n_sp) * 100.0, 1) if n_sp else 0.0,
                "hybrid_count": hyb_cnt,
                "hybrid_n": n_hyb,
                "hybrid_pct": round((hyb_cnt / n_hyb) * 100.0, 1) if n_hyb else 0.0,
            }
        )

    _write_csv(
        OUTPUTS_DIR / "rq1_persuasion_by_classification.csv",
        [
            "persuasion_principle",
            "global_count",
            "global_n",
            "global_pct",
            "pure_bec_count",
            "pure_bec_n",
            "pure_bec_pct",
            "pure_spear_phishing_count",
            "pure_spear_phishing_n",
            "pure_spear_phishing_pct",
            "hybrid_count",
            "hybrid_n",
            "hybrid_pct",
        ],
        rq1_by_class_rows,
    )

    persuasion_set_counter: Counter[tuple[str, ...]] = Counter()
    for r in rows:
        p_set = tuple(sorted({normalize_persuasion(x) for x in split_multivalue(r.get("persuasion_principles", ""))}))
        persuasion_set_counter[p_set] += 1

    rq1_persuasion_combinations = [
        {
            "combination": " + ".join(combo),
            "size": len(combo),
            "count": cnt,
            "denominator_n": n_total,
            "pct_of_campaigns": round((cnt / n_total) * 100.0, 1),
        }
        for combo, cnt in sorted(persuasion_set_counter.items(), key=lambda x: (-x[1], x[0]))
    ]

    tactic_sets_per_row: list[tuple[str, ...]] = []
    for r in rows:
        t_set = tuple(sorted({normalize_tactic(x) for x in split_multivalue(r.get("tactics", ""))}))
        tactic_sets_per_row.append(t_set)

    tactic_size_counts = Counter(len(s) for s in tactic_sets_per_row)
    rq2_tactics_per_campaign = [
        {
            "tactics_count_in_campaign": k,
            "campaigns_count": tactic_size_counts[k],
            "denominator_n": n_total,
            "pct_of_campaigns": round((tactic_size_counts[k] / n_total) * 100.0, 1),
        }
        for k in sorted(tactic_size_counts)
    ]
    multi_tactic_campaigns = sum(cnt for k, cnt in tactic_size_counts.items() if k >= 2)
    multi_tactic_pct = round((multi_tactic_campaigns / n_total) * 100.0, 1)

    pair_counter: Counter[tuple[str, str]] = Counter()
    triple_counter: Counter[tuple[str, str, str]] = Counter()
    for t_set in tactic_sets_per_row:
        for pair in itertools.combinations(t_set, 2):
            pair_counter[pair] += 1
        for tri in itertools.combinations(t_set, 3):
            triple_counter[tri] += 1

    rq2_top_tactic_pairs = [
        {
            "rank": idx,
            "combination_type": "Pair (2 tactics)",
            "tactics_combination": f"{pair[0]} + {pair[1]}",
            "tactic_1": pair[0],
            "tactic_2": pair[1],
            "count": cnt,
            "denominator_n": n_total,
            "pct_of_campaigns": round((cnt / n_total) * 100.0, 1),
        }
        for idx, (pair, cnt) in enumerate(
            sorted(pair_counter.items(), key=lambda x: (-x[1], x[0]))[:12],
            start=1,
        )
    ]

    rq2_top_tactic_triples = [
        {
            "rank": idx,
            "combination_type": "Triple (3 tactics)",
            "tactics_combination": f"{tri[0]} + {tri[1]} + {tri[2]}",
            "tactic_1": tri[0],
            "tactic_2": tri[1],
            "tactic_3": tri[2],
            "count": cnt,
            "denominator_n": n_total,
            "pct_of_campaigns": round((cnt / n_total) * 100.0, 1),
        }
        for idx, (tri, cnt) in enumerate(
            sorted(triple_counter.items(), key=lambda x: (-x[1], x[0]))[:8],
            start=1,
        )
    ]

    rq2_tactics_by_classification: list[dict[str, Any]] = []
    for cls_fam in class_order:
        cls_rows = rows_by_class[cls_fam]
        cls_n = len(cls_rows)
        exp_t = explode_multivalue(cls_rows, "tactics", normalizer=normalize_tactic)
        t_counts = Counter(item["label"] for item in exp_t)
        top_cls_tactics = [
            {
                "tactic": tac,
                "count": cnt,
                "class_n": cls_n,
                "pct_within_class": round((cnt / cls_n) * 100.0, 1) if cls_n else 0.0,
            }
            for tac, cnt in sorted(t_counts.items(), key=lambda x: (-x[1], x[0]))[:6]
        ]
        rq2_tactics_by_classification.append(
            {
                "attack_classification_family": cls_fam,
                "class_n": cls_n,
                "total_tactic_mentions": len(exp_t),
                "avg_tactics_per_campaign": round(len(exp_t) / cls_n, 2) if cls_n else 0.0,
                "top_tactics": top_cls_tactics,
            }
        )

    rq2_csv_rows: list[dict[str, Any]] = []
    for item in rq2_tactics_per_campaign:
        rq2_csv_rows.append(
            {
                "section": "Tactics count per campaign",
                "label": f"{item['tactics_count_in_campaign']} tactic(s) in a single campaign",
                "count": item["campaigns_count"],
                "denominator_n": item["denominator_n"],
                "percentage": item["pct_of_campaigns"],
            }
        )
    for item in rq2_top_tactic_pairs:
        rq2_csv_rows.append(
            {
                "section": "Top pairwise tactic co-occurrence",
                "label": item["tactics_combination"],
                "count": item["count"],
                "denominator_n": item["denominator_n"],
                "percentage": item["pct_of_campaigns"],
            }
        )
    for item in rq2_top_tactic_triples:
        rq2_csv_rows.append(
            {
                "section": "Top 3-tactic co-occurrence (triples)",
                "label": item["tactics_combination"],
                "count": item["count"],
                "denominator_n": item["denominator_n"],
                "percentage": item["pct_of_campaigns"],
            }
        )

    _write_csv(
        OUTPUTS_DIR / "rq2_tactic_combinations.csv",
        ["section", "label", "count", "denominator_n", "percentage"],
        rq2_csv_rows,
    )

    # 3. Compute raw & homologated 5-variable signatures
    raw_sig_groups: dict[str, list[str]] = defaultdict(list)
    homolog_groups: dict[tuple[str, str, str, str, str], list[dict[str, str]]] = defaultdict(list)
    enriched_rows: list[dict[str, Any]] = []

    for row in rows:
        raw_parts = [
            row["channels"],
            row["channel_transition"],
            row["role_impersonated"],
            row["pretext"],
            row["request"],
        ]
        raw_sig = " -> ".join(raw_parts)
        raw_sig_groups[raw_sig].append(row["campaign_id"])

        init_ch, next_ch = parse_channels_homologated(
            row["channels"],
            row["channel_transition"],
            row["tactics"],
        )
        role_imp = homologate_role(row["role_impersonated"])
        pretext_cat = homologate_pretext(row["pretext"])
        request_cat = homologate_request(row["request"], row["tactics"])

        sig_tuple = (init_ch, next_ch, role_imp, pretext_cat, request_cat)
        enriched = {
            "campaign_id": row["campaign_id"],
            "campaign_name": row["campaign_name"],
            "attack_classification": row["attack_classification"],
            "sig_initial_channel": init_ch,
            "sig_next_channels": next_ch,
            "sig_role_impersonated": role_imp,
            "sig_pretext": pretext_cat,
            "sig_request": request_cat,
            "homologated_signature": " -> ".join(sig_tuple),
            "raw_signature": raw_sig,
            "tactics": row["tactics"],
            "persuasion_principles": row["persuasion_principles"],
            "outcome": row["outcome"],
            "timing": row["timing"],
        }
        enriched_rows.append(enriched)
        homolog_groups[sig_tuple].append(enriched)

    raw_freq_rows = [
        {
            "rank": idx,
            "raw_signature": sig,
            "count": len(ids),
            "denominator_n": n_total,
            "pct_of_campaigns": round((len(ids) / n_total) * 100.0, 1),
            "campaign_ids": ", ".join(ids),
        }
        for idx, (sig, ids) in enumerate(
            sorted(raw_sig_groups.items(), key=lambda x: (-len(x[1]), x[0])),
            start=1,
        )
    ]
    _write_csv(
        OUTPUTS_DIR / "signature_frequencies_raw.csv",
        ["rank", "raw_signature", "count", "denominator_n", "pct_of_campaigns", "campaign_ids"],
        raw_freq_rows,
    )

    sorted_homolog = sorted(homolog_groups.items(), key=lambda x: (-len(x[1]), x[0]))
    homolog_freq_rows: list[dict[str, Any]] = []
    template_assignment: dict[tuple[str, str, str, str, str], str] = {}
    templates_summary: list[dict[str, Any]] = []
    t_counter = 0

    for rank, (sig_tuple, members) in enumerate(sorted_homolog, start=1):
        cnt = len(members)
        pct = round((cnt / n_total) * 100.0, 1)
        if cnt >= TEMPLATE_THRESHOLD:
            t_counter += 1
            tpl_id = f"T{t_counter}"
            status = "CANONICAL_TEMPLATE"
        else:
            tpl_id = "OUTLIER"
            status = "NEAR_MISS_N2" if cnt == 2 else "SINGLETON_N1"

        template_assignment[sig_tuple] = tpl_id
        sig_str = " -> ".join(sig_tuple)
        member_ids = [m["campaign_id"] for m in members]

        homolog_freq_rows.append(
            {
                "rank": rank,
                "template_id": tpl_id,
                "status": status,
                "initial_channel": sig_tuple[0],
                "next_channels": sig_tuple[1],
                "role_impersonated": sig_tuple[2],
                "pretext": sig_tuple[3],
                "request": sig_tuple[4],
                "homologated_signature": sig_str,
                "count": cnt,
                "denominator_n": n_total,
                "pct_of_campaigns": pct,
                "campaign_ids": ", ".join(member_ids),
            }
        )

        if cnt >= TEMPLATE_THRESHOLD:
            tactics_exp = Counter(
                norm_t
                for m in members
                for norm_t in {normalize_tactic(t) for t in split_multivalue(m["tactics"])}
            )
            pers_exp = Counter(
                norm_p
                for m in members
                for norm_p in {normalize_persuasion(p) for p in split_multivalue(m["persuasion_principles"])}
            )
            cls_counts = Counter(attack_classification_family(m["attack_classification"]) for m in members)
            templates_summary.append(
                {
                    "template_id": tpl_id,
                    "title": TEMPLATE_TITLES.get(tpl_id, sig_str),
                    "count": cnt,
                    "denominator_n": n_total,
                    "pct": pct,
                    "signature": {
                        "initial_channel": sig_tuple[0],
                        "next_channels": sig_tuple[1],
                        "role_impersonated": sig_tuple[2],
                        "pretext": sig_tuple[3],
                        "request": sig_tuple[4],
                    },
                    "homologated_signature": sig_str,
                    "campaign_ids": member_ids,
                    "attack_classifications": dict(cls_counts),
                    "top_tactics": tactics_exp.most_common(),
                    "top_persuasion_principles": pers_exp.most_common(),
                }
            )

    _write_csv(
        OUTPUTS_DIR / "signature_frequencies_homologated.csv",
        [
            "rank",
            "template_id",
            "status",
            "initial_channel",
            "next_channels",
            "role_impersonated",
            "pretext",
            "request",
            "homologated_signature",
            "count",
            "denominator_n",
            "pct_of_campaigns",
            "campaign_ids",
        ],
        homolog_freq_rows,
    )

    outliers_rows: list[dict[str, Any]] = []
    for er in enriched_rows:
        sig_tuple = (
            er["sig_initial_channel"],
            er["sig_next_channels"],
            er["sig_role_impersonated"],
            er["sig_pretext"],
            er["sig_request"],
        )
        tpl_id = template_assignment[sig_tuple]
        grp_size = len(homolog_groups[sig_tuple])
        er["template_id"] = tpl_id
        er["signature_group_count"] = grp_size
        if tpl_id == "OUTLIER":
            outliers_rows.append(
                {
                    "campaign_id": er["campaign_id"],
                    "campaign_name": er["campaign_name"],
                    "signature_group_count": grp_size,
                    "initial_channel": er["sig_initial_channel"],
                    "next_channels": er["sig_next_channels"],
                    "role_impersonated": er["sig_role_impersonated"],
                    "pretext": er["sig_pretext"],
                    "request": er["sig_request"],
                    "homologated_signature": er["homologated_signature"],
                    "why_not_canonical": (
                        "Near-miss recurrent variant (n=2, below threshold n>=3)"
                        if grp_size == 2
                        else "Unique single-campaign variant (n=1, below threshold n>=3)"
                    ),
                }
            )

    _write_csv(
        OUTPUTS_DIR / "campaigns_with_signatures.csv",
        [
            "campaign_id",
            "campaign_name",
            "template_id",
            "signature_group_count",
            "attack_classification",
            "sig_initial_channel",
            "sig_next_channels",
            "sig_role_impersonated",
            "sig_pretext",
            "sig_request",
            "homologated_signature",
            "raw_signature",
            "tactics",
            "persuasion_principles",
            "outcome",
            "timing",
        ],
        enriched_rows,
    )

    _write_csv(
        OUTPUTS_DIR / "outliers_non_template_campaigns.csv",
        [
            "campaign_id",
            "campaign_name",
            "signature_group_count",
            "initial_channel",
            "next_channels",
            "role_impersonated",
            "pretext",
            "request",
            "homologated_signature",
            "why_not_canonical",
        ],
        outliers_rows,
    )

    covered_count = sum(t["count"] for t in templates_summary)
    outliers_count = n_total - covered_count

    # 4. Markdown Reports
    md_basic = [
        "# Week 11 — Basic Univariate & Multi-Value Counts (OSP Campaign Atlas)",
        "",
        f"- **Frozen Dataset:** `data/dataset_v1_FROZEN.csv` (read-only)",
        f"- **SHA-256:** `{frozen_sha256}`",
        f"- **Denominator:** `N = {n_total}` in-scope campaigns (Exclusion Log records strictly excluded)",
        "",
        "## 1. Univariate Distributions (N = 69)",
        "",
    ]
    for var_name, _extractor in univariate_specs:
        md_basic.append(f"### `{var_name}` (N = {n_total})")
        md_basic.append("")
        md_basic.append("| Category | Count ($n$) | Percentage ($n/N$) |")
        md_basic.append("| --- | ---: | ---: |")
        for entry in basic_counts_by_var[var_name]:
            md_basic.append(
                f"| {entry['category']} | {entry['count']} / {n_total} | {entry['percentage']:.1f}% |"
            )
        md_basic.append("")

    md_basic.extend(
        [
            "## 2. Multi-Value Variables via `explode()` (Percentages Can Exceed 100%)",
            "",
            "> **Methodological Note:** Because a single campaign often combines multiple MITRE/coding tactics or multiple Cialdini persuasion principles, each cell was split with `explode()` (`explode_multivalue`). Percentages report the proportion of the `N = 69` campaigns exhibiting each technique; therefore, column totals exceed 100%.",
            "",
        ]
    )
    for var_name, _src, _norm in multi_specs:
        info = multi_counts_by_var[var_name]
        md_basic.append(
            f"### `{var_name}` — {info['total_mentions']} total tags across N = {n_total} campaigns "
            f"(avg {info['avg_per_campaign']} per campaign, percentage sum = {info['sum_of_percentages']:.1f}%)"
        )
        md_basic.append("")
        md_basic.append("| Category | Campaigns ($n$) | % of N = 69 |")
        md_basic.append("| --- | ---: | ---: |")
        for item in info["items"]:
            md_basic.append(
                f"| {item['category']} | {item['campaign_mentions']} / {n_total} | {item['pct_of_campaigns']:.1f}% |"
            )
        md_basic.append("")

    md_basic.extend(
        [
            "## 3. Answering RQ1: Persuasion Principles by Attack Classification & Co-occurrence",
            "",
            "> **RQ1:** *Which persuasion principles predominate in OSP campaigns, and how do they vary by classification (Pure BEC, Pure Spear Phishing, Hybrid)?*",
            "",
            "| Persuasion Principle (`grouped`) | Global ($N = 69$) | Pure BEC ($n = 19$) | Pure Spear Phishing ($n = 31$) | Hybrid Campaign ($n = 19$) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for r_rq1 in rq1_by_class_rows:
        md_basic.append(
            f"| {r_rq1['persuasion_principle']} | {r_rq1['global_count']}/{r_rq1['global_n']} ({r_rq1['global_pct']:.1f}%) | "
            f"{r_rq1['pure_bec_count']}/{r_rq1['pure_bec_n']} ({r_rq1['pure_bec_pct']:.1f}%) | "
            f"{r_rq1['pure_spear_phishing_count']}/{r_rq1['pure_spear_phishing_n']} ({r_rq1['pure_spear_phishing_pct']:.1f}%) | "
            f"{r_rq1['hybrid_count']}/{r_rq1['hybrid_n']} ({r_rq1['hybrid_pct']:.1f}%) |"
        )
    md_basic.extend(
        [
            "",
            "### Top Co-Occurring Persuasion Principle Sets Within a Single Campaign ($N = 69$)",
            "",
            "| Persuasion Principle Set | Campaigns ($n / 69$) | Percentage |",
            "| --- | ---: | ---: |",
        ]
    )
    for combo_row in rq1_persuasion_combinations[:8]:
        md_basic.append(
            f"| `{combo_row['combination']}` | {combo_row['count']} / {n_total} | {combo_row['pct_of_campaigns']:.1f}% |"
        )
    md_basic.extend(
        [
            "",
            "## 4. Answering RQ2: Tactic Co-occurrence & Combinations Within a Single Campaign",
            "",
            "> **RQ2:** *Which tactics appear most frequently, and how do they combine within a single campaign?*",
            "",
            f"- **Multi-tactic prevalence:** **{multi_tactic_campaigns} / {n_total} ({multi_tactic_pct:.1f}%)** campaigns combine **2 or more tactics** simultaneously.",
            "",
            "### 4.1 Number of Tactics Combined per Campaign ($N = 69$)",
            "",
            "| Tactics per Campaign ($k$) | Campaigns ($n / 69$) | Percentage |",
            "| ---: | ---: | ---: |",
        ]
    )
    for item in rq2_tactics_per_campaign:
        md_basic.append(
            f"| {item['tactics_count_in_campaign']} | {item['campaigns_count']} / {n_total} | {item['pct_of_campaigns']:.1f}% |"
        )
    md_basic.extend(
        [
            "",
            "### 4.2 Tactic Density by Attack Classification Family",
            "",
            "| Attack Classification Family | Campaigns ($n$) | Total Tactic Mentions | Avg Tactics / Campaign | Top 3 Dominant Tactics Within Family |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
    )
    for cls_info in rq2_tactics_by_classification:
        top3_str = ", ".join(
            f"`{t['tactic']}` ({t['count']}/{cls_info['class_n']}, {t['pct_within_class']:.1f}%)"
            for t in cls_info["top_tactics"][:3]
        )
        md_basic.append(
            f"| {cls_info['attack_classification_family']} | {cls_info['class_n']} | "
            f"{cls_info['total_tactic_mentions']} | **{cls_info['avg_tactics_per_campaign']:.2f}** | {top3_str} |"
        )
    md_basic.extend(
        [
            "",
            "### 4.3 Top Pairwise Tactic Combinations Within a Single Campaign ($N = 69$)",
            "",
            "| Rank | Co-Occurring Tactic Pair $(t_i + t_j)$ | Campaigns ($n / 69$) | Percentage |",
            "| ---: | --- | ---: | ---: |",
        ]
    )
    for pair_row in rq2_top_tactic_pairs:
        md_basic.append(
            f"| {pair_row['rank']} | `{pair_row['tactics_combination']}` | {pair_row['count']} / {n_total} | {pair_row['pct_of_campaigns']:.1f}% |"
        )
    md_basic.extend(
        [
            "",
            "### 4.4 Top Three-Tactic Combinations (Triples) Within a Single Campaign ($N = 69$)",
            "",
            "| Rank | Co-Occurring Tactic Triple $(t_i + t_j + t_k)$ | Campaigns ($n / 69$) | Percentage |",
            "| ---: | --- | ---: | ---: |",
        ]
    )
    for tri_row in rq2_top_tactic_triples:
        md_basic.append(
            f"| {tri_row['rank']} | `{tri_row['tactics_combination']}` | {tri_row['count']} / {n_total} | {tri_row['pct_of_campaigns']:.1f}% |"
        )
    md_basic.append("")

    (OUTPUTS_DIR / "01_basic_counts_summary.md").write_text("\n".join(md_basic), encoding="utf-8")

    md_sigs = [
        "# Week 11 — 5-Variable Signatures, Homologation, Canonical Templates & Outliers",
        "",
        f"- **Denominator:** `N = {n_total}` in-scope campaigns",
        f"- **Pre-registered Threshold:** $n \\ge {TEMPLATE_THRESHOLD}$ campaigns (`log/decision_log.md`)",
        f"- **Canonical Templates Found (T1–T{len(templates_summary)}):** {len(templates_summary)} templates covering **{covered_count}/{n_total} ({covered_count / n_total * 100:.1f}%)** campaigns",
        f"- **Non-Template / Outlier Campaigns:** **{outliers_count}/{n_total} ({outliers_count / n_total * 100:.1f}%)** across {len(homolog_freq_rows) - len(templates_summary)} distinct signatures ($n = 2$ near-misses: {sum(1 for r in homolog_freq_rows if r['count'] == 2)}; $n = 1$ singletons: {sum(1 for r in homolog_freq_rows if r['count'] == 1)})",
        "",
        "## 1. Canonical Templates ($n \\ge 3$)",
        "",
        "| Template | Count | % of N=69 | Signature (`Initial -> Next -> Impersonated Role -> Pretext -> Request`) | Campaign IDs |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for tpl in templates_summary:
        md_sigs.append(
            f"| **{tpl['template_id']}** | {tpl['count']} / {n_total} | {tpl['pct']:.1f}% | `{tpl['homologated_signature']}` | {', '.join(tpl['campaign_ids'])} |"
        )
    md_sigs.extend(
        [
            "",
            "## 2. Campaigns Outside Canonical Templates (Outliers, $n < 3$)",
            "",
            "| Signature Count | Homologated Signature | Campaign IDs | Classification Note |",
            "| ---: | --- | --- | --- |",
        ]
    )
    for r in homolog_freq_rows:
        if r["template_id"] == "OUTLIER":
            md_sigs.append(
                f"| {r['count']} / {n_total} ({r['pct_of_campaigns']:.1f}%) | `{r['homologated_signature']}` | {r['campaign_ids']} | {r['status']} |"
            )
    (OUTPUTS_DIR / "02_signatures_and_grouping.md").write_text("\n".join(md_sigs), encoding="utf-8")

    # 5. Figures (SVG with explicit N = 69 denominator)
    _render_horizontal_bar_svg(
        title="Figure 1. Attack Classification Distribution (Frozen Dataset V1)",
        subtitle=f"Univariate counts across N = {n_total} in-scope OSP campaigns (Schema V2.1)",
        items=[
            (row["category"], row["count"], "highlight" if idx == 0 else "normal")
            for idx, row in enumerate(basic_counts_by_var["attack_classification_family"])
        ],
        denominator_n=n_total,
        output_path=FIGURES_DIR / "fig1_attack_classifications.svg",
    )

    top_tactics = [
        (f"[Tactic] {item['category']}", item["campaign_mentions"], "normal")
        for item in multi_counts_by_var["tactics_grouped"]["items"][:8]
    ]
    top_persuasion = [
        (f"[Persuasion] {item['category']}", item["campaign_mentions"], "highlight")
        for item in multi_counts_by_var["persuasion_principles_grouped"]["items"][:6]
    ]
    _render_horizontal_bar_svg(
        title="Figure 2. Exploded Tactics & Persuasion Principles (Percentages > 100%)",
        subtitle=f"Multi-value campaign prevalence via explode() across N = {n_total} campaigns",
        items=top_tactics + top_persuasion,
        denominator_n=n_total,
        output_path=FIGURES_DIR / "fig2_tactics_persuasion_exploded.svg",
    )

    near_miss_pair_cnt = sum(1 for r in homolog_freq_rows if r["count"] == 2)
    singleton_cnt = sum(1 for r in homolog_freq_rows if r["count"] == 1)

    tpl_chart_items = [
        (f"{tpl['template_id']}: {tpl['title'][:46]}", tpl["count"], "highlight")
        for tpl in templates_summary
    ]
    tpl_chart_items.append(
        (
            f"Near-miss clusters ({near_miss_pair_cnt} pairs with n=2 each)",
            sum(r["count"] for r in homolog_freq_rows if r["count"] == 2),
            "normal",
        )
    )
    tpl_chart_items.append(
        (
            f"Unique singletons ({singleton_cnt} signatures with n=1)",
            singleton_cnt,
            "normal",
        )
    )
    _render_horizontal_bar_svg(
        title=f"Figure 3. Canonical Templates (n >= {TEMPLATE_THRESHOLD}) vs. Non-Template Campaigns",
        subtitle=(
            f"{len(templates_summary)} canonical templates cover {covered_count}/{n_total} "
            f"campaigns ({covered_count/n_total*100:.1f}%); threshold n >= {TEMPLATE_THRESHOLD}"
        ),
        items=tpl_chart_items,
        denominator_n=n_total,
        output_path=FIGURES_DIR / "fig3_canonical_templates_coverage.svg",
    )

    summary = {
        "frozen_dataset": _portable_rel_path(FROZEN_CSV_PATH),
        "frozen_sha256": frozen_sha256,
        "scope_check": scope_check,
        "threshold": TEMPLATE_THRESHOLD,
        "univariate_counts": basic_counts_by_var,
        "multivalue_counts": multi_counts_by_var,
        "rq1_persuasion_by_classification": rq1_by_class_rows,
        "rq1_persuasion_combinations": rq1_persuasion_combinations,
        "rq2_multi_tactic_campaigns": multi_tactic_campaigns,
        "rq2_multi_tactic_pct": multi_tactic_pct,
        "rq2_tactics_per_campaign": rq2_tactics_per_campaign,
        "rq2_tactics_by_classification": rq2_tactics_by_classification,
        "rq2_top_tactic_pairs": rq2_top_tactic_pairs,
        "rq2_top_tactic_triples": rq2_top_tactic_triples,
        "raw_unique_signatures": len(raw_sig_groups),
        "homologated_unique_signatures": len(homolog_groups),
        "canonical_templates_count": len(templates_summary),
        "canonical_covered_campaigns": covered_count,
        "canonical_coverage_pct": round((covered_count / n_total) * 100.0, 1),
        "outliers_count": outliers_count,
        "outliers_pct": round((outliers_count / n_total) * 100.0, 1),
        "near_miss_n2_groups": [r for r in homolog_freq_rows if r["count"] == 2],
        "templates": templates_summary,
    }
    (OUTPUTS_DIR / "week11_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return summary


def main() -> None:
    global FROZEN_CSV_PATH, OUTPUTS_DIR, FIGURES_DIR, TEMPLATE_THRESHOLD

    parser = argparse.ArgumentParser(description="Run reproducible OSP Atlas canonical template analysis")
    parser.add_argument("--threshold", type=int, default=TEMPLATE_THRESHOLD, help="Minimum cluster count for canonical templates.")
    parser.add_argument("--frozen-csv", type=Path, default=FROZEN_CSV_PATH, help="Frozen input CSV path.")
    parser.add_argument("--outputs-dir", type=Path, default=OUTPUTS_DIR, help="Output directory for CSV/JSON/MD reports.")
    parser.add_argument("--figures-dir", type=Path, default=FIGURES_DIR, help="Output directory for SVG figures.")
    args = parser.parse_args()

    TEMPLATE_THRESHOLD = max(1, args.threshold)
    FROZEN_CSV_PATH = args.frozen_csv
    OUTPUTS_DIR = args.outputs_dir
    FIGURES_DIR = args.figures_dir

    summary = run_analysis()
    print(
        json.dumps(
            {
                "frozen_sha256": summary["frozen_sha256"],
                "scope_check": summary["scope_check"],
                "raw_unique_signatures": summary["raw_unique_signatures"],
                "homologated_unique_signatures": summary["homologated_unique_signatures"],
                "canonical_templates_count": summary["canonical_templates_count"],
                "canonical_covered_campaigns": summary["canonical_covered_campaigns"],
                "canonical_coverage_pct": summary["canonical_coverage_pct"],
                "outliers_count": summary["outliers_count"],
                "templates": [
                    {
                        "id": t["template_id"],
                        "count": t["count"],
                        "pct": t["pct"],
                        "campaigns": t["campaign_ids"],
                        "signature": t["homologated_signature"],
                    }
                    for t in summary["templates"]
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
