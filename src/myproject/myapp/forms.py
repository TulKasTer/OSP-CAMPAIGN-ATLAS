"""Django ModelForms, categorical Other (specify) widgets, and DoubleCodingSet validation."""

from __future__ import annotations

import json
import re
from typing import Any

from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

from .models import Campaign, DoubleCodingSet, ExcludedCampaign, Report
from .roles import ROLE_PRIMARY_CODER, is_admin_user, is_primary_coder
from .services.cheatsheet_service import (
    CATEGORICAL_CHOICES_BY_TYPE,
    MULTI_TAXONOMY_CHOICES,
)


def _split_categorical_other(value: Any, choices: list[str]) -> tuple[str, str]:
    text = ("" if value is None else str(value)).strip()
    if not text:
        return "", ""
    if text in choices:
        return text, ""

    lower = text.lower()
    if lower.startswith("other (specify) - "):
        return "Other (specify)", text[len("Other (specify) - ") :].strip()
    if lower.startswith("other (specify):"):
        return "Other (specify)", text.split(":", 1)[1].strip()
    if lower.startswith("hybrid campaign - targeting and impersonation necessary ("):
        inner = text[text.find("(") + 1 : text.rfind(")")].strip() if "(" in text and ")" in text else ""
        for ch in choices:
            if "hybrid campaign" in ch.lower():
                return ch, "" if "other vector" in inner.lower() else inner
    if lower.startswith("all rights reserved (research / fair-use citation only) - "):
        spec = text.split(" - ", 1)[1].strip()
        for ch in choices:
            if ch.lower().startswith("all rights reserved"):
                return ch, "" if spec.lower() == "specify" else spec
    if lower.startswith("creative commons - ") or lower.startswith("creative commons ("):
        for ch in choices:
            if ch.lower().startswith("creative commons"):
                spec = text.split("-", 1)[1].strip() if "-" in text else ""
                return ch, "" if "specify variant" in spec.lower() else spec

    return "Other (specify)", text


def compose_categorical_other(selected: str, spec: str) -> str:
    selected = (selected or "").strip()
    spec = (spec or "").strip()
    if not selected:
        return ""
    if not spec:
        return selected

    low = selected.lower()
    if low == "other (specify)":
        return f"Other (specify) - {spec}"
    if low.startswith("hybrid campaign - targeting and impersonation necessary"):
        return f"Hybrid Campaign - Targeting and impersonation necessary ({spec})"
    if low.startswith("all rights reserved"):
        base = "All rights reserved (research / fair-use citation only)"
        return f"{base} - {spec}"
    if low.startswith("creative commons"):
        return f"Creative Commons ({spec})"
    return selected


def requires_specification(choice_value: str) -> bool:
    low = (choice_value or "").strip().lower()
    return (
        low == "other (specify)"
        or "other vector - specify" in low
        or low.endswith("- specify")
        or "(specify variant)" in low
    )


class CategoricalOtherWidget(forms.Widget):
    """Render a categorical <select> dropdown paired with an auto-toggled specification input."""

    def __init__(self, choices: list[str], attrs: dict[str, Any] | None = None):
        self.choices_list = list(choices)
        super().__init__(attrs=attrs)

    def render(self, name: str, value: Any, attrs: dict[str, Any] | None = None, renderer=None) -> str:
        selected, spec = _split_categorical_other(value, self.choices_list)
        widget_id = (attrs or {}).get("id") or f"id_{name}"
        other_id = f"{widget_id}_other"
        other_name = f"{name}_other"
        is_disabled = bool((attrs or {}).get("disabled")) or bool(self.attrs.get("disabled"))
        disabled_attr = " disabled" if is_disabled else ""

        options_html = ['<option value="">--------- Select ---------</option>']
        seen = set()
        for choice in self.choices_list:
            seen.add(choice)
            sel_attr = " selected" if choice == selected else ""
            options_html.append(f'<option value="{escape(choice)}"{sel_attr}>{escape(choice)}</option>')
        if selected and selected not in seen:
            options_html.append(f'<option value="{escape(selected)}" selected>{escape(selected)}</option>')

        needs_spec = requires_specification(selected) or bool(spec)
        spec_style = "" if needs_spec else 'style="display:none;"'
        spec_disabled = " disabled" if (is_disabled or not needs_spec) else ""

        return mark_safe(
            f'<div class="atlas-cat-wrapper">'
            f'<select name="{escape(name)}" id="{escape(widget_id)}" '
            f'class="atlas-cat-select" data-other-input="{escape(other_id)}"{disabled_attr}>'
            f'{"".join(options_html)}'
            f'</select>'
            f'<input type="text" name="{escape(other_name)}" id="{escape(other_id)}" '
            f'value="{escape(spec)}" class="atlas-other-input" {spec_style}{spec_disabled} '
            f'placeholder="Specify details for Other (specify)...">'
            f'</div>'
        )

    def value_from_datadict(self, data, files, name: str) -> str:
        selected = (data.get(name) or "").strip()
        spec = (data.get(f"{name}_other") or "").strip()
        if spec and requires_specification(selected):
            return compose_categorical_other(selected, spec)
        return selected


