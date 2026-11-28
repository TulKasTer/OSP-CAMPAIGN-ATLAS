"""Inter-rater agreement, Diff Engine, evidence audit logging, and LLM disagreement analysis."""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_date

from myapp.constants import Provenance
from myapp.models import (
    Campaign,
    CodingAuditLog,
    CodingComment,
    DoubleCodingSet,
    ExcludedCampaign,
    Report,
)
from myapp.roles import can_resolve_agreement, can_use_llm_service, get_user_role

CAMPAIGN_ANALYTICAL_VARIABLES: list[tuple[str, str]] = [
    ("campaign_name", "Campaign Name"),
    ("publisher", "Publisher"),
    ("publisher_type", "Publisher Type"),
    ("publication_date", "Publication Date"),
    ("case_source_type", "Case Source Type"),
    ("campaign_specificity", "Campaign Specificity"),
    ("attack_classification", "Attack Classification"),
    ("targeting_evidence", "Targeting Evidence"),
    ("outcome", "Outcome"),
    ("target", "Target"),
    ("channels", "Channels"),
    ("channel_transition", "Channel Transition"),
    ("tactics", "Tactics"),
    ("role_attacker", "Attacker Role"),
    ("role_impersonated", "Impersonated Role"),
    ("role_victim", "Victim Role"),
    ("request", "Request"),
    ("pretext", "Pretext"),
    ("persuasion_principles", "Persuasion Principles"),
    ("timing", "Timing"),
    ("impact", "Impact"),
    ("license", "License"),
]

REPORT_ANALYTICAL_VARIABLES: list[tuple[str, str]] = [
    ("report_name", "Report Name"),
    ("report_type", "Report Type"),
    ("period_report", "Period Report"),
    ("report_year", "Report Year"),
    ("geographic_scope", "Geographic Scope"),
    ("publisher", "Publisher"),
    ("publisher_type", "Publisher Type"),
    ("data_source", "Data Source"),
    ("incident_counts", "Incident Counts"),
    ("financial_loss", "Financial Loss"),
    ("license", "License"),
]

EXCLUDED_ANALYTICAL_VARIABLES: list[tuple[str, str]] = [
    ("campaign_name", "Campaign Name"),
    ("publisher", "Publisher"),
    ("rule_triggered", "Rule Triggered"),
    ("exclusion_reason", "Exclusion Reason"),
    ("information_website", "Information Website"),
]


def variables_for_item_type(item_type: str) -> list[tuple[str, str]]:
    if item_type == "campaign":
        return CAMPAIGN_ANALYTICAL_VARIABLES
    if item_type == "report":
        return REPORT_ANALYTICAL_VARIABLES
    if item_type == "excluded_campaign":
        return EXCLUDED_ANALYTICAL_VARIABLES
    raise ValueError(f"Unsupported item type: {item_type}")


def get_item_and_pk(item_type: str, item_id: str):
    if item_type == "campaign":
        return Campaign.objects.get(campaign_id=item_id), item_id
    if item_type == "report":
        return Report.objects.get(report_id=item_id), item_id
    if item_type == "excluded_campaign":
        return ExcludedCampaign.objects.get(excluded_id=item_id), item_id
    raise ValueError(f"Unsupported item type: {item_type}")


def get_item_id(item_type: str, item) -> str:
    if item_type == "campaign":
        return item.campaign_id
    if item_type == "report":
        return item.report_id
    if item_type == "excluded_campaign":
        return item.excluded_id
    raise ValueError(f"Unsupported item type: {item_type}")


def _serialize_value(value: Any) -> Any:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def extract_primary_coding_dict(item_type: str, item) -> dict[str, Any]:
    return {
        field: _serialize_value(getattr(item, field))
        for field, _label in variables_for_item_type(item_type)
    }


def _normalize_scalar(value: Any) -> str:
    text = str(value if value is not None else "").strip().lower()
    text = re.sub(r"\s+", " ", text).rstrip(".")
    return text


def _normalize_attack_classification(value: str) -> str:
    norm = _normalize_scalar(value)
    if norm.startswith("hybrid campaign"):
        return "hybrid campaign - targeting and impersonation necessary"
    if norm.startswith("pure bec"):
        return "pure bec (impersonation + fraud)"
    if norm.startswith("pure spear phishing"):
        return "pure spear phishing (targeted lure + impersonation)"
    if "impersonation unnecessary" in norm:
        return "impersonation unnecessary (out of scope)"
    if "no target selection" in norm:
        return "no target selection (out of scope)"
    return norm


