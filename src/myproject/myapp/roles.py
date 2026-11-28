"""Role groups, permissions, and RBAC helpers for the Atlas application."""

from __future__ import annotations

from collections.abc import Iterable

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import router

from .models import (
    Candidate,
    Campaign,
    CodingAuditLog,
    CodingComment,
    DoubleCodingSet,
    ExcludedCampaign,
    Report,
)

ROLE_PRIMARY_CODER = "Primary coder"
ROLE_SECONDARY_CODER = "Secondary coder"
ROLE_JUDGE = "Judge"
ROLE_ADMIN = "Admin"
ROLE_GUEST = "Guest"
ROLE_ANONYMOUS = "Anonymous"

ROLE_NAMES = (
    ROLE_PRIMARY_CODER,
    ROLE_SECONDARY_CODER,
    ROLE_JUDGE,
    ROLE_ADMIN,
    ROLE_GUEST,
)

PRIMARY_CODER_PERMISSIONS = (
    "view_campaign",
    "add_campaign",
    "change_campaign",
    "delete_campaign",
    "view_report",
    "add_report",
    "change_report",
    "delete_report",
    "view_excludedcampaign",
    "add_excludedcampaign",
    "change_excludedcampaign",
    "delete_excludedcampaign",
    "view_candidate",
    "add_candidate",
    "change_candidate",
    "delete_candidate",
    "view_doublecodingset",
    "add_doublecodingset",
    "change_doublecodingset",
    "delete_doublecodingset",
    "view_codingcomment",
    "add_codingcomment",
    "change_codingcomment",
    "view_codingauditlog",
)

SECONDARY_CODER_PERMISSIONS = (
    "view_campaign",
    "add_campaign",
    "change_campaign",
    "view_report",
    "add_report",
    "change_report",
    "view_excludedcampaign",
    "add_excludedcampaign",
    "view_doublecodingset",
    "view_codingcomment",
    "add_codingcomment",
)

JUDGE_PERMISSIONS = (
    "view_campaign",
    "view_report",
    "view_excludedcampaign",
    "view_doublecodingset",
    "view_codingcomment",
    "add_codingcomment",
    "change_codingcomment",
    "delete_codingcomment",
)

GUEST_PERMISSIONS = (
    "view_campaign",
    "view_report",
    "view_excludedcampaign",
)

# Backward-compatible export alias used elsewhere if imported
CODER_PERMISSIONS = PRIMARY_CODER_PERMISSIONS


def _permissions_for_models(
    models: Iterable[type],
    codenames: Iterable[str],
    *,
    using: str,
) -> list[Permission]:
    permissions: list[Permission] = []
    for model in models:
        content_type = ContentType.objects.db_manager(using).get_for_model(model)
        permissions.extend(
            Permission.objects.using(using).filter(
                content_type=content_type,
                codename__in=[
                    codename
                    for codename in codenames
                    if codename.endswith(f"_{model._meta.model_name}")
                ],
            )
        )
    return permissions


def ensure_roles(*, using: str | None = None) -> None:
    """Create the application role groups and assign their model permissions."""
    database = using or router.db_for_write(Group)
    models = (
        Campaign,
        Report,
        ExcludedCampaign,
        Candidate,
        DoubleCodingSet,
        CodingComment,
        CodingAuditLog,
    )

    role_permissions = {
        ROLE_PRIMARY_CODER: PRIMARY_CODER_PERMISSIONS,
        ROLE_SECONDARY_CODER: SECONDARY_CODER_PERMISSIONS,
        ROLE_JUDGE: JUDGE_PERMISSIONS,
        ROLE_GUEST: GUEST_PERMISSIONS,
    }

    for role_name in ROLE_NAMES:
        group, _ = Group.objects.using(database).get_or_create(name=role_name)
        if role_name == ROLE_ADMIN:
            permissions = Permission.objects.using(database).all()
        else:
            permissions = _permissions_for_models(
                models,
                role_permissions[role_name],
                using=database,
            )
        group.permissions.set(permissions)


def _user_group_names(user) -> frozenset[str]:
    if not user or not getattr(user, "is_authenticated", False):
        return frozenset()
    cached = getattr(user, "_atlas_group_names", None)
    if cached is not None:
        return cached
    names = frozenset(user.groups.values_list("name", flat=True))
    setattr(user, "_atlas_group_names", names)
    return names


