"""Secondary Coder blind coding workspace, completeness enforcement, and Admin unlock views."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from myapp.constants import ITEM_TYPES
from myapp.forms import parse_secondary_post_values
from myapp.models import Campaign, DoubleCodingSet, ExcludedCampaign, Report
from myapp.roles import (
    can_unlock_secondary_coding,
    clear_user_role_cache,
    is_admin_user,
    is_primary_coder,
    is_secondary_coder,
)
from myapp.services.agreement_service import (
    double_set_all_items_secondary_locked,
    get_item_and_pk,
    recalculate_set_average_agreement,
    record_coding_evidence,
    validate_secondary_coding_complete,
    variables_for_item_type,
)
from myapp.services.cheatsheet_service import (
    CATEGORICAL_CHOICES_BY_TYPE,
    MULTI_TAXONOMY_CHOICES,
    get_cheatsheet_list,
    get_cheatsheet_map,
)
from myapp.views.helpers import build_context, find_parent_double_set


@login_required
def secondary_coding_campaigns(request):
    if not (is_secondary_coder(request.user) or is_admin_user(request.user)):
        return HttpResponseForbidden("Blind secondary coding workspace is restricted to Secondary coder or Admin.")

    if is_admin_user(request.user):
        assigned_sets = DoubleCodingSet.objects.prefetch_related(
            "campaigns", "reports", "excluded_campaigns"
        ).all()
        assigned_campaigns = Campaign.objects.filter(coding_status=Campaign.CodingStatus.DOUBLE)
        assigned_reports = Report.objects.filter(coding_status=Report.CodingStatus.DOUBLE)
        assigned_excluded = ExcludedCampaign.objects.filter(coding_status=Campaign.CodingStatus.DOUBLE)
    else:
        assigned_sets = DoubleCodingSet.objects.filter(
            secondary_coder=request.user
        ).prefetch_related("campaigns", "reports", "excluded_campaigns")
        assigned_campaigns = Campaign.objects.filter(secondary_coder_user=request.user)
        assigned_reports = Report.objects.filter(secondary_coder_user=request.user)
        assigned_excluded = ExcludedCampaign.objects.filter(secondary_coder_user=request.user)

    annotated_sets = []
    for ds in assigned_sets:
        all_locked, pending_ids = double_set_all_items_secondary_locked(ds)
        total_items = len(ds.campaigns.all()) + len(ds.reports.all()) + len(ds.excluded_campaigns.all())
        annotated_sets.append(
            {
                "set": ds,
                "all_items_coded": total_items > 0 and all_locked,
                "pending_ids": pending_ids,
                "total_items": total_items,
            }
        )

    return render(
        request,
        "myapp/secondary_coding.html",
        build_context(
            request,
            {
                "assigned_sets": annotated_sets,
                "assigned_campaigns": assigned_campaigns,
                "assigned_reports": assigned_reports,
                "assigned_excluded": assigned_excluded,
            },
        ),
    )


@login_required
def secondary_coding_campaign_review(request, campaign_id):
    return secondary_coding_item_review(request, item_type="campaign", item_id=campaign_id)


@login_required
def secondary_coding_item_review(request, item_type: str, item_id: str):
    if item_type not in ITEM_TYPES:
        return HttpResponseForbidden("Invalid item type.")

    if is_primary_coder(request.user) and not is_admin_user(request.user):
        return HttpResponseForbidden(
            "Primary coder cannot perform blind secondary coding for their own primary coding."
        )

    item, pk = get_item_and_pk(item_type, item_id)
    is_owner_secondary = getattr(item, "secondary_coder_user_id", None) == request.user.id
    if not (is_admin_user(request.user) or (is_secondary_coder(request.user) and is_owner_secondary)):
        return HttpResponseForbidden("You are not assigned as Secondary coder for this item.")

    parent_set = find_parent_double_set(item_type, item)
    variables = variables_for_item_type(item_type)
    cheatsheet_map = get_cheatsheet_map(item_type)
    cat_choices_map = CATEGORICAL_CHOICES_BY_TYPE.get(item_type, {})

    def _build_field_rows(source_data: dict[str, Any]) -> list[dict[str, Any]]:
        rows = []
        for field, label in variables:
            val = source_data.get(field, "")
            field_kind = "text"
            if field in MULTI_TAXONOMY_CHOICES:
                field_kind = "multi"
            elif field in cat_choices_map:
                field_kind = "categorical"
            elif field == "publication_date":
                field_kind = "date"

            rows.append(
                {
                    "field": field,
                    "label": label,
                    "kind": field_kind,
                    "choices": MULTI_TAXONOMY_CHOICES.get(field) or cat_choices_map.get(field, []),
                    "value": val,
                    "display_value": ", ".join(val) if isinstance(val, list) else ("" if val is None else str(val)),
                    "help": cheatsheet_map.get(field, {}),
                }
            )
        return rows

    if request.method == "POST":
        action = request.POST.get("action", "save_draft").strip()

        if action == "unlock":
            if not can_unlock_secondary_coding(request.user):
                return HttpResponseForbidden(
                    "Only Admin can unlock already-locked secondary coding."
                )
            item.secondary_coding_locked = False
            item.save(update_fields=["secondary_coding_locked"])
            if parent_set and parent_set.status != DoubleCodingSet.Status.COMPLETE:
                parent_set.secondary_submitted = False
                parent_set.status = DoubleCodingSet.Status.IN_PROGRESS
                parent_set.save(update_fields=["secondary_submitted", "status"])
            clear_user_role_cache(getattr(item, "secondary_coder_user", None))
            record_coding_evidence(
                action="secondary_coding_unlocked",
                actor=request.user,
                item_type=item_type,
                item_id=pk,
                double_coding_set=parent_set,
                summary=f"Admin {request.user.get_username()} unlocked secondary coding for {item_type} {pk}; Secondary coder must re-code and re-lock.",
            )
            messages.info(request, f"Secondary coding unlocked for {pk}.")
            return redirect("secondary_coding_item_review", item_type=item_type, item_id=pk)

        if item.secondary_coding_locked:
            return HttpResponseForbidden(
                "Secondary coding for this item is finalized and locked. Only Admin can unlock it."
            )

        if parent_set and parent_set.status == DoubleCodingSet.Status.COMPLETE and not is_admin_user(request.user):
            return HttpResponseForbidden("Double coding set is Complete and locked.")

        coded_payload = parse_secondary_post_values(item_type, request.POST)
        finalize = action == "finalize"
        if finalize:
            missing_labels = validate_secondary_coding_complete(item_type, coded_payload)
            if missing_labels:
                messages.error(
                    request,
                    f"Cannot finalize {pk}: complete all variables first ({', '.join(missing_labels[:5])}).",
                )
                return render(
                    request,
                    "myapp/secondary_coding_review.html",
                    build_context(
                        request,
                        {
                            "item_type": item_type,
                            "item": item,
                            "item_id": pk,
                            "field_rows": _build_field_rows(coded_payload),
                            "cheatsheet_list": get_cheatsheet_list(item_type),
                            "parent_set": parent_set,
                        },
                    ),
                    status=400,
                )

        item.secondary_coding = coded_payload
        if finalize:
            item.secondary_coding_locked = True
        item.save(update_fields=["secondary_coding", "secondary_coding_locked"])
        clear_user_role_cache(request.user)

        record_coding_evidence(
            action="secondary_coding_finalized" if finalize else "secondary_coding_saved",
            actor=request.user,
            item_type=item_type,
            item_id=pk,
            double_coding_set=parent_set,
            summary=(
                f"Secondary coder {'finalized and locked' if finalize else 'saved draft'} "
                f"independent coding for {item_type} {pk}."
            ),
            evidence_payload={"secondary_coding": coded_payload},
        )
        if parent_set:
            recalculate_set_average_agreement(parent_set)

        messages.success(
            request,
            f"Secondary coding for {pk} {'finalized and locked' if finalize else 'saved as draft'}.",
        )
        if finalize:
            return redirect("agreement_diff_view", item_type=item_type, item_id=pk)
        return redirect("secondary_coding_item_review", item_type=item_type, item_id=pk)

    secondary_data = item.secondary_coding if isinstance(item.secondary_coding, dict) else {}
    return render(
        request,
        "myapp/secondary_coding_review.html",
        build_context(
            request,
            {
                "item_type": item_type,
                "item": item,
                "item_id": pk,
                "field_rows": _build_field_rows(secondary_data),
                "cheatsheet_list": get_cheatsheet_list(item_type),
                "parent_set": parent_set,
            },
        ),
    )


@login_required
@require_POST
def secondary_submit_set(request, set_id: str):
    if is_primary_coder(request.user) and not is_admin_user(request.user):
        return HttpResponseForbidden("Primary coder cannot submit Secondary coding sets.")

    double_set = get_object_or_404(
        DoubleCodingSet.objects.prefetch_related("campaigns", "reports", "excluded_campaigns"),
        set_id=set_id,
    )
    if not (
        is_admin_user(request.user)
        or (is_secondary_coder(request.user) and double_set.secondary_coder_id == request.user.id)
    ):
        return HttpResponseForbidden("Only the assigned Secondary coder or Admin can submit this set.")

    if double_set.status == DoubleCodingSet.Status.COMPLETE and not is_admin_user(request.user):
        return HttpResponseForbidden("Double coding set is Complete and locked.")

    all_locked, pending_ids = double_set_all_items_secondary_locked(double_set)
    total_items = (
        len(double_set.campaigns.all())
        + len(double_set.reports.all())
        + len(double_set.excluded_campaigns.all())
    )
    if total_items == 0 or not all_locked:
        return HttpResponse(
            f"Cannot finalize set {double_set.set_id}: you must code and lock every assigned item first ({', '.join(pending_ids) or 'no items assigned'}).",
            status=400,
        )

    double_set.secondary_submitted = True
    if double_set.status == DoubleCodingSet.Status.IN_PROGRESS:
        double_set.status = DoubleCodingSet.Status.JUDGE_REVIEW
    double_set.save(update_fields=["secondary_submitted", "status"])
    clear_user_role_cache(request.user)
    recalculate_set_average_agreement(double_set)

    record_coding_evidence(
        action="secondary_set_submitted",
        actor=request.user,
        item_type="double_coding_set",
        item_id=double_set.set_id,
        double_coding_set=double_set,
        summary=f"Secondary coder finalized DoubleCodingSet {double_set.set_id}; items ready for agreement review.",
        evidence_payload={"average_agreement_rate": double_set.average_agreement_rate},
    )
    messages.success(
        request,
        f"Double coding set {double_set.set_id} finalized. You can now review the Diff Engine and Agreement session.",
    )
    return redirect("agreement_set_detail", set_id=double_set.set_id)
