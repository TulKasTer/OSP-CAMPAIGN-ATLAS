"""Dashboard, dataset synchronization/export, and canonical template analysis views."""

from __future__ import annotations

import json
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from myapp.constants import AttackClass, ExclusionRule, EXPORT_SCOPES
from myapp.models import CodingAuditLog, DoubleCodingSet
from myapp.roles import (
    can_export_unified_datasets,
    can_import_external_datasets,
    can_import_main_datasets,
    can_run_canonical_analysis,
    secondary_has_incomplete_sets,
)
from myapp.services.agreement_service import record_coding_evidence
from myapp.services.atlas_import import (
    default_campaigns_path,
    default_exclusion_log_path,
    default_reports_path,
    export_datasets_payload,
    import_all_datasets,
    import_external_dataset_payload,
    verified_campaigns_qs,
    verified_excluded_qs,
    verified_reports_qs,
)
from myapp.services.canonical_templates_service import (
    ALLOWED_ARTIFACTS,
    ALLOWED_FIGURES,
    FIGURES_DIR,
    get_canonical_dashboard_data,
    get_canonical_template_sheet,
    get_outliers_and_log_data,
    run_canonical_pipeline,
)
from myapp.services.dataset_export import (
    SUPPORTED_EXPORT_FORMATS,
    generate_unified_dataset_export,
)
from myapp.services.llm_candidate_service import (
    pending_llm_campaigns_qs,
    pending_llm_excluded_qs,
    pending_llm_reports_qs,
)
from myapp.services.patterns_service import get_all_patterns_summary
from myapp.views.helpers import build_context


def dashboard(request):
    campaigns_qs = verified_campaigns_qs()
    reports_qs = verified_reports_qs()
    excluded_qs = verified_excluded_qs()

    patterns_summary = get_all_patterns_summary()
    total_campaigns = patterns_summary["campaigns"]["total"]
    total_reports = patterns_summary["reports"]["total"]
    total_excluded = patterns_summary["excluded_campaigns"]["total"]

    classification_counts = campaigns_qs.aggregate(
        pure_bec=Count("campaign_id", filter=Q(attack_classification=AttackClass.PURE_BEC)),
        pure_spear_phishing=Count(
            "campaign_id",
            filter=Q(attack_classification=AttackClass.PURE_SPEAR_PHISHING),
        ),
        hybrid=Count(
            "campaign_id",
            filter=Q(attack_classification__startswith=AttackClass.HYBRID_PREFIX),
        ),
    )

    publisher_breakdown = list(
        campaigns_qs.values("publisher")
        .annotate(total=Count("campaign_id"))
        .order_by("-total", "publisher")[:8]
    )

    exclusion_rule_counts = excluded_qs.aggregate(
        rule_1=Count("excluded_id", filter=Q(rule_triggered=ExclusionRule.RULE_1)),
        rule_2=Count("excluded_id", filter=Q(rule_triggered=ExclusionRule.RULE_2)),
        rule_3=Count("excluded_id", filter=Q(rule_triggered=ExclusionRule.RULE_3)),
    )

    campaigns_path = default_campaigns_path()
    reports_path = default_reports_path()
    exclusion_path = default_exclusion_log_path()

    dataset_files = [
        {
            "label": "Campaigns Dataset",
            "filename": campaigns_path.name,
            "available": campaigns_path.is_file(),
            "db_count": total_campaigns,
        },
        {
            "label": "Reports Dataset",
            "filename": reports_path.name,
            "available": reports_path.is_file(),
            "db_count": total_reports,
        },
        {
            "label": "Exclusion Log",
            "filename": exclusion_path.name,
            "available": exclusion_path.is_file(),
            "db_count": total_excluded,
        },
    ]

    pending_llm_counts = {
        "campaigns": pending_llm_campaigns_qs().count(),
        "reports": pending_llm_reports_qs().count(),
        "excluded": pending_llm_excluded_qs().count(),
    }
    pending_llm_counts["total"] = sum(pending_llm_counts.values())

    double_sets_stats = DoubleCodingSet.objects.aggregate(
        total=Count("set_id"),
        complete=Count("set_id", filter=Q(status=DoubleCodingSet.Status.COMPLETE)),
    )

    user_sets: list[DoubleCodingSet] = []
    if request.user.is_authenticated:
        user_sets = list(
            DoubleCodingSet.objects.filter(
                Q(primary_coder=request.user)
                | Q(secondary_coder=request.user)
                | Q(judge=request.user)
            )
            .distinct()[:10]
        )

    recent_limit = settings.ATLAS_RECENT_ITEMS_LIMIT
    blind_locked = secondary_has_incomplete_sets(request.user)
    canonical_analysis = None if blind_locked else get_canonical_dashboard_data()

    return render(
        request,
        "myapp/dashboard.html",
        build_context(
            request,
            {
                "total_campaigns": total_campaigns,
                "total_reports": total_reports,
                "total_excluded": total_excluded,
                "classification_counts": classification_counts,
                "publisher_breakdown": publisher_breakdown,
                "exclusion_rule_counts": exclusion_rule_counts,
                "dataset_files": dataset_files,
                "all_datasets_available": all(item["available"] for item in dataset_files),
                "recent_campaigns": campaigns_qs.order_by("-publication_date", "campaign_id")[:recent_limit],
                "recent_reports": reports_qs.order_by("-report_year", "report_id")[:recent_limit],
                "recent_excluded": excluded_qs.order_by("-exclusion_date", "excluded_id")[:recent_limit],
                "pending_llm_counts": pending_llm_counts,
                "double_sets_total": double_sets_stats["total"],
                "double_sets_complete": double_sets_stats["complete"],
                "user_sets": user_sets,
                "patterns_summary": patterns_summary,
                "audit_logs_count": CodingAuditLog.objects.count(),
                "unified_export_formats": SUPPORTED_EXPORT_FORMATS,
                "canonical_analysis": canonical_analysis,
            },
        ),
    )


