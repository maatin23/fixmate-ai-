"""Local diagnostic dashboard driven exclusively by stored SQLite data (new look)."""

from __future__ import annotations

import streamlit as st

from i18n import t

from components.icons import icon
from components.pf import empty_state, icon_tile, page_head, tag
from components.render import html_block
from config import CATEGORY_BY_ID, DEVICE_CATEGORIES
from database import get_stats
from state import begin_diagnosis, choose_device, go_history, open_saved_diagnostic
from utils import escape, relative_time, severity_tone, truncate


def _kpis(stats: dict) -> None:
    percent_pro = round(stats["professional_count"] / stats["total"] * 100)
    items = [
        ("Total diagnostics", str(stats["total"]), "Stored in local SQLite", "history"),
        ("Categories explored", f"{stats['category_count']} / {len(DEVICE_CATEGORIES)}", "Distinct device types", "grid"),
        ("Professional referrals", f"{percent_pro}%", f"{stats['professional_count']} of {stats['total']} sessions", "wrench"),
        ("Last activity", relative_time(stats["last_activity"]), "Most recent saved session", "clock"),
    ]
    cells = "".join(
        f'<div class="pf-kpi"><div class="top"><span>{escape(label)}</span>{icon_tile(name, 16, small=True)}</div>'
        f"<b>{escape(value)}</b><small>{escape(note)}</small></div>"
        for label, value, note, name in items
    )
    html_block(f'<div class="pf-kpis">{cells}</div>')


def _chart(stats: dict) -> None:
    activity = stats["activity"]
    counts = [day["count"] for day in activity]
    peak = max(counts) if counts else 0
    week_total = sum(counts)

    cols = ""
    for day in activity:
        count = day["count"]
        height = f"{max(6, round(count / peak * 100))}%" if count and peak else "0%"
        title = f'{count} session{"s" if count != 1 else ""} on {escape(day["date"])}'
        cols += (
            f'<div title="{title}"><span class="v">{count}</span>'
            f'<div class="col"><i style="height:{height}"></i></div>'
            f'<small>{escape(day["label"])}</small></div>'
        )
    note = (
        '<p class="pf-muted" style="margin-top:12px">No sessions in the last 7 days. Older sessions remain in history.</p>'
        if not week_total
        else ""
    )
    html_block(
        f"""
        <div class="pf-card-head">{icon_tile("activity", 18, small=True)}<h3>Sessions this week</h3>{tag(f"{week_total} in 7 days")}</div>
        <div class="pf-chart" role="img" aria-label="Diagnostics created per day over the last seven days">{cols}</div>
        {note}
        <div class="pf-legend"><span>Daily intake count</span><span>Stored locally</span></div>
        """
    )


def _categories(stats: dict) -> None:
    total = max(1, stats["total"])
    rows = []
    for category in stats["categories"]:
        count = category["count"]
        pct = round(count / total * 100)
        config = CATEGORY_BY_ID.get(category["id"], {})
        rows.append(
            f"""
            <div class="pf-dist-row">
                {icon_tile(config.get("icon", "chip"), 15, small=True)}
                <div>
                    <div class="top"><b>{escape(category["label"])}</b><span>{count} · {pct}%</span></div>
                    <div class="pf-bar"><i style="--w:{max(3, pct)}%"></i></div>
                </div>
            </div>
            """
        )
    body = "".join(rows) or '<p class="pf-muted">No categories yet.</p>'
    html_block(
        f"""
        <div class="pf-card-head">{icon_tile("layers", 18, small=True)}<h3>Frequent categories</h3>{tag(f"{stats['category_count']} explored")}</div>
        <div class="pf-dist">{body}</div>
        <p class="pf-muted" style="margin-top:16px;font-size:.82rem">Share of all {stats["total"]} stored diagnostic{'s' if stats["total"] != 1 else ''}.</p>
        """
    )


