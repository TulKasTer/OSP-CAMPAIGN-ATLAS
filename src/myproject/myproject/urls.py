"""
URL configuration for myproject project.
"""

from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from myapp.views import (
    admin_logs_and_console,
    agreement_dashboard,
    agreement_diff_view,
    agreement_set_delete,
    agreement_set_detail,
    agreement_set_edit,
    campaign_detail,
    campaigns,
    canonical_artifact_download_view,
    canonical_figure_view,
    canonical_outliers_view,
    canonical_template_detail_view,
    dashboard,
    delete_campaign,
    delete_excluded_campaign,
    delete_report,
    download_patterns_summary,
    edit_campaign,
    edit_excluded_campaign,
    edit_report,
    excluded_campaign_detail,
    excluded_campaigns,
    export_datasets_view,
    export_unified_datasets_view,
    import_datasets_view,
    import_external_dataset_view,
    llm_candidate_campaign_detail,
    llm_candidate_campaigns,
    llm_candidate_excluded_campaign_detail,
    llm_candidate_excluded_campaigns,
    llm_candidate_report_detail,
    llm_candidate_reports,
    llm_candidates_hub,
    llm_service_status_view,
    new_campaign,
    new_excluded_campaign,
    new_report,
    participants_management,
    report_detail,
    reports,
    run_canonical_analysis_view,
    secondary_coding_campaign_review,
    secondary_coding_campaigns,
    secondary_coding_item_review,
    secondary_submit_set,
    toggle_record_admin_lock,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("", dashboard, name="dashboard"),
    path("dashboard/import-datasets/", import_datasets_view, name="import_datasets"),
    path(
        "dashboard/import-external/",
        import_external_dataset_view,
        name="import_external_dataset",
    ),
    path("datasets/export/", export_datasets_view, name="export_datasets"),
    path(
        "datasets/export-unified/",
        export_unified_datasets_view,
        name="export_unified_datasets",
    ),
    path("patterns/download/", download_patterns_summary, name="download_patterns"),
    path(
        "dashboard/canonical-analysis/run/",
        run_canonical_analysis_view,
        name="run_canonical_analysis",
    ),
    path(
        "canonical-templates/<str:template_id>/",
        canonical_template_detail_view,
        name="canonical_template_detail",
    ),
    path(
        "canonical-analysis/outliers/",
        canonical_outliers_view,
        name="canonical_outliers",
    ),
    path(
        "canonical-analysis/figures/<str:figure_name>/",
        canonical_figure_view,
        name="canonical_figure",
    ),
    path(
        "canonical-analysis/download/<str:artifact_key>/",
        canonical_artifact_download_view,
        name="canonical_artifact_download",
    ),
    path("llm-service-status/", llm_service_status_view, name="llm_service_status"),
    path(
        "records/<str:item_type>/<str:item_id>/toggle-lock/",
        toggle_record_admin_lock,
        name="toggle_record_admin_lock",
    ),
    path(
        "accounts/login/",
        LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    # Campaigns (literal routes before parameterized <str:campaign_id>)
    path("campaigns/", campaigns, name="campaigns"),
    path("campaigns/new/", new_campaign, name="new_campaign"),
    path("campaigns/<str:campaign_id>/edit/", edit_campaign, name="edit_campaign"),
    path("campaigns/<str:campaign_id>/delete/", delete_campaign, name="delete_campaign"),
    path("campaigns/<str:campaign_id>/", campaign_detail, name="campaign_detail"),
    # Reports
    path("reports/", reports, name="reports"),
    path("reports/new/", new_report, name="new_report"),
    path("reports/<str:report_id>/edit/", edit_report, name="edit_report"),
    path("reports/<str:report_id>/delete/", delete_report, name="delete_report"),
    path("reports/<str:report_id>/", report_detail, name="report_detail"),
    # Excluded Campaigns
    path("excluded_campaigns/", excluded_campaigns, name="excluded_campaigns"),
    path("excluded_campaigns/new/", new_excluded_campaign, name="new_excluded_campaign"),
    path(
        "excluded_campaigns/<str:excluded_id>/edit/",
        edit_excluded_campaign,
        name="edit_excluded_campaign",
    ),
    path(
        "excluded_campaigns/<str:excluded_id>/delete/",
        delete_excluded_campaign,
        name="delete_excluded_campaign",
    ),
    path(
        "excluded_campaigns/<str:excluded_id>/",
        excluded_campaign_detail,
        name="excluded_campaign_detail",
    ),
    # LLM Candidates Session
    path("llm-candidates/", llm_candidates_hub, name="llm_candidates_hub"),
    path(
        "llm-candidates/campaigns/",
        llm_candidate_campaigns,
        name="llm_candidate_campaigns",
    ),
    path(
        "llm-candidates/campaigns/<str:candidate_id>/",
        llm_candidate_campaign_detail,
        name="llm_candidate_campaign_detail",
    ),
    path("llm-candidates/reports/", llm_candidate_reports, name="llm_candidate_reports"),
    path(
        "llm-candidates/reports/<str:candidate_id>/",
        llm_candidate_report_detail,
        name="llm_candidate_report_detail",
    ),
    path(
        "llm-candidates/excluded/",
        llm_candidate_excluded_campaigns,
        name="llm_candidate_excluded_campaigns",
    ),
    path(
        "llm-candidates/excluded/<str:candidate_id>/",
        llm_candidate_excluded_campaign_detail,
        name="llm_candidate_excluded_campaign_detail",
    ),
    # Secondary Coding
    path("secondary-coding/", secondary_coding_campaigns, name="secondary_coding_campaigns"),
    path(
        "secondary-coding/set/<str:set_id>/submit/",
        secondary_submit_set,
        name="secondary_submit_set",
    ),
    path(
        "secondary-coding/campaign/<str:campaign_id>/",
        secondary_coding_campaign_review,
        name="secondary_coding_campaign_review",
    ),
    path(
        "secondary-coding/<str:item_type>/<str:item_id>/",
        secondary_coding_item_review,
        name="secondary_coding_item_review",
    ),
    # Agreement & Diff Engine
    path("agreement/", agreement_dashboard, name="agreement_dashboard"),
    path(
        "agreement/sets/<str:set_id>/",
        agreement_set_detail,
        name="agreement_set_detail",
    ),
    path(
        "agreement/sets/<str:set_id>/edit/",
        agreement_set_edit,
        name="agreement_set_edit",
    ),
    path(
        "agreement/sets/<str:set_id>/delete/",
        agreement_set_delete,
        name="agreement_set_delete",
    ),
    path(
        "agreement/diff/<str:item_type>/<str:item_id>/",
        agreement_diff_view,
        name="agreement_diff_view",
    ),
    # Participants & Admin Console
    path("participants/", participants_management, name="participants_management"),
    path("console/", admin_logs_and_console, name="admin_logs_and_console"),
]
