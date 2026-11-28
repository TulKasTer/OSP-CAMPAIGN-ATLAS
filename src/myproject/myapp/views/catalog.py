"""Catalog views: Campaigns, Reports, Excluded Campaigns CRUD, Filters, Pagination, and Immutability."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from myapp.constants import ITEM_TYPES, Provenance
from myapp.forms import CampaignForm, ExcludedCampaignForm, ReportForm
from myapp.models import Campaign, CodingAuditLog, ExcludedCampaign, Report
from myapp.roles import (
    can_create_or_edit_main_records,
    can_delete_main_records,
    can_log_exclusion,
    can_unlock_dual_coded_record,
    can_verify_llm_candidates,
    is_admin_user,
    is_primary_coder,
    is_secondary_coder,
    secondary_has_incomplete_sets,
    secondary_has_pending_blind_coding,
)
from myapp.services.agreement_service import (
    extract_primary_coding_dict,
    get_item_and_pk,
    is_record_immutable,
    record_coding_evidence,
)
from myapp.services.atlas_import import (
    verified_campaigns_qs,
    verified_excluded_qs,
    verified_reports_qs,
)
from myapp.services.cheatsheet_service import get_cheatsheet_list, get_cheatsheet_map
from myapp.services.llm_candidate_service import next_prefixed_id
from myapp.services.patterns_service import (
    get_campaign_patterns,
    get_excluded_patterns,
    get_report_patterns,
)
from myapp.views.helpers import (
    build_context,
    find_parent_double_set,
    is_ajax_partial,
    is_secondary_blind_blocked_for_item,
    item_in_locked_completed_set,
    paginate_queryset,
)


def _is_llm_provenance(value: str | None) -> bool:
    return (value or "").strip().lower() == Provenance.LLM_ASSISTED.lower()


@login_required
@require_POST
def toggle_record_admin_lock(request, item_type: str, item_id: str):
    if not can_unlock_dual_coded_record(request.user):
        return HttpResponseForbidden("Only Admin can unlock or re-lock Dual coded records.")
    if item_type not in ITEM_TYPES:
        return HttpResponseForbidden("Invalid record type.")

    item, pk = get_item_and_pk(item_type, item_id)
    item.admin_unlocked = not item.admin_unlocked
    item.save(update_fields=["admin_unlocked"])
    record_coding_evidence(
        action="record_admin_unlocked" if item.admin_unlocked else "record_admin_locked",
        actor=request.user,
        item_type=item_type,
        item_id=pk,
        summary=(
            f"Admin {request.user.get_username()} "
            f"{'unlocked' if item.admin_unlocked else 're-locked'} Dual coded {item_type} {pk}."
        ),
    )
    messages.info(
        request,
        f"{item_type.replace('_', ' ').title()} {pk} {'unlocked for editing' if item.admin_unlocked else 'locked as immutable'}.",
    )
    if item_type == "campaign":
        return redirect("campaign_detail", campaign_id=pk)
    if item_type == "report":
        return redirect("report_detail", report_id=pk)
    return redirect("excluded_campaign_detail", excluded_id=pk)


def campaigns(request):
    query = request.GET.get("q", "").strip()
    publisher = request.GET.get("publisher", "").strip()
    publisher_type = request.GET.get("publisher_type", "").strip()
    outcome = request.GET.get("outcome", "").strip()
    campaign_specificity = request.GET.get("campaign_specificity", "").strip()
    case_source_type = request.GET.get("case_source_type", "").strip()
    attack_classification = request.GET.get("attack_classification", "").strip()
    channel_transition = request.GET.get("channel_transition", "").strip()
    timing = request.GET.get("timing", "").strip()
    coder = request.GET.get("coder", "").strip()
    publication_date_from = request.GET.get("publication_date_from", "").strip()
    publication_date_to = request.GET.get("publication_date_to", "").strip()

    base_qs = verified_campaigns_qs()
    blind_pending = secondary_has_pending_blind_coding(request.user)
    blind_restricted = secondary_has_incomplete_sets(request.user)
    if blind_pending:
        base_qs = base_qs.filter(secondary_coder_user=request.user)

    campaigns_qs = base_qs

    if query:
        campaigns_qs = campaigns_qs.filter(
            Q(campaign_id__icontains=query)
            | Q(campaign_name__icontains=query)
            | Q(publisher__icontains=query)
        )
    if publisher:
        campaigns_qs = campaigns_qs.filter(publisher=publisher)
    if publisher_type:
        campaigns_qs = campaigns_qs.filter(publisher_type=publisher_type)
    if outcome:
        campaigns_qs = campaigns_qs.filter(outcome=outcome)
    if campaign_specificity:
        campaigns_qs = campaigns_qs.filter(campaign_specificity=campaign_specificity)
    if case_source_type:
        campaigns_qs = campaigns_qs.filter(case_source_type=case_source_type)
    if attack_classification:
        campaigns_qs = campaigns_qs.filter(attack_classification=attack_classification)
    if channel_transition:
        campaigns_qs = campaigns_qs.filter(channel_transition=channel_transition)
    if timing:
        campaigns_qs = campaigns_qs.filter(timing=timing)
    if coder:
        campaigns_qs = campaigns_qs.filter(coder=coder)

    date_from = parse_date(publication_date_from)
    date_to = parse_date(publication_date_to)
    if date_from:
        campaigns_qs = campaigns_qs.filter(publication_date__gte=date_from)
    if date_to:
        campaigns_qs = campaigns_qs.filter(publication_date__lte=date_to)

    ajax_partial = is_ajax_partial(request)
    filter_options: dict[str, Any] = {}
    if not ajax_partial:
        filter_options = {
            "publishers": base_qs.values_list("publisher", flat=True).distinct().order_by("publisher"),
            "publisher_types": base_qs.values_list("publisher_type", flat=True).distinct().order_by("publisher_type"),
            "outcomes": base_qs.values_list("outcome", flat=True).distinct().order_by("outcome"),
            "campaign_specificities": base_qs.values_list("campaign_specificity", flat=True).distinct().order_by("campaign_specificity"),
            "case_source_types": base_qs.values_list("case_source_type", flat=True).distinct().order_by("case_source_type"),
            "attack_classifications": base_qs.values_list("attack_classification", flat=True).distinct().order_by("attack_classification"),
            "channel_transitions": base_qs.values_list("channel_transition", flat=True).distinct().order_by("channel_transition"),
            "timings": base_qs.values_list("timing", flat=True).distinct().order_by("timing"),
            "coders": base_qs.values_list("coder", flat=True).distinct().order_by("coder"),
        }

    campaign_patterns = get_campaign_patterns(campaigns_qs)
    page_obj, per_page, pagination_query = paginate_queryset(request, campaigns_qs)

    context = build_context(
        request,
        {
            "campaigns": page_obj.object_list,
            "page_obj": page_obj,
            "per_page": per_page,
            "pagination_query": pagination_query,
            "total_count": page_obj.paginator.count,
            "blind_restricted": blind_restricted,
            "blind_pending": blind_pending,
            "campaign_patterns": campaign_patterns,
            "query": query,
            "selected_publisher": publisher,
            "selected_publisher_type": publisher_type,
            "selected_outcome": outcome,
            "selected_campaign_specificity": campaign_specificity,
            "selected_case_source_type": case_source_type,
            "selected_attack_classification": attack_classification,
            "selected_channel_transition": channel_transition,
            "selected_timing": timing,
            "selected_coder": coder,
            "publication_date_from": publication_date_from,
            "publication_date_to": publication_date_to,
            **filter_options,
        },
    )

    if ajax_partial:
        return render(request, "myapp/partials/campaigns_results.html", context)
    return render(request, "myapp/campaigns.html", context)


def campaign_detail(request, campaign_id):
    campaign = get_object_or_404(Campaign, campaign_id=campaign_id)
    if (
        (
            _is_llm_provenance(campaign.coder)
            or campaign.verification_status in (Campaign.VerificationStatus.PENDING, Campaign.VerificationStatus.REJECTED)
        )
        and not can_verify_llm_candidates(request.user)
    ):
        return HttpResponseForbidden("This LLM candidate campaign has not been verified yet.")

    if is_secondary_blind_blocked_for_item(request.user, "campaign", campaign):
        return HttpResponseForbidden(
            "Blind coding active: complete and finalize your assigned double-coding set before viewing primary campaign details."
        )

    return render(
        request,
        "myapp/campaign_detail.html",
        build_context(
            request,
            {
                "campaign": campaign,
                "is_immutable": is_record_immutable("campaign", campaign),
                "audit_logs": CodingAuditLog.objects.filter(
                    target_type="campaign", target_id=campaign_id
                )[:10],
            },
        ),
    )


@login_required
def new_campaign(request):
    if not can_create_or_edit_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can create campaigns.")

    initial_id = next_prefixed_id("CMP", Campaign.objects.all(), "campaign_id")
    form = CampaignForm(request.POST or None, initial={"campaign_id": initial_id})
    if request.method == "POST" and form.is_valid():
        campaign = form.save(commit=False)
        campaign.primary_coder_user = request.user
        campaign.verification_status = (
            Campaign.VerificationStatus.PENDING
            if _is_llm_provenance(campaign.coder)
            else Campaign.VerificationStatus.VERIFIED
        )
        campaign.save()
        record_coding_evidence(
            action="campaign_created",
            actor=request.user,
            item_type="campaign",
            item_id=campaign.campaign_id,
            summary=f"Created campaign {campaign.campaign_id} ({campaign.coder}).",
            evidence_payload=extract_primary_coding_dict("campaign", campaign),
        )
        messages.success(request, f"Campaign {campaign.campaign_id} saved.")
        if campaign.verification_status == Campaign.VerificationStatus.PENDING:
            return redirect("llm_candidate_campaigns")
        return redirect("campaign_detail", campaign_id=campaign.campaign_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "record_type": "campaign",
                "cheatsheet_map": get_cheatsheet_map("campaign"),
                "cheatsheet_list": get_cheatsheet_list("campaign"),
                "page_title": "New Campaign",
                "submit_label": "Create Campaign",
                "cancel_url_name": "campaigns",
            },
        ),
    )


@login_required
def edit_campaign(request, campaign_id):
    if not can_create_or_edit_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can edit campaigns.")

    campaign = get_object_or_404(Campaign, campaign_id=campaign_id)
    if is_record_immutable("campaign", campaign):
        return HttpResponseForbidden(
            "This Dual coded campaign is immutable. Only Admin can unlock it for editing."
        )
    if item_in_locked_completed_set("campaign", campaign) and not is_admin_user(request.user):
        return HttpResponseForbidden("This campaign belongs to a Complete double-coding set (Admin reopen required).")

    form = CampaignForm(request.POST or None, instance=campaign)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        updated.verification_status = (
            Campaign.VerificationStatus.PENDING
            if _is_llm_provenance(updated.coder)
            else Campaign.VerificationStatus.VERIFIED
        )
        updated.save()
        record_coding_evidence(
            action="campaign_edited",
            actor=request.user,
            item_type="campaign",
            item_id=updated.campaign_id,
            summary=f"Updated campaign {updated.campaign_id}.",
            evidence_payload=extract_primary_coding_dict("campaign", updated),
        )
        messages.success(request, f"Campaign {updated.campaign_id} updated.")
        return redirect("campaign_detail", campaign_id=updated.campaign_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "record_type": "campaign",
                "cheatsheet_map": get_cheatsheet_map("campaign"),
                "cheatsheet_list": get_cheatsheet_list("campaign"),
                "page_title": f"Edit Campaign {campaign.campaign_id}",
                "submit_label": "Save Changes",
                "cancel_url_name": "campaigns",
                "record": campaign,
            },
        ),
    )


@login_required
@require_POST
def delete_campaign(request, campaign_id):
    if not can_delete_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can delete campaigns.")

    campaign = get_object_or_404(Campaign, campaign_id=campaign_id)
    if is_record_immutable("campaign", campaign):
        return HttpResponseForbidden(
            "This Dual coded campaign is immutable. Only Admin can unlock it before deletion."
        )

    snapshot = extract_primary_coding_dict("campaign", campaign)
    campaign.delete()
    record_coding_evidence(
        action="campaign_deleted",
        actor=request.user,
        item_type="campaign",
        item_id=campaign_id,
        summary=f"Deleted campaign {campaign_id}.",
        evidence_payload=snapshot,
    )
    messages.success(request, f"Campaign {campaign_id} deleted.")
    return redirect("campaigns")


def reports(request):
    query = request.GET.get("q", "").strip()
    publisher = request.GET.get("publisher", "").strip()
    report_type = request.GET.get("report_type", "").strip()
    geographic_scope = request.GET.get("geographic_scope", "").strip()
    report_year = request.GET.get("report_year", "").strip()
    coder = request.GET.get("coder", "").strip()

    base_qs = verified_reports_qs()
    blind_pending = secondary_has_pending_blind_coding(request.user)
    blind_restricted = secondary_has_incomplete_sets(request.user)
    if blind_pending:
        base_qs = base_qs.filter(secondary_coder_user=request.user)

    reports_qs = base_qs
    if query:
        reports_qs = reports_qs.filter(
            Q(report_id__icontains=query)
            | Q(report_name__icontains=query)
            | Q(publisher__icontains=query)
        )
    if publisher:
        reports_qs = reports_qs.filter(publisher=publisher)
    if report_type:
        reports_qs = reports_qs.filter(report_type=report_type)
    if geographic_scope:
        reports_qs = reports_qs.filter(geographic_scope=geographic_scope)
    if report_year and report_year.isdigit():
        reports_qs = reports_qs.filter(report_year=int(report_year))
    if coder:
        reports_qs = reports_qs.filter(coder=coder)

    ajax_partial = is_ajax_partial(request)
    filter_options: dict[str, Any] = {}
    if not ajax_partial:
        filter_options = {
            "publishers": base_qs.values_list("publisher", flat=True).distinct().order_by("publisher"),
            "report_types": base_qs.values_list("report_type", flat=True).distinct().order_by("report_type"),
            "geographic_scopes": base_qs.values_list("geographic_scope", flat=True).distinct().order_by("geographic_scope"),
            "report_years": base_qs.values_list("report_year", flat=True).distinct().order_by("-report_year"),
            "coders": base_qs.values_list("coder", flat=True).distinct().order_by("coder"),
        }

    report_patterns = get_report_patterns(reports_qs)
    page_obj, per_page, pagination_query = paginate_queryset(request, reports_qs)

    context = build_context(
        request,
        {
            "reports": page_obj.object_list,
            "page_obj": page_obj,
            "per_page": per_page,
            "pagination_query": pagination_query,
            "total_count": page_obj.paginator.count,
            "blind_restricted": blind_restricted,
            "blind_pending": blind_pending,
            "report_patterns": report_patterns,
            "query": query,
            "selected_publisher": publisher,
            "selected_report_type": report_type,
            "selected_geographic_scope": geographic_scope,
            "selected_report_year": report_year,
            "selected_coder": coder,
            **filter_options,
        },
    )

    if ajax_partial:
        return render(request, "myapp/partials/reports_results.html", context)
    return render(request, "myapp/reports.html", context)


def report_detail(request, report_id):
    report = get_object_or_404(Report, report_id=report_id)
    if (
        (
            _is_llm_provenance(report.coder)
            or report.verification_status in (Report.VerificationStatus.PENDING, Report.VerificationStatus.REJECTED)
        )
        and not can_verify_llm_candidates(request.user)
    ):
        return HttpResponseForbidden("This LLM candidate report has not been verified yet.")

    if is_secondary_blind_blocked_for_item(request.user, "report", report):
        return HttpResponseForbidden(
            "Blind coding active: complete and finalize your assigned double-coding set before viewing primary report details."
        )

    return render(
        request,
        "myapp/report_detail.html",
        build_context(
            request,
            {
                "report": report,
                "is_immutable": is_record_immutable("report", report),
                "audit_logs": CodingAuditLog.objects.filter(
                    target_type="report", target_id=report_id
                )[:10],
            },
        ),
    )


@login_required
def new_report(request):
    if not can_create_or_edit_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can create reports.")

    initial_id = next_prefixed_id("REP", Report.objects.all(), "report_id")
    form = ReportForm(request.POST or None, initial={"report_id": initial_id})
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.primary_coder_user = request.user
        report.verification_status = (
            Report.VerificationStatus.PENDING
            if _is_llm_provenance(report.coder)
            else Report.VerificationStatus.VERIFIED
        )
        report.save()
        record_coding_evidence(
            action="report_created",
            actor=request.user,
            item_type="report",
            item_id=report.report_id,
            summary=f"Created report {report.report_id} ({report.coder}).",
            evidence_payload=extract_primary_coding_dict("report", report),
        )
        messages.success(request, f"Report {report.report_id} saved.")
        if report.verification_status == Report.VerificationStatus.PENDING:
            return redirect("llm_candidate_reports")
        return redirect("report_detail", report_id=report.report_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "record_type": "report",
                "cheatsheet_map": get_cheatsheet_map("report"),
                "cheatsheet_list": get_cheatsheet_list("report"),
                "page_title": "New Report",
                "submit_label": "Create Report",
                "cancel_url_name": "reports",
            },
        ),
    )


@login_required
def edit_report(request, report_id):
    if not can_create_or_edit_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can edit reports.")

    report = get_object_or_404(Report, report_id=report_id)
    if is_record_immutable("report", report):
        return HttpResponseForbidden(
            "This Dual coded report is immutable. Only Admin can unlock it for editing."
        )
    if item_in_locked_completed_set("report", report) and not is_admin_user(request.user):
        return HttpResponseForbidden("This report belongs to a Complete double-coding set (Admin reopen required).")

    form = ReportForm(request.POST or None, instance=report)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        updated.verification_status = (
            Report.VerificationStatus.PENDING
            if _is_llm_provenance(updated.coder)
            else Report.VerificationStatus.VERIFIED
        )
        updated.save()
        record_coding_evidence(
            action="report_edited",
            actor=request.user,
            item_type="report",
            item_id=updated.report_id,
            summary=f"Updated report {updated.report_id}.",
            evidence_payload=extract_primary_coding_dict("report", updated),
        )
        messages.success(request, f"Report {updated.report_id} updated.")
        return redirect("report_detail", report_id=updated.report_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "record_type": "report",
                "cheatsheet_map": get_cheatsheet_map("report"),
                "cheatsheet_list": get_cheatsheet_list("report"),
                "page_title": f"Edit Report {report.report_id}",
                "submit_label": "Save Changes",
                "cancel_url_name": "reports",
                "record": report,
            },
        ),
    )


@login_required
@require_POST
def delete_report(request, report_id):
    if not can_delete_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can delete reports.")

    report = get_object_or_404(Report, report_id=report_id)
    if is_record_immutable("report", report):
        return HttpResponseForbidden(
            "This Dual coded report is immutable. Only Admin can unlock it before deletion."
        )

    snapshot = extract_primary_coding_dict("report", report)
    report.delete()
    record_coding_evidence(
        action="report_deleted",
        actor=request.user,
        item_type="report",
        item_id=report_id,
        summary=f"Deleted report {report_id}.",
        evidence_payload=snapshot,
    )
    messages.success(request, f"Report {report_id} deleted.")
    return redirect("reports")


def excluded_campaigns(request):
    query = request.GET.get("q", "").strip()
    publisher = request.GET.get("publisher", "").strip()
    rule_triggered = request.GET.get("rule_triggered", "").strip()
    evaluator = request.GET.get("evaluator", "").strip()

    base_qs = verified_excluded_qs()
    blind_pending = secondary_has_pending_blind_coding(request.user)
    blind_restricted = secondary_has_incomplete_sets(request.user)
    if blind_pending:
        base_qs = base_qs.filter(secondary_coder_user=request.user)

    excluded_qs = base_qs
    if query:
        excluded_qs = excluded_qs.filter(
            Q(excluded_id__icontains=query)
            | Q(campaign_name__icontains=query)
            | Q(publisher__icontains=query)
            | Q(exclusion_reason__icontains=query)
        )
    if publisher:
        excluded_qs = excluded_qs.filter(publisher=publisher)
    if rule_triggered:
        excluded_qs = excluded_qs.filter(rule_triggered=rule_triggered)
    if evaluator:
        excluded_qs = excluded_qs.filter(evaluator=evaluator)

    ajax_partial = is_ajax_partial(request)
    filter_options: dict[str, Any] = {}
    if not ajax_partial:
        filter_options = {
            "publishers": base_qs.values_list("publisher", flat=True).distinct().order_by("publisher"),
            "rules": base_qs.values_list("rule_triggered", flat=True).distinct().order_by("rule_triggered"),
            "evaluators": base_qs.values_list("evaluator", flat=True).distinct().order_by("evaluator"),
        }

    excluded_patterns = get_excluded_patterns(excluded_qs)
    page_obj, per_page, pagination_query = paginate_queryset(request, excluded_qs)

    context = build_context(
        request,
        {
            "excluded_campaigns": page_obj.object_list,
            "page_obj": page_obj,
            "per_page": per_page,
            "pagination_query": pagination_query,
            "total_count": page_obj.paginator.count,
            "blind_restricted": blind_restricted,
            "blind_pending": blind_pending,
            "excluded_patterns": excluded_patterns,
            "query": query,
            "selected_publisher": publisher,
            "selected_rule": rule_triggered,
            "selected_evaluator": evaluator,
            **filter_options,
        },
    )

    if ajax_partial:
        return render(request, "myapp/partials/excluded_results.html", context)
    return render(request, "myapp/excluded_campaigns.html", context)


def excluded_campaign_detail(request, excluded_id):
    excluded_campaign = get_object_or_404(ExcludedCampaign, excluded_id=excluded_id)
    if (
        (
            _is_llm_provenance(excluded_campaign.evaluator)
            or excluded_campaign.verification_status
            in (Campaign.VerificationStatus.PENDING, Campaign.VerificationStatus.REJECTED)
        )
        and not can_verify_llm_candidates(request.user)
    ):
        return HttpResponseForbidden("This exclusion candidate is still pending verification.")

    if is_secondary_blind_blocked_for_item(request.user, "excluded_campaign", excluded_campaign):
        return HttpResponseForbidden(
            "Blind coding active: complete and finalize your assigned double-coding set before viewing primary exclusion details."
        )

    return render(
        request,
        "myapp/excluded_campaign_detail.html",
        build_context(
            request,
            {
                "excluded_campaign": excluded_campaign,
                "is_immutable": is_record_immutable("excluded_campaign", excluded_campaign),
                "audit_logs": CodingAuditLog.objects.filter(
                    target_type="excluded_campaign", target_id=excluded_id
                )[:10],
            },
        ),
    )


@login_required
def new_excluded_campaign(request):
    if not can_log_exclusion(request.user):
        return HttpResponseForbidden("Only Primary coder, Secondary coder (exception), or Admin can log exclusions.")

    from_campaign_id = request.GET.get("from_campaign", "").strip()
    source_campaign = None
    if from_campaign_id:
        source_campaign = Campaign.objects.filter(campaign_id=from_campaign_id).first()

    is_pure_secondary = (
        is_secondary_coder(request.user)
        and not is_primary_coder(request.user)
        and not is_admin_user(request.user)
    )
    if (
        is_pure_secondary
        and source_campaign is not None
        and source_campaign.secondary_coder_user_id == request.user.id
        and source_campaign.secondary_coding_locked
    ):
        return HttpResponseForbidden(
            "Secondary coding for this campaign is already finalized and locked."
        )

    initial_data: dict[str, Any] = {
        "excluded_id": next_prefixed_id("EXC", ExcludedCampaign.objects.all(), "excluded_id"),
        "evaluator": request.user.get_username(),
    }
    if source_campaign:
        initial_data.update(
            {
                "campaign_name": source_campaign.campaign_name,
                "publisher": source_campaign.publisher,
                "information_website": source_campaign.information_website,
            }
        )

    form = ExcludedCampaignForm(request.POST or None, initial=initial_data)
    if request.method == "POST" and form.is_valid():
        exc = form.save(commit=False)
        if is_pure_secondary:
            if not exc.evaluator or _is_llm_provenance(exc.evaluator):
                exc.evaluator = request.user.get_username()
            exc.verification_status = Campaign.VerificationStatus.PENDING
            exc.coding_status = Campaign.CodingStatus.CANDIDATE
        else:
            exc.verification_status = (
                Campaign.VerificationStatus.PENDING
                if _is_llm_provenance(exc.evaluator)
                else Campaign.VerificationStatus.VERIFIED
            )
        exc.primary_coder_user = (
            source_campaign.primary_coder_user if source_campaign and is_pure_secondary else request.user
        )
        exc.save()

        parent_set = None
        if is_pure_secondary and source_campaign is not None:
            parent_set = find_parent_double_set("campaign", source_campaign)
            sec_payload = dict(source_campaign.secondary_coding or {})
            sec_payload["__proposed_table__"] = "excluded_campaign"
            sec_payload["__exclusion_proposal__"] = {
                "excluded_id": exc.excluded_id,
                "rule_triggered": exc.rule_triggered,
                "exclusion_reason": exc.exclusion_reason,
                "proposed_by": request.user.get_username(),
            }
            source_campaign.secondary_coding = sec_payload
            source_campaign.secondary_coding_locked = True
            source_campaign.save(update_fields=["secondary_coding", "secondary_coding_locked"])

        record_coding_evidence(
            action="exclusion_exception_logged" if is_pure_secondary else "excluded_campaign_created",
            actor=request.user,
            item_type="excluded_campaign",
            item_id=exc.excluded_id,
            double_coding_set=parent_set,
            summary=(
                f"Logged exclusion {'candidate ' if is_pure_secondary else ''}{exc.excluded_id} ({exc.rule_triggered})"
                + (f" from campaign {from_campaign_id}" if from_campaign_id else "")
                + "."
            ),
            evidence_payload={
                "from_campaign": from_campaign_id,
                "verification_status": exc.verification_status,
                **extract_primary_coding_dict("excluded_campaign", exc),
            },
        )
        if is_pure_secondary:
            messages.success(
                request,
                f"Exclusion candidate {exc.excluded_id} submitted for review (not added to main Exclusion Log until verified/agreed).",
            )
            if source_campaign:
                return redirect("agreement_diff_view", item_type="campaign", item_id=source_campaign.campaign_id)
            return redirect("secondary_coding_campaigns")

        messages.success(request, f"Exclusion log {exc.excluded_id} recorded.")
        if exc.verification_status == Campaign.VerificationStatus.PENDING:
            return redirect("llm_candidate_excluded_campaigns")
        return redirect("excluded_campaign_detail", excluded_id=exc.excluded_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "record_type": "excluded_campaign",
                "cheatsheet_map": get_cheatsheet_map("excluded_campaign"),
                "cheatsheet_list": get_cheatsheet_list("excluded_campaign"),
                "page_title": (
                    "Propose Exclusion Exception (Candidate Queue)"
                    if is_pure_secondary
                    else "Log Excluded Campaign"
                ),
                "submit_label": "Submit Exclusion Candidate" if is_pure_secondary else "Record Exclusion",
                "cancel_url_name": "secondary_coding_campaigns" if is_pure_secondary else "excluded_campaigns",
            },
        ),
    )


@login_required
def edit_excluded_campaign(request, excluded_id):
    if not can_create_or_edit_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can edit excluded campaigns.")

    exc = get_object_or_404(ExcludedCampaign, excluded_id=excluded_id)
    if is_record_immutable("excluded_campaign", exc):
        return HttpResponseForbidden(
            "This Dual coded excluded campaign is immutable. Only Admin can unlock it for editing."
        )
    if item_in_locked_completed_set("excluded_campaign", exc) and not is_admin_user(request.user):
        return HttpResponseForbidden("This record belongs to a Complete double-coding set (Admin reopen required).")

    form = ExcludedCampaignForm(request.POST or None, instance=exc)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        updated.verification_status = (
            Campaign.VerificationStatus.PENDING
            if _is_llm_provenance(updated.evaluator)
            else Campaign.VerificationStatus.VERIFIED
        )
        updated.save()
        record_coding_evidence(
            action="excluded_campaign_edited",
            actor=request.user,
            item_type="excluded_campaign",
            item_id=updated.excluded_id,
            summary=f"Updated excluded campaign {updated.excluded_id}.",
            evidence_payload=extract_primary_coding_dict("excluded_campaign", updated),
        )
        messages.success(request, f"Excluded campaign {updated.excluded_id} updated.")
        return redirect("excluded_campaign_detail", excluded_id=updated.excluded_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "record_type": "excluded_campaign",
                "cheatsheet_map": get_cheatsheet_map("excluded_campaign"),
                "cheatsheet_list": get_cheatsheet_list("excluded_campaign"),
                "page_title": f"Edit Excluded Campaign {exc.excluded_id}",
                "submit_label": "Save Changes",
                "cancel_url_name": "excluded_campaigns",
                "record": exc,
            },
        ),
    )


@login_required
@require_POST
def delete_excluded_campaign(request, excluded_id):
    if not can_delete_main_records(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can delete excluded campaigns.")

    exc = get_object_or_404(ExcludedCampaign, excluded_id=excluded_id)
    if is_record_immutable("excluded_campaign", exc):
        return HttpResponseForbidden(
            "This Dual coded excluded campaign is immutable. Only Admin can unlock it before deletion."
        )

    snapshot = extract_primary_coding_dict("excluded_campaign", exc)
    exc.delete()
    record_coding_evidence(
        action="excluded_campaign_deleted",
        actor=request.user,
        item_type="excluded_campaign",
        item_id=excluded_id,
        summary=f"Deleted excluded campaign {excluded_id}.",
        evidence_payload=snapshot,
    )
    messages.success(request, f"Excluded campaign {excluded_id} deleted.")
    return redirect("excluded_campaigns")
