"""Rendering for diagnostic reports and visual inspection findings (new look)."""

from __future__ import annotations

from urllib.parse import quote_plus

import streamlit as st

from components.icons import icon
from components.pf import icon_tile, tag as _tag
from components.render import html_block
from i18n import t
from utils import escape, format_timestamp, severity_tone, title_case

_CONFIDENCE_PCT = {"high": 82, "medium": 56, "low": 30}
_LIKELIHOOD_TONE = {"high": "strong", "medium": "medium", "low": "weak"}
_LIKELIHOOD_WIDTH = {"high": 82, "medium": 52, "low": 24}


def _card(title: str, hint: str, body: str, icon_name: str, extra: str = "") -> str:
    return f"""
    <section class="pf-card {extra}">
        <div class="pf-card-head">{icon_tile(icon_name, 18, small=True)}<h3>{escape(title)}</h3><small>{escape(hint)}</small></div>
        {body}
    </section>
    """


def _checks(items: list[str], icon_name: str = "check", cls: str = "") -> str:
    if not items:
        return ""
    rows = "".join(f"<li>{icon(icon_name, 15)}<span>{escape(item)}</span></li>" for item in items)
    return f'<ul class="pf-checks {cls}">{rows}</ul>'


def _hazard_panel(diagnostic: dict) -> str:
    hazards = diagnostic.get("hazards") or []
    notices = diagnostic.get("safety_notices") or []
    if not hazards:
        if not notices:
            return ""
        items = "".join(f"<li>{escape(n)}</li>" for n in notices)
        return (
            f'<div class="pf-alert warn">{icon_tile("shield", 18, small=True)}<div>'
            f'<b>Guardrail notices</b><ul class="pf-hz-notes">{items}</ul></div></div>'
        )

    cards = []
    rank = 0
    for hazard in hazards:
        level = str(hazard.get("level", "caution")).lower()
        rank = max(rank, {"critical": 3, "high": 2, "caution": 1}.get(level, 1))
        tone = level if level in {"critical", "high"} else "moderate"
        cards.append(
            f"""
            <article class="pf-hz-i">
                <div class="top"><b>{escape(hazard.get("title", "Hazard"))}</b>{_tag(level.title(), tone)}</div>
                <p>{escape(hazard.get("message", ""))}</p>
                <div class="act">{icon("bolt", 14)}<span>{escape(hazard.get("action", ""))}</span></div>
            </article>
            """
        )
    actions = {str(h.get("action", "")).strip() for h in hazards}
    extra = [n for n in notices if str(n).strip() and str(n).strip() not in actions]
    extra_html = f'<ul class="pf-hz-notes">{"".join(f"<li>{escape(n)}</li>" for n in extra)}</ul>' if extra else ""
    severe = rank >= 2
    title = "Stop and read before touching the device" if severe else "Safety notes for this device"
    kicker = f"Safety layer · {len(hazards)} signal{'s' if len(hazards) != 1 else ''}"
    return (
        f'<div class="pf-alert {"crit" if severe else "warn"}">{icon_tile("alert" if severe else "shield", 18, small=True)}<div>'
        f'<b>{escape(title)}</b><p>{escape(kicker)}</p>'
        f'<div class="pf-hz">{"".join(cards)}</div>{extra_html}</div></div>'
    )


def _causes(report: dict) -> str:
    causes = report.get("causes") or []
    if not causes:
        return ""
    rows = []
    for index, cause in enumerate(causes):
        likelihood = str(cause.get("likelihood", "low")).lower()
        quick = cause.get("quick_test", "")
        test = (
            f'<div class="pf-test"><b>{icon("target", 13)} Safe distinguishing test</b><p>{escape(quick)}</p></div>'
            if quick
            else ""
        )
        rows.append(
            f"""
            <article class="pf-cause">
                <span class="rank">{index + 1}</span>
                <div>
                    <div class="top"><h4>{escape(cause.get("title", "Possible cause"))}</h4>
                    {_tag(f"{likelihood.title()} plausibility", _LIKELIHOOD_TONE.get(likelihood, "weak"))}</div>
                    <div class="pf-bar"><i style="--w:{_LIKELIHOOD_WIDTH.get(likelihood, 24)}%"></i></div>
                    <p>{escape(cause.get("explanation", ""))}</p>
                    {test}
                </div>
            </article>
            """
        )
    return _card("Ranked possible causes", "Hypotheses, not confirmed faults", "".join(rows), "layers")