@require_POST
def import_datasets_view(request):
    User = get_user_model()
    if User.objects.exists() and not can_import_main_datasets(request.user):
        return HttpResponseForbidden("Only authenticated workflow roles can import main datasets.")

    try:
        counts = import_all_datasets(only_if_empty=False)
    except (OSError, ValueError) as error:
        messages.error(request, f"Error importing datasets from data/dataset/: {error}")
    else:
        record_coding_evidence(
            action="import_main_datasets",
            actor=request.user,
            item_type="dataset",
            item_id="main",
            summary=(
                f"Imported main datasets: {counts['campaigns']} campaigns, "
                f"{counts['reports']} reports, {counts['excluded_campaigns']} excluded."
            ),
            evidence_payload=counts,
        )
        messages.success(
            request,
            (
                f"Datasets synchronized from data/dataset/: "
                f"{counts['campaigns']} campaigns, "
                f"{counts['reports']} reports, and "
                f"{counts['excluded_campaigns']} excluded campaigns."
            ),
        )
    return redirect("dashboard")


@login_required
@require_POST
def import_external_dataset_view(request):
    if not can_import_external_datasets(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can import external datasets.")

    dataset_type = request.POST.get("dataset_type", "auto").strip() or "auto"
    raw_json = request.POST.get("external_json", "").strip()
    uploaded = request.FILES.get("external_file")

    if uploaded is not None:
        raw_json = uploaded.read().decode("utf-8")

    if not raw_json:
        messages.error(request, "Provide a JSON file or JSON content to import.")
        return redirect("dashboard")

    try:
        payload = json.loads(raw_json)
        counts = import_external_dataset_payload(payload, dataset_type=dataset_type)
    except (ValueError, json.JSONDecodeError) as error:
        messages.error(request, f"External dataset import error: {error}")
    else:
        record_coding_evidence(
            action="import_external_dataset",
            actor=request.user,
            item_type="dataset",
            item_id=dataset_type,
            summary=(
                f"Imported external dataset ({dataset_type}): {counts['campaigns']} campaigns, "
                f"{counts['reports']} reports, {counts['excluded_campaigns']} excluded."
            ),
            evidence_payload=counts,
        )
        messages.success(
            request,
            (
                f"External dataset imported: {counts['campaigns']} campaigns, "
                f"{counts['reports']} reports, and {counts['excluded_campaigns']} excluded campaigns."
            ),
        )
    return redirect("dashboard")


def export_datasets_view(request):
    scope = request.GET.get("scope", "all").strip().lower()
    if scope not in EXPORT_SCOPES:
        scope = "all"

    payload = export_datasets_payload(scope=scope)
    response = HttpResponse(
        json.dumps(payload, indent=2, ensure_ascii=False),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = f'attachment; filename="osp-atlas-{scope}.json"'
    return response


@login_required
def export_unified_datasets_view(request):
    """Download all Atlas datasets bundled into a single multi-format document (Admin & Primary coder only)."""
    if not can_export_unified_datasets(request.user):
        return HttpResponseForbidden(
            "Only Admin and Primary coder can download all datasets in unified multi-format documents."
        )

    export_format = request.GET.get("format", "xlsx").strip().lower() or "xlsx"
    include_candidates = request.GET.get("include_candidates", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )

    try:
        payload_bytes, content_type, filename, metadata = generate_unified_dataset_export(
            export_format=export_format,
            include_candidates=include_candidates,
            exported_by=request.user.get_username(),
        )
    except ValueError as err:
        return HttpResponse(str(err), status=400, content_type="text/plain; charset=utf-8")

    record_coding_evidence(
        action="dataset_unified_exported",
        actor=request.user,
        item_type="dataset",
        item_id=export_format,
        summary=(
            f"{request.user.get_username()} exported unified Atlas datasets as .{export_format} "
            f"({metadata['counts']['total_records']} records; include_candidates={include_candidates})."
        ),
        evidence_payload=metadata,
    )

    response = HttpResponse(payload_bytes, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
@require_POST
def run_canonical_analysis_view(request):
    """Re-run frozen V2.1 canonical template analysis pipeline (Admin & Primary coder only)."""
    if not can_run_canonical_analysis(request.user):
        return HttpResponseForbidden(
            "Only Admin and Primary coder can run the canonical template analysis pipeline."
        )

    refreeze = request.POST.get("refreeze", "").strip().lower() in ("1", "true", "yes", "on")
    try:
        summary = run_canonical_pipeline(refreeze=refreeze)
    except (OSError, ValueError, RuntimeError) as err:
        messages.error(request, f"Canonical analysis execution failed: {err}")
    else:
        record_coding_evidence(
            action="canonical_analysis_executed",
            actor=request.user,
            item_type="dataset",
            item_id="canonical_v1_frozen",
            summary=(
                f"{request.user.get_username()} executed canonical analysis "
                f"(N={summary['scope_check']['total_n']}, templates={summary['canonical_templates_count']}, "
                f"coverage={summary['canonical_coverage_pct']}%, outliers={summary['outliers_count']})."
            ),
            evidence_payload={
                "frozen_sha256": summary["frozen_sha256"],
                "canonical_templates_count": summary["canonical_templates_count"],
                "canonical_covered_campaigns": summary["canonical_covered_campaigns"],
                "outliers_count": summary["outliers_count"],
                "refreeze": refreeze,
            },
        )
        messages.success(
            request,
            (
                f"Canonical template analysis updated: {summary['canonical_templates_count']} templates "
                f"covering {summary['canonical_covered_campaigns']}/{summary['scope_check']['total_n']} "
                f"({summary['canonical_coverage_pct']}%) campaigns, {summary['outliers_count']} outliers."
            ),
        )
    return redirect("dashboard")


def canonical_template_detail_view(request, template_id: str):
    if secondary_has_incomplete_sets(request.user):
        return HttpResponseForbidden(
            "Blind coding active: complete assigned double-coding sets before inspecting canonical template sheets."
        )
    sheet = get_canonical_template_sheet(template_id)
    if sheet is None:
        raise Http404(f"Canonical template '{template_id}' not found.")
    return render(
        request,
        "myapp/canonical_template_detail.html",
        build_context(request, {"sheet": sheet}),
    )


def canonical_outliers_view(request):
    if secondary_has_incomplete_sets(request.user):
        return HttpResponseForbidden(
            "Blind coding active: complete assigned double-coding sets before inspecting outlier campaigns and decision logs."
        )
    data = get_outliers_and_log_data()
    return render(
        request,
        "myapp/canonical_outliers.html",
        build_context(request, data),
    )


def canonical_figure_view(request, figure_name: str):
    if secondary_has_incomplete_sets(request.user):
        return HttpResponseForbidden("Blind coding active: figures are restricted until sets are complete.")
    if figure_name not in ALLOWED_FIGURES:
        raise Http404("Unknown canonical analysis figure.")
    fig_path = FIGURES_DIR / ALLOWED_FIGURES[figure_name][1]
    if not fig_path.is_file():
        raise Http404("Figure SVG file not generated yet.")
    return HttpResponse(fig_path.read_text(encoding="utf-8"), content_type="image/svg+xml; charset=utf-8")


def canonical_artifact_download_view(request, artifact_key: str):
    if secondary_has_incomplete_sets(request.user):
        return HttpResponseForbidden("Blind coding active: downloads are restricted until sets are complete.")

    if artifact_key.startswith("template_"):
        tid = artifact_key.removeprefix("template_")
        sheet = get_canonical_template_sheet(tid)
        if sheet is None or not sheet.get("sheet_path"):
            raise Http404("Canonical template sheet not found.")
        resp = HttpResponse(sheet["raw_markdown"].encode("utf-8"), content_type="text/markdown; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{sheet["sheet_filename"]}"'
        return resp

    if artifact_key not in ALLOWED_ARTIFACTS:
        raise Http404("Unknown canonical analysis artifact.")
    file_path, content_type, download_name = ALLOWED_ARTIFACTS[artifact_key]
    if not file_path.is_file():
        raise Http404("Artifact file not found on disk.")
    resp = HttpResponse(file_path.read_bytes(), content_type=content_type)
    resp["Content-Disposition"] = f'attachment; filename="{download_name}"'
    return resp
