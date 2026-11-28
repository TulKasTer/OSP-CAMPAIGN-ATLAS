import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from myapp.constants import Provenance
from myapp.models import Campaign, ExcludedCampaign, Report


def _resolve_dataset_path(primary_path: Path, fallback_path: Path) -> Path:
    if primary_path.is_file():
        return primary_path
    return fallback_path


def default_campaigns_path() -> Path:
    root = settings.ATLAS_DATA_DIR
    return _resolve_dataset_path(
        root / "dataset" / "campaigns-dataset.json",
        root / "interim" / "human-coded" / "campaigns" / "campaigns-dataset.json",
    )


def default_reports_path() -> Path:
    root = settings.ATLAS_DATA_DIR
    return _resolve_dataset_path(
        root / "dataset" / "reports-dataset.json",
        root / "interim" / "human-coded" / "reports" / "reports-dataset.json",
    )


def default_exclusion_log_path() -> Path:
    root = settings.ATLAS_DATA_DIR
    return _resolve_dataset_path(
        root / "dataset" / "exclusion-log.json",
        root / "interim" / "human-coded" / "campaigns" / "exclusion-log.json",
    )


def verified_campaigns_qs():
    return (
        Campaign.objects.exclude(coder__iexact=Provenance.LLM_ASSISTED)
        .exclude(
            verification_status__in=[
                Campaign.VerificationStatus.PENDING,
                Campaign.VerificationStatus.REJECTED,
            ]
        )
    )


def verified_reports_qs():
    return (
        Report.objects.exclude(coder__iexact=Provenance.LLM_ASSISTED)
        .exclude(
            verification_status__in=[
                Report.VerificationStatus.PENDING,
                Report.VerificationStatus.REJECTED,
            ]
        )
    )


def verified_excluded_qs():
    return (
        ExcludedCampaign.objects.exclude(evaluator__iexact=Provenance.LLM_ASSISTED)
        .exclude(
            verification_status__in=[
                Campaign.VerificationStatus.PENDING,
                Campaign.VerificationStatus.REJECTED,
            ]
        )
    )


def _import_campaign_records(records: list[dict[str, Any]]) -> int:
    imported = 0
    with transaction.atomic():
        for record in records:
            campaign_id = _required(record, "campaign_id")
            roles = record.get("roles") or {}
            coder_value = _required(record, "coder")
            is_llm_candidate = coder_value.lower() == "llm assisted"
            Campaign.objects.update_or_create(
                campaign_id=campaign_id,
                defaults={
                    "campaign_name": _required(record, "campaign_name"),
                    "publisher": _required(record, "publisher"),
                    "publisher_type": _required(record, "publisher_type"),
                    "publication_date": _required_date(record, "publication_date"),
                    "case_source_type": _required(record, "case_source_type"),
                    "campaign_specificity": _required(record, "campaign_specificity"),
                    "attack_classification": _required(record, "attack_classification"),
                    "targeting_evidence": _required(record, "targeting_evidence"),
                    "outcome": _required(record, "outcome"),
                    "target": _required(record, "target"),
                    "channels": _required(record, "channels"),
                    "channel_transition": _required(record, "channel_transition"),
                    "tactics": record.get("tactics") or [],
                    "role_attacker": _required(roles, "role_attacker") if roles else _required(record, "role_attacker"),
                    "role_impersonated": _required(roles, "role_impersonated") if roles else _required(record, "role_impersonated"),
                    "role_victim": _required(roles, "role_victim") if roles else _required(record, "role_victim"),
                    "request": _required(record, "request"),
                    "pretext": _required(record, "pretext"),
                    "persuasion_principles": record.get("persuasion_principles") or [],
                    "timing": _required(record, "timing"),
                    "impact": _required(record, "impact"),
                    "information_website": _required(record, "information_website"),
                    "coding_date": _required_datetime(record, "coding_date"),
                    "coder": coder_value,
                    "license": _required(record, "license"),
                    "note_on_ambiguity": record.get("note_on_ambiguity") or "",
                    "agreement_rate": record.get("agreement_rate") or "",
                    "verification_status": (
                        Campaign.VerificationStatus.PENDING
                        if is_llm_candidate
                        else Campaign.VerificationStatus.VERIFIED
                    ),
                    "coding_status": (
                        Campaign.CodingStatus.CANDIDATE
                        if is_llm_candidate
                        else Campaign.CodingStatus.PRIMARY
                    ),
                },
            )
            imported += 1
    return imported


