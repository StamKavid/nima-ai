"""Escaped source fields for inspection; never an analytical or identity model."""

import hashlib
import json
import re
from html import escape
from typing import Any

from nima.analytics.request import constant_hook, pairs_hook


def record_id(digest: str, pointer: str) -> str:
    return "source-" + digest + "-" + hashlib.sha256(pointer.encode()).hexdigest()


def _text(value: object) -> str:
    return escape(str(value).encode("utf-8", "backslashreplace").decode(), quote=True)


def _select(value: Any, pointer: str) -> Any:
    if not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError("display_pointer")
    for part in pointer[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            value = value[key]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", key):
            value = value[int(key)]
        else:
            raise ValueError("display_pointer")
    return value


def _fields(value: Any, depth: int = 0) -> str:
    if depth > 32:
        raise ValueError("display_depth")
    if isinstance(value, dict):
        if not value:
            return '<span class="muted">Empty object</span>'
        fields = (
            '<dl class="source-fields">'
            + "".join(
                "<dt>" + _text(key) + "</dt><dd>" + _fields(item, depth + 1) + "</dd>"
                for key, item in value.items()
            )
            + "</dl>"
        )
        return (
            '<details class="source-list" open><summary>Fields: '
            + str(len(value))
            + "</summary>"
            + fields
            + "</details>"
            if depth
            else fields
        )
    if isinstance(value, list):
        if not value:
            return '<span class="muted">Empty array</span>'
        return (
            '<details class="source-list"><summary>'
            + str(len(value))
            + (" item" if len(value) == 1 else " items")
            + "</summary><ol>"
            + "".join("<li>" + _fields(item, depth + 1) + "</li>" for item in value)
            + "</ol></details>"
        )
    text = (
        {True: "true", False: "false", None: "null"}.get(value)
        if not isinstance(value, str)
        else value
    )
    return '<span class="source-value">' + _text(text or "Empty string") + "</span>"


def readable_templates(
    originals: tuple[tuple[str, bytes], ...], locations: set[tuple[str, str]]
) -> str:
    """Decode each required page once, retaining number lexemes and source keys."""
    templates = []
    for digest, body in originals:
        pointers = sorted(pointer for key, pointer in locations if key == digest)
        if not pointers:
            continue
        try:
            page = json.loads(
                body.decode("utf-8"),
                parse_int=str,
                parse_float=str,
                object_pairs_hook=pairs_hook,
                parse_constant=constant_hook,
            )
        except (ValueError, RecursionError, UnicodeError):
            page = None
        for pointer in pointers:
            try:
                fields = _fields(_select(page, pointer))
            except (ValueError, KeyError, IndexError, RecursionError):
                fields = (
                    '<p class="muted">Readable fields unavailable; '
                    "inspect the exact source response below.</p>"
                )
            templates.append(
                '<template id="' + record_id(digest, pointer) + '">' + fields + "</template>"
            )
    return "".join(templates)
