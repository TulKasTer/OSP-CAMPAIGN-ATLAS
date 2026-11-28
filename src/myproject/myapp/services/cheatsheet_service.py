"""Coding scheme cheatsheet, canonical taxonomies, and per-variable help guidance."""

from __future__ import annotations

from typing import Any

CAMPAIGN_PUBLISHERS = [
    "Microsoft Threat Intelligence",
    "Proofpoint",
    "Abnormal",
    "Mandiant",
    "Cofense",
    "APWG",
    "FBI IC3",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

REPORT_PUBLISHERS = [
    "FBI IC3",
    "Microsoft",
    "Microsoft Threat Intelligence",
    "APWG",
    "Proofpoint",
    "Abnormal",
    "Mandiant",
    "Cofense",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

PUBLISHER_TYPES = [
    "Government",
    "Vendor",
    "Academic",
    "Non-profit",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

CASE_SOURCE_TYPES = [
    "Standalone campaign report",
    "Illustrative case within aggregate report",
    "Non-real life case (OUT OF SCOPE)",
]

CAMPAIGN_SPECIFICITY_VALUES = [
    "Single campaign",
    "Multi-Campaign aggregate / Generalized trend (OUT OF SCOPE)",
]

ATTACK_CLASSIFICATIONS = [
    "Pure BEC (Impersonation + Fraud)",
    "Pure Spear Phishing (Targeted lure + Impersonation)",
    "Hybrid Campaign - Targeting and impersonation necessary (other vector - specify)",
    "Impersonation unnecessary (OUT OF SCOPE)",
    "No target selection (OUT OF SCOPE)",
]

OUTCOMES = [
    "Successful (funds/data/credentials/access obtained)",
    "Thwarted / Prevented",
    "Partial",
    "Not specified in the report",
    "Conflicting (see note)",
]

CHANNEL_TRANSITIONS = [
    "None (single channel throughout)",
    "Email > Phone call",
    "Email > Messaging app",
    "Different email thread/domain",
    "Multiple transitions",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

TACTICS_TAXONOMY = [
    "Display - name spoofing",
    "Domain spoofing",
    "Typosquatting / lookalike domain",
    "Homoglyph domain spoofing",
    "Fake reply-chain / thread hijacking",
    "Reply-To manipulation",
    "Message encoding / obfuscation",
    "Compromised legitimate account (ATO)",
    "Mailbox rule manipulation",
    "Adversary-in-the-middle (AiTM)",
    "Compromised third-party vendor account",
    "Malicious attachment",
    "Malicious link / redirect",
    "Fake login / credential-collection page",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

PERSUASION_PRINCIPLES_TAXONOMY = [
    "Reciprocity",
    "Consistency",
    "Social Proof",
    "Authority",
    "Liking",
    "Scarcity",
    "Commitment",
    "Urgency",
    "Other (specify)",
    "Not specified in the report",
]

TIMING_VALUES = [
    "Real estate closing",
    "Invoice payment cycle",
    "Holiday",
    "Payroll cycle",
    "Other (specify)",
    "Not specific",
    "Not specified in the report",
    "Conflicting (see note)",
]

LICENSE_VALUES = [
    "Public domain / government work",
    "Creative Commons (specify variant)",
    "All rights reserved (research / fair-use citation only) - Specify",
    "Not specified in the source",
    "Other (specify)",
]

CODER_PROVENANCE_VALUES = [
    "Human coded",
    "LLM assisted",
    "Human verified",
    "Dual coded",
]

REPORT_TYPES = [
    "Trimestral",
    "Landscape",
    "Annual",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

PERIOD_REPORTS = [
    "Annual",
    "Q1",
    "Q2",
    "Q3",
    "Q4",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

GEOGRAPHIC_SCOPES = [
    "Global",
    "U.S.",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

DATA_SOURCES = [
    "Self-reported victims",
    "Vendor customer telemetry",
    "Other (specify)",
    "Not specified in the report",
    "Conflicting (see note)",
]

EXCLUSION_RULES = [
    "Rule #1",
    "Rule #2",
    "Rule #3",
]


CATEGORICAL_CHOICES_BY_TYPE: dict[str, dict[str, list[str]]] = {
    "campaign": {
        "publisher": CAMPAIGN_PUBLISHERS,
        "publisher_type": PUBLISHER_TYPES,
        "case_source_type": CASE_SOURCE_TYPES,
        "campaign_specificity": CAMPAIGN_SPECIFICITY_VALUES,
        "attack_classification": ATTACK_CLASSIFICATIONS,
        "outcome": OUTCOMES,
        "channel_transition": CHANNEL_TRANSITIONS,
        "timing": TIMING_VALUES,
        "license": LICENSE_VALUES,
        "coder": CODER_PROVENANCE_VALUES,
    },
    "report": {
        "report_type": REPORT_TYPES,
        "period_report": PERIOD_REPORTS,
        "geographic_scope": GEOGRAPHIC_SCOPES,
        "publisher": REPORT_PUBLISHERS,
        "publisher_type": PUBLISHER_TYPES,
        "data_source": DATA_SOURCES,
        "license": LICENSE_VALUES,
        "coder": CODER_PROVENANCE_VALUES,
    },
    "excluded_campaign": {
        "publisher": CAMPAIGN_PUBLISHERS,
        "rule_triggered": EXCLUSION_RULES,
    },
}


MULTI_TAXONOMY_CHOICES: dict[str, list[str]] = {
    "tactics": TACTICS_TAXONOMY,
    "persuasion_principles": PERSUASION_PRINCIPLES_TAXONOMY,
}


CHEATSHEET_BY_TYPE: dict[str, list[dict[str, str]]] = {
    "campaign": [
        {
            "variable": "campaign_id",
            "label": "Campaign ID",
            "definition": "Unique sequential identifier for an eligible Organizational Spear Phishing campaign (CMP-XXXX).",
            "valid_values": "Format: CMP-0001 .. CMP-9999",
            "example": "CMP-0001",
        },
        {
            "variable": "campaign_name",
            "label": "Campaign Name",
            "definition": "Descriptive title identifying the campaign from the primary report.",
            "valid_values": "Free text matching source incident title",
            "example": "Storm 2755 Payroll pirate attacks",
        },
        {
            "variable": "publisher",
            "label": "Publisher",
            "definition": "Organization that authored or published the campaign report.",
            "valid_values": ", ".join(CAMPAIGN_PUBLISHERS),
            "example": "Microsoft Threat Intelligence (or 'Other (specify) - Palo Alto Unit 42')",
        },
        {
            "variable": "publisher_type",
            "label": "Publisher Type",
            "definition": "Category of the publisher deterministically linked to the publisher.",
            "valid_values": ", ".join(PUBLISHER_TYPES),
            "example": "Vendor (for Proofpoint/Microsoft), Government (for FBI IC3), Non-profit (for APWG)",
        },
        {
            "variable": "publication_date",
            "label": "Publication Date",
            "definition": "ISO date (YYYY-MM-DD) when the report was published.",
            "valid_values": "YYYY-MM-DD",
            "example": "2026-04-09",
        },
        {
            "variable": "case_source_type",
            "label": "Case Source Type (Gate #2)",
            "definition": "Verifies that the incident is a real-world documented campaign rather than a simulation or drill.",
            "valid_values": ", ".join(CASE_SOURCE_TYPES),
            "example": "Standalone campaign report",
        },
        {
            "variable": "campaign_specificity",
            "label": "Campaign Specificity (Gate #3)",
            "definition": "Verifies the source isolates a single campaign rather than generalized multi-campaign trends.",
            "valid_values": ", ".join(CAMPAIGN_SPECIFICITY_VALUES),
            "example": "Single campaign",
        },
        {
            "variable": "attack_classification",
            "label": "Attack Classification (Gate #1)",
            "definition": "Determines whether impersonation and deliberate organizational targeting occurred.",
            "valid_values": ", ".join(ATTACK_CLASSIFICATIONS),
            "example": "Pure BEC (Impersonation + Fraud)",
        },
        {
            "variable": "targeting_evidence",
            "label": "Targeting Evidence",
            "definition": "Concrete textual evidence proving deliberate selection of an organization, sector, or role.",
            "valid_values": "Text evidence or 'Not specified in the report'",
            "example": "Attacker spoofed executive names and targeted corporate HR and finance personnel.",
        },
        {
            "variable": "outcome",
            "label": "Outcome",
            "definition": "Observed result of the campaign.",
            "valid_values": ", ".join(OUTCOMES),
            "example": "Successful (funds/data/credentials/access obtained)",
        },
        {
            "variable": "target",
            "label": "Target",
            "definition": "Specific organization, demographic, industry, or region targeted.",
            "valid_values": "Text description or 'Not specified in the report'",
            "example": "Canadian employees",
        },
        {
            "variable": "channels",
            "label": "Channels",
            "definition": "Communication channels traversed across the attack sequence.",
            "valid_values": "Ordered channels separated by ' > '",
            "example": "Corporate email > Microsoft Teams",
        },
        {
            "variable": "channel_transition",
            "label": "Channel Transition",
            "definition": "Whether and how the attacker pivoted across communication channels.",
            "valid_values": ", ".join(CHANNEL_TRANSITIONS),
            "example": "Email > Phone call",
        },
        {
            "variable": "tactics",
            "label": "Tactics",
            "definition": "Technical and social delivery/deception techniques used in the campaign (multi-value).",
            "valid_values": ", ".join(TACTICS_TAXONOMY),
            "example": "Display - name spoofing; Adversary-in-the-middle (AiTM)",
        },
        {
            "variable": "role_attacker",
            "label": "Attacker Role",
            "definition": "Named threat group/actor or attribution given in the report. Never infer.",
            "valid_values": "Actor name or 'Not specified in the report'",
            "example": "Storm-2755",
        },
        {
            "variable": "role_impersonated",
            "label": "Impersonated Role",
            "definition": "Role or identity impersonated by the attacker.",
            "valid_values": "Role description or 'Not specified in the report'",
            "example": "Executive / CEO",
        },
        {
            "variable": "role_victim",
            "label": "Victim Role",
            "definition": "Organizational role targeted as recipient/victim.",
            "valid_values": "Role description or 'Not specified in the report'",
            "example": "HR or finance staff members",
        },
        {
            "variable": "request",
            "label": "Request",
            "definition": "Action requested from the victim (wire transfer, credential login, payroll update, etc.).",
            "valid_values": "Text description or 'Not specified in the report'",
            "example": "Change direct deposit details to redirect payroll payment",
        },
        {
            "variable": "pretext",
            "label": "Pretext",
            "definition": "Cover story or narrative used to justify the request.",
            "valid_values": "Text description or 'Not specified in the report'",
            "example": "Updating direct deposit instructions ahead of payday",
        },
        {
            "variable": "persuasion_principles",
            "label": "Persuasion Principles",
            "definition": "Social engineering influence principles evidenced in the lure (multi-value).",
            "valid_values": ", ".join(PERSUASION_PRINCIPLES_TAXONOMY),
            "example": "Authority; Urgency",
        },
        {
            "variable": "timing",
            "label": "Timing",
            "definition": "Business cycle or temporal exploit leveraged by the attacker.",
            "valid_values": ", ".join(TIMING_VALUES),
            "example": "Payroll cycle",
        },
        {
            "variable": "impact",
            "label": "Impact",
            "definition": "Documented organizational, financial, or operational impact.",
            "valid_values": "Text description or 'Not specified in the report'",
            "example": "Direct financial loss due to diverted salary payments",
        },
        {
            "variable": "information_website",
            "label": "Source URL",
            "definition": "Direct URL of the threat intelligence source.",
            "valid_values": "Valid http/https URL",
            "example": "https://www.microsoft.com/en-us/security/blog/...",
        },
        {
            "variable": "license",
            "label": "License",
            "definition": "Copyright or licensing terms explicitly shown on the source document.",
            "valid_values": ", ".join(LICENSE_VALUES),
            "example": "All rights reserved (research / fair-use citation only) - Microsoft 2026",
        },
        {
            "variable": "coder",
            "label": "Coder",
            "definition": "Provenance of the coding record.",
            "valid_values": ", ".join(CODER_PROVENANCE_VALUES),
            "example": "Human coded / LLM assisted / Human verified / Dual coded",
        },
    ],
    "report": [
        {
            "variable": "report_id",
            "label": "Report ID",
            "definition": "Unique identifier for an aggregated OSP/BEC statistical report (REP-XXXX).",
            "valid_values": "Format: REP-0001 .. REP-9999",
            "example": "REP-0001",
        },
        {
            "variable": "report_name",
            "label": "Report Name",
            "definition": "Official title of the threat intelligence or government report.",
            "valid_values": "Free text",
            "example": "2016 Internet Crime Report",
        },
        {
            "variable": "report_type",
            "label": "Report Type",
            "definition": "Publication cadence or classification of the report.",
            "valid_values": ", ".join(REPORT_TYPES),
            "example": "Annual",
        },
        {
            "variable": "period_report",
            "label": "Period Report",
            "definition": "Reporting period covered.",
            "valid_values": ", ".join(PERIOD_REPORTS),
            "example": "Annual / Q3",
        },
        {
            "variable": "report_year",
            "label": "Report Year",
            "definition": "Four-digit calendar year of the dataset reported.",
            "valid_values": "Integer year (YYYY)",
            "example": "2024",
        },
        {
            "variable": "geographic_scope",
            "label": "Geographic Scope",
            "definition": "Region covered by the report metrics.",
            "valid_values": ", ".join(GEOGRAPHIC_SCOPES),
            "example": "Global / U.S.",
        },
        {
            "variable": "publisher",
            "label": "Publisher",
            "definition": "Publishing agency or security vendor.",
            "valid_values": ", ".join(REPORT_PUBLISHERS),
            "example": "FBI IC3",
        },
        {
            "variable": "publisher_type",
            "label": "Publisher Type",
            "definition": "Organization category for the report publisher.",
            "valid_values": ", ".join(PUBLISHER_TYPES),
            "example": "Government",
        },
        {
            "variable": "data_source",
            "label": "Data Source",
            "definition": "Underlying origin of the statistics reported.",
            "valid_values": ", ".join(DATA_SOURCES),
            "example": "Self-reported victims",
        },
        {
            "variable": "incident_counts",
            "label": "Incident Counts",
            "definition": "Exact BEC/OSP complaint count reported, or 'Conflicting (see note)' / 'Not specified in the report'.",
            "valid_values": "Numeric string, 'Conflicting (see note)', or 'Not specified in the report'",
            "example": "12,005",
        },
        {
            "variable": "financial_loss",
            "label": "Financial Loss",
            "definition": "Exact reported loss figure for BEC/OSP, preserving currency.",
            "valid_values": "Currency amount, 'Conflicting (see note)', or 'Not specified in the report'",
            "example": "USD 360,513,961",
        },
        {
            "variable": "license",
            "label": "License",
            "definition": "Source licensing terms.",
            "valid_values": ", ".join(LICENSE_VALUES),
            "example": "Public domain / government work",
        },
    ],
    "excluded_campaign": [
        {
            "variable": "excluded_id",
            "label": "Excluded ID",
            "definition": "Unique identifier for an excluded candidate report/campaign (EXC-XXXX).",
            "valid_values": "Format: EXC-0001 .. EXC-9999",
            "example": "EXC-0001",
        },
        {
            "variable": "campaign_name",
            "label": "Campaign Name",
            "definition": "Title of the excluded source or candidate campaign.",
            "valid_values": "Free text",
            "example": "Lumma Stealer delivery techniques (General Trends)",
        },
        {
            "variable": "publisher",
            "label": "Publisher",
            "definition": "Authoring organization of the excluded source.",
            "valid_values": ", ".join(CAMPAIGN_PUBLISHERS),
            "example": "Microsoft Threat Intelligence",
        },
        {
            "variable": "rule_triggered",
            "label": "Rule Triggered",
            "definition": "Decision Rule that disqualified the candidate from the eligible campaign corpus.",
            "valid_values": "Rule #1 (Targeting/Impersonation), Rule #2 (Non-real life), Rule #3 (Generalized/Multi-campaign trend)",
            "example": "Rule #3",
        },
        {
            "variable": "exclusion_reason",
            "label": "Exclusion Reason",
            "definition": "Concrete justification referencing the eligibility gate criteria and source facts.",
            "valid_values": "Text sentence(s)",
            "example": "The report presents generalized trends without sufficient detail to isolate a single organizational spear phishing incident.",
        },
        {
            "variable": "information_website",
            "label": "Source URL",
            "definition": "URL of the excluded source.",
            "valid_values": "Valid http/https URL",
            "example": "https://www.proofpoint.com/us/blog/...",
        },
        {
            "variable": "evaluator",
            "label": "Evaluator (Coder)",
            "definition": "Analyst initials or provenance ('LLM assisted', 'Human verified', 'Dual coded').",
            "valid_values": "Analyst code or provenance string",
            "example": "JFBV / LLM assisted / Human verified / Dual coded",
        },
    ],
}


def get_cheatsheet_map(record_type: str) -> dict[str, dict[str, str]]:
    entries = CHEATSHEET_BY_TYPE.get(record_type, CHEATSHEET_BY_TYPE["campaign"])
    return {entry["variable"]: entry for entry in entries}


def get_cheatsheet_list(record_type: str) -> list[dict[str, str]]:
    return CHEATSHEET_BY_TYPE.get(record_type, CHEATSHEET_BY_TYPE["campaign"])