def _import_report_records(records: list[dict[str, Any]]) -> int:
    imported = 0
    with transaction.atomic():
        for record in records:
            report_id = _required(record, "report_id")
            coder_value = _required(record, "coder")
            is_llm_candidate = coder_value.lower() == "llm assisted"
            Report.objects.update_or_create(
                report_id=report_id,
                defaults={
                    "report_name": _required(record, "report_name"),
                    "report_type": _required(record, "report_type"),
                    "period_report": _required(record, "period_report"),
                    "report_year": _required_integer(record, "report_year"),
                    "geographic_scope": _required(record, "geographic_scope"),
                    "publisher": _required(record, "publisher"),
                    "publisher_type": _required(record, "publisher_type"),
                    "data_source": _required(record, "data_source"),
                    "incident_counts": _required(record, "incident_counts"),
                    "financial_loss": _required(record, "financial_loss"),
                    "information_website": _required(record, "information_website"),
                    "coding_date": _required_datetime(record, "coding_date"),
                    "coder": coder_value,
                    "license": _required(record, "license"),
                    "note_on_ambiguity": record.get("note_on_ambiguity") or "",
                    "agreement_rate": record.get("agreement_rate") or "",
                    "verification_status": (
                        Report.VerificationStatus.PENDING
                        if is_llm_candidate
                        else Report.VerificationStatus.VERIFIED
                    ),
                    "coding_status": (
                        Report.CodingStatus.CANDIDATE
                        if is_llm_candidate
                        else Report.CodingStatus.PRIMARY
                    ),
                },
            )
            imported += 1
    return imported


def _import_excluded_records(records: list[dict[str, Any]]) -> int:
    imported = 0
    with transaction.atomic():
        for record in records:
            excluded_id = _required(record, "excluded_id")
            evaluator_value = _required(record, "evaluator")
            is_llm_candidate = evaluator_value.lower() == "llm assisted"
            ExcludedCampaign.objects.update_or_create(
                excluded_id=excluded_id,
                defaults={
                    "campaign_name": _required(record, "campaign_name"),
                    "publisher": _required(record, "publisher"),
                    "information_website": _required(record, "information_website"),
                    "rule_triggered": _required(record, "rule_triggered"),
                    "exclusion_reason": _required(record, "exclusion_reason"),
                    "exclusion_date": _required_datetime(record, "exclusion_date"),
                    "evaluator": evaluator_value,
                    "agreement_rate": record.get("agreement_rate") or "",
                    "verification_status": (
                        Campaign.VerificationStatus.PENDING
                        if is_llm_candidate
                        else Campaign.VerificationStatus.VERIFIED
                    ),
                    "coding_status": (
                        Campaign.CodingStatus.CANDIDATE
                        if is_llm_candidate
                        else Campaign.CodingStatus.PRIMARY
                    ),
                },
            )
            imported += 1
    return imported


def import_campaigns(path: Path) -> int:
    records = _load_records(path, "campaigns")
    return _import_campaign_records(records)


def import_reports(path: Path) -> int:
    records = _load_records(path, "reports")
    return _import_report_records(records)


def import_excluded_campaigns(path: Path) -> int:
    records = _load_records(path, "exclusion_log")
    return _import_excluded_records(records)


def import_all_datasets(
    campaigns_path: Path | None = None,
    reports_path: Path | None = None,
    exclusion_path: Path | None = None,
    only_if_empty: bool = False,
) -> dict[str, int]:
    resolved_campaigns = campaigns_path or default_campaigns_path()
    resolved_reports = reports_path or default_reports_path()
    resolved_exclusions = exclusion_path or default_exclusion_log_path()

    counts = {
        "campaigns": 0,
        "reports": 0,
        "excluded_campaigns": 0,
    }

    if not only_if_empty or not Campaign.objects.exists():
        counts["campaigns"] = import_campaigns(resolved_campaigns)
    if not only_if_empty or not Report.objects.exists():
        counts["reports"] = import_reports(resolved_reports)
    if not only_if_empty or not ExcludedCampaign.objects.exists():
        counts["excluded_campaigns"] = import_excluded_campaigns(resolved_exclusions)

    return counts