def _steps(steps: list[dict]) -> str:
    if not steps:
        return ""
    rows = []
    for index, step in enumerate(steps):
        expected = step.get("expected_result", "")
        risk = step.get("risk_note", "")
        look = f'<div class="look"><b>What to look for:</b>{escape(expected)}</div>' if expected else ""
        risk_html = f'<div class="risk">{icon("alert", 14)}<span>{escape(risk)}</span></div>' if risk else ""
        rows.append(
            f"""
            <li><span class="n">{index + 1}</span>
            <div><h4>{escape(step.get("title", "Step"))}</h4><p>{escape(step.get("detail", ""))}</p>{look}{risk_html}</div></li>
            """
        )
    return f'<ol class="pf-steplist">{"".join(rows)}</ol>'


def _professional(report: dict) -> str:
    pro = report.get("professional_repair") or {}
    recommended = bool(pro.get("recommended"))
    urgency = str(pro.get("urgency", "routine")).lower()
    reason = pro.get("reason", "")
    if recommended:
        label = {"urgent": "Urgent", "soon": "Soon", "routine": "Routine"}.get(urgency, title_case(urgency))
        cls = "urgent" if urgency == "urgent" else "soon"
        return f"""
        <section class="pf-card pf-pro {cls}">
            <span class="kick">Professional service</span>
            <h3>Professional repair recommended</h3>
            <div class="pf-tags" style="margin-bottom:12px">{_tag(label, "critical" if urgency == "urgent" else "moderate")}</div>
            <p class="pf-muted">{escape(reason or "This repair involves work that should be handled by a qualified technician.")}</p>
            <div class="pf-note">{icon("info", 15)}<p>Ask the technician to diagnose before authorising parts or labour. You can share this report as background.</p></div>
        </section>
        """
    return f"""
    <section class="pf-card pf-pro">
        <span class="kick">Professional service</span>
        <h3>Not flagged as mandatory</h3>
        <p class="pf-muted">{escape(reason or "The model did not flag a mandatory professional repair for the evidence provided. Stop and seek a technician if symptoms worsen or you reach a step outside your comfort and skill level.")}</p>
    </section>
    """


def _tools(report: dict) -> str:
    tools = report.get("tools") or []
    if not tools:
        return ""
    rows = []
    for tool in tools:
        scope = str(tool.get("needed_for", "as required")).lower()
        tone = "advanced" if scope == "advanced repair" else "safe" if scope == "safe checks" else "neutral"
        purpose = tool.get("purpose", "")
        rows.append(
            f'<div class="pf-tool"><div><b>{escape(tool.get("name", "Tool"))}</b>'
            f'{f"<p>{escape(purpose)}</p>" if purpose else ""}</div>{_tag(scope.title(), tone)}</div>'
        )
    return _card("Tools & materials", "Match the tool to the task", "".join(rows), "wrench")


_REPAIR_SEARCH_TERMS = {
    "smartphone": "phone repair",
    "laptop": "laptop repair",
    "desktop": "computer repair",
    "washing_machine": "washing machine repair",
    "refrigerator": "refrigerator repair",
    "air_conditioner": "air conditioner repair",
    "television": "TV repair",
    "tablet": "tablet repair",
    "printer": "printer repair",
    "game_console": "game console repair",
    "router": "router repair",
    "microwave": "microwave repair",
    "dishwasher": "dishwasher repair",
    "smartwatch": "smartwatch repair",
    "headphones": "headphone repair",
}


def _repair_shop_url(inputs: dict) -> str:
    term = _REPAIR_SEARCH_TERMS.get(inputs.get("category", ""), "electronics repair")
    brand = str(inputs.get("manufacturer") or "").strip()
    if brand.lower().startswith("custom") or len(brand) > 30:
        brand = ""
    query = f"{brand} {term} near me".strip()
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(query)


def _repair_shop_button(report: dict, inputs: dict) -> None:
    """Link to a Google Maps search for repair shops. Nothing is stored or sent from the app."""
    with st.container(key="fm-repair-shop"):
        if (report.get("professional_repair") or {}).get("recommended"):
            st.markdown(f"**{t('A professional repair is recommended for this problem.')}**")
        st.link_button(
            t("Find a repair shop near me"),
            _repair_shop_url(inputs),
            icon=":material/location_on:",
            width="stretch",
        )
        st.caption(t("Opens Google Maps in a new tab. Always check reviews and ask for a price before you hand over your device."))


