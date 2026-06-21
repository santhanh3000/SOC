"""Compose the outbound email from a finished case — structured-first, like the report renderers.

Two variants, both derived purely from the case's structured ``Report`` (no new facts, CLAUDE.md
§10): a SERVICE-DESK variant (a concise, ticket-friendly subject + body that threads cleanly into an
ITSM queue) and a richer STAFF variant (timeline, evidence, ATT&CK for a security analyst). A DIGEST
variant summarises a burst of cases so a noisy night never sends hundreds of separate emails.

Safety of content: only this tenant's single case is ever rendered (the ``Case`` is tenant-scoped),
every narrative string is HTML-escaped exactly like ``core.report.render``, and the body carries the
analyst-grade facts plus a deep-link back to the portal for the full, RLS-protected detail. The
recommended-actions block always states that OwlSOC executes nothing without explicit human
approval.
"""

from __future__ import annotations

import base64
import html
import logging

from core.brand import EMAIL_LOGO_PNG, PRODUCT_NAME
from core.email.config import CHANNEL_SERVICE_DESK
from core.email.transport import EmailMessage
from core.schema import Case

logger = logging.getLogger(__name__)

_FOOTER = (
    f"This is an automated notification from {PRODUCT_NAME}. Recommended actions are advisory — "
    f"{PRODUCT_NAME} never executes a containment action without explicit human approval."
)
_MAX_TIMELINE = 6  # keep emails skimmable; the portal has the full detail
_MAX_EVIDENCE = 6


def _header_safe(value: str) -> str:
    """Collapse CR/LF (and other control chars) so untrusted text in a header line — e.g. the case
    title in the Subject — can never inject a second SMTP header (defence-in-depth; the recipient is
    already newline-free by validation and stdlib email policy guards headers too)."""
    return " ".join(value.split()).strip()


def _severity_label(case: Case) -> str:
    report = case.report
    sev = (report.severity if report and report.severity else case.severity) or None
    return sev.value.upper() if sev else "UNSPECIFIED"


def _priority_label(case: Case) -> str:
    report = case.report
    pri = (report.priority if report and report.priority else case.priority) or None
    return pri.value if pri else "unprioritised"


def _confidence_label(case: Case) -> str | None:
    report = case.report
    conf = report.confidence if report else None
    return f"{round(conf * 100)}%" if conf is not None else None


def _portal_link(case: Case, portal_base_url: str | None) -> str | None:
    if not portal_base_url:
        return None
    return f"{portal_base_url.rstrip('/')}/cases/{case.id}"


def _source_refs(case: Case) -> list[str]:
    """The client's OWN source finding IDs (Sentinel/AWS) — useful pivots for a service desk."""
    return [f"{ref.source}:{ref.source_alert_id}" for ref in case.source_refs]


# --------------------------------------------------------------------------------------------------
# Plain-text body (always present; the lowest-common-denominator that every mail client renders)
# --------------------------------------------------------------------------------------------------


def _text_body(case: Case, *, staff: bool, portal_url: str | None) -> str:
    report = case.report
    lines: list[str] = [f"{PRODUCT_NAME} — Security Incident", ""]
    lines.append(case.title)
    meta = [f"Severity: {_severity_label(case)}", f"Priority: {_priority_label(case)}"]
    confidence = _confidence_label(case)
    if confidence:
        meta.append(f"Confidence: {confidence}")
    lines.append(" | ".join(meta))
    lines.append(f"Status: {case.status.value.replace('_', ' ')}")
    lines.append("")

    if report and report.executive_summary:
        lines += ["WHAT HAPPENED", report.executive_summary, ""]
    if staff and report and report.technical_summary:
        lines += ["TECHNICAL SUMMARY", report.technical_summary, ""]

    if report and report.blast_radius:
        lines += [f"BLAST RADIUS: {report.blast_radius}", ""]

    if staff and report and report.timeline:
        lines.append("KEY TIMELINE")
        for event in report.timeline[:_MAX_TIMELINE]:
            ts = event.timestamp.isoformat() if event.timestamp else "(no time)"
            entity = f" [{event.entity}]" if event.entity else ""
            src = f" (source: {event.source_id})" if event.source_id else ""
            lines.append(f"- {ts}{entity} — {event.what}{src}")
        lines.append("")

    if staff and report and report.evidence:
        lines.append("EVIDENCE")
        for item in report.evidence[:_MAX_EVIDENCE]:
            src = f" — {item.source_ref}" if item.source_ref else ""
            lines.append(f"- {item.ref} ({item.tool}) {item.summary}{src}")
        lines.append("")

    if report and report.attack_techniques:
        lines.append("MITRE ATT&CK")
        for tech in report.attack_techniques:
            name = f" — {tech.technique_name}" if tech.technique_name else ""
            lines.append(f"- {tech.technique_id}{name}")
        lines.append("")

    if report and report.recommended_actions:
        lines.append("RECOMMENDED ACTIONS")
        for action in report.recommended_actions:
            rationale = f" — {action.rationale}" if action.rationale else ""
            gate = " (requires human approval)" if action.requires_approval else ""
            lines.append(f"- {action.action}{rationale}{gate}")
        lines.append("")

    if report and report.affected_entities:
        lines += ["AFFECTED ENTITIES", *(f"- {e}" for e in report.affected_entities), ""]

    source_refs = _source_refs(case)
    if source_refs:
        lines += [
            "SOURCE FINDINGS (pivot in your own console)",
            *(f"- {r}" for r in source_refs),
            "",
        ]

    if portal_url:
        lines += [f"View the full investigation: {portal_url}", ""]
    lines += ["—", _FOOTER]
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------------
# HTML body (a clean, escaped variant with the brand masthead; degrades to text if assets missing)
# --------------------------------------------------------------------------------------------------