def import_external_dataset_payload(
    payload: dict[str, Any] | list[dict[str, Any]],
    dataset_type: str = "auto",
) -> dict[str, int]:
    counts = {
        "campaigns": 0,
        "reports": 0,
        "excluded_campaigns": 0,
    }

    if isinstance(payload, list):
        if dataset_type == "campaigns":
            counts["campaigns"] = _import_campaign_records(payload)
        elif dataset_type == "reports":
            counts["reports"] = _import_report_records(payload)
        elif dataset_type == "exclusion_log":
            counts["excluded_campaigns"] = _import_excluded_records(payload)
        else:
            raise ValueError("Specify dataset_type when importing a JSON list.")
        return counts

    if not isinstance(payload, dict):
        raise ValueError("External dataset payload must be a JSON object or list.")

    recognized = False
    if (dataset_type in ("auto", "campaigns")) and isinstance(payload.get("campaigns"), list):
        counts["campaigns"] = _import_campaign_records(payload["campaigns"])
        recognized = True
    if (dataset_type in ("auto", "reports")) and isinstance(payload.get("reports"), list):
        counts["reports"] = _import_report_records(payload["reports"])
        recognized = True
    if (dataset_type in ("auto", "exclusion_log")) and isinstance(payload.get("exclusion_log"), list):
        counts["excluded_campaigns"] = _import_excluded_records(payload["exclusion_log"])
        recognized = True

    if not recognized:
        raise ValueError(
            "JSON payload must contain 'campaigns', 'reports', or 'exclusion_log' list."
        )
    return counts


def export_datasets_payload(scope: str = "all") -> dict[str, Any]:
    payload: dict[str, Any] = {}

    if scope in ("all", "campaigns"):
        payload["campaigns"] = [
            {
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
                "tactics": item.tactics,
                "roles": {
                    "role_attacker": item.role_attacker,
                    "role_impersonated": item.role_impersonated,
                    "role_victim": item.role_victim,
                },
                "request": item.request,
                "pretext": item.pretext,
                "persuasion_principles": item.persuasion_principles,
                "timing": item.timing,
                "impact": item.impact,
                "information_website": item.information_website,
                "coding_date": item.coding_date.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "coder": item.coder,
                "license": item.license,
                "note_on_ambiguity": item.note_on_ambiguity,
                "agreement_rate": item.agreement_rate or "N/A",
            }
            for item in verified_campaigns_qs()
        ]

    if scope in ("all", "reports"):
        payload["reports"] = [
            {
                "report_id": item.report_id,
                "report_name": item.report_name,
                "report_type": item.report_type,
                "period_report": item.period_report,
                "report_year": str(item.report_year),
                "geographic_scope": item.geographic_scope,
                "publisher": item.publisher,
                "publisher_type": item.publisher_type,
                "data_source": item.data_source,
                "incident_counts": item.incident_counts,
                "financial_loss": item.financial_loss,
                "information_website": item.information_website,
                "coding_date": item.coding_date.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "coder": item.coder,
                "license": item.license,
                "note_on_ambiguity": item.note_on_ambiguity,
                "agreement_rate": item.agreement_rate or "N/A",
            }
            for item in verified_reports_qs()
        ]

    if scope in ("all", "excluded"):
        payload["exclusion_log"] = [
            {
                "excluded_id": item.excluded_id,
                "campaign_name": item.campaign_name,
                "publisher": item.publisher,
                "information_website": item.information_website,
                "rule_triggered": item.rule_triggered,
                "exclusion_reason": item.exclusion_reason,
                "exclusion_date": item.exclusion_date.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "evaluator": item.evaluator,
            }
            for item in verified_excluded_qs()
        ]

    return payload


def _load_records(path: Path, key: str) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"JSON file not found: {path}")

    with path.open(encoding="utf-8") as file:
        payload = json.load(file)

    records = payload.get(key)
    if not isinstance(records, list):
        raise ValueError(f"{path} must contain a '{key}' list")
    if not all(isinstance(record, dict) for record in records):
        raise ValueError(f"All items in '{key}' must be JSON objects")
    return records


def _required(record: dict[str, Any], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing required field '{field}'")
    return value.strip()


def _required_date(record: dict[str, Any], field: str) -> date:
    value = parse_date(_required(record, field))
    if value is None:
        raise ValueError(f"Invalid date in '{field}'")
    return value


def _required_datetime(record: dict[str, Any], field: str) -> datetime:
    value = parse_datetime(_required(record, field))
    if value is None:
        raise ValueError(f"Invalid datetime in '{field}'")
    if timezone.is_naive(value):
        return timezone.make_aware(value, timezone.get_current_timezone())
    return value


def _required_integer(record: dict[str, Any], field: str) -> int:
    value = str(record.get(field, "")).strip()
    if not value:
        raise ValueError(f"Missing required field '{field}'")
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"Invalid integer in '{field}': {value}") from error