def render_report(diagnostic: dict) -> None:
    report = diagnostic.get("report") or {}
    inputs = diagnostic.get("input") or {}
    severity = str(report.get("severity", "moderate")).lower()
    confidence = str(report.get("confidence", "low")).lower()
    confidence_pct = _CONFIDENCE_PCT.get(confidence, 30)
    professional = report.get("professional_repair") or {}

    tags = [
        _tag(f"{severity.title()} severity", severity_tone(severity)),
        _tag(f"{confidence.title()} confidence", "strong" if confidence == "high" else "weak" if confidence == "low" else "medium"),
    ]
    if professional.get("recommended"):
        tags.append(_tag("Professional referral", "high"))

    device = " ".join(filter(None, [inputs.get("manufacturer", ""), inputs.get("model", "")])).strip()
    device = " · ".join(filter(None, [inputs.get("category_label", ""), device]))
    session_id = diagnostic.get("id")
    session_label = f"Session #{int(session_id):04d}" if session_id else "Current session"

    summary = f"""
    <section class="pf-card">
        <div class="pf-card-head">{icon_tile("sparkles", 18, small=True)}<h3>AI diagnostic report</h3><small>{escape(session_label)} · {escape(format_timestamp(diagnostic.get("created_at")))}</small></div>
        <div class="pf-tags">{"".join(tags)}</div>
        <p class="pf-summary">{escape(report.get("summary", ""))}</p>
        <div class="pf-conf">
            <div class="top"><span>Model confidence in this assessment</span><b>{confidence_pct}%</b></div>
            <div class="pf-bar lg"><i style="--w:{confidence_pct}%"></i></div>
            <p>Confidence reflects the strength of the description only — not a physical test result.</p>
        </div>
    </section>
    """

    safe_body = _steps(report.get("safe_checks") or []) or '<p class="pf-muted">No specific basic checks were returned for this case. Do not improvise internal work.</p>'
    safe_checks = _card("Safe checks you can do", "With the device unplugged and powered off", safe_body, "check")

    advanced_steps = report.get("advanced_steps") or []
    if diagnostic.get("advanced_withheld"):
        advanced_body = f"""
        <div class="pf-lock">{icon("lock", 22)}<div>
            <h4>Advanced steps withheld by the safety layer</h4>
            <p>This session contains a hazard pattern where internal repair guidance could be unsafe. The safety layer removed advanced steps regardless of what the model suggested. Have the device assessed by a qualified technician.</p>
        </div></div>
        """
    elif advanced_steps:
        advanced_body = (
            f'<div class="pf-warnline">{icon("alert", 15)}<span>Advanced repairs can expose you to hazardous voltage, heat, refrigerant, or moving parts. '
            "Only continue if you have the right skills and tools. When in doubt, stop and call a technician.</span></div>"
            + _steps(advanced_steps)
        )
    else:
        advanced_body = '<p class="pf-muted">No advanced steps were returned. Keep to the safe checks above.</p>'
    advanced = _card("Advanced repair path", "For qualified technicians or experienced hobbyists", advanced_body, "wrench")

    glance = f"""
    <section class="pf-card">
        <div class="pf-card-head">{icon_tile("gauge", 18, small=True)}<h3>At a glance</h3></div>
        <div class="pf-glance">
            <div><span>Device</span><b>{escape(device or "Not specified")}</b></div>
            <div><span>Difficulty</span><b>{escape(report.get("difficulty", "Not specified"))}</b></div>
            <div><span>Est. repair time</span><b>{escape(report.get("estimated_time", "Not specified"))}</b></div>
            <div><span>Confidence</span><b>{escape(confidence.title())}</b></div>
        </div>
    </section>
    """

    uncertainty = _card(
        "What remains uncertain", "Read this before acting",
        f'<p class="pf-muted">{escape(report.get("uncertainty", ""))}</p>', "info",
    )
    stop = _card(
        "When to stop", "Hard limits, not suggestions",
        _checks(report.get("when_to_stop") or [], "alert", "stop") or '<p class="pf-muted">Stop if anything feels unsafe.</p>',
        "alert",
    )
    prevention_items = report.get("prevention") or []
    prevention = _card("Reduce repeat risk", "General care", _checks(prevention_items, "shield", "shield"), "shield") if prevention_items else ""

    main = _causes(report) + safe_checks + advanced + prevention
    side = glance + _professional(report) + _tools(report) + uncertainty + stop

    html_block(
        '<div class="pf-report">'
        + _hazard_panel(diagnostic)
        + summary.replace('<section class="pf-card">', '<section class="pf-card" style="margin-bottom:20px">', 1)
        + f'<div class="pf-rgrid"><div class="pf-rmain">{main}</div><aside class="pf-rside">{side}</aside></div>'
        + f'<div class="pf-disclaimer" style="margin-top:18px">{icon("info", 14)}<span>This report is AI-generated advisory guidance based only on the details and images you supplied. It is not a confirmed diagnosis and does not replace an in-person inspection.</span></div>'
        + "</div>"
    )
    _repair_shop_button(report, inputs)