def _recent(stats: dict) -> None:
    recent = stats["recent"]
    html_block(
        f'<div class="pf-card-head">{icon_tile("history", 18, small=True)}<h3>Pick up where you left off</h3></div>'
    )
    if not recent:
        html_block('<p class="pf-muted">No sessions yet.</p>')
    for item in recent:
        category = CATEGORY_BY_ID.get(item["category"], {})
        brand = " ".join(filter(None, [item.get("manufacturer", ""), item.get("model", "")])).strip()
        title = brand or item.get("category_label", "Device")
        severity = str(item.get("severity", "moderate"))
        with st.container(key=f"pf-row-{item['id']}"):
            left, right = st.columns([5, 1.1], vertical_alignment="center")
            with left:
                html_block(
                    f"""
                    <div class="pf-recent">
                        {icon_tile(category.get("icon", "chip"), 17, small=True)}
                        <div>
                            <div class="top"><b>{escape(title)}</b>{tag(severity.title(), severity_tone(severity))}</div>
                            <small>{escape(item.get("category_label", "Device"))} · {escape(relative_time(item.get("created_at")))}</small>
                            <p>{escape(truncate(item.get("summary", ""), 150))}</p>
                        </div>
                    </div>
                    """
                )
            with right:
                st.button(
                    t("Open"),
                    key=f"dash_open_{item['id']}",
                    on_click=open_saved_diagnostic,
                    args=(item["id"],),
                    width="stretch",
                )
    st.button(t("Open full history"), key="dash_history", on_click=go_history, width="stretch")


def _quick_start(stats: dict) -> None:
    categories = stats["categories"][:4] or [
        {"id": c["id"], "label": c["label"], "count": 0} for c in DEVICE_CATEGORIES[:4]
    ]
    html_block(f'<div class="pf-card-head">{icon_tile("bolt", 18, small=True)}<h3>Diagnose again</h3></div>')
    for category in categories:
        config = CATEGORY_BY_ID.get(category["id"], {})
        with st.container(key=f"pf-tile-{category['id']}"):
            info, action = st.columns([2.4, 1.3], vertical_alignment="center")
            with info:
                html_block(
                    f"""
                    <div class="pf-quick" style="margin:0">
                        {icon_tile(config.get("icon", "chip"), 16, small=True)}
                        <div><b>{escape(category.get("label", config.get("label", "Device")))}</b>
                        <span>{'most used' if category.get("count") else 'start here'}</span></div>
                    </div>
                    """
                )
            with action:
                st.button(
                    t("Diagnose"),
                    key=f"dash_quick_{category['id']}",
                    on_click=choose_device,
                    args=(category["id"],),
                    width="stretch",
                )
        html_block('<div style="height:8px"></div>')
    st.button(t("Browse all devices"), key="dash_browse", on_click=begin_diagnosis, args=(), width="stretch")


def render() -> None:
    stats = get_stats()
    page_head(
        "Dashboard",
        "Your diagnostic history,<br>at a glance.",
        "Every number on this page comes from this app's local SQLite file. There is no demo data, cloud account, or shared usage count.",
    )

    if stats["total"] == 0:
        empty_state(
            "activity",
            "No diagnostics yet.",
            "Generate your first report and this dashboard will fill with real sessions, device categories and a seven-day activity chart.",
            "Start a diagnosis",
            begin_diagnosis,
            key="dashboard",
            args=(),
        )
        html_block(
            f"""
            <div class="pf-trio">
                <div>{icon_tile("gauge", 20)}<b>Session metrics</b><p>Totals, referral rate and category coverage appear once a report is stored.</p></div>
                <div>{icon_tile("activity", 20)}<b>Activity chart</b><p>A seven-day view built from actual creation timestamps, never estimated.</p></div>
                <div>{icon_tile("history", 20)}<b>Recent timeline</b><p>The latest sessions with direct links back into their full reports.</p></div>
            </div>
            """
        )
        return

    _kpis(stats)

    chart_col, cat_col = st.columns([1.45, 1], gap="medium")
    with chart_col:
        with st.container(key="pf-card-chart"):
            _chart(stats)
    with cat_col:
        with st.container(key="pf-card-cats"):
            _categories(stats)

    html_block('<div style="height:6px"></div>')
    recent_col, quick_col = st.columns([1.45, 1], gap="medium")
    with recent_col:
        with st.container(key="pf-card-recent"):
            _recent(stats)
    with quick_col:
        with st.container(key="pf-card-quick"):
            _quick_start(stats)
