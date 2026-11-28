"""Shared view helpers for permissions context, pagination, AJAX detection, and double-coding sync."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from django.conf import settings
from django.core.paginator import Paginator

from myapp.models import Campaign, DoubleCodingSet
from myapp.roles import (
    get_role_permissions_context,
    is_admin_user,
    is_primary_coder,
    is_secondary_coder,
    secondary_has_incomplete_sets,
    secondary_has_pending_blind_coding,
)
from myapp.services.agreement_service import recalculate_set_average_agreement


def build_context(request, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    context = get_role_permissions_context(request.user)
    if extra:
        context.update(extra)
    return context


def paginate_queryset(request, queryset, default_per_page: int | None = None):
    default_size = default_per_page or settings.ATLAS_DEFAULT_PAGE_SIZE
    max_size = settings.ATLAS_MAX_PAGE_SIZE
    try:
        per_page = int(request.GET.get("per_page", default_size))
    except (TypeError, ValueError):
        per_page = default_size
    per_page = max(5, min(per_page, max_size))

    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    params = request.GET.copy()
    params.pop("page", None)
    params.pop("partial", None)
    base_qs = urlencode(params, doseq=True)
    return page_obj, per_page, base_qs


def is_ajax_partial(request) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.GET.get("partial") == "1"
    )


def sync_double_coding_set_items(double_set: DoubleCodingSet) -> None:
    """Propagate set coder assignments onto linked Campaign, Report, and ExcludedCampaign records."""
    target_status = (
        Campaign.CodingStatus.COMPLETE
        if double_set.status == DoubleCodingSet.Status.COMPLETE
        else Campaign.CodingStatus.DOUBLE
    )
    for model_qs in (
        double_set.campaigns.all(),
        double_set.reports.all(),
        double_set.excluded_campaigns.all(),
    ):
        model_qs.update(
            primary_coder_user=double_set.primary_coder,
            secondary_coder_user=double_set.secondary_coder,
            coding_status=target_status,
        )
    recalculate_set_average_agreement(double_set)


def find_parent_double_set(item_type: str, item) -> DoubleCodingSet | None:
    if item_type in ("campaign", "report", "excluded_campaign"):
        return item.double_coding_sets.first()
    return None


def is_secondary_blind_blocked_for_item(user, item_type: str, item) -> bool:
    if not is_secondary_coder(user) or is_primary_coder(user) or is_admin_user(user):
        return False
    if secondary_has_pending_blind_coding(user):
        if getattr(item, "secondary_coder_user_id", None) == user.id and getattr(
            item, "secondary_coding_locked", False
        ):
            return False
        return True
    if secondary_has_incomplete_sets(user) and getattr(item, "secondary_coder_user_id", None) == user.id:
        return not getattr(item, "secondary_coding_locked", False)
    return False


def item_in_locked_completed_set(item_type: str, item) -> bool:
    parent_set = find_parent_double_set(item_type, item)
    return bool(parent_set and parent_set.status == DoubleCodingSet.Status.COMPLETE)
