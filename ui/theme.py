"""Dark/Light gradient theme tokens and Altair configuration."""

from __future__ import annotations

from typing import Any

TOKENS: dict[str, dict[str, str]] = {
    "dark": {
        "bg-gradient": "radial-gradient(circle at 15% 10%, #1b2440 0%, #0b1020 45%, #070a14 100%)",
        "sidebar-gradient": "linear-gradient(180deg, #111a33 0%, #0b1020 100%)",
        "card-gradient": "linear-gradient(135deg, rgba(255,255,255,0.09), rgba(255,255,255,0.03))",
        "text": "#e8edf7",
        "muted": "#a3adbf",
        "border": "rgba(255,255,255,0.12)",
        "primary": "#6c8cff",
        "primary-contrast": "#07101f",
        "success": "#3ddc97",
        "warning": "#ffc861",
        "danger": "#ff6b81",
        "code-bg": "rgba(0,0,0,0.35)",
        "chat-user": "linear-gradient(135deg, #2f4bd8 0%, #6c8cff 100%)",
        "chat-bot": "rgba(255,255,255,0.06)",
        "chart-primary": "#6c8cff",
        "chart-secondary": "#3ddc97",
        "chart-accent": "#ffc861",
        "shadow": "0 18px 44px rgba(0,0,0,0.35)",
        "auth-visual-bg": "radial-gradient(ellipse at 52% 39%, rgba(73, 105, 219, .19), transparent 43%), linear-gradient(145deg, #1c284c, #0a0f1e)",
        "auth-input-bg": "rgba(0,0,0,0.22)",
        "auth-button-bg": "#6c8cff",
    },
    "light": {
        "bg-gradient": "radial-gradient(circle at 15% 10%, #e9efff 0%, #f7f9fc 45%, #eef1f7 100%)",
        "sidebar-gradient": "linear-gradient(180deg, #e8edfa 0%, #f7f9fc 100%)",
        "card-gradient": "linear-gradient(135deg, rgba(255,255,255,0.96), rgba(255,255,255,0.78))",
        "text": "#121a2b",
        "muted": "#55617a",
        "border": "rgba(15,25,50,0.12)",
        "primary": "#2f4bd8",
        "primary-contrast": "#ffffff",
        "success": "#159a62",
        "warning": "#b97700",
        "danger": "#c0392b",
        "code-bg": "rgba(15,25,50,0.06)",
        "chat-user": "linear-gradient(135deg, #2f4bd8 0%, #5f7cff 100%)",
        "chat-bot": "rgba(15,25,50,0.04)",
        "chart-primary": "#2f4bd8",
        "chart-secondary": "#159a62",
        "chart-accent": "#b97700",
        "shadow": "0 18px 44px rgba(15,25,50,0.12)",
        "auth-visual-bg": "radial-gradient(ellipse at 52% 39%, rgba(91, 119, 242, .12), transparent 43%), linear-gradient(145deg, #e8edfa, #f7f9fc)",
        "auth-input-bg": "rgba(255,255,255,0.58)",
        "auth-button-bg": "#243b8f",
    },
}


def normalize_theme(theme: str | None) -> str:
    return theme if theme in TOKENS else "dark"


def css_variables(theme: str) -> str:
    theme = normalize_theme(theme)
    lines = [":root {"]
    for key, value in TOKENS[theme].items():
        lines.append(f"  --{key}: {value};")
    lines.append(f"  --theme-name: {theme};")
    lines.append("}")
    return "\n".join(lines)


def apply_theme(theme: str) -> str:
    return css_variables(theme)


def altair_config(theme: str) -> dict[str, Any]:
    tokens = TOKENS[normalize_theme(theme)]
    return {
        "background": "transparent",
        "title": {"color": tokens["text"], "font": "Inter, sans-serif"},
        "axis": {
            "labelColor": tokens["muted"],
            "titleColor": tokens["text"],
            "gridColor": tokens["border"],
            "domainColor": tokens["border"],
        },
        "legend": {"labelColor": tokens["muted"], "titleColor": tokens["text"]},
        "view": {"stroke": tokens["border"]},
        "mark": {"color": tokens["chart-primary"]},
    }
