from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from django.db.models import Q

from .models import (
    Campaign,
    Candidate,
    CodingAuditLog,
    CodingComment,
    DoubleCodingSet,
    ExcludedCampaign,
    Report,
)
from .roles import (
    ROLE_ADMIN,
    ROLE_JUDGE,
    ROLE_PRIMARY_CODER,
    ROLE_SECONDARY_CODER,
)


User = get_user_model()


class AtlasUserAdmin(UserAdmin):
    def has_add_permission(self, request):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name=ROLE_ADMIN).exists()
        )


admin.site.unregister(User)
admin.site.register(User, AtlasUserAdmin)


def _is_role(user, role):
    return user.is_superuser or user.groups.filter(name=role).exists()


def _is_admin(user):
    return _is_role(user, ROLE_ADMIN)


CAMPAIGN_SECONDARY_FIELDS = (
    'campaign_id',
    'campaign_name',
    'publisher',
    'publisher_type',
    'publication_date',
    'information_website',
    'secondary_coding',
)
REPORT_SECONDARY_FIELDS = (
    'report_id',
    'report_name',
    'report_type',
    'period_report',
    'report_year',
    'geographic_scope',
    'publisher',
    'publisher_type',
    'information_website',
    'secondary_coding',
)


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = (
        'campaign_id',
        'campaign_name',
        'publication_date',
        'coding_status',
        'secondary_coder_user',
    )
    search_fields = ('campaign_id', 'campaign_name', 'publisher', 'target')
    list_filter = ('publisher_type', 'outcome', 'coder', 'coding_status')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER):
            return queryset
        if _is_role(request.user, ROLE_JUDGE):
            return queryset.filter(coding_status=Campaign.CodingStatus.DOUBLE)
        return queryset.filter(secondary_coder_user=request.user)

    def has_add_permission(self, request):
        return _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER)

    def has_change_permission(self, request, obj=None):
        if _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER):
            return True
        return (
            _is_role(request.user, ROLE_SECONDARY_CODER)
            and obj is not None
            and obj.secondary_coder_user_id == request.user.id
            and not obj.secondary_coding_locked
        )

    def has_delete_permission(self, request, obj=None):
        return _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER)

    def get_readonly_fields(self, request, obj=None):
        if _is_role(request.user, ROLE_SECONDARY_CODER):
            return tuple(field for field in CAMPAIGN_SECONDARY_FIELDS if field != 'secondary_coding')
        return ()

    def get_fields(self, request, obj=None):
        if _is_role(request.user, ROLE_SECONDARY_CODER):
            return CAMPAIGN_SECONDARY_FIELDS
        return super().get_fields(request, obj)

    def save_model(self, request, obj, form, change):
        if _is_role(request.user, ROLE_PRIMARY_CODER) and not obj.primary_coder_user_id:
            obj.primary_coder_user = request.user
        if obj.secondary_coder_user_id and obj.coding_status == Campaign.CodingStatus.PRIMARY:
            obj.coding_status = Campaign.CodingStatus.DOUBLE
        super().save_model(request, obj, form, change)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        'report_id',
        'report_name',
        'report_year',
        'coding_status',
        'secondary_coder_user',
    )
    search_fields = ('report_id', 'report_name', 'publisher')
    list_filter = ('publisher_type', 'report_type', 'report_year', 'coder', 'coding_status')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER):
            return queryset
        if _is_role(request.user, ROLE_JUDGE):
            return queryset.filter(coding_status=Report.CodingStatus.DOUBLE)
        return queryset.filter(secondary_coder_user=request.user)

    def has_add_permission(self, request):
        return _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER)

    def has_change_permission(self, request, obj=None):
        if _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER):
            return True
        return (
            _is_role(request.user, ROLE_SECONDARY_CODER)
            and obj is not None
            and obj.secondary_coder_user_id == request.user.id
            and not obj.secondary_coding_locked
        )

    def has_delete_permission(self, request, obj=None):
        return _is_admin(request.user) or _is_role(request.user, ROLE_PRIMARY_CODER)

    def get_readonly_fields(self, request, obj=None):
        if _is_role(request.user, ROLE_SECONDARY_CODER):
            return tuple(field for field in REPORT_SECONDARY_FIELDS if field != 'secondary_coding')
        return ()

    def get_fields(self, request, obj=None):
        if _is_role(request.user, ROLE_SECONDARY_CODER):
            return REPORT_SECONDARY_FIELDS
        return super().get_fields(request, obj)

    def save_model(self, request, obj, form, change):
        if _is_role(request.user, ROLE_PRIMARY_CODER) and not obj.primary_coder_user_id:
            obj.primary_coder_user = request.user
        if obj.secondary_coder_user_id and obj.coding_status == Report.CodingStatus.PRIMARY:
            obj.coding_status = Report.CodingStatus.DOUBLE
        super().save_model(request, obj, form, change)