def compare_variable_values(field: str, primary_val: Any, secondary_val: Any) -> tuple[bool, float]:
    if isinstance(primary_val, list) or isinstance(secondary_val, list):
        p_list = primary_val if isinstance(primary_val, list) else _split_list(primary_val)
        s_list = secondary_val if isinstance(secondary_val, list) else _split_list(secondary_val)
        p_set = {_normalize_scalar(v) for v in p_list if str(v).strip()}
        s_set = {_normalize_scalar(v) for v in s_list if str(v).strip()}
        if p_set == s_set:
            return True, 1.0
        union = p_set | s_set
        jaccard = len(p_set & s_set) / len(union) if union else 1.0
        return False, round(jaccard, 4)

    if field == "attack_classification":
        matched = _normalize_attack_classification(str(primary_val or "")) == _normalize_attack_classification(
            str(secondary_val or "")
        )
        return matched, 1.0 if matched else 0.0

    matched = _normalize_scalar(primary_val) == _normalize_scalar(secondary_val)
    return matched, 1.0 if matched else 0.0


def _split_list(raw: Any) -> list[str]:
    if isinstance(raw, list):
        return [str(v).strip() for v in raw if str(v).strip()]
    if raw is None:
        return []
    return [part.strip() for part in re.split(r"[,;\n]+", str(raw)) if part.strip()]