class CategoricalOtherField(forms.CharField):
    """Categorical field enforcing specification text when 'Other (specify)' is selected via UI."""

    def __init__(self, choices: list[str], *, required: bool = True, **kwargs):
        self.choices_list = list(choices)
        super().__init__(
            required=required,
            widget=CategoricalOtherWidget(self.choices_list),
            **kwargs,
        )

    def clean(self, value: Any) -> str:
        cleaned = super().clean(value)
        if not cleaned:
            return ""
        return cleaned.strip()


class MultiTaxonomyWidget(forms.Widget):
    """Multi-select taxonomy checkboxes plus repeatable 'Other (specify) - {Text}' slots."""

    def __init__(self, choices: list[str], attrs: dict[str, Any] | None = None):
        self.choices_list = list(choices)
        super().__init__(attrs=attrs)

    def _split_values(self, value: Any) -> tuple[list[str], list[str]]:
        if value is None:
            raw_list = []
        elif isinstance(value, list):
            raw_list = [str(v).strip() for v in value if str(v).strip()]
        else:
            raw_list = [p.strip() for p in re.split(r"[,;\n]+", str(value)) if p.strip()]

        standard_set = set(self.choices_list) - {"Other (specify)"}
        checked: list[str] = []
        custom_specs: list[str] = []
        for item in raw_list:
            if item in standard_set:
                checked.append(item)
            elif item.lower().startswith("other (specify) - "):
                spec = item[len("Other (specify) - ") :].strip()
                if spec:
                    custom_specs.append(spec)
            elif item.lower() == "other (specify)":
                custom_specs.append("")
            else:
                custom_specs.append(item)
        return checked, custom_specs

    def render(self, name: str, value: Any, attrs: dict[str, Any] | None = None, renderer=None) -> str:
        checked, custom_specs = self._split_values(value)
        widget_id = (attrs or {}).get("id") or f"id_{name}"
        is_disabled = bool((attrs or {}).get("disabled")) or bool(self.attrs.get("disabled"))
        disabled_attr = " disabled" if is_disabled else ""

        boxes_html: list[str] = []
        for idx, opt in enumerate(self.choices_list):
            if opt == "Other (specify)":
                continue
            chk = " checked" if opt in checked else ""
            cb_id = f"{widget_id}_{idx}"
            boxes_html.append(
                f'<label class="atlas-multi-opt" for="{escape(cb_id)}">'
                f'<input type="checkbox" id="{escape(cb_id)}" name="{escape(name)}" '
                f'value="{escape(opt)}"{chk}{disabled_attr}> {escape(opt)}</label>'
            )

        if not custom_specs:
            custom_specs = [""]

        slots_html: list[str] = []
        for spec in custom_specs:
            slots_html.append(
                f'<div class="atlas-other-slot">'
                f'<input type="text" name="{escape(name)}_other" value="{escape(spec)}" '
                f'placeholder="Other (specify) details..."{disabled_attr}>'
                f'</div>'
            )

        add_btn = (
            ""
            if is_disabled
            else f'<button type="button" class="secondary atlas-add-other-btn" '
            f'data-field-name="{escape(name)}">+ Add Other (specify) entry</button>'
        )

        return mark_safe(
            f'<div class="atlas-multi-wrapper" id="{escape(widget_id)}_container">'
            f'<div class="atlas-multi-grid">{"".join(boxes_html)}</div>'
            f'<div class="atlas-other-slots" id="{escape(widget_id)}_slots">'
            f'<small class="kpi-meta">Additional custom values (stored as <code>Other (specify) - {{Text}}</code>):</small>'
            f'{"".join(slots_html)}'
            f'</div>'
            f'{add_btn}'
            f'</div>'
        )

    def value_from_datadict(self, data, files, name: str) -> list[str]:
        results: list[str] = []
        if hasattr(data, "getlist"):
            raw_vals = data.getlist(name)
        else:
            raw = data.get(name)
            raw_vals = raw if isinstance(raw, list) else ([raw] if raw else [])

        for val in raw_vals:
            val_str = str(val).strip()
            if not val_str:
                continue
            if val_str.startswith("["):
                try:
                    parsed = json.loads(val_str)
                    if isinstance(parsed, list):
                        results.extend(str(p).strip() for p in parsed if str(p).strip())
                        continue
                except json.JSONDecodeError:
                    pass
            if len(raw_vals) == 1 and ("," in val_str or ";" in val_str) and val_str not in self.choices_list:
                results.extend(p.strip() for p in re.split(r"[,;\n]+", val_str) if p.strip())
            elif val_str != "Other (specify)":
                results.append(val_str)

        if hasattr(data, "getlist"):
            extra_specs = data.getlist(f"{name}_other")
        else:
            extra_raw = data.get(f"{name}_other")
            extra_specs = extra_raw if isinstance(extra_raw, list) else ([extra_raw] if extra_raw else [])

        for spec in extra_specs:
            clean_spec = str(spec).strip()
            if clean_spec:
                formatted = (
                    clean_spec
                    if clean_spec.lower().startswith("other (specify) - ")
                    else f"Other (specify) - {clean_spec}"
                )
                if formatted not in results:
                    results.append(formatted)

        return results


