"""Small, single-line HTML builders used across the Streamlit pages."""

from __future__ import annotations

import html
from typing import Any, Iterable


def escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


def kpi_card(label: str, value: Any, hint: str = "", tone: str = "") -> str:
    return (
        f'<div class="ri-kpi {tone}">'
        f'<div class="ri-kpi-label">{escape(label)}</div>'
        f'<div class="ri-kpi-value">{escape(value)}</div>'
        f'<div class="ri-kpi-hint">{escape(hint)}</div>'
        f"</div>"
    )


def section_header(title: str, subtitle: str | None = None, eyebrow: str | None = None) -> str:
    parts = []
    if eyebrow:
        parts.append(f'<div class="ri-eyebrow">{escape(eyebrow)}</div>')
    parts.append(f'<h2 class="ri-section-title">{escape(title)}</h2>')
    if subtitle:
        parts.append(f'<p class="ri-section-subtitle">{escape(subtitle)}</p>')
    return f'<div class="ri-section-header">{"".join(parts)}</div>'


def citation_pills(sources: Iterable[dict[str, Any]]) -> str:
    pills = []
    for source in sources:
        name = escape(source.get("source", "unknown"))
        page = int(source.get("page", 0)) + 1
        pills.append(f'<span class="ri-pill"><span class="ri-pill-file">{name}</span> · p.{page}</span>')
    return f'<div class="ri-pill-row">{"".join(pills)}</div>'


def info_callout(title: str, body: str, kind: str = "info") -> str:
    return (
        f'<div class="ri-callout ri-callout-{escape(kind)}">'
        f'<div class="ri-callout-title">{escape(title)}</div>'
        f'<div class="ri-callout-body">{escape(body)}</div>'
        f"</div>"
    )


def empty_state(title: str, body: str) -> str:
    return (
        f'<div class="ri-empty">'
        f'<div class="ri-empty-title">{escape(title)}</div>'
        f'<div class="ri-empty-body">{escape(body)}</div>'
        f"</div>"
    )


def brand_block(name: str = "ResearchIQ", caption: str = "Dynamic multi-user RAG") -> str:
    caption_html = f'<div class="ri-brand-caption">{escape(caption)}</div>' if caption else ""
    return (
        f'<div class="ri-brand">'
        f'<div class="ri-brand-mark">RQ</div>'
        f'<div class="ri-brand-text">'
        f'<div class="ri-brand-name">{escape(name)}</div>'
        f'{caption_html}'
        f"</div></div>"
    )
