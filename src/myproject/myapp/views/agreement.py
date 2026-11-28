"""Agreement dashboard, double-coding set management, Diff Engine, and evidence views."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from myapp.constants import ITEM_TYPES
from myapp.forms import DoubleCodingSetForm
from myapp.models import Campaign, CodingComment, DoubleCodingSet
from myapp.roles import (
    can_manage_double_sets,
    can_participate_in_agreement,
    can_reopen_completed_set,
    can_resolve_agreement,
    can_unlock_secondary_coding,
    can_use_llm_service,
    clear_user_role_cache,
    get_user_role,
    is_admin_user,
    is_judge,
    is_primary_coder,
    is_secondary_coder,
)
from myapp.services.agreement_service import (
    agreement_audit_logs_qs,
    compute_item_diff,
    double_set_all_items_secondary_locked,
    finalize_item_agreement,
    get_item_and_pk,
    item_comments_queryset,
    recalculate_set_average_agreement,
    record_coding_evidence,
    resolve_table_disagreement_to_excluded,
    run_llm_disagreement_analysis,
    variables_for_item_type,
)
from myapp.services.llm_candidate_service import next_prefixed_id
from myapp.views.helpers import (
    build_context,
    find_parent_double_set,
    sync_double_coding_set_items,
)


@login_required
def agreement_dashboard(request):
    if not can_participate_in_agreement(request.user):
        return HttpResponseForbidden("Only Primary coder, Secondary coder, Judge, or Admin can access Agreement.")

    set_form = None
    if request.method == "POST":
        if not can_manage_double_sets(request.user):
            return HttpResponseForbidden("Only Primary coder or Admin can create double coding sets.")
        initial_set_id = next_prefixed_id("DCS", DoubleCodingSet.objects.all(), "set_id")
        set_form = DoubleCodingSetForm(
            request.POST,
            current_user=request.user,
            initial={"set_id": initial_set_id, "primary_coder": request.user},
        )
        if set_form.is_valid():
            double_set = set_form.save()
            sync_double_coding_set_items(double_set)
            clear_user_role_cache(double_set.secondary_coder)
            record_coding_evidence(
                action="double_set_created",
                actor=request.user,
                item_type="double_coding_set",
                item_id=double_set.set_id,
                double_coding_set=double_set,
                summary=(
                    f"Created DoubleCodingSet {double_set.set_id} ('{double_set.name}') "
                    f"assigned to primary={double_set.primary_coder}, secondary={double_set.secondary_coder}, judge={double_set.judge}."
                ),
                evidence_payload={
                    "campaigns": list(double_set.campaigns.values_list("campaign_id", flat=True)),
                    "reports": list(double_set.reports.values_list("report_id", flat=True)),
                    "excluded_campaigns": list(double_set.excluded_campaigns.values_list("excluded_id", flat=True)),
                },
            )
            messages.success(request, f"Double coding set {double_set.set_id} created.")
            return redirect("agreement_set_detail", set_id=double_set.set_id)
    elif can_manage_double_sets(request.user):
        initial_set_id = next_prefixed_id("DCS", DoubleCodingSet.objects.all(), "set_id")
        set_form = DoubleCodingSetForm(
            None,
            current_user=request.user,
            initial={"set_id": initial_set_id, "primary_coder": request.user},
        )

    sets_qs = DoubleCodingSet.objects.select_related(
        "primary_coder", "secondary_coder", "judge"
    ).prefetch_related("campaigns", "reports", "excluded_campaigns")

    if is_secondary_coder(request.user) and not is_primary_coder(request.user) and not is_admin_user(request.user):
        visible_sets = list(sets_qs.filter(secondary_coder=request.user))
    elif is_judge(request.user) and not is_primary_coder(request.user) and not is_admin_user(request.user):
        visible_sets = list(sets_qs.filter(Q(judge=request.user) | Q(judge__isnull=True)))
    else:
        visible_sets = list(sets_qs)

    user_tasks = []
    for ds in visible_sets:
        if is_secondary_coder(request.user) and ds.secondary_coder_id == request.user.id:
            task_label = "Finalized — Ready for Diff/Agreement" if ds.secondary_submitted else "Pending Blind Secondary Coding"
        elif is_judge(request.user):
            task_label = "Completed" if ds.status == DoubleCodingSet.Status.COMPLETE else "Review Diffs & Post Feedback"
        else:
            task_label = ds.get_status_display()
        item_count = (
            len(ds.campaigns.all())
            + len(ds.reports.all())
            + len(ds.excluded_campaigns.all())
        )
        user_tasks.append({"set": ds, "task_label": task_label, "item_count": item_count})

    set_rates = []
    for ds in DoubleCodingSet.objects.values_list("average_agreement_rate", flat=True):
        raw = (ds or "").replace("%", "").strip()
        try:
            set_rates.append(float(raw))
        except ValueError:
            pass
    overall_avg = f"{round(sum(set_rates) / len(set_rates), 1)}%" if set_rates else "N/A"

    return render(
        request,
        "myapp/agreement_dashboard.html",
        build_context(
            request,
            {
                "double_sets": visible_sets,
                "user_tasks": user_tasks,
                "overall_avg_rate": overall_avg,
                "set_form": set_form,
                "recent_audit_logs": agreement_audit_logs_qs()[:15],
            },
        ),
    )


@login_required
def agreement_set_detail(request, set_id: str):
    if not can_participate_in_agreement(request.user):
        return HttpResponseForbidden("Access denied.")

    double_set = get_object_or_404(
        DoubleCodingSet.objects.select_related(
            "primary_coder", "secondary_coder", "judge"
        ).prefetch_related("campaigns", "reports", "excluded_campaigns"),
        set_id=set_id,
    )

    if request.method == "POST":
        action = request.POST.get("action", "").strip()

        if action == "add_set_comment":
            body = request.POST.get("comment_body", "").strip()
            if body:
                CodingComment.objects.create(
                    double_coding_set=double_set,
                    judge=request.user,
                    author_role=get_user_role(request.user),
                    body=body,
                )
                record_coding_evidence(
                    action="agreement_set_comment",
                    actor=request.user,
                    item_type="double_coding_set",
                    item_id=double_set.set_id,
                    double_coding_set=double_set,
                    summary=f"{request.user.get_username()} ({get_user_role(request.user)}) commented on set {double_set.set_id}.",
                    evidence_payload={"comment": body},
                )
                messages.success(request, "Comment recorded in evidence log.")
            return redirect("agreement_set_detail", set_id=double_set.set_id)

        if action == "unlock_secondary":
            if not can_unlock_secondary_coding(request.user):
                return HttpResponseForbidden("Only Admin can unlock locked secondary coding.")
            if double_set.status == DoubleCodingSet.Status.COMPLETE and not is_admin_user(request.user):
                return HttpResponseForbidden("Set is Complete; only Admin can reopen it.")
            for qs in (
                double_set.campaigns.all(),
                double_set.reports.all(),
                double_set.excluded_campaigns.all(),
            ):
                qs.update(secondary_coding_locked=False)
            double_set.secondary_submitted = False
            double_set.status = DoubleCodingSet.Status.IN_PROGRESS
            double_set.save(update_fields=["secondary_submitted", "status"])
            clear_user_role_cache(double_set.secondary_coder)
            record_coding_evidence(
                action="double_set_unlocked_secondary",
                actor=request.user,
                item_type="double_coding_set",
                item_id=double_set.set_id,
                double_coding_set=double_set,
                summary=f"Admin unlocked secondary coding on set {double_set.set_id}; Secondary coder must re-code and re-submit.",
            )
            messages.info(request, f"Secondary coding unlocked for set {double_set.set_id}.")
            return redirect("agreement_set_detail", set_id=double_set.set_id)

        if action == "complete_set":
            if not can_resolve_agreement(request.user):
                return HttpResponseForbidden("Only Primary coder or Admin can mark a set Complete.")

            all_locked, pending_ids = double_set_all_items_secondary_locked(double_set)
            if not all_locked or not double_set.secondary_submitted:
                return HttpResponse(
                    f"Cannot mark set {double_set.set_id} Complete before Secondary Coder completes and submits all assigned items ({', '.join(pending_ids)}).",
                    status=400,
                )

            recalculate_set_average_agreement(double_set)
            double_set.status = DoubleCodingSet.Status.COMPLETE
            double_set.completed_at = timezone.now()
            double_set.save(update_fields=["status", "completed_at"])
            for qs in (
                double_set.campaigns.all(),
                double_set.reports.all(),
                double_set.excluded_campaigns.all(),
            ):
                qs.update(
                    secondary_coding_locked=True,
                    coding_status=Campaign.CodingStatus.COMPLETE,
                )
            clear_user_role_cache(double_set.secondary_coder)
            record_coding_evidence(
                action="double_set_completed",
                actor=request.user,
                item_type="double_coding_set",
                item_id=double_set.set_id,
                double_coding_set=double_set,
                summary=f"DoubleCodingSet {double_set.set_id} marked Complete and archived as evidence.",
                evidence_payload={"average_agreement_rate": double_set.average_agreement_rate},
            )
            messages.success(request, f"Set {double_set.set_id} marked Complete and preserved as evidence.")
            return redirect("agreement_set_detail", set_id=double_set.set_id)

        if action == "reopen_set":
            if not can_reopen_completed_set(request.user):
                return HttpResponseForbidden("Only Admin can reopen a Complete double-coding set.")
            double_set.status = DoubleCodingSet.Status.JUDGE_REVIEW
            double_set.completed_at = None
            double_set.save(update_fields=["status", "completed_at"])
            for qs in (
                double_set.campaigns.all(),
                double_set.reports.all(),
                double_set.excluded_campaigns.all(),
            ):
                qs.update(coding_status=Campaign.CodingStatus.DOUBLE)
            clear_user_role_cache(double_set.secondary_coder)
            record_coding_evidence(
                action="double_set_reopened",
                actor=request.user,
                item_type="double_coding_set",
                item_id=double_set.set_id,
                double_coding_set=double_set,
                summary=f"Admin {request.user.get_username()} reopened Complete set {double_set.set_id}.",
            )
            messages.warning(request, f"Set {double_set.set_id} reopened by Admin.")
            return redirect("agreement_set_detail", set_id=double_set.set_id)

    recalculate_set_average_agreement(double_set)
    all_items_locked, pending_ids = double_set_all_items_secondary_locked(double_set)
    set_items = []
    for item_type, queryset in (
        ("campaign", double_set.campaigns.all()),
        ("report", double_set.reports.all()),
        ("excluded_campaign", double_set.excluded_campaigns.all()),
    ):
        for item in queryset:
            pk = item.campaign_id if item_type == "campaign" else (item.report_id if item_type == "report" else item.excluded_id)
            title = item.report_name if item_type == "report" else item.campaign_name
            diff = compute_item_diff(item_type, item)
            set_items.append(
                {
                    "item_type": item_type,
                    "item_id": pk,
                    "title": title,
                    "coder": item.coder,
                    "coding_status": item.coding_status,
                    "secondary_locked": item.secondary_coding_locked,
                    "has_secondary_coding": diff["has_secondary_coding"],
                    "table_disagreement": diff["table_disagreement"],
                    "agreement_rate": item.agreement_rate or diff["agreement_rate_str"],
                    "mismatches_count": len(diff["mismatches"]),
                }
            )

    return render(
        request,
        "myapp/agreement_set_detail.html",
        build_context(
            request,
            {
                "double_set": double_set,
                "set_items": set_items,
                "all_items_secondary_locked": all_items_locked and len(set_items) > 0,
                "pending_secondary_ids": pending_ids,
                "set_comments": double_set.comments.select_related("judge").all(),
                "audit_logs": agreement_audit_logs_qs().filter(double_coding_set=double_set)[:30],
            },
        ),
    )


@login_required
def agreement_set_edit(request, set_id: str):
    if not can_manage_double_sets(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can edit double coding sets.")

    double_set = get_object_or_404(DoubleCodingSet, set_id=set_id)
    if double_set.status == DoubleCodingSet.Status.COMPLETE and not is_admin_user(request.user):
        return HttpResponseForbidden("Complete sets cannot be modified unless unlocked/reopened by Admin.")

    form = DoubleCodingSetForm(
        request.POST or None,
        current_user=request.user,
        instance=double_set,
    )
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        sync_double_coding_set_items(updated)
        clear_user_role_cache(updated.secondary_coder)
        record_coding_evidence(
            action="double_set_edited",
            actor=request.user,
            item_type="double_coding_set",
            item_id=updated.set_id,
            double_coding_set=updated,
            summary=f"Edited DoubleCodingSet {updated.set_id}.",
        )
        messages.success(request, f"Set {updated.set_id} updated.")
        return redirect("agreement_set_detail", set_id=updated.set_id)

    return render(
        request,
        "myapp/record_form.html",
        build_context(
            request,
            {
                "form": form,
                "page_title": f"Edit Double Coding Set {double_set.set_id}",
                "submit_label": "Save Set",
                "cancel_url_name": "agreement_dashboard",
                "record": double_set,
            },
        ),
    )


@login_required
@require_POST
def agreement_set_delete(request, set_id: str):
    if not can_manage_double_sets(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can delete double coding sets.")

    double_set = get_object_or_404(DoubleCodingSet, set_id=set_id)
    if double_set.status == DoubleCodingSet.Status.COMPLETE and not is_admin_user(request.user):
        return HttpResponseForbidden("Complete sets cannot be deleted unless Admin allows it.")

    sec_user = double_set.secondary_coder
    name = double_set.name
    double_set.delete()
    clear_user_role_cache(sec_user)
    record_coding_evidence(
        action="double_set_deleted",
        actor=request.user,
        item_type="double_coding_set",
        item_id=set_id,
        summary=f"Deleted DoubleCodingSet {set_id} ({name}).",
    )
    messages.success(request, f"Double coding set {set_id} deleted.")
    return redirect("agreement_dashboard")


@login_required
def agreement_diff_view(request, item_type: str, item_id: str):
    if not can_participate_in_agreement(request.user):
        return HttpResponseForbidden("Access denied.")
    if item_type not in ITEM_TYPES:
        return HttpResponseForbidden("Invalid item type.")

    item, pk = get_item_and_pk(item_type, item_id)
    parent_set = find_parent_double_set(item_type, item)

    if (
        is_secondary_coder(request.user)
        and not is_primary_coder(request.user)
        and not is_admin_user(request.user)
        and not item.secondary_coding_locked
    ):
        return HttpResponseForbidden(
            "Complete and lock your Secondary Coding before viewing the Diff Engine comparison."
        )

    secondary_ready = bool(item.secondary_coding_locked and item.secondary_coding)

    if request.method == "POST":
        action = request.POST.get("action", "").strip()

        if action == "add_comment":
            body = request.POST.get("comment_body", "").strip()
            if body:
                comment_kwargs: dict[str, Any] = {
                    "judge": request.user,
                    "author_role": get_user_role(request.user),
                    "double_coding_set": parent_set,
                    "body": body,
                }
                if item_type == "campaign":
                    comment_kwargs["campaign"] = item
                elif item_type == "report":
                    comment_kwargs["report"] = item
                else:
                    comment_kwargs["excluded_campaign"] = item
                CodingComment.objects.create(**comment_kwargs)

                record_coding_evidence(
                    action="agreement_comment",
                    actor=request.user,
                    item_type=item_type,
                    item_id=pk,
                    double_coding_set=parent_set,
                    summary=f"{request.user.get_username()} ({get_user_role(request.user)}) commented on {item_type} {pk}.",
                    evidence_payload={"comment": body},
                )
                messages.success(request, "Comment added and logged as agreement evidence.")
            return redirect("agreement_diff_view", item_type=item_type, item_id=pk)

        if action == "run_llm_analysis":
            if not can_use_llm_service(request.user):
                return HttpResponseForbidden("Only Primary coder or Admin can run LLM disagreement analysis.")
            if not secondary_ready:
                return HttpResponse(
                    "Secondary Coder must finish coding before running LLM disagreement analysis.",
                    status=400,
                )
            run_llm_disagreement_analysis(
                item_type=item_type,
                item=item,
                actor=request.user,
                double_coding_set=parent_set,
            )
            messages.success(request, "LLM disagreement analysis saved and attached as evidence.")
            return redirect("agreement_diff_view", item_type=item_type, item_id=pk)

        if action == "resolve_to_excluded":
            if not can_resolve_agreement(request.user):
                return HttpResponseForbidden("Only Primary coder or Admin can resolve table disagreements.")
            if item_type != "campaign" or not secondary_ready:
                return HttpResponse("Secondary coding exclusion proposal required.", status=400)
            rule = request.POST.get("exclude_rule", "Rule #1").strip()
            reason = request.POST.get("exclude_reason", "").strip()
            exc = resolve_table_disagreement_to_excluded(
                campaign=item,
                rule_triggered=rule,
                exclusion_reason=reason,
                actor=request.user,
                double_coding_set=parent_set,
            )
            messages.success(
                request,
                f"Resolved table disagreement: {pk} moved to Excluded Campaign {exc.excluded_id} with evaluator='Dual coded'.",
            )
            return redirect("excluded_campaign_detail", excluded_id=exc.excluded_id)

        if action == "reach_agreement":
            if not can_resolve_agreement(request.user):
                return HttpResponseForbidden("Only Primary coder or Admin can finalize agreement.")
            if not secondary_ready:
                return HttpResponse(
                    "Cannot declare Dual coded agreement before Secondary Coder finishes and locks coding.",
                    status=400,
                )
            if parent_set and parent_set.status == DoubleCodingSet.Status.COMPLETE and not is_admin_user(request.user):
                return HttpResponseForbidden("Double coding set is Complete and locked.")

            agreed_fields = {}
            for field, _label in variables_for_item_type(item_type):
                if f"agree_{field}" in request.POST:
                    agreed_fields[field] = request.POST.get(f"agree_{field}", "")

            diff_result = finalize_item_agreement(
                item_type=item_type,
                item=item,
                agreed_fields=agreed_fields,
                actor=request.user,
                double_coding_set=parent_set,
            )
            messages.success(
                request,
                f"Agreement reached for {pk}. Provenance updated to 'Dual coded' (Agreement Rate: {diff_result['agreement_rate_str']}).",
            )
            return redirect("agreement_diff_view", item_type=item_type, item_id=pk)

    diff = compute_item_diff(item_type, item)
    comments = item_comments_queryset(item_type, item)
    audit_logs = agreement_audit_logs_qs().filter(target_type=item_type, target_id=pk)[
        : settings.ATLAS_AGREEMENT_LOG_LIMIT
    ]

    return render(
        request,
        "myapp/agreement_diff.html",
        build_context(
            request,
            {
                "item_type": item_type,
                "item": item,
                "item_id": pk,
                "parent_set": parent_set,
                "secondary_ready": secondary_ready,
                "diff": diff,
                "comments": comments,
                "audit_logs": audit_logs,
            },
        ),
    )