def _severity_tag(value: str) -> str:
    return _tag(str(value or "Unclear").title(), severity_tone(value))


def render_image_analysis(analysis: dict | None) -> None:
    if not analysis:
        return

    quality = analysis.get("image_quality") or {}
    severity = analysis.get("overall_severity", "unknown")
    findings = analysis.get("visible_findings") or []
    meta = analysis.get("_meta") or {}

    finding_rows = "".join(
        f"""
        <div class="pf-finding">
            <div><b>{escape(f.get("area", "Unspecified area"))}</b><p>{escape(f.get("observation", ""))}</p></div>
            <div class="pf-tags">{_severity_tag(f.get("severity", "unclear"))}
            {_tag(f"{str(f.get('confidence', 'low')).title()} confidence", {"high": "strong", "medium": "medium"}.get(str(f.get("confidence", "low")), "weak"))}</div>
        </div>
        """
        for f in findings
    )
    what_not = _checks(analysis.get("what_image_cannot_tell") or [], "alert", "stop")
    checks = "".join(
        f'<div class="pf-next"><b>{escape(c.get("title", "Next check"))}</b><p>{escape(c.get("detail", ""))}</p></div>'
        for c in analysis.get("next_safe_checks") or []
    )

    review = analysis.get("professional_review") or {}
    review_html = ""
    if review.get("recommended"):
        urgency = str(review.get("urgency", "soon")).lower()
        review_html = (
            f'<div class="pf-alert {"crit" if urgency == "urgent" else "warn"}" style="margin:16px 0 0">{icon_tile("wrench", 18, small=True)}<div>'
            f'<b>Professional inspection recommended</b><p>{escape(review.get("reason", "Visible evidence warrants an in-person assessment."))}</p></div></div>'
        )

    quality_html = ""
    if not quality.get("usable", True) or quality.get("notes"):
        quality_html = (
            f'<div class="pf-note">{icon("info", 15)}<p>'
            f"{escape(quality.get('notes') or 'The image may not be clear enough for reliable inspection.')}</p></div>"
        )
    safety_html = (
        f'<div class="pf-note">{icon("shield", 15)}<p>{escape(analysis.get("safety_note", ""))}</p></div>'
        if analysis.get("safety_note")
        else ""
    )

    analyzed_at = format_timestamp(meta.get("analyzed_at")) if meta.get("analyzed_at") else ""
    model_name = meta.get("model", "")
    meta_bits = "".join(
        f"<span>{escape(x)}</span>" for x in (model_name, analyzed_at, "Visible evidence only") if x
    )

    html_block(
        f"""
        <section class="pf-card">
            <div class="pf-card-head">{icon_tile("eye", 18, small=True)}<h3>Visual inspection</h3>
                <div class="pf-tags">{_severity_tag(severity)}{_tag(f"{len(findings)} visible finding{'s' if len(findings) != 1 else ''}", "neutral")}</div></div>
            <p class="pf-summary" style="margin-top:0">{escape(analysis.get("summary", ""))}</p>
            {quality_html}
            <div class="pf-findings">{finding_rows or '<p class="pf-muted">No specific visible findings were identified.</p>'}</div>
            <div class="pf-split">
                <div><h4>{icon("eye", 16)} What the photo cannot tell</h4>{what_not}</div>
                <div><h4>{icon("check", 16)} Safe next checks</h4>{checks or '<p class="pf-muted">No camera-based checks were suggested.</p>'}</div>
            </div>
            {safety_html}
            {review_html}
            <div class="pf-meta-line">{meta_bits}</div>
            <div class="pf-disclaimer">{icon("info", 14)}<span>Image findings describe visible condition only. A photograph cannot confirm internal damage, live electrical state, or the cause of a fault.</span></div>
        </section>
        """
    )