_HTML_STYLE = (
    "body{font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1a1a1a;margin:0;"
    "background:#f4f5f7}.wrap{max-width:40rem;margin:0 auto;background:#fff}"
    ".head{background:#0B1220;padding:18px 24px}.body{padding:20px 24px;line-height:1.5}"
    "h1{font-size:1.15rem;margin:0 0 .3rem}.meta{color:#555;font-size:.85rem;margin:0 0 1rem}"
    "h2{font-size:.95rem;margin:1.1rem 0 .3rem;text-transform:uppercase;letter-spacing:.04em;"
    "color:#444}.foot{color:#777;font-size:.78rem;padding:14px 24px;border-top:1px solid #eee}"
    "a.btn{display:inline-block;background:#2bb3a3;color:#06231f;font-weight:600;"
    "padding:.55rem 1rem;"
    "border-radius:.4rem;text-decoration:none}code{background:#f2f2f2;padding:.05rem .3rem;"
    "border-radius:.2rem}ul{margin:.2rem 0;padding-left:1.2rem}"
)


def _brand_header() -> str:
    """A dark header band with the on-dark brand lockup (base64), or the product name if missing."""
    name = html.escape(PRODUCT_NAME)
    try:
        data = base64.b64encode(EMAIL_LOGO_PNG.read_bytes()).decode("ascii")
        img = f'<img src="data:image/png;base64,{data}" alt="{name}" height="28">'
    except OSError:
        logger.warning("email brand logo unavailable (%s); using text header", EMAIL_LOGO_PNG)
        img = f'<span style="color:#fff;font-weight:700;font-size:1.1rem">{name}</span>'
    return f'<div class="head">{img}</div>'


def _html_body(case: Case, *, staff: bool, portal_url: str | None) -> str:
    esc = html.escape
    report = case.report
    parts: list[str] = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<style>{_HTML_STYLE}</style></head><body><div class='wrap'>",
        _brand_header(),
        '<div class="body">',
        f"<h1>{esc(case.title)}</h1>",
    ]
    meta = [
        f"Severity: <strong>{esc(_severity_label(case))}</strong>",
        f"Priority: {esc(_priority_label(case))}",
    ]
    confidence = _confidence_label(case)
    if confidence:
        meta.append(f"Confidence: {esc(confidence)}")
    meta.append(f"Status: {esc(case.status.value.replace('_', ' '))}")
    parts.append(f'<p class="meta">{" &middot; ".join(meta)}</p>')

    if report and report.executive_summary:
        parts.append(f"<h2>What happened</h2><p>{esc(report.executive_summary)}</p>")
    if staff and report and report.technical_summary:
        parts.append(f"<h2>Technical summary</h2><p>{esc(report.technical_summary)}</p>")
    if report and report.blast_radius:
        parts.append(f"<p><strong>Blast radius:</strong> {esc(report.blast_radius)}</p>")

    if staff and report and report.timeline:
        parts.append("<h2>Key timeline</h2><ul>")
        for event in report.timeline[:_MAX_TIMELINE]:
            ts = event.timestamp.isoformat() if event.timestamp else "(no time)"
            entity = f" [{esc(event.entity)}]" if event.entity else ""
            src = f" (source: {esc(event.source_id)})" if event.source_id else ""
            parts.append(f"<li>{esc(ts)}{entity} — {esc(event.what)}{src}</li>")
        parts.append("</ul>")

    if staff and report and report.evidence:
        parts.append("<h2>Evidence</h2><ul>")
        for item in report.evidence[:_MAX_EVIDENCE]:
            src = f" — <code>{esc(item.source_ref)}</code>" if item.source_ref else ""
            parts.append(
                f"<li><strong>{esc(item.ref)}</strong> ({esc(item.tool)}) "
                f"{esc(item.summary)}{src}</li>"
            )
        parts.append("</ul>")

    if report and report.attack_techniques:
        parts.append("<h2>MITRE ATT&amp;CK</h2><ul>")
        for tech in report.attack_techniques:
            name = f" — {esc(tech.technique_name)}" if tech.technique_name else ""
            parts.append(f"<li><code>{esc(tech.technique_id)}</code>{name}</li>")
        parts.append("</ul>")

    if report and report.recommended_actions:
        parts.append("<h2>Recommended actions</h2><ul>")
        for action in report.recommended_actions:
            rationale = f" — {esc(action.rationale)}" if action.rationale else ""
            gate = " <em>(requires human approval)</em>" if action.requires_approval else ""
            parts.append(f"<li>{esc(action.action)}{rationale}{gate}</li>")
        parts.append("</ul>")

    if report and report.affected_entities:
        parts.append("<h2>Affected entities</h2><ul>")
        parts += [f"<li>{esc(e)}</li>" for e in report.affected_entities]
        parts.append("</ul>")

    source_refs = _source_refs(case)
    if source_refs:
        parts.append("<h2>Source findings</h2><ul>")
        parts += [f"<li><code>{esc(r)}</code></li>" for r in source_refs]
        parts.append("</ul>")

    if portal_url:
        parts.append(
            f'<p style="margin-top:1.2rem"><a class="btn" href="{esc(portal_url)}">'
            "View the full investigation</a></p>"
        )
    parts.append("</div>")
    parts.append(f'<div class="foot">{esc(_FOOTER)}</div>')
    parts.append("</div></body></html>")
    return "".join(parts)