class MultiTaxonomyField(forms.Field):
    """Multi-value field for Tactics and Persuasion Principles."""

    def __init__(self, choices: list[str], *, required: bool = False, **kwargs):
        self.choices_list = list(choices)
        super().__init__(
            required=required,
            widget=MultiTaxonomyWidget(self.choices_list),
            **kwargs,
        )

    def to_python(self, value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        if not value:
            return []
        return [p.strip() for p in re.split(r"[,;\n]+", str(value)) if p.strip()]


def parse_secondary_post_values(record_type: str, post_data) -> dict[str, Any]:
    """Parse secondary coding form submission supporting dropdowns + _other + multi-taxonomy."""
    from .services.agreement_service import variables_for_item_type

    cat_map = CATEGORICAL_CHOICES_BY_TYPE.get(record_type, {})
    parsed: dict[str, Any] = {}

    for field, _label in variables_for_item_type(record_type):
        key = f"sec_{field}"
        if field in MULTI_TAXONOMY_CHOICES:
            widget = MultiTaxonomyWidget(MULTI_TAXONOMY_CHOICES[field])
            parsed[field] = widget.value_from_datadict(post_data, {}, key)
        elif field in cat_map:
            widget = CategoricalOtherWidget(cat_map[field])
            parsed[field] = widget.value_from_datadict(post_data, {}, key)
        else:
            parsed[field] = (post_data.get(key) or "").strip()

    return parsed


class CampaignForm(forms.ModelForm):
    publisher = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["publisher"])
    publisher_type = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["publisher_type"])
    case_source_type = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["case_source_type"])
    campaign_specificity = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["campaign_specificity"])
    attack_classification = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["attack_classification"])
    outcome = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["outcome"])
    channel_transition = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["channel_transition"])
    timing = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["timing"])
    license = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["license"])
    coder = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["campaign"]["coder"])
    tactics = MultiTaxonomyField(MULTI_TAXONOMY_CHOICES["tactics"], required=False)
    persuasion_principles = MultiTaxonomyField(MULTI_TAXONOMY_CHOICES["persuasion_principles"], required=False)

    coding_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"],
    )
    publication_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    class Meta:
        model = Campaign
        fields = [
            "campaign_id",
            "campaign_name",
            "publisher",
            "publisher_type",
            "publication_date",
            "case_source_type",
            "campaign_specificity",
            "attack_classification",
            "targeting_evidence",
            "outcome",
            "target",
            "channels",
            "channel_transition",
            "tactics",
            "role_attacker",
            "role_impersonated",
            "role_victim",
            "request",
            "pretext",
            "persuasion_principles",
            "timing",
            "impact",
            "information_website",
            "coding_date",
            "coder",
            "license",
            "note_on_ambiguity",
            "agreement_rate",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.initial.get("coding_date") and not (self.instance and self.instance.pk):
            self.initial["coding_date"] = timezone.now()
            self.initial["coder"] = "Human coded"
            self.initial["agreement_rate"] = "N/A"
        if self.instance and self.instance.pk:
            self.fields["campaign_id"].widget.attrs["readonly"] = True

    def clean_coding_date(self):
        return self.cleaned_data.get("coding_date") or timezone.now()


class ReportForm(forms.ModelForm):
    report_type = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["report_type"])
    period_report = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["period_report"])
    geographic_scope = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["geographic_scope"])
    publisher = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["publisher"])
    publisher_type = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["publisher_type"])
    data_source = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["data_source"])
    license = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["license"])
    coder = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["report"]["coder"])

    coding_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"],
    )

    class Meta:
        model = Report
        fields = [
            "report_id",
            "report_name",
            "report_type",
            "period_report",
            "report_year",
            "geographic_scope",
            "publisher",
            "publisher_type",
            "data_source",
            "incident_counts",
            "financial_loss",
            "information_website",
            "coding_date",
            "coder",
            "license",
            "note_on_ambiguity",
            "agreement_rate",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not (self.instance and self.instance.pk):
            self.initial.setdefault("coding_date", timezone.now())
            self.initial.setdefault("coder", "Human coded")
            self.initial.setdefault("agreement_rate", "N/A")
        else:
            self.fields["report_id"].widget.attrs["readonly"] = True

    def clean_coding_date(self):
        return self.cleaned_data.get("coding_date") or timezone.now()


class ExcludedCampaignForm(forms.ModelForm):
    publisher = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["excluded_campaign"]["publisher"])
    rule_triggered = CategoricalOtherField(CATEGORICAL_CHOICES_BY_TYPE["excluded_campaign"]["rule_triggered"])
    exclusion_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"],
    )

    class Meta:
        model = ExcludedCampaign
        fields = [
            "excluded_id",
            "campaign_name",
            "publisher",
            "information_website",
            "rule_triggered",
            "exclusion_reason",
            "exclusion_date",
            "evaluator",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not (self.instance and self.instance.pk):
            self.initial.setdefault("exclusion_date", timezone.now())
            self.initial.setdefault("evaluator", "Human coded")
        else:
            self.fields["excluded_id"].widget.attrs["readonly"] = True

    def clean_exclusion_date(self):
        return self.cleaned_data.get("exclusion_date") or timezone.now()


class DoubleCodingSetForm(forms.ModelForm):
    class Meta:
        model = DoubleCodingSet
        fields = [
            "set_id",
            "name",
            "description",
            "primary_coder",
            "secondary_coder",
            "judge",
            "campaigns",
            "reports",
            "excluded_campaigns",
        ]
        widgets = {
            "campaigns": forms.CheckboxSelectMultiple(),
            "reports": forms.CheckboxSelectMultiple(),
            "excluded_campaigns": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, current_user=None, **kwargs):
        self.current_user = current_user
        super().__init__(*args, **kwargs)
        User = get_user_model()
        active_users = User.objects.filter(is_active=True).order_by("username")

        if current_user is not None and is_primary_coder(current_user) and not is_admin_user(current_user):
            # Primary coder can ONLY choose themselves as primary_coder
            self.fields["primary_coder"].queryset = active_users.filter(pk=current_user.pk)
            self.fields["primary_coder"].initial = current_user.pk
            self.fields["primary_coder"].empty_label = None
        else:
            self.fields["primary_coder"].queryset = active_users

        self.fields["secondary_coder"].queryset = active_users
        self.fields["judge"].queryset = active_users

        self.fields["campaigns"].queryset = Campaign.objects.exclude(
            verification_status=Campaign.VerificationStatus.REJECTED
        ).order_by("campaign_id")
        self.fields["reports"].queryset = Report.objects.exclude(
            verification_status=Report.VerificationStatus.REJECTED
        ).order_by("-report_year", "report_id")
        self.fields["excluded_campaigns"].queryset = ExcludedCampaign.objects.exclude(
            verification_status=Campaign.VerificationStatus.REJECTED
        ).order_by("excluded_id")

        if self.instance and self.instance.pk:
            self.fields["set_id"].widget.attrs["readonly"] = True

    def clean(self):
        cleaned = super().clean()
        primary = cleaned.get("primary_coder")
        secondary = cleaned.get("secondary_coder")
        judge = cleaned.get("judge")

        if (
            self.current_user is not None
            and is_primary_coder(self.current_user)
            and not is_admin_user(self.current_user)
            and primary is not None
            and primary.pk != self.current_user.pk
        ):
            raise forms.ValidationError(
                "Primary coder cannot assign another user as Primary Coder in a Double Coding Set."
            )

        selected_ids = [u.pk for u in (primary, secondary, judge) if u is not None]
        if len(selected_ids) != len(set(selected_ids)):
            raise forms.ValidationError(
                "A single user cannot hold more than one role (Primary, Secondary, or Judge) in the same Double Coding Set."
            )

        return cleaned
