"""LLM Candidate ingestion (PDF/URL/Text) and human-verification queue views."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from myapp.forms import CampaignForm, ExcludedCampaignForm, ReportForm
from myapp.models import Campaign, Candidate, ExcludedCampaign, Report
from myapp.roles import can_use_llm_service, can_verify_llm_candidates
from myapp.services.agreement_service import variables_for_item_type
from myapp.services.cheatsheet_service import get_cheatsheet_list, get_cheatsheet_map
from myapp.services.llm_candidate_service import (
    create_candidate_from_source,
    pending_llm_campaigns_qs,
    pending_llm_excluded_qs,
    pending_llm_reports_qs,
    verify_candidate_item,
)
from myapp.views.helpers import build_context

_CANDIDATE_CONFIG: dict[str, dict[str, Any]] = {
    "campaign": {
        "model": Campaign,
        "pk_field": "campaign_id",
        "form_class": CampaignForm,
        "back_url_name": "llm_candidate_campaigns",
        "detail_url_name": "campaign_detail",
        "detail_kwarg": "campaign_id",
        "label": "Campaign",
        "list_label": "Campaigns",
    },
    "report": {
        "model": Report,
        "pk_field": "report_id",
        "form_class": ReportForm,
        "back_url_name": "llm_candidate_reports",
        "detail_url_name": "report_detail",
        "detail_kwarg": "report_id",
        "label": "Report",
        "list_label": "Reports",
    },
    "excluded_campaign": {
        "model": ExcludedCampaign,
        "pk_field": "excluded_id",
        "form_class": ExcludedCampaignForm,
        "back_url_name": "llm_candidate_excluded_campaigns",
        "detail_url_name": "excluded_campaign_detail",
        "detail_kwarg": "excluded_id",
        "label": "Excluded campaign",
        "list_label": "Excluded Campaigns",
    },
}


def _candidate_hub_context(section_mode: str, *, target_type: str | None = None) -> dict[str, Any]:
    sources = (
        Candidate.objects.filter(target_type=target_type)[:15]
        if target_type
        else Candidate.objects.all()[:20]
    )
    return {
        "section_mode": section_mode,
        "candidate_campaigns": pending_llm_campaigns_qs(),
        "candidate_reports": pending_llm_reports_qs(),
        "candidate_excluded": pending_llm_excluded_qs(),
        "submitted_sources": sources,
    }


def _handle_candidate_detail(request, item_type: str, candidate_id: str):
    if not can_verify_llm_candidates(request.user):
        return HttpResponseForbidden(
            f"Only Primary coder or Admin can verify LLM candidate {item_type.replace('_', ' ')}s."
        )

    cfg = _CANDIDATE_CONFIG[item_type]
    item = get_object_or_404(cfg["model"], **{cfg["pk_field"]: candidate_id})
    form = cfg["form_class"](request.POST or None, instance=item)

    if request.method == "POST":
        decision = request.POST.get("decision", "approve").strip()
        if decision == "reject":
            verify_candidate_item(
                item_type=item_type,
                item=item,
                decision="reject",
                updated_fields=None,
                actor=request.user,
            )
            messages.warning(request, f"{cfg['label']} {candidate_id} rejected.")
            return redirect(cfg["back_url_name"])

        updated_fields = None
        if decision == "edit_approve":
            if form.is_valid():
                updated_fields = {
                    field: form.cleaned_data[field]
                    for field, _ in variables_for_item_type(item_type)
                    if field in form.cleaned_data
                }
            else:
                messages.error(request, f"Validation error while editing candidate: {form.errors.as_text()}")
                return render(
                    request,
                    "myapp/llm_candidate_detail.html",
                    build_context(
                        request,
                        {
                            "item_type": item_type,
                            "item": item,
                            "item_id": candidate_id,
                            "form": form,
                            "cheatsheet_map": get_cheatsheet_map(item_type),
                            "cheatsheet_list": get_cheatsheet_list(item_type),
                            "back_url_name": cfg["back_url_name"],
                        },
                    ),
                )

        verify_candidate_item(
            item_type=item_type,
            item=item,
            decision=decision,
            updated_fields=updated_fields,
            actor=request.user,
        )
        messages.success(
            request,
            f"{cfg['label']} {candidate_id} verified ('Human verified') and moved to {cfg['list_label']}.",
        )
        return redirect(cfg["detail_url_name"], **{cfg["detail_kwarg"]: candidate_id})

    return render(
        request,
        "myapp/llm_candidate_detail.html",
        build_context(
            request,
            {
                "item_type": item_type,
                "item": item,
                "item_id": candidate_id,
                "form": form,
                "cheatsheet_map": get_cheatsheet_map(item_type),
                "cheatsheet_list": get_cheatsheet_list(item_type),
                "back_url_name": cfg["back_url_name"],
            },
        ),
    )


@login_required
def llm_candidates_hub(request):
    if not can_verify_llm_candidates(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can access LLM Candidates.")

    if request.method == "POST":
        if not can_use_llm_service(request.user):
            return HttpResponseForbidden("Only Primary coder or Admin can invoke LLM candidate coding.")
        target_type = request.POST.get("target_type", "campaign").strip()
        title = request.POST.get("title", "").strip()
        source_url = request.POST.get("source_url", "").strip()
        raw_text = request.POST.get("raw_text", "").strip()
        uploaded = request.FILES.get("source_document")
        document_name = uploaded.name if uploaded is not None else ""
        file_bytes = uploaded.read() if uploaded is not None else None

        if not (source_url or raw_text or file_bytes is not None):
            messages.error(request, "Provide a source URL, uploaded PDF/document, or text excerpt.")
        else:
            try:
                candidate = create_candidate_from_source(
                    target_type=target_type,
                    title=title,
                    source_url=source_url,
                    raw_text=raw_text,
                    document_name=document_name,
                    file_bytes=file_bytes,
                    actor=request.user,
                )
            except ValueError as err:
                messages.error(request, str(err))
            else:
                if candidate.target_type == "excluded_campaign" and target_type == "campaign":
                    messages.warning(
                        request,
                        f"Source {candidate.candidate_id} did not meet Campaign eligibility Gates #1-#3 and was routed to Exclusion Candidates ({candidate.linked_excluded_id}).",
                    )
                else:
                    messages.success(
                        request,
                        f"Source {candidate.candidate_id} processed with 'LLM assisted' provenance and queued for verification.",
                    )
                if candidate.linked_report_id:
                    return redirect("llm_candidate_report_detail", candidate_id=candidate.linked_report_id)
                if candidate.linked_excluded_id:
                    return redirect("llm_candidate_excluded_campaign_detail", candidate_id=candidate.linked_excluded_id)
                if candidate.linked_campaign_id:
                    return redirect("llm_candidate_campaign_detail", candidate_id=candidate.linked_campaign_id)

    return render(
        request,
        "myapp/llm_candidates.html",
        build_context(request, _candidate_hub_context("hub")),
    )


@login_required
def llm_candidate_campaigns(request):
    if not can_verify_llm_candidates(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can review LLM candidate campaigns.")
    return render(
        request,
        "myapp/llm_candidates.html",
        build_context(request, _candidate_hub_context("campaigns", target_type="campaign")),
    )


@login_required
def llm_candidate_campaign_detail(request, candidate_id):
    return _handle_candidate_detail(request, "campaign", candidate_id)


@login_required
def llm_candidate_reports(request):
    if not can_verify_llm_candidates(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can review LLM candidate reports.")
    return render(
        request,
        "myapp/llm_candidates.html",
        build_context(request, _candidate_hub_context("reports", target_type="report")),
    )


@login_required
def llm_candidate_report_detail(request, candidate_id):
    return _handle_candidate_detail(request, "report", candidate_id)


@login_required
def llm_candidate_excluded_campaigns(request):
    if not can_verify_llm_candidates(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can review excluded candidates.")
    return render(
        request,
        "myapp/llm_candidates.html",
        build_context(request, _candidate_hub_context("excluded", target_type="excluded_campaign")),
    )


@login_required
def llm_candidate_excluded_campaign_detail(request, candidate_id):
    return _handle_candidate_detail(request, "excluded_campaign", candidate_id)
