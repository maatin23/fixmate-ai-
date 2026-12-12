"""Small builders for the new-look inner pages (Diagnose, report, Dashboard, History)."""

from __future__ import annotations

import re
from typing import Callable

import streamlit as st

from components.icons import icon
from components.render import html_block
from utils import escape

_TONES = {
    "critical", "high", "moderate", "low", "urgent", "soon",
    "strong", "medium", "weak", "neutral", "safe", "advanced",
}


def tag(text: str, tone: str = "neutral") -> str:
    tone = tone if tone in _TONES else "neutral"
    return f'<span class="pf-tag {tone}">{escape(text)}</span>'


def icon_tile(name: str, size: int = 20, small: bool = False) -> str:
    return f'<span class="pf-ic{" sm" if small else ""}">{icon(name, size)}</span>'


def page_head(kicker: str, title: str, copy: str = "") -> None:
    """Page title block. `title` may contain <br>; it is trusted markup."""
    copy_html = f"<p>{copy}</p>" if copy else ""
    html_block(
        f"""
        <header class="pf-pagehead">
            <span class="pf-kicker">{escape(kicker)}</span>
            <h1>{title}</h1>
            {copy_html}
        </header>
        """
    )


def progress(active: int) -> None:
    steps = [
        ("1", "Device", "Pick the hardware"),
        ("2", "Evidence", "Describe the fault"),
        ("3", "Report", "Review the findings"),
    ]
    cells = "".join(
        f'<div class="pf-prog-i {"is-active" if i + 1 == active else "is-done" if i + 1 < active else ""}">'
        f'<span class="pf-prog-n">{"✓" if i + 1 < active else num}</span>'
        f"<div><b>{escape(title)}</b><small>{escape(copy)}</small></div></div>"
        for i, (num, title, copy) in enumerate(steps)
    )
    html_block(f'<div class="pf-prog">{cells}</div>')


def alert(kind: str, icon_name: str, title: str, body: str, *, raw_body: bool = False) -> str:
    """kind: warn | crit | error | info"""
    body_html = body if raw_body else f"<p>{escape(body)}</p>"
    return (
        f'<div class="pf-alert {escape(kind)}">{icon_tile(icon_name, 18, small=True)}'
        f"<div><b>{escape(title)}</b>{body_html}</div></div>"
    )


def render_alert(kind: str, icon_name: str, title: str, body: str, *, raw_body: bool = False) -> None:
    html_block(alert(kind, icon_name, title, body, raw_body=raw_body))


def error_block(message: str, title: str = "We couldn't complete that AI request.") -> str:
    body = escape(message).replace("\n", "<br>")
    body = re.sub(r"`([^`]+)`", r"<code>\1</code>", body)
    return (
        f'<div class="pf-alert error">{icon_tile("alert", 18, small=True)}'
        f"<div><b>{escape(title)}</b><p>{body}</p></div></div>"
    )


def setup_notice() -> str:
    return (
        f'<div class="pf-alert warn">{icon_tile("lock", 18, small=True)}<div>'
        "<b>Connect an OpenAI API key to run live analysis.</b>"
        "<p>Add <code>OPENAI_API_KEY</code> to a local <code>.env</code> file, or to the app secrets when deployed. "
        "Restart the app after changing local environment variables. No mock results are generated when the API is unavailable.</p>"
        '<div class="pf-rows"><span><b>Local</b> OPENAI_API_KEY=sk-… in .env</span>'
        "<span><b>Cloud</b> App settings → Secrets → OPENAI_API_KEY</span></div>"
        "</div></div>"
    )


def empty(icon_name: str, title: str, copy: str, *, compact: bool = False) -> str:
    return (
        f'<div class="pf-empty{" compact" if compact else ""}">{icon_tile(icon_name, 26)}'
        f"<h3>{escape(title)}</h3><p>{escape(copy)}</p></div>"
    )


def empty_state(
    icon_name: str,
    title: str,
    copy: str,
    action_label: str,
    on_click: Callable,
    *,
    key: str,
    args: tuple = (),
) -> None:
    html_block(empty(icon_name, title, copy))
    _, mid, _ = st.columns([1.2, 1.1, 1.2])
    with mid:
        st.button(action_label, key=f"empty_action_{key}", type="primary", width="stretch", on_click=on_click, args=args)