def clear_user_role_cache(user) -> None:
    """Clear per-instance cached group and blind-coding checks after role or set mutations."""
    if not user:
        return
    for attr in ("_atlas_group_names", "_atlas_pending_blind", "_atlas_incomplete_sets"):
        if hasattr(user, attr):
            delattr(user, attr)


def _has_group(user, group_name: str) -> bool:
    return group_name in _user_group_names(user)


def is_admin_user(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return bool(user.is_superuser or _has_group(user, ROLE_ADMIN))


def is_primary_coder(user) -> bool:
    return bool(user and getattr(user, "is_authenticated", False) and _has_group(user, ROLE_PRIMARY_CODER))


def is_secondary_coder(user) -> bool:
    return bool(user and getattr(user, "is_authenticated", False) and _has_group(user, ROLE_SECONDARY_CODER))


def is_judge(user) -> bool:
    return bool(user and getattr(user, "is_authenticated", False) and _has_group(user, ROLE_JUDGE))


def is_guest_user(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return True
    if is_admin_user(user) or is_primary_coder(user) or is_secondary_coder(user) or is_judge(user):
        return False
    return _has_group(user, ROLE_GUEST) or True


def get_user_role(user) -> str:
    if not user or not getattr(user, "is_authenticated", False):
        return ROLE_ANONYMOUS
    if is_admin_user(user):
        return ROLE_ADMIN
    if is_primary_coder(user):
        return ROLE_PRIMARY_CODER
    if is_secondary_coder(user):
        return ROLE_SECONDARY_CODER
    if is_judge(user):
        return ROLE_JUDGE
    if _has_group(user, ROLE_GUEST):
        return ROLE_GUEST
    return ROLE_GUEST


def get_dashboard_tier(user) -> str:
    """Return 'complete' (Admin/Primary), 'advanced' (Secondary/Judge), or 'basic' (Guest/Anonymous)."""
    if is_admin_user(user) or is_primary_coder(user):
        return "complete"
    if is_secondary_coder(user) or is_judge(user):
        return "advanced"
    return "basic"


def can_create_or_edit_main_records(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_delete_main_records(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_log_exclusion(user) -> bool:
    """Primary coder, Admin, and Secondary coder (exception candidate) can log exclusions."""
    return is_admin_user(user) or is_primary_coder(user) or is_secondary_coder(user)


def can_verify_llm_candidates(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_use_llm_service(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_import_main_datasets(user) -> bool:
    return (
        is_admin_user(user)
        or is_primary_coder(user)
        or is_secondary_coder(user)
        or is_judge(user)
    )


def can_import_external_datasets(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_export_datasets(user) -> bool:
    return True


def can_export_unified_datasets(user) -> bool:
    """Only Admin and Primary coder can download all datasets bundled in multi-format documents."""
    return is_admin_user(user) or is_primary_coder(user)


def can_run_canonical_analysis(user) -> bool:
    """Only Admin and Primary coder can trigger freezing or re-running canonical template analysis."""
    return is_admin_user(user) or is_primary_coder(user)


def can_manage_double_sets(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_unlock_secondary_coding(user) -> bool:
    """Only Admin can unlock already-locked secondary coding."""
    return is_admin_user(user)


def can_reopen_completed_set(user) -> bool:
    return is_admin_user(user)


def can_unlock_dual_coded_record(user) -> bool:
    """Once a record is 'Dual coded', it is immutable unless an Admin unlocks it."""
    return is_admin_user(user)


def can_participate_in_agreement(user) -> bool:
    return (
        is_admin_user(user)
        or is_primary_coder(user)
        or is_secondary_coder(user)
        or is_judge(user)
    )


def can_resolve_agreement(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_manage_participants(user) -> bool:
    return is_admin_user(user) or is_primary_coder(user)


def can_manage_users_admin(user) -> bool:
    """Only Admin can change roles, disable/enable accounts, or create/delete users."""
    return is_admin_user(user)


def can_access_admin_console(user) -> bool:
    return is_admin_user(user)


def can_view_llm_status(user) -> bool:
    return is_admin_user(user)


def secondary_has_pending_blind_coding(user) -> bool:
    """True when a Secondary coder still has unsubmitted/unlocked double-coding assignments."""
    if not is_secondary_coder(user) or is_admin_user(user) or is_primary_coder(user):
        return False

    cached = getattr(user, "_atlas_pending_blind", None)
    if cached is not None:
        return cached

    result = (
        DoubleCodingSet.objects.filter(secondary_coder=user, secondary_submitted=False)
        .exclude(status=DoubleCodingSet.Status.COMPLETE)
        .exists()
        or Campaign.objects.filter(
            secondary_coder_user=user,
            coding_status=Campaign.CodingStatus.DOUBLE,
            secondary_coding_locked=False,
        ).exists()
        or Report.objects.filter(
            secondary_coder_user=user,
            coding_status=Report.CodingStatus.DOUBLE,
            secondary_coding_locked=False,
        ).exists()
        or ExcludedCampaign.objects.filter(
            secondary_coder_user=user,
            coding_status=Campaign.CodingStatus.DOUBLE,
            secondary_coding_locked=False,
        ).exists()
    )
    setattr(user, "_atlas_pending_blind", result)
    return result


def secondary_has_incomplete_sets(user) -> bool:
    """True when a Secondary coder participates in any DoubleCodingSet/item not yet Complete."""
    if not is_secondary_coder(user) or is_admin_user(user) or is_primary_coder(user):
        return False

    cached = getattr(user, "_atlas_incomplete_sets", None)
    if cached is not None:
        return cached

    result = (
        DoubleCodingSet.objects.filter(secondary_coder=user)
        .exclude(status=DoubleCodingSet.Status.COMPLETE)
        .exists()
        or Campaign.objects.filter(
            secondary_coder_user=user,
            coding_status__in=[Campaign.CodingStatus.DOUBLE, Campaign.CodingStatus.JUDGED],
        ).exists()
        or Report.objects.filter(
            secondary_coder_user=user,
            coding_status__in=[Report.CodingStatus.DOUBLE, Report.CodingStatus.JUDGED],
        ).exists()
        or ExcludedCampaign.objects.filter(
            secondary_coder_user=user,
            coding_status__in=[Campaign.CodingStatus.DOUBLE, Campaign.CodingStatus.JUDGED],
        ).exists()
    )
    setattr(user, "_atlas_incomplete_sets", result)
    return result


def get_role_permissions_context(user) -> dict[str, object]:
    role = get_user_role(user)
    tier = get_dashboard_tier(user)
    sec_incomplete = secondary_has_incomplete_sets(user)
    sec_pending_blind = secondary_has_pending_blind_coding(user)
    return {
        "user_role": role,
        "dashboard_tier": tier,
        "is_admin_role": is_admin_user(user),
        "is_primary_role": is_primary_coder(user),
        "is_secondary_role": is_secondary_coder(user),
        "is_judge_role": is_judge(user),
        "is_guest_role": role == ROLE_GUEST,
        "can_edit_records": can_create_or_edit_main_records(user),
        "can_delete_records": can_delete_main_records(user),
        "can_log_exclusion": can_log_exclusion(user),
        "can_verify_llm": can_verify_llm_candidates(user),
        "can_use_llm": can_use_llm_service(user),
        "can_import_main": can_import_main_datasets(user),
        "can_import_external": can_import_external_datasets(user),
        "can_export": can_export_datasets(user),
        "can_export_unified": can_export_unified_datasets(user),
        "can_run_canonical_analysis": can_run_canonical_analysis(user),
        "can_manage_double_sets": can_manage_double_sets(user),
        "can_unlock_secondary": can_unlock_secondary_coding(user),
        "can_reopen_completed_set": can_reopen_completed_set(user),
        "can_unlock_dual_coded": can_unlock_dual_coded_record(user),
        "can_participate_agreement": can_participate_in_agreement(user),
        "can_resolve_agreement": can_resolve_agreement(user),
        "can_manage_participants": can_manage_participants(user),
        "can_manage_users_admin": can_manage_users_admin(user),
        "can_access_admin_console": can_access_admin_console(user),
        "can_view_llm_status": can_view_llm_status(user),
        "secondary_blind_pending": sec_pending_blind,
        "secondary_incomplete_sets": sec_incomplete,
        "secondary_catalog_locked": sec_incomplete,
    }
