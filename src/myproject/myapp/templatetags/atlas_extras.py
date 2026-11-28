from __future__ import annotations

from django import template

from myapp.forms import _split_categorical_other, requires_specification

register = template.Library()


@register.filter
def get_item(mapping, key):
    if isinstance(mapping, dict):
        return mapping.get(key)
    return None


@register.filter
def cat_selected(value, choices):
    selected, _spec = _split_categorical_other(value, list(choices or []))
    return selected


@register.filter
def cat_spec(value, choices):
    _selected, spec = _split_categorical_other(value, list(choices or []))
    return spec


@register.filter
def needs_spec_input(selected_val):
    return requires_specification(str(selected_val or ""))


@register.filter
def split_multi_custom(value, choices):
    raw_list = value if isinstance(value, list) else []
    standard = set(choices or []) - {"Other (specify)"}
    out = []
    for item in raw_list:
        s = str(item).strip()
        if s and s not in standard:
            if s.lower().startswith("other (specify) - "):
                out.append(s[len("Other (specify) - ") :].strip())
            elif s.lower() != "other (specify)":
                out.append(s)
    return out or [""]


@register.filter
def is_in_list(val, items):
    if isinstance(items, (list, tuple, set)):
        return val in items
    return False