@admin.register(CodingComment)
class CodingCommentAdmin(admin.ModelAdmin):
    list_display = ('judge', 'campaign', 'report', 'created_at')
    readonly_fields = ('judge', 'created_at')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if _is_admin(request.user):
            return queryset
        return queryset.filter(judge=request.user).filter(
            Q(campaign__coding_status=Campaign.CodingStatus.DOUBLE)
            | Q(report__coding_status=Report.CodingStatus.DOUBLE)
        )

    def has_add_permission(self, request):
        return _is_admin(request.user) or _is_role(request.user, ROLE_JUDGE)

    def has_change_permission(self, request, obj=None):
        return _is_admin(request.user) or (
            _is_role(request.user, ROLE_JUDGE)
            and (obj is None or obj.judge_id == request.user.id)
        )

    def has_delete_permission(self, request, obj=None):
        return self.has_change_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if not (_is_admin(request.user) or _is_role(request.user, ROLE_JUDGE)):
            raise PermissionDenied
        if obj.campaign_id and obj.campaign.coding_status != Campaign.CodingStatus.DOUBLE:
            raise PermissionDenied('Comments are only allowed during double coding.')
        if obj.report_id and obj.report.coding_status != Report.CodingStatus.DOUBLE:
            raise PermissionDenied('Comments are only allowed during double coding.')
        if not obj.judge_id:
            obj.judge = request.user
        super().save_model(request, obj, form, change)


@admin.register(ExcludedCampaign)
class ExcludedCampaignAdmin(admin.ModelAdmin):
    list_display = (
        'excluded_id',
        'campaign_name',
        'publisher',
        'rule_triggered',
        'exclusion_date',
        'evaluator',
    )
    list_filter = ('rule_triggered', 'publisher', 'evaluator')
    search_fields = ('excluded_id', 'campaign_name', 'publisher', 'exclusion_reason')


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('candidate_id', 'target_type', 'title', 'status', 'coder', 'created_by', 'created_at')
    list_filter = ('target_type', 'status', 'coder')
    search_fields = ('candidate_id', 'title', 'source_url', 'source_document_name')


@admin.register(DoubleCodingSet)
class DoubleCodingSetAdmin(admin.ModelAdmin):
    list_display = ('set_id', 'name', 'status', 'primary_coder', 'secondary_coder', 'judge', 'average_agreement_rate')
    list_filter = ('status', 'secondary_submitted', 'llm_analysis_enabled')
    search_fields = ('set_id', 'name', 'description')


@admin.register(CodingAuditLog)
class CodingAuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'action', 'actor_username', 'actor_role', 'target_type', 'target_id')
    list_filter = ('action', 'actor_role', 'target_type')
    search_fields = ('actor_username', 'target_id', 'summary')
    readonly_fields = (
        'action',
        'actor',
        'actor_username',
        'actor_role',
        'target_type',
        'target_id',
        'double_coding_set',
        'summary',
        'evidence_payload',
        'created_at',
    )