def format_value_for_display(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(str(x) for x in value) if value else "[]"
    if value is None or value == "":
        return "—"
    return str(value)


def format_value_for_input(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(str(x) for x in value)
    if value is None:
        return ""
    return str(value)


def compute_item_diff(item_type: str, item) -> dict[str, Any]:
    variables = variables_for_item_type(item_type)
    primary_data = extract_primary_coding_dict(item_type, item)
    secondary_raw = item.secondary_coding if isinstance(item.secondary_coding, dict) else {}
    has_secondary = bool(secondary_raw)
    proposed_table = str(secondary_raw.get("__proposed_table__") or "").strip()
    proposed_exclusion = secondary_raw.get("__exclusion_proposal__") or {}
    table_disagreement = bool(proposed_table and proposed_table != item_type)

    comparisons: list[dict[str, Any]] = []
    matched_count = 0

    for field, label in variables:
        primary_val = primary_data.get(field)
        secondary_val = secondary_raw.get(field, "")
        matched, similarity = compare_variable_values(field, primary_val, secondary_val)
        if has_secondary and matched:
            matched_count += 1
        comparisons.append(
            {
                "variable": field,
                "label": label,
                "primary_value": primary_val,
                "secondary_value": secondary_val,
                "primary_display": format_value_for_display(primary_val),
                "primary_input_value": format_value_for_input(primary_val),
                "secondary_display": format_value_for_display(secondary_val),
                "matched": matched if has_secondary else False,
                "similarity_score": similarity if has_secondary else 0.0,
            }
        )

    total = len(variables)
    if table_disagreement:
        pct = 0.0
        rate_str = "0% (Table conflict)"
    else:
        pct = round((matched_count / total) * 100.0, 2) if (has_secondary and total > 0) else 0.0
        rate_str = f"{round(pct)}%" if has_secondary else (item.agreement_rate or "Pending")

    return {
        "has_secondary_coding": has_secondary,
        "table_disagreement": table_disagreement,
        "primary_table": item_type,
        "secondary_table": proposed_table or item_type,
        "proposed_exclusion": proposed_exclusion,
        "comparisons": comparisons,
        "mismatches": [c for c in comparisons if not c["matched"]],
        "matched_count": matched_count,
        "total_variables": total,
        "agreement_percentage": pct,
        "agreement_rate_str": rate_str,
    }


def is_record_immutable(item_type: str, item) -> bool:
    provenance = (item.evaluator if item_type == "excluded_campaign" else item.coder) or ""
    return provenance.strip().lower() == "dual coded" and not getattr(item, "admin_unlocked", False)


def validate_secondary_coding_complete(item_type: str, payload: dict[str, Any]) -> list[str]:
    """Return list of missing analytical variable labels in a secondary coding submission."""
    if payload.get("__proposed_table__") == "excluded_campaign":
        return []
    missing: list[str] = []
    for field, label in variables_for_item_type(item_type):
        val = payload.get(field)
        if isinstance(val, list):
            if not any(str(v).strip() for v in val):
                missing.append(label)
        elif not str(val or "").strip():
            missing.append(label)
    return missing


def record_coding_evidence(
    *,
    action: str,
    actor,
    item_type: str,
    item_id: str,
    summary: str,
    evidence_payload: dict[str, Any] | None = None,
    double_coding_set: DoubleCodingSet | None = None,
) -> CodingAuditLog:
    username = actor.get_username() if actor and getattr(actor, "is_authenticated", False) else "system"
    role = get_user_role(actor)
    return CodingAuditLog.objects.create(
        action=action,
        actor=actor if actor and getattr(actor, "is_authenticated", False) else None,
        actor_username=username,
        actor_role=role,
        target_type=item_type,
        target_id=item_id,
        double_coding_set=double_coding_set,
        summary=summary,
        evidence_payload=evidence_payload or {},
    )


def apply_agreed_fields(item_type: str, item, agreed_fields: dict[str, Any]) -> None:
    valid_fields = {field for field, _ in variables_for_item_type(item_type)}
    for field, value in agreed_fields.items():
        if field not in valid_fields:
            continue
        if field in ("tactics", "persuasion_principles"):
            setattr(item, field, _split_list(value))
        elif field == "publication_date":
            if isinstance(value, str):
                parsed = parse_date(value.strip())
                if parsed:
                    setattr(item, field, parsed)
            else:
                setattr(item, field, value)
        elif field == "report_year":
            if str(value).strip().isdigit():
                setattr(item, field, int(str(value).strip()))
        else:
            setattr(item, field, str(value).strip())


def finalize_item_agreement(
    *,
    item_type: str,
    item,
    agreed_fields: dict[str, Any],
    actor,
    double_coding_set: DoubleCodingSet | None = None,
) -> dict[str, Any]:
    if not can_resolve_agreement(actor):
        raise PermissionError("Only Primary coder or Admin can finalize agreed coding.")

    if not (item.secondary_coding_locked and bool(item.secondary_coding)):
        raise ValueError(
            "Cannot declare agreement ('Dual coded') until Secondary Coder finishes and locks their coding."
        )

    if double_coding_set and double_coding_set.status == DoubleCodingSet.Status.COMPLETE:
        raise ValueError("This double coding set is Complete and locked.")

    primary_before = extract_primary_coding_dict(item_type, item)
    diff = compute_item_diff(item_type, item)

    apply_agreed_fields(item_type, item, agreed_fields)
    if item_type == "excluded_campaign":
        item.evaluator = "Dual coded"
    else:
        item.coder = "Dual coded"
    item.verification_status = Campaign.VerificationStatus.VERIFIED
    item.coding_status = Campaign.CodingStatus.COMPLETE
    item.admin_unlocked = False
    item.agreement_rate = diff["agreement_rate_str"]
    item.save()

    agreed_after = extract_primary_coding_dict(item_type, item)
    item_id = get_item_id(item_type, item)

    record_coding_evidence(
        action="agreement_reached",
        actor=actor,
        item_type=item_type,
        item_id=item_id,
        double_coding_set=double_coding_set,
        summary=(
            f"Agreement finalized for {item_type} {item_id}. "
            f"Coder updated to 'Dual coded', Agreement Rate: {diff['agreement_rate_str']}."
        ),
        evidence_payload={
            "primary_before": primary_before,
            "secondary_coding": item.secondary_coding,
            "agreed_result": agreed_after,
            "agreement_rate": diff["agreement_rate_str"],
            "matched_count": diff["matched_count"],
            "total_variables": diff["total_variables"],
            "mismatches": [m["variable"] for m in diff["mismatches"]],
        },
    )

    if double_coding_set:
        recalculate_set_average_agreement(double_coding_set)

    return diff


def recalculate_set_average_agreement(double_set: DoubleCodingSet) -> str:
    rates: list[float] = []
    for item_type, queryset in (
        ("campaign", double_set.campaigns.all()),
        ("report", double_set.reports.all()),
        ("excluded_campaign", double_set.excluded_campaigns.all()),
    ):
        for item in queryset:
            rate_text = (item.agreement_rate or "").replace("%", "").strip()
            if rate_text and _is_number(rate_text):
                rates.append(float(rate_text))
            elif item.secondary_coding:
                diff = compute_item_diff(item_type, item)
                rates.append(diff["agreement_percentage"])

    if not rates:
        double_set.average_agreement_rate = "N/A"
    else:
        avg = round(sum(rates) / len(rates), 1)
        avg_str = f"{int(round(avg))}%" if avg.is_integer() else f"{avg}%"
        double_set.average_agreement_rate = avg_str
    double_set.save(update_fields=["average_agreement_rate"])
    return double_set.average_agreement_rate


def _is_number(text: str) -> bool:
    try:
        float(text)
        return True
    except ValueError:
        return False


def _try_llm_api_row_analysis(item_type: str, item, diff: dict[str, Any]) -> str | None:
    if "test" in sys.argv:
        return None
    base_url = settings.LLM_API_URL
    endpoint = f"{base_url}/api/v1/agreement/row"
    if item_type not in ("campaign", "report"):
        return None

    payload = {
        "record_type": item_type,
        "coder_a": extract_primary_coding_dict(item_type, item),
        "coder_b": item.secondary_coding or {},
        "compare_only_closed_variables": False,
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=settings.LLM_STATUS_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        pct = body.get("agreement_percentage")
        mismatched = body.get("mismatched_variables") or []
        return (
            f"[LLM-API Verification] Row Agreement verified at {pct}%. "
            f"Discrepancies flagged by LLM-API service: {', '.join(mismatched) or 'None'}."
        )
    except (OSError, ValueError, urllib.error.URLError):
        return None


def run_llm_disagreement_analysis(
    *,
    item_type: str,
    item,
    actor,
    double_coding_set: DoubleCodingSet | None = None,
) -> str:
    if not can_use_llm_service(actor):
        raise PermissionError("Only Primary coder or Admin can execute LLM disagreement analysis.")

    diff = compute_item_diff(item_type, item)
    item_id = get_item_id(item_type, item)
    api_note = _try_llm_api_row_analysis(item_type, item, diff)

    lines = [
        f"LLM Disagreement Analysis — {item_type.upper()} {item_id}",
        f"Executed by: {actor.get_username()} ({get_user_role(actor)}) at {timezone.now().strftime('%Y-%m-%d %H:%M UTC')}",
        f"Agreement Rate: {diff['agreement_rate_str']} ({diff['matched_count']}/{diff['total_variables']} matched variables).",
    ]
    if api_note:
        lines.append(api_note)

    mismatches = diff["mismatches"]
    if not diff["has_secondary_coding"]:
        lines.append("Secondary coding has not been submitted yet; comparison unavailable.")
    elif not mismatches:
        lines.append("Result: 100% concordance across all variables. Ready to finalize as 'Dual coded'.")
    else:
        lines.append(f"Discrepant Variables ({len(mismatches)}):")
        for entry in mismatches:
            lines.append(
                f"- {entry['label']} ({entry['variable']}): "
                f"Primary='{entry['primary_display']}' vs Secondary='{entry['secondary_display']}' "
                f"(similarity={entry['similarity_score']}). "
                f"Recommendation: Verify supporting text against FREEZE CODING SCHEME V2.1 definitions."
            )

    analysis_text = "\n".join(lines)
    item.llm_agreement_analysis = analysis_text
    item.save(update_fields=["llm_agreement_analysis"])

    if double_coding_set:
        double_coding_set.llm_analysis_enabled = True
        existing_notes = double_coding_set.llm_summary_evidence.strip()
        separator = "\n\n---\n\n" if existing_notes else ""
        double_coding_set.llm_summary_evidence = f"{existing_notes}{separator}{analysis_text}"
        double_coding_set.save(update_fields=["llm_analysis_enabled", "llm_summary_evidence"])

    record_coding_evidence(
        action="llm_disagreement_analysis",
        actor=actor,
        item_type=item_type,
        item_id=item_id,
        double_coding_set=double_coding_set,
        summary=f"LLM disagreement analysis attached to {item_type} {item_id}.",
        evidence_payload={
            "analysis": analysis_text,
            "agreement_rate": diff["agreement_rate_str"],
            "mismatched_variables": [m["variable"] for m in mismatches],
        },
    )
    return analysis_text


def item_comments_queryset(item_type: str, item):
    if item_type == "campaign":
        return CodingComment.objects.filter(campaign=item).select_related("judge")
    if item_type == "report":
        return CodingComment.objects.filter(report=item).select_related("judge")
    if item_type == "excluded_campaign":
        return CodingComment.objects.filter(excluded_campaign=item).select_related("judge")
    raise ValueError(f"Unsupported item type: {item_type}")


def agreement_audit_logs_qs():
    from django.db.models import Q

    return CodingAuditLog.objects.filter(
        Q(action__startswith="double_set_")
        | Q(action__startswith="secondary_")
        | Q(action__startswith="agreement_")
        | Q(action="llm_disagreement_analysis")
        | Q(action="exclusion_exception_logged")
    )


def double_set_all_items_secondary_locked(double_set: DoubleCodingSet) -> tuple[bool, list[str]]:
    pending_ids: list[str] = []
    for item_type, qs in (
        ("campaign", double_set.campaigns.all()),
        ("report", double_set.reports.all()),
        ("excluded_campaign", double_set.excluded_campaigns.all()),
    ):
        for item in qs:
            if not item.secondary_coding_locked or not item.secondary_coding:
                pending_ids.append(get_item_id(item_type, item))
    return len(pending_ids) == 0, pending_ids


def resolve_table_disagreement_to_excluded(
    *,
    campaign: Campaign,
    rule_triggered: str,
    exclusion_reason: str,
    actor,
    double_coding_set: DoubleCodingSet | None = None,
) -> ExcludedCampaign:
    if not can_resolve_agreement(actor):
        raise PermissionError("Only Primary coder or Admin can resolve table disagreements.")

    proposed = (campaign.secondary_coding or {}).get("__exclusion_proposal__") or {}
    candidate_exc_id = proposed.get("excluded_id")
    exc = None
    if candidate_exc_id:
        exc = ExcludedCampaign.objects.filter(excluded_id=candidate_exc_id).first()

    if exc is None:
        max_num = 0
        for val in ExcludedCampaign.objects.values_list("excluded_id", flat=True):
            m = re.match(r"^EXC-(\d+)$", str(val or ""), re.IGNORECASE)
            if m:
                max_num = max(max_num, int(m.group(1)))
        exc = ExcludedCampaign.objects.create(
            excluded_id=f"EXC-{max_num + 1:04d}",
            campaign_name=campaign.campaign_name,
            publisher=campaign.publisher,
            information_website=campaign.information_website,
            rule_triggered=rule_triggered or "Rule #1",
            exclusion_reason=exclusion_reason or "Agreed exclusion during double coding.",
            exclusion_date=timezone.now(),
            evaluator="Dual coded",
            agreement_rate="0%",
            primary_coder_user=campaign.primary_coder_user,
            secondary_coder_user=campaign.secondary_coder_user,
            coding_status=Campaign.CodingStatus.COMPLETE,
            verification_status=Campaign.VerificationStatus.VERIFIED,
            admin_unlocked=False,
        )
    else:
        exc.rule_triggered = rule_triggered or exc.rule_triggered
        exc.exclusion_reason = exclusion_reason or exc.exclusion_reason
        exc.evaluator = "Dual coded"
        exc.agreement_rate = "0%"
        exc.coding_status = Campaign.CodingStatus.COMPLETE
        exc.verification_status = Campaign.VerificationStatus.VERIFIED
        exc.admin_unlocked = False
        exc.save()

    campaign.verification_status = Campaign.VerificationStatus.REJECTED
    campaign.coding_status = Campaign.CodingStatus.COMPLETE
    campaign.agreement_rate = "0%"
    campaign.save(update_fields=["verification_status", "coding_status", "agreement_rate"])

    if double_coding_set:
        double_coding_set.excluded_campaigns.add(exc)
        double_coding_set.campaigns.remove(campaign)
        recalculate_set_average_agreement(double_coding_set)

    record_coding_evidence(
        action="agreement_table_moved_to_excluded",
        actor=actor,
        item_type="excluded_campaign",
        item_id=exc.excluded_id,
        double_coding_set=double_coding_set,
        summary=(
            f"Table disagreement resolved: Campaign {campaign.campaign_id} moved to "
            f"Excluded Campaign {exc.excluded_id} with evaluator='Dual coded'."
        ),
        evidence_payload={
            "original_campaign_id": campaign.campaign_id,
            "excluded_id": exc.excluded_id,
            "rule_triggered": exc.rule_triggered,
            "exclusion_reason": exc.exclusion_reason,
        },
    )
    return exc
