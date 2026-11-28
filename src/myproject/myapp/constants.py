"""Centralized domain constants for OSP Campaign Atlas."""

from __future__ import annotations

NOT_SPECIFIED_REPORT = "Not specified in the report"
NOT_SPECIFIED_SOURCE = "Not specified in the source"
NA_VALUE = "N/A"


class Provenance:
    HUMAN_CODED = "Human coded"
    HUMAN_VERIFIED = "Human verified"
    LLM_ASSISTED = "LLM assisted"
    DUAL_CODED = "Dual coded"


class ExclusionRule:
    RULE_1 = "Rule #1"
    RULE_2 = "Rule #2"
    RULE_3 = "Rule #3"


class AttackClass:
    PURE_BEC = "Pure BEC (Impersonation + Fraud)"
    PURE_SPEAR_PHISHING = "Pure Spear Phishing (Targeted lure + Impersonation)"
    HYBRID_PREFIX = "Hybrid Campaign"


ITEM_TYPES = ("campaign", "report", "excluded_campaign")
EXPORT_SCOPES = ("all", "campaigns", "reports", "excluded")

ALLOWED_CONSOLE_COMMANDS: dict[str, list[str]] = {
    "check": [],
    "showmigrations": [],
    "create_roles": [],
    "import_atlas_data": ["--if-empty"],
}

LLM_ENDPOINTS: tuple[dict[str, str], ...] = (
    {"method": "GET", "path": "/health", "desc": "API health, sampling parameters & RAM/VRAM configuration"},
    {"method": "GET", "path": "/api/v1/schemas", "desc": "Canonical JSON schemas and frozen V2.1 taxonomies"},
    {"method": "GET", "path": "/docs", "desc": "Interactive Swagger UI (OpenAPI documentation)"},
    {"method": "GET", "path": "/redoc", "desc": "ReDoc API reference documentation"},
    {"method": "POST", "path": "/api/v1/campaigns/evaluate-gates", "desc": "Stage 1 Gate #1-#3 eligibility evaluation"},
    {"method": "POST", "path": "/api/v1/campaigns/code", "desc": "2-phase Campaign coding (Gates -> 28 variables)"},
    {"method": "POST", "path": "/api/v1/reports/code", "desc": "Aggregate Report coding (17 variables)"},
    {"method": "POST", "path": "/api/v1/sources/metadata", "desc": "URL Markdown/metadata extraction & SHA-256 hash"},
    {"method": "POST", "path": "/api/v1/agreement/row", "desc": "Row-level Agreement Rate calculation"},
    {"method": "POST", "path": "/api/v1/agreement/dataset", "desc": "Dataset-level Cohen's kappa calculation"},
    {"method": "POST", "path": "/api/v1/validate", "desc": "Validate and normalize a Campaign/Report/Exclusion JSON record"},
)