# --------------------------------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------------------------------


def compose_case_email(
    case: Case, *, channel: str, recipient: str, portal_base_url: str | None = None
) -> EmailMessage:
    """Compose the per-case email for a channel. Service-desk = concise; staff = richer."""
    staff = channel != CHANNEL_SERVICE_DESK
    portal_url = _portal_link(case, portal_base_url)
    severity = _severity_label(case)
    if channel == CHANNEL_SERVICE_DESK:
        # Ticket-friendly: severity up front for ITSM routing; the case ref keeps a thread stable.
        subject = f"[{PRODUCT_NAME}][{severity}] {case.title} — case {case.id}"
    else:
        subject = f"[{PRODUCT_NAME}] {severity}/{_priority_label(case)} — {case.title}"
    return EmailMessage(
        to=recipient,
        subject=_header_safe(subject),
        text_body=_text_body(case, staff=staff, portal_url=portal_url),
        html_body=_html_body(case, staff=staff, portal_url=portal_url),
        headers={"X-OwlSOC-Case": str(case.id), "X-OwlSOC-Channel": channel},
    )


def compose_digest_email(
    cases: list[Case], *, channel: str, recipient: str, portal_base_url: str | None = None
) -> EmailMessage:
    """Compose ONE digest summarising several cases — storm protection, never a flood."""
    count = len(cases)
    subject = f"[{PRODUCT_NAME}] {count} new security findings need attention"
    esc = html.escape
    text_lines = [f"{PRODUCT_NAME} — {count} new security findings", ""]
    html_rows: list[str] = []
    for case in cases:
        tag = f"[{_severity_label(case)}/{_priority_label(case)}]"
        link = _portal_link(case, portal_base_url)
        text_lines.append(f"- {tag} {case.title}" + (f" — {link}" if link else ""))
        if link:
            html_rows.append(
                f"<li><strong>{esc(tag)}</strong> {esc(case.title)} — "
                f'<a href="{esc(link)}">view</a></li>'
            )
        else:
            html_rows.append(f"<li><strong>{esc(tag)}</strong> {esc(case.title)}</li>")
    cases_url = f"{portal_base_url.rstrip('/')}/cases" if portal_base_url else None
    if cases_url:
        text_lines += ["", f"View all cases: {cases_url}"]
    text_lines += ["", "—", _FOOTER]

    html_parts = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        f"<style>{_HTML_STYLE}</style></head><body><div class='wrap'>",
        _brand_header(),
        '<div class="body">',
        f"<h1>{count} new security findings need attention</h1>",
        "<ul>",
        *html_rows,
        "</ul>",
    ]
    if cases_url:
        html_parts.append(f'<p><a class="btn" href="{esc(cases_url)}">View all cases</a></p>')
    html_parts.append("</div>")
    html_parts.append(f'<div class="foot">{esc(_FOOTER)}</div>')
    html_parts.append("</div></body></html>")
    return EmailMessage(
        to=recipient,
        subject=subject,
        text_body="\n".join(text_lines),
        html_body="".join(html_parts),
        headers={"X-OwlSOC-Channel": channel, "X-OwlSOC-Digest": str(count)},
    )
