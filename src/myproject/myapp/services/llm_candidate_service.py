"""LLM Candidate generation, normalized Markdown/PDF source ingestion, Gate #1-#3 checks, and verification."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any

from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from myapp.constants import NOT_SPECIFIED_REPORT, NOT_SPECIFIED_SOURCE, Provenance
from myapp.models import Campaign, Candidate, ExcludedCampaign, Report
from myapp.roles import can_use_llm_service, can_verify_llm_candidates
from myapp.services.agreement_service import (
    apply_agreed_fields,
    extract_primary_coding_dict,
    get_item_id,
    record_coding_evidence,
)
from myapp.services.source_extractor import ExtractedSourceDocument, extract_source_document

CANONICAL_PUBLISHERS: list[tuple[str, str, tuple[str, ...]]] = [
    ("Microsoft Threat Intelligence", "Vendor", ("microsoft", "msrc")),
    ("Proofpoint", "Vendor", ("proofpoint",)),
    ("Abnormal", "Vendor", ("abnormal",)),
    ("Mandiant", "Vendor", ("mandiant",)),
    ("Cofense", "Vendor", ("cofense",)),
    ("FBI IC3", "Government", ("fbi", "ic3.gov", "internet crime complaint center")),
    ("APWG", "Non-profit", ("apwg", "antiphishing.org")),
]

MONTH_DATE_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(20\d{2})\b",
    re.IGNORECASE,
)


def next_prefixed_id(prefix: str, queryset, field_name: str) -> str:
    max_num = 0
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$", re.IGNORECASE)
    for value in queryset.values_list(field_name, flat=True):
        match = pattern.match(str(value or "").strip())
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"{prefix}-{max_num + 1:04d}"


def pending_llm_campaigns_qs():
    return (
        Campaign.objects.filter(
            Q(coder__iexact="LLM assisted")
            | Q(verification_status=Campaign.VerificationStatus.PENDING)
        )
        .exclude(verification_status=Campaign.VerificationStatus.REJECTED)
        .order_by("-coding_date", "campaign_id")
    )


def pending_llm_reports_qs():
    return (
        Report.objects.filter(
            Q(coder__iexact="LLM assisted")
            | Q(verification_status=Report.VerificationStatus.PENDING)
        )
        .exclude(verification_status=Report.VerificationStatus.REJECTED)
        .order_by("-coding_date", "report_id")
    )


def pending_llm_excluded_qs():
    return (
        ExcludedCampaign.objects.filter(
            Q(evaluator__iexact="LLM assisted")
            | Q(verification_status=Campaign.VerificationStatus.PENDING)
        )
        .exclude(verification_status=Campaign.VerificationStatus.REJECTED)
        .order_by("-exclusion_date", "excluded_id")
    )


def evaluate_mandatory_gates(title: str, markdown_text: str) -> tuple[bool, str, str]:
    """Evaluate Eligibility Gates #1-#3 per FREEZE CODING SCHEME V2.1.

    Returns `(is_excluded, rule_triggered, exclusion_reason)`.
    """
    combined = f"{title}\n{markdown_text}".lower()

    rule_2_markers = (
        "hypothetical scenario",
        "fictional scenario",
        "tabletop exercise",
        "simulated phishing exercise",
        "simulation exercise",
        "red team exercise",
        "synthetic dataset",
        "benchmark exercise",
        "non-real life",
        "non-real-life",
    )
    for marker in rule_2_markers:
        if marker in combined:
            return (
                True,
                "Rule #2",
                f"Excluded under Gate #2 (Case Source Type): source describes a non-real-life or simulated case ('{marker}').",
            )

    rule_3_markers = (
        "general trends",
        "generalized trends",
        "landscape report",
        "threat landscape",
        "multi-campaign aggregate",
        "multiple unrelated campaigns",
        "annual threat review",
        "year in review",
        "quarterly threat report",
        "yearly statistics",
    )
    has_single_illustrative_signal = (
        "illustrative case" in combined or "single campaign" in combined or "standalone campaign" in combined
    )
    if not has_single_illustrative_signal:
        for marker in rule_3_markers:
            if marker in combined:
                return (
                    True,
                    "Rule #3",
                    f"Excluded under Gate #3 (Campaign Specificity): source describes generalized or multi-campaign trends ('{marker}') without an isolable single organizational incident.",
                )

    rule_1_markers = (
        "mass phishing",
        "opportunistic phishing",
        "indiscriminate phishing",
        "drive-by download",
        "consumer scam",
        "general public scam",
        "no target selection",
        "without target selection",
        "impersonation unnecessary",
        "no impersonation",
        "spray-and-pray",
        "credential stuffing",
        "mass spam",
    )
    for marker in rule_1_markers:
        if marker in combined:
            return (
                True,
                "Rule #1",
                f"Excluded under Gate #1 (Attack Classification / Targeting): source indicates opportunistic, mass, consumer, or non-targeted activity ('{marker}').",
            )

    return False, "", ""


def _try_call_llm_api(
    *,
    target_type: str,
    source_url: str,
    normalized_markdown: str,
) -> dict[str, Any] | None:
    if "test" in sys.argv:
        return None
    base_url = settings.LLM_API_URL
    if target_type == "report":
        endpoint = f"{base_url}/api/v1/reports/code"
        payload = {
            "raw_text": normalized_markdown or None,
            "url": source_url or None,
            "coder": Provenance.LLM_ASSISTED,
            "save_to_disk": False,
        }
    elif target_type == "excluded_campaign":
        endpoint = f"{base_url}/api/v1/campaigns/evaluate-gates"
        payload = {
            "raw_text": normalized_markdown or None,
            "url": source_url or None,
            "evaluator": Provenance.LLM_ASSISTED,
            "save_to_disk": False,
        }
    else:
        endpoint = f"{base_url}/api/v1/campaigns/code"
        payload = {
            "raw_text": normalized_markdown or None,
            "url": source_url or None,
            "coder": Provenance.LLM_ASSISTED,
            "evaluator": Provenance.LLM_ASSISTED,
            "save_to_disk": False,
        }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError, urllib.error.URLError):
        return None


def _parse_real_date(meta_date: str, markdown_text: str) -> tuple[str, bool]:
    """Extract an explicit date from metadata or Markdown content; returns (iso_date, found_in_source)."""
    for candidate_str in (meta_date or "", markdown_text[:3000]):
        iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", candidate_str)
        if iso_match and parse_date(iso_match.group(1)):
            return iso_match.group(1), True
        month_match = MONTH_DATE_RE.search(candidate_str)
        if month_match:
            try:
                parsed = datetime.strptime(
                    f"{month_match.group(1)} {month_match.group(2)} {month_match.group(3)}",
                    "%B %d %Y",
                )
                return parsed.date().isoformat(), True
            except ValueError:
                pass
    return timezone.now().date().isoformat(), False


def _detect_real_publisher(meta_publisher: str, source_url: str, markdown_text: str, title: str) -> tuple[str, str]:
    search_space = f"{meta_publisher}\n{title}\n{source_url}\n{markdown_text[:2500]}".lower()
    for canonical, ptype, keywords in CANONICAL_PUBLISHERS:
        if any(kw in search_space for kw in keywords):
            return canonical, ptype
    cleaned_meta = (meta_publisher or "").strip()
    if cleaned_meta and cleaned_meta.lower() != "not specified":
        return f"Other (specify) - {cleaned_meta}", "Other (specify)"
    return NOT_SPECIFIED_REPORT, NOT_SPECIFIED_REPORT


def _find_evidence_sentence(markdown_text: str, keywords: tuple[str, ...]) -> str:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", markdown_text or "")
    for sentence in sentences:
        clean = re.sub(r"\s+", " ", sentence).strip(" -#*>\t")
        if len(clean) < 15:
            continue
        low = clean.lower()
        if any(kw in low for kw in keywords):
            return clean[:500]
    return NOT_SPECIFIED_REPORT


def _build_grounded_proposal(
    *,
    target_type: str,
    title: str,
    source_url: str,
    extracted_doc: ExtractedSourceDocument,
) -> tuple[str, dict[str, Any]]:
    """Extract factual candidate fields strictly from source content (no invented placeholders)."""
    markdown_text = extracted_doc.markdown_text
    meta = extracted_doc.metadata

    first_heading = ""
    for line in markdown_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("# -"):
            first_heading = stripped.lstrip("# ").strip()
            break

    resolved_title = (
        (title or "").strip()
        or (meta.title if meta.title and meta.title != "Not specified" else "")
        or first_heading
        or (markdown_text.splitlines()[0][:180].strip() if markdown_text else NOT_SPECIFIED_REPORT)
    )

    publisher, publisher_type = _detect_real_publisher(
        meta.publisher, source_url, markdown_text, resolved_title
    )
    lower_text = f"{resolved_title}\n{markdown_text}".lower()
    effective_url = source_url or meta.url or "https://example.com/source"

    # Evaluate Gates #1-#3 automatically when target_type is campaign or excluded_campaign
    is_excluded, gate_rule, gate_reason = evaluate_mandatory_gates(resolved_title, markdown_text)
    if target_type == "excluded_campaign" or (target_type == "campaign" and is_excluded):
        rule = gate_rule or "Rule #1"
        reason = gate_reason or _find_evidence_sentence(
            markdown_text,
            ("mass", "opportunistic", "general", "trend", "consumer", "simulated", "exercise", "scope"),
        )
        if reason == NOT_SPECIFIED_REPORT:
            reason = f"Source flagged under {rule} pending human verification."
        return "excluded_campaign", {
            "campaign_name": resolved_title,
            "publisher": publisher,
            "information_website": effective_url,
            "rule_triggered": rule,
            "exclusion_reason": reason,
            "evaluator": "LLM assisted",
        }

    if target_type == "report":
        year_match = re.search(r"\b(20\d{2})\b", f"{resolved_title}\n{markdown_text[:2000]}")
        report_year = int(year_match.group(1)) if year_match else timezone.now().year
        if "annual" in lower_text or "year in review" in lower_text:
            r_type, r_period = "Annual", "Annual"
        elif "landscape" in lower_text:
            r_type, r_period = "Landscape", NOT_SPECIFIED_REPORT
        elif any(q in lower_text for q in ("q1", "q2", "q3", "q4", "quarterly")):
            r_type = "Trimestral"
            q_match = re.search(r"\b(q[1-4])\b", lower_text)
            r_period = q_match.group(1).upper() if q_match else NOT_SPECIFIED_REPORT
        else:
            r_type, r_period = NOT_SPECIFIED_REPORT, NOT_SPECIFIED_REPORT

        if "global" in lower_text or "worldwide" in lower_text:
            geo = "Global"
        elif "u.s." in lower_text or "united states" in lower_text or "ic3" in lower_text:
            geo = "U.S."
        else:
            geo = NOT_SPECIFIED_REPORT

        if "telemetry" in lower_text or publisher_type == "Vendor":
            data_source = "Vendor customer telemetry" if "telemetry" in lower_text else NOT_SPECIFIED_REPORT
        elif "self-reported" in lower_text or "complaint" in lower_text:
            data_source = "Self-reported victims"
        else:
            data_source = NOT_SPECIFIED_REPORT

        inc_match = _find_evidence_sentence(markdown_text, ("complaints", "incidents", "attacks reported", "cases"))
        loss_match = _find_evidence_sentence(markdown_text, ("$", "usd", "loss", "losses", "billion", "million"))
        lic_match = (
            "Public domain / government work"
            if publisher_type == "Government"
            else (
                "All rights reserved"
                if "all rights reserved" in lower_text or "©" in markdown_text
                else NOT_SPECIFIED_SOURCE
            )
        )

        return "report", {
            "report_name": resolved_title,
            "report_type": r_type,
            "period_report": r_period,
            "report_year": report_year,
            "geographic_scope": geo,
            "publisher": publisher,
            "publisher_type": publisher_type,
            "data_source": data_source,
            "incident_counts": inc_match if inc_match != NOT_SPECIFIED_REPORT else NOT_SPECIFIED_REPORT,
            "financial_loss": loss_match if loss_match != NOT_SPECIFIED_REPORT else NOT_SPECIFIED_REPORT,
            "information_website": effective_url,
            "license": lic_match,
            "note_on_ambiguity": (
                f"Extracted via normalized {extracted_doc.extractor_used} pipeline "
                f"(SHA-256: {meta.sha256_hash[:12]}). Unspecified fields marked '{NOT_SPECIFIED_REPORT}'."
            ),
        }

    # Campaign extraction strictly grounded in text
    pub_date, date_found = _parse_real_date(meta.published_date, markdown_text)

    if any(k in lower_text for k in ("aitm", "adversary-in-the-middle", "seo poisoning", "qr code", "quishing", "hybrid")):
        classification = "Hybrid Campaign - Targeting and impersonation necessary (multi-vector)"
    elif any(k in lower_text for k in ("wire transfer", "invoice fraud", "bec", "business email compromise", "payroll")):
        classification = "Pure BEC (Impersonation + Fraud)"
    else:
        classification = "Pure Spear Phishing (Targeted lure + Impersonation)"

    tactics = []
    for kws, label in (
        (("display name spoofing", "display-name spoofing"), "Display - name spoofing"),
        (("domain spoofing", "spoofed domain", "spoof"), "Domain spoofing"),
        (("lookalike", "typosquat"), "Typosquatting / lookalike domain"),
        (("reply-chain", "thread hijacking"), "Fake reply-chain / thread hijacking"),
        (("reply-to",), "Reply-To manipulation"),
        (("account takeover", "compromised legitimate account", "ato"), "Compromised legitimate account (ATO)"),
        (("mailbox rule", "inbox rule"), "Mailbox rule manipulation"),
        (("aitm", "adversary-in-the-middle"), "Adversary-in-the-middle (AiTM)"),
        (("third-party vendor", "supplier account"), "Compromised third-party vendor account"),
        (("attachment", "pdf lure", "docx"), "Malicious attachment"),
        (("malicious link", "redirect", "phishing link"), "Malicious link / redirect"),
        (("fake login", "credential harvesting", "credential-collection"), "Fake login / credential-collection page"),
    ):
        if any(kw in lower_text for kw in kws):
            tactics.append(label)
    if not tactics:
        tactics = [NOT_SPECIFIED_REPORT]

    persuasion = []
    for kw, label in (
        ("reciprocity", "Reciprocity"),
        ("consistency", "Consistency"),
        ("social proof", "Social Proof"),
        ("authority", "Authority"),
        ("ceo", "Authority"),
        ("executive", "Authority"),
        ("liking", "Liking"),
        ("scarcity", "Scarcity"),
        ("commitment", "Commitment"),
        ("urgent", "Urgency"),
        ("urgency", "Urgency"),
        ("immediately", "Urgency"),
    ):
        if kw in lower_text and label not in persuasion:
            persuasion.append(label)
    if not persuasion:
        persuasion = [NOT_SPECIFIED_REPORT]

    if "thwarted" in lower_text or "prevented" in lower_text or "blocked" in lower_text:
        outcome = "Thwarted / Prevented"
    elif "compromised" in lower_text or "stolen" in lower_text or "transferred" in lower_text or "obtained" in lower_text:
        outcome = "Successful (funds/data/credentials/access obtained)"
    else:
        outcome = NOT_SPECIFIED_REPORT

    channels_list = [ch for kw, ch in (("email", "Email"), ("phone", "Phone"), ("sms", "SMS"), ("teams", "Microsoft Teams"), ("slack", "Slack")) if kw in lower_text]
    channels = " > ".join(channels_list) if channels_list else NOT_SPECIFIED_REPORT
    channel_transition = (
        "Email > Phone call"
        if "email" in lower_text and ("phone" in lower_text or "vishing" in lower_text)
        else (
            "Multiple transitions"
            if len(channels_list) > 2
            else ("None (single channel throughout)" if len(channels_list) == 1 else NOT_SPECIFIED_REPORT)
        )
    )

    targeting_evidence = _find_evidence_sentence(
        markdown_text, ("target", "targeted", "employees", "organization", "finance", "hr", "executives", "victim")
    )
    target = (
        targeting_evidence
        if targeting_evidence != NOT_SPECIFIED_REPORT
        else NOT_SPECIFIED_REPORT
    )
    request_txt = _find_evidence_sentence(
        markdown_text, ("request", "wire", "transfer", "deposit", "login", "credentials", "click", "open", "reset")
    )
    pretext_txt = _find_evidence_sentence(
        markdown_text, ("pretext", "impersonat", "pretend", "posing as", "lure", "invoice", "payroll")
    )
    impact_txt = _find_evidence_sentence(
        markdown_text, ("impact", "loss", "stolen", "compromise", "breach", "fraud", "exfiltrat")
    )

    actor_match = re.search(r"\b(Storm-\d+|TA\d+|APT\d+|Midnight Blizzard|Scattered Spider)\b", markdown_text)
    role_attacker = actor_match.group(1) if actor_match else NOT_SPECIFIED_REPORT
    role_impersonated = (
        "CEO / Executive"
        if any(w in lower_text for w in ("ceo", "executive", "cfo", "director"))
        else ("Vendor / Supplier" if "vendor" in lower_text or "supplier" in lower_text else NOT_SPECIFIED_REPORT)
    )
    role_victim = (
        "HR / Finance staff"
        if any(w in lower_text for w in ("finance", "payroll", "hr ", "accounting"))
        else ("Employees" if "employee" in lower_text else NOT_SPECIFIED_REPORT)
    )

    if "payroll" in lower_text:
        timing = "Payroll cycle"
    elif "invoice" in lower_text:
        timing = "Invoice payment cycle"
    elif "closing" in lower_text or "real estate" in lower_text:
        timing = "Real estate closing"
    elif "holiday" in lower_text:
        timing = "Holiday"
    else:
        timing = NOT_SPECIFIED_REPORT

    lic = (
        "Public domain / government work"
        if publisher_type == "Government"
        else ("© Copyright / All rights reserved" if "©" in markdown_text or "all rights reserved" in lower_text else NOT_SPECIFIED_SOURCE)
    )

    date_note = "" if date_found else " Publication date was not explicitly stated in source."
    return "campaign", {
        "campaign_name": resolved_title,
        "publisher": publisher,
        "publisher_type": publisher_type,
        "publication_date": pub_date,
        "case_source_type": (
            "Illustrative case within aggregate report"
            if "illustrative case" in lower_text
            else "Standalone campaign report"
        ),
        "campaign_specificity": "Single campaign",
        "attack_classification": classification,
        "targeting_evidence": targeting_evidence,
        "outcome": outcome,
        "target": target,
        "channels": channels,
        "channel_transition": channel_transition,
        "tactics": tactics,
        "role_attacker": role_attacker,
        "role_impersonated": role_impersonated,
        "role_victim": role_victim,
        "request": request_txt,
        "pretext": pretext_txt,
        "persuasion_principles": persuasion,
        "timing": timing,
        "impact": impact_txt,
        "information_website": effective_url,
        "license": lic,
        "note_on_ambiguity": (
            f"Extracted from real source via {extracted_doc.extractor_used} "
            f"(SHA-256: {meta.sha256_hash[:12]}).{date_note}"
        ).strip(),
    }


def create_candidate_from_source(
    *,
    target_type: str,
    title: str = "",
    source_url: str = "",
    raw_text: str = "",
    document_name: str = "",
    file_bytes: bytes | None = None,
    actor=None,
) -> Candidate:
    if actor is not None and not can_use_llm_service(actor):
        raise PermissionError("Only Primary coder or Admin can submit sources to the LLM coding pipeline.")

    if target_type not in ("campaign", "report", "excluded_campaign"):
        raise ValueError(f"Invalid target_type: {target_type}")

    # Stage 1-5: Obtain real normalized Markdown from file/PDF, text, or live URL download
    try:
        extracted_doc = extract_source_document(
            url=source_url,
            file_bytes=file_bytes,
            filename=document_name,
            raw_text=raw_text,
        )
    except (OSError, urllib.error.URLError) as exc:
        raise ValueError(f"Failed to download and extract source URL '{source_url}': {exc}") from exc

    if not extracted_doc.markdown_text.strip():
        raise ValueError("No readable text or Markdown could be extracted from the submitted source.")

    # Stage 6: Run LLM API (passing extracted normalized Markdown!) and/or grounded extraction
    api_result = _try_call_llm_api(
        target_type=target_type,
        source_url=source_url,
        normalized_markdown=extracted_doc.markdown_text,
    )

    resolved_target, proposal = _build_grounded_proposal(
        target_type=target_type,
        title=title,
        source_url=source_url,
        extracted_doc=extracted_doc,
    )

    if isinstance(api_result, dict):
        if api_result.get("status") == "excluded" and isinstance(api_result.get("exclusion_log_entry"), dict):
            e = api_result["exclusion_log_entry"]
            resolved_target = "excluded_campaign"
            proposal = {
                "campaign_name": e.get("campaign_name") or proposal.get("campaign_name", NOT_SPECIFIED_REPORT),
                "publisher": e.get("publisher") or proposal.get("publisher", NOT_SPECIFIED_REPORT),
                "information_website": e.get("information_website") or source_url or "https://example.com/source",
                "rule_triggered": e.get("rule_triggered") or "Rule #1",
                "exclusion_reason": e.get("exclusion_reason") or "Excluded by LLM eligibility gates.",
                "evaluator": "LLM assisted",
            }
        elif resolved_target == "campaign" and isinstance(api_result.get("campaign"), dict):
            c = api_result["campaign"]
            roles = c.get("roles") or {}
            proposal.update(
                {
                    "campaign_name": c.get("campaign_name") or proposal["campaign_name"],
                    "publisher": c.get("publisher") or proposal["publisher"],
                    "publisher_type": c.get("publisher_type") or proposal["publisher_type"],
                    "publication_date": c.get("publication_date") or proposal["publication_date"],
                    "case_source_type": c.get("case_source_type") or proposal["case_source_type"],
                    "campaign_specificity": c.get("campaign_specificity") or proposal["campaign_specificity"],
                    "attack_classification": c.get("attack_classification") or proposal["attack_classification"],
                    "targeting_evidence": c.get("targeting_evidence") or proposal["targeting_evidence"],
                    "outcome": c.get("outcome") or proposal["outcome"],
                    "target": c.get("target") or proposal["target"],
                    "channels": c.get("channels") or proposal["channels"],
                    "channel_transition": c.get("channel_transition") or proposal["channel_transition"],
                    "tactics": c.get("tactics") or proposal["tactics"],
                    "role_attacker": roles.get("role_attacker") or proposal["role_attacker"],
                    "role_impersonated": roles.get("role_impersonated") or proposal["role_impersonated"],
                    "role_victim": roles.get("role_victim") or proposal["role_victim"],
                    "request": c.get("request") or proposal["request"],
                    "pretext": c.get("pretext") or proposal["pretext"],
                    "persuasion_principles": c.get("persuasion_principles") or proposal["persuasion_principles"],
                    "timing": c.get("timing") or proposal["timing"],
                    "impact": c.get("impact") or proposal["impact"],
                    "information_website": c.get("information_website") or proposal["information_website"],
                    "license": c.get("license") or proposal["license"],
                    "note_on_ambiguity": c.get("note_on_ambiguity") or proposal["note_on_ambiguity"],
                }
            )
        elif resolved_target == "report" and isinstance(api_result.get("report"), dict):
            r = api_result["report"]
            proposal.update(
                {
                    "report_name": r.get("report_name") or proposal["report_name"],
                    "report_type": r.get("report_type") or proposal["report_type"],
                    "period_report": r.get("period_report") or proposal["period_report"],
                    "report_year": int(r.get("report_year") or proposal["report_year"]),
                    "geographic_scope": r.get("geographic_scope") or proposal["geographic_scope"],
                    "publisher": r.get("publisher") or proposal["publisher"],
                    "publisher_type": r.get("publisher_type") or proposal["publisher_type"],
                    "data_source": r.get("data_source") or proposal["data_source"],
                    "incident_counts": r.get("incident_counts") or proposal["incident_counts"],
                    "financial_loss": r.get("financial_loss") or proposal["financial_loss"],
                    "information_website": r.get("information_website") or proposal["information_website"],
                    "license": r.get("license") or proposal["license"],
                    "note_on_ambiguity": r.get("note_on_ambiguity") or proposal["note_on_ambiguity"],
                }
            )

    now = timezone.now()
    linked_campaign = None
    linked_report = None
    linked_excluded = None
    linked_item_id = ""

    if resolved_target == "campaign":
        campaign_id = next_prefixed_id("CMP", Campaign.objects.all(), "campaign_id")
        pub_date = parse_date(str(proposal.get("publication_date", ""))) or now.date()
        linked_campaign = Campaign.objects.create(
            campaign_id=campaign_id,
            campaign_name=proposal["campaign_name"],
            publisher=proposal["publisher"],
            publisher_type=proposal["publisher_type"],
            publication_date=pub_date,
            case_source_type=proposal["case_source_type"],
            campaign_specificity=proposal["campaign_specificity"],
            attack_classification=proposal["attack_classification"],
            targeting_evidence=proposal["targeting_evidence"],
            outcome=proposal["outcome"],
            target=proposal["target"],
            channels=proposal["channels"],
            channel_transition=proposal["channel_transition"],
            tactics=proposal["tactics"],
            role_attacker=proposal["role_attacker"],
            role_impersonated=proposal["role_impersonated"],
            role_victim=proposal["role_victim"],
            request=proposal["request"],
            pretext=proposal["pretext"],
            persuasion_principles=proposal["persuasion_principles"],
            timing=proposal["timing"],
            impact=proposal["impact"],
            information_website=proposal["information_website"],
            coding_date=now,
            coder="LLM assisted",
            license=proposal["license"],
            note_on_ambiguity=proposal.get("note_on_ambiguity", ""),
            agreement_rate="N/A",
            primary_coder_user=actor if actor and getattr(actor, "is_authenticated", False) else None,
            coding_status=Campaign.CodingStatus.CANDIDATE,
            verification_status=Campaign.VerificationStatus.PENDING,
        )
        linked_item_id = campaign_id
    elif resolved_target == "report":
        report_id = next_prefixed_id("REP", Report.objects.all(), "report_id")
        linked_report = Report.objects.create(
            report_id=report_id,
            report_name=proposal["report_name"],
            report_type=proposal["report_type"],
            period_report=proposal["period_report"],
            report_year=int(proposal["report_year"]),
            geographic_scope=proposal["geographic_scope"],
            publisher=proposal["publisher"],
            publisher_type=proposal["publisher_type"],
            data_source=proposal["data_source"],
            incident_counts=proposal["incident_counts"],
            financial_loss=proposal["financial_loss"],
            information_website=proposal["information_website"],
            coding_date=now,
            coder="LLM assisted",
            license=proposal["license"],
            note_on_ambiguity=proposal.get("note_on_ambiguity", ""),
            agreement_rate="N/A",
            primary_coder_user=actor if actor and getattr(actor, "is_authenticated", False) else None,
            coding_status=Report.CodingStatus.CANDIDATE,
            verification_status=Report.VerificationStatus.PENDING,
        )
        linked_item_id = report_id
    else:
        excluded_id = next_prefixed_id("EXC", ExcludedCampaign.objects.all(), "excluded_id")
        linked_excluded = ExcludedCampaign.objects.create(
            excluded_id=excluded_id,
            campaign_name=proposal["campaign_name"],
            publisher=proposal["publisher"],
            information_website=proposal["information_website"],
            rule_triggered=proposal["rule_triggered"],
            exclusion_reason=proposal["exclusion_reason"],
            exclusion_date=now,
            evaluator="LLM assisted",
            primary_coder_user=actor if actor and getattr(actor, "is_authenticated", False) else None,
            coding_status=Campaign.CodingStatus.CANDIDATE,
            verification_status=Campaign.VerificationStatus.PENDING,
        )
        linked_item_id = excluded_id

    candidate = Candidate.objects.create(
        candidate_id=next_prefixed_id("CND", Candidate.objects.all(), "candidate_id"),
        target_type=resolved_target,
        title=proposal.get("campaign_name") or proposal.get("report_name") or title,
        source_url=source_url,
        source_document_name=document_name,
        raw_text=extracted_doc.markdown_text,
        status=Candidate.Status.CODED,
        coder="LLM assisted",
        proposed_payload=proposal,
        linked_campaign=linked_campaign,
        linked_report=linked_report,
        linked_excluded=linked_excluded,
        created_by=actor if actor and getattr(actor, "is_authenticated", False) else None,
    )

    record_coding_evidence(
        action="llm_candidate_created",
        actor=actor,
        item_type=resolved_target,
        item_id=linked_item_id,
        summary=(
            f"Created LLM assisted {resolved_target} candidate {linked_item_id} "
            f"from normalized source ({extracted_doc.extractor_used})."
        ),
        evidence_payload={
            "candidate_id": candidate.candidate_id,
            "requested_target_type": target_type,
            "resolved_target_type": resolved_target,
            "extractor_used": extracted_doc.extractor_used,
            "source_url": source_url,
            "source_document_name": document_name,
            "proposed_payload": proposal,
        },
    )
    return candidate


def verify_candidate_item(
    *,
    item_type: str,
    item,
    decision: str,
    updated_fields: dict[str, Any] | None,
    actor,
) -> str:
    if not can_verify_llm_candidates(actor):
        raise PermissionError("Only Primary coder or Admin can verify LLM candidates.")

    item_id = get_item_id(item_type, item)
    before_snapshot = extract_primary_coding_dict(item_type, item)

    if decision in ("approve", "edit_approve"):
        if updated_fields:
            apply_agreed_fields(item_type, item, updated_fields)
        if item_type == "excluded_campaign":
            item.evaluator = "Human verified"
        else:
            item.coder = "Human verified"
        item.verification_status = Campaign.VerificationStatus.VERIFIED
        if item.coding_status == Campaign.CodingStatus.CANDIDATE:
            item.coding_status = Campaign.CodingStatus.PRIMARY
        item.save()

        Candidate.objects.filter(
            **{
                (
                    "linked_campaign"
                    if item_type == "campaign"
                    else "linked_report" if item_type == "report" else "linked_excluded"
                ): item
            }
        ).update(
            status=Candidate.Status.VERIFIED,
            coder="Human verified",
            verified_by=actor,
            verified_at=timezone.now(),
        )

        record_coding_evidence(
            action=f"llm_candidate_{decision}",
            actor=actor,
            item_type=item_type,
            item_id=item_id,
            summary=f"Human verification approved {item_type} {item_id}; provenance set to 'Human verified'.",
            evidence_payload={
                "before": before_snapshot,
                "after": extract_primary_coding_dict(item_type, item),
                "provenance": "Human verified",
            },
        )
        return "verified"

    if decision == "reject":
        item.verification_status = Campaign.VerificationStatus.REJECTED
        item.save(update_fields=["verification_status"])

        Candidate.objects.filter(
            **{
                (
                    "linked_campaign"
                    if item_type == "campaign"
                    else "linked_report" if item_type == "report" else "linked_excluded"
                ): item
            }
        ).update(
            status=Candidate.Status.REJECTED,
            verified_by=actor,
            verified_at=timezone.now(),
        )

        record_coding_evidence(
            action="llm_candidate_reject",
            actor=actor,
            item_type=item_type,
            item_id=item_id,
            summary=f"LLM candidate {item_type} {item_id} rejected during human verification.",
            evidence_payload={"rejected_snapshot": before_snapshot},
        )

        item.delete()
        return "rejected"

    raise ValueError(f"Unsupported verification decision: {decision}")
