"""Patterns download, participants management, admin console, and LLM telemetry views."""

from __future__ import annotations

import io
import json
import os
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db.models import Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from myapp.constants import ALLOWED_CONSOLE_COMMANDS, EXPORT_SCOPES, LLM_ENDPOINTS
from myapp.models import CodingAuditLog, DoubleCodingSet
from myapp.roles import (
    ROLE_ADMIN,
    ROLE_NAMES,
    can_access_admin_console,
    can_manage_participants,
    can_manage_users_admin,
    can_view_llm_status,
    clear_user_role_cache,
    get_user_role,
)
from myapp.services.agreement_service import agreement_audit_logs_qs, record_coding_evidence
from myapp.services.patterns_service import get_all_patterns_summary, render_patterns_markdown
from myapp.views.helpers import build_context


def download_patterns_summary(request):
    scope = request.GET.get("scope", "all").strip().lower()
    if scope not in EXPORT_SCOPES:
        scope = "all"
    fmt = request.GET.get("format", "json").strip().lower()

    summary = get_all_patterns_summary()
    if scope == "campaigns":
        export_data = {"campaigns": summary["campaigns"]}
    elif scope == "reports":
        export_data = {"reports": summary["reports"]}
    elif scope == "excluded":
        export_data = {"excluded_campaigns": summary["excluded_campaigns"]}
    else:
        export_data = summary

    if fmt in ("md", "markdown"):
        content = render_patterns_markdown(summary, scope=scope)
        response = HttpResponse(content, content_type="text/markdown; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="osp-atlas-patterns-{scope}.md"'
        return response

    response = HttpResponse(
        json.dumps(export_data, indent=2, ensure_ascii=False),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = f'attachment; filename="osp-atlas-patterns-{scope}.json"'
    return response


@login_required
def participants_management(request):
    if not can_manage_participants(request.user):
        return HttpResponseForbidden("Only Primary coder or Admin can view participants.")

    User = get_user_model()
    available_roles = list(ROLE_NAMES)

    if request.method == "POST":
        if not can_manage_users_admin(request.user):
            return HttpResponseForbidden(
                "Only Admin can change user roles, disable/enable accounts, or create/delete users."
            )

        action = request.POST.get("action", "").strip()

        if action == "set_role":
            user_id = request.POST.get("user_id")
            role_name = request.POST.get("role_name", "").strip()
            target_user = get_object_or_404(User, pk=user_id)
            if role_name not in available_roles:
                return HttpResponseForbidden("Invalid role specified.")
            target_user.groups.set([Group.objects.get_or_create(name=role_name)[0]])
            target_user.is_staff = role_name == ROLE_ADMIN or target_user.is_superuser
            target_user.save(update_fields=["is_staff"])
            clear_user_role_cache(target_user)
            record_coding_evidence(
                action="participant_role_updated",
                actor=request.user,
                item_type="user",
                item_id=str(target_user.pk),
                summary=f"Admin changed role for {target_user.get_username()} to {role_name}.",
            )
            messages.success(request, f"Updated role for {target_user.get_username()} to {role_name}.")
            return redirect("participants_management")

        if action == "toggle_active":
            user_id = request.POST.get("user_id")
            target_user = get_object_or_404(User, pk=user_id)
            if target_user.pk == request.user.pk:
                messages.error(request, "You cannot disable your own active Admin account.")
            else:
                target_user.is_active = not target_user.is_active
                target_user.save(update_fields=["is_active"])
                clear_user_role_cache(target_user)
                record_coding_evidence(
                    action="user_status_toggled",
                    actor=request.user,
                    item_type="user",
                    item_id=str(target_user.pk),
                    summary=(
                        f"Admin {'enabled' if target_user.is_active else 'disabled'} user "
                        f"{target_user.get_username()}."
                    ),
                )
                messages.success(
                    request,
                    f"User {target_user.get_username()} {'enabled' if target_user.is_active else 'disabled'}.",
                )
            return redirect("participants_management")

        if action == "create_user":
            username = request.POST.get("username", "").strip()
            email = request.POST.get("email", "").strip()
            password = request.POST.get("password", "").strip()
            role_name = request.POST.get("role_name", "").strip()
            if not username or not password:
                messages.error(request, "Username and password are required.")
            elif User.objects.filter(username=username).exists():
                messages.error(request, f"User '{username}' already exists.")
            else:
                new_user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    is_staff=(role_name == ROLE_ADMIN),
                )
                if role_name in ROLE_NAMES:
                    new_user.groups.add(Group.objects.get_or_create(name=role_name)[0])
                record_coding_evidence(
                    action="user_created",
                    actor=request.user,
                    item_type="user",
                    item_id=str(new_user.pk),
                    summary=f"Admin created user {username} with role {role_name or 'Guest'}.",
                )
                messages.success(request, f"User {username} created.")
            return redirect("participants_management")

        if action == "delete_user":
            user_id = request.POST.get("user_id")
            target_user = get_object_or_404(User, pk=user_id)
            if target_user.pk == request.user.pk:
                messages.error(request, "You cannot delete your own active session account.")
            else:
                uname = target_user.get_username()
                target_user.delete()
                record_coding_evidence(
                    action="user_deleted",
                    actor=request.user,
                    item_type="user",
                    item_id=str(user_id),
                    summary=f"Admin deleted user {uname}.",
                )
                messages.success(request, f"User {uname} deleted.")
            return redirect("participants_management")

    # Compute assigned DoubleCodingSet counts per user in a single query (eliminates N+1 loop)
    set_counts: Counter[int] = Counter()
    for p_id, s_id, j_id in DoubleCodingSet.objects.values_list(
        "primary_coder_id", "secondary_coder_id", "judge_id"
    ):
        for uid in {p_id, s_id, j_id}:
            if uid is not None:
                set_counts[uid] += 1

    users_qs = User.objects.prefetch_related("groups").order_by("username")
    users_data = [
        {
            "user": u,
            "role": get_user_role(u),
            "sets_count": set_counts[u.pk],
        }
        for u in users_qs
    ]

    return render(
        request,
        "myapp/participants.html",
        build_context(
            request,
            {
                "users_data": users_data,
                "available_roles": available_roles,
            },
        ),
    )


@login_required
def admin_logs_and_console(request):
    if not can_access_admin_console(request.user):
        return HttpResponseForbidden("Only Admin can access audit logs and management console.")

    command_output = ""
    selected_command = ""

    if request.method == "POST":
        selected_command = request.POST.get("command_name", "").strip()
        if selected_command not in ALLOWED_CONSOLE_COMMANDS:
            return HttpResponseForbidden("Command not allowlisted.")
        buf = io.StringIO()
        call_command(selected_command, *ALLOWED_CONSOLE_COMMANDS[selected_command], stdout=buf, stderr=buf)
        command_output = buf.getvalue() or f"Command '{selected_command}' executed successfully."
        record_coding_evidence(
            action="admin_command_executed",
            actor=request.user,
            item_type="management_command",
            item_id=selected_command,
            summary=f"Admin executed management command '{selected_command}'.",
            evidence_payload={"output": command_output[:2000]},
        )

    category = request.GET.get("category", "all").strip().lower()
    logs_qs = CodingAuditLog.objects.all()
    if category == "agreement":
        logs_qs = agreement_audit_logs_qs()
    elif category == "llm":
        logs_qs = logs_qs.filter(action__startswith="llm_candidate")
    elif category == "users":
        logs_qs = logs_qs.filter(
            Q(action__startswith="user_") | Q(action="participant_role_updated")
        )
    elif category == "admin":
        logs_qs = logs_qs.filter(
            Q(action="admin_command_executed") | Q(action__startswith="record_admin_")
        )
    elif category == "records":
        logs_qs = logs_qs.filter(
            Q(action__startswith="campaign_")
            | Q(action__startswith="report_")
            | Q(action__startswith="excluded_campaign_")
            | Q(action__startswith="import_")
            | Q(action__startswith="dataset_")
            | Q(action="canonical_analysis_executed")
        )

    return render(
        request,
        "myapp/admin_console.html",
        build_context(
            request,
            {
                "logs": logs_qs[: settings.ATLAS_AUDIT_LOG_LIMIT],
                "selected_category": category,
                "allowed_commands": list(ALLOWED_CONSOLE_COMMANDS.keys()),
                "selected_command": selected_command,
                "command_output": command_output,
            },
        ),
    )


@login_required
def llm_service_status_view(request):
    """Admin-only telemetry page inspecting the FastAPI LLM service, .env config, endpoints, and docs."""
    if not can_view_llm_status(request.user):
        return HttpResponseForbidden("Only Admin can inspect LLM service status and configuration.")

    base_url = settings.LLM_API_URL
    probe_timeout = settings.LLM_STATUS_TIMEOUT
    health_data: dict[str, Any] | None = None
    schemas_data: dict[str, Any] | None = None
    fetch_error = ""

    if "test" not in sys.argv:
        try:
            with urllib.request.urlopen(f"{base_url}/health", timeout=probe_timeout) as resp:
                health_data = json.loads(resp.read().decode("utf-8"))
        except (OSError, ValueError, urllib.error.URLError) as err:
            fetch_error = str(err)

        try:
            with urllib.request.urlopen(f"{base_url}/api/v1/schemas", timeout=probe_timeout) as resp:
                schemas_data = json.loads(resp.read().decode("utf-8"))
        except (OSError, ValueError, urllib.error.URLError):
            pass

    docs_files = []
    docs_dir = Path(settings.ATLAS_DOCS_DIR)
    if docs_dir.is_dir():
        for doc_path in sorted(docs_dir.glob("*")):
            if doc_path.is_file():
                docs_files.append({"name": doc_path.name, "size_kb": round(doc_path.stat().st_size / 1024, 1)})

    env_snapshot = {
        "LLM_API_URL": base_url,
        "LLM_MODEL": os.getenv("LLM_MODEL", "ollama/qwen3.5:9b"),
        "LLM_LOCAL_API_BASE": os.getenv("LLM_LOCAL_API_BASE", "http://localhost:11434"),
        "LLM_TEMPERATURE": os.getenv("LLM_TEMPERATURE", "0.0"),
        "LLM_GATES_TEMPERATURE": os.getenv("LLM_GATES_TEMPERATURE", "0.0"),
        "LLM_CODING_TEMPERATURE": os.getenv("LLM_CODING_TEMPERATURE", "0.0"),
        "LLM_NUM_CTX": os.getenv("LLM_NUM_CTX", "16384"),
        "LLM_NUM_GPU": os.getenv("LLM_NUM_GPU", "-1"),
        "LLM_LOW_VRAM": os.getenv("LLM_LOW_VRAM", "false"),
        "LLM_MAX_TOKENS": os.getenv("LLM_MAX_TOKENS", "4096"),
    }

    return render(
        request,
        "myapp/llm_status.html",
        build_context(
            request,
            {
                "base_url": base_url,
                "service_online": bool(health_data and health_data.get("status") == "ok"),
                "health_data": health_data,
                "schemas_data": schemas_data,
                "fetch_error": fetch_error,
                "env_snapshot": env_snapshot,
                "endpoints": LLM_ENDPOINTS,
                "docs_files": docs_files,
            },
        ),
    )
