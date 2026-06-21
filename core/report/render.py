"""Render a structured Report into Markdown, HTML, or PDF — all derived from the same facts.

Structured-first (CLAUDE.md §10): these renderers are pure presentation over the Report model and
invent nothing. Degraded / no-enrichment status is shown explicitly so a reader always knows
whether the narrative was AI-refined or purely deterministic (PHASE-05). Technical detail — source
finding IDs, raw indicators, evidence refs — is preserved so a client analyst can pivot back to
their own tool.
"""

from __future__ import annotations

import base64
import html
import logging

from core.brand import PRODUCT_NAME, REPORT_HEADING, REPORT_LOGO_PNG, REPORT_LOGO_SVG
from core.schema import InvestigationTimelineEvent, Report, ReportSource

logger = logging.getLogger(__name__)


def _html_brand_masthead() -> str:
    """The brand lockup as a self-contained data-URI <img> for the report masthead.

    Reports render on a light background, so this uses the dark-text on-light lockup. Returns "" if
    the asset is unavailable so the report still renders (degrades to the typographic heading)."""
    try:
        svg = REPORT_LOGO_SVG.read_bytes()
    except OSError:
        logger.warning(
            "report brand logo unavailable (%s); rendering heading only", REPORT_LOGO_SVG
        )
        return ""
    data = base64.b64encode(svg).decode("ascii")
    # Fixed height + width:auto preserves the lockup aspect ratio (no stretch / no layout shift).
    return (
        f'<img class="brand" src="data:image/svg+xml;base64,{data}" '
        f'alt="{html.escape(PRODUCT_NAME)}" height="46">'
    )


def _source_note(report: Report) -> str:
    if report.degraded:
        return "AI narrative enrichment was unavailable — this is the deterministic report."
    if report.report_source == ReportSource.llm_enriched:
        return "Narrative AI-enriched; every fact remains deterministic."
    return "Deterministic report (no AI enrichment)."


def _confidence_str(report: Report) -> str:
    if report.confidence is None:
        return "Confidence not assessed"
    return f"Confidence {round(report.confidence * 100)}%"


def _metadata_pairs(report: Report) -> list[tuple[str, str]]:
    return [
        ("Severity", report.severity.value if report.severity else "unknown"),
        ("Priority", report.priority.value if report.priority else "unprioritised"),
        (
            "Confidence",
            f"{round(report.confidence * 100)}%" if report.confidence is not None else "n/a",
        ),
        ("Generated", report.generated_at.isoformat()),
        ("Source", report.report_source.value),
        ("Version", str(report.version)),
        ("Case", str(report.case_id)),
    ]


def _timeline_line(event: InvestigationTimelineEvent) -> str:
    timestamp = event.timestamp.isoformat() if event.timestamp else "(no time)"
    entity = f" [{event.entity}]" if event.entity else ""
    source = f" (source: {event.source_id})" if event.source_id else ""
    ref = f" ({event.evidence_ref})" if event.evidence_ref else ""
    return f"{timestamp}{entity} — {event.what}{source}{ref}"


def render_markdown(report: Report) -> str:
    """Render the canonical Markdown view of a report."""
    lines: list[str] = [f"# {REPORT_HEADING}", ""]
    if report.degraded:
        lines += [
            "> **Degraded:** AI narrative enrichment was unavailable — deterministic report shown.",
            "",
        ]
    lines += [" · ".join(f"**{key}:** {value}" for key, value in _metadata_pairs(report)), ""]
    lines += [f"_{_source_note(report)}_", ""]

    lines += ["## Executive summary", "", report.executive_summary or "_None._", ""]
    lines += ["## Technical summary", "", report.technical_summary or "_None._", ""]
    if report.confidence_rationale:
        lines += [
            "## Confidence",
            "",
            f"{_confidence_str(report)} — {report.confidence_rationale}",
            "",
        ]

    if report.affected_entities or report.blast_radius:
        lines += ["## Affected entities & blast radius", ""]
        lines += [f"- {entity}" for entity in report.affected_entities]
        if report.blast_radius:
            lines += ["", f"**Blast radius:** {report.blast_radius}"]
        lines.append("")

    if report.attack_techniques:
        lines += ["## MITRE ATT&CK", ""]
        for technique in report.attack_techniques:
            name = f" — {technique.technique_name}" if technique.technique_name else ""
            lines.append(f"- `{technique.technique_id}`{name}")
        lines.append("")

    if report.timeline:
        lines += ["## Timeline", ""]
        lines += [f"- {_timeline_line(event)}" for event in report.timeline]
        lines.append("")

    if report.evidence:
        lines += ["## Evidence", ""]
        for item in report.evidence:
            source = f" — `{item.source_ref}`" if item.source_ref else ""
            lines.append(f"- **{item.ref}** ({item.tool}) {item.summary}{source}")
        lines.append("")

    if report.recommended_actions:
        lines += ["## Recommended actions", ""]
        for action in report.recommended_actions:
            rationale = f" — {action.rationale}" if action.rationale else ""
            gate = " _(requires human approval)_" if action.requires_approval else ""
            lines.append(f"- {action.action}{rationale}{gate}")
        lines.append("")

    if report.unresolved_questions:
        lines += ["## Unresolved questions", ""]
        lines += [f"- {question}" for question in report.unresolved_questions]
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


_HTML_STYLE = (
    "body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:48rem;margin:2rem auto;"
    "line-height:1.5;color:#1a1a1a;padding:0 1rem}h1,h2{line-height:1.2}"
    ".meta{color:#555;font-size:.9rem}.note{color:#555;font-style:italic}"
    ".degraded{background:#fff3cd;border:1px solid #ffe69c;padding:.6rem .8rem;border-radius:.4rem}"
    "code{background:#f2f2f2;padding:.1rem .3rem;border-radius:.2rem}"
    ".brand{display:block;height:46px;width:auto;margin-bottom:.5rem}"
)


def render_html(report: Report) -> str:
    """Render a standalone, self-contained HTML document (all content escaped)."""
    esc = html.escape
    parts: list[str] = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{esc(REPORT_HEADING)} — {esc(str(report.case_id))}</title>",
        f"<style>{_HTML_STYLE}</style></head><body>",
        _html_brand_masthead(),  # brand lockup (self-contained); "" if the asset is unavailable
        f"<h1>{esc(REPORT_HEADING)}</h1>",
    ]
    if report.degraded:
        parts.append(
            '<p class="degraded"><strong>Degraded:</strong> AI narrative enrichment was '
            "unavailable — deterministic report shown.</p>"
        )
    meta = " &middot; ".join(
        f"<strong>{esc(key)}:</strong> {esc(value)}" for key, value in _metadata_pairs(report)
    )
    parts.append(f'<p class="meta">{meta}</p>')
    parts.append(f'<p class="note">{esc(_source_note(report))}</p>')
    parts.append(f"<h2>Executive summary</h2><p>{esc(report.executive_summary)}</p>")
    parts.append(f"<h2>Technical summary</h2><p>{esc(report.technical_summary)}</p>")
    if report.confidence_rationale:
        parts.append(
            f"<h2>Confidence</h2><p>{esc(_confidence_str(report))} — "
            f"{esc(report.confidence_rationale)}</p>"
        )
    if report.affected_entities or report.blast_radius:
        parts.append("<h2>Affected entities &amp; blast radius</h2>")
        if report.affected_entities:
            parts.append(
                "<ul>"
                + "".join(f"<li>{esc(entity)}</li>" for entity in report.affected_entities)
                + "</ul>"
            )
        if report.blast_radius:
            parts.append(f"<p><strong>Blast radius:</strong> {esc(report.blast_radius)}</p>")
    if report.attack_techniques:
        parts.append("<h2>MITRE ATT&amp;CK</h2><ul>")
        for technique in report.attack_techniques:
            name = f" — {esc(technique.technique_name)}" if technique.technique_name else ""
            parts.append(f"<li><code>{esc(technique.technique_id)}</code>{name}</li>")
        parts.append("</ul>")
    if report.timeline:
        parts.append("<h2>Timeline</h2><ul>")
        parts += [f"<li>{esc(_timeline_line(event))}</li>" for event in report.timeline]
        parts.append("</ul>")
    if report.evidence:
        parts.append("<h2>Evidence</h2><ul>")
        for item in report.evidence:
            source = f" — <code>{esc(item.source_ref)}</code>" if item.source_ref else ""
            parts.append(
                f"<li><strong>{esc(item.ref)}</strong> ({esc(item.tool)}) "
                f"{esc(item.summary)}{source}</li>"
            )
        parts.append("</ul>")
    if report.recommended_actions:
        parts.append("<h2>Recommended actions</h2><ul>")
        for action in report.recommended_actions:
            rationale = f" — {esc(action.rationale)}" if action.rationale else ""
            gate = " <em>(requires human approval)</em>" if action.requires_approval else ""
            parts.append(f"<li>{esc(action.action)}{rationale}{gate}</li>")
        parts.append("</ul>")
    if report.unresolved_questions:
        parts.append("<h2>Unresolved questions</h2><ul>")
        parts += [f"<li>{esc(question)}</li>" for question in report.unresolved_questions]
        parts.append("</ul>")
    parts.append("</body></html>")
    return "".join(parts)


# fpdf2's core fonts are latin-1 only; map the punctuation our templates use, then replace the
# rest so a stray glyph degrades to '?' rather than raising at render time.
_PDF_REPLACEMENTS = {
    "—": "-",  # em dash
    "–": "-",  # en dash
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "·": "-",  # middle dot
    "…": "...",
}


def _pdf_text(text: str) -> str:
    for bad, good in _PDF_REPLACEMENTS.items():
        text = text.replace(bad, good)
    return text.encode("latin-1", "replace").decode("latin-1")


def render_pdf(report: Report) -> bytes:
    """Render the report to PDF bytes via fpdf2 (text sanitised to the core-font charset)."""
    try:
        from fpdf import FPDF
    except ModuleNotFoundError as exc:  # pragma: no cover - dependency guard
        raise RuntimeError("fpdf2 is required for PDF rendering") from exc

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def line(text: str, height: float = 5) -> None:
        # new_x=LMARGIN/new_y=NEXT returns the cursor to the left margin on a fresh line, so each
        # multi_cell gets the full page width (without it, width-0 cells collapse to zero width).
        pdf.multi_cell(0, height, _pdf_text(text), new_x="LMARGIN", new_y="NEXT")

    def heading(text: str) -> None:
        pdf.set_font("Helvetica", "B", 12)
        line(text, 6)
        pdf.set_font("Helvetica", "", 10)

    def paragraph(text: str) -> None:
        pdf.set_font("Helvetica", "", 10)
        line(text)
        pdf.ln(1)

    def bullet(text: str) -> None:
        pdf.set_font("Helvetica", "", 10)
        line(f"- {text}")

    # Brand lockup masthead (on-light PNG — mail/PDF can't render SVG). Best-effort: a missing or
    # unreadable asset degrades to the typographic heading rather than failing the render.
    if REPORT_LOGO_PNG.exists():
        try:
            pdf.image(str(REPORT_LOGO_PNG), w=58)  # height auto from aspect; no stretching
            pdf.ln(2)
        except Exception:  # pragma: no cover - never let branding break a report
            logger.warning("report PDF logo could not be embedded; rendering heading only")

    pdf.set_font("Helvetica", "B", 16)
    line(REPORT_HEADING, 8)
    pdf.ln(1)
    if report.degraded:
        pdf.set_font("Helvetica", "B", 10)
        line("Degraded: AI narrative enrichment was unavailable — deterministic report shown.")
        pdf.ln(1)
    pdf.set_font("Helvetica", "", 9)
    for key, value in _metadata_pairs(report):
        line(f"{key}: {value}")
    line(_source_note(report))
    pdf.ln(2)

    heading("Executive summary")
    paragraph(report.executive_summary)
    heading("Technical summary")
    paragraph(report.technical_summary)
    if report.confidence_rationale:
        heading("Confidence")
        paragraph(f"{_confidence_str(report)} — {report.confidence_rationale}")
    if report.affected_entities or report.blast_radius:
        heading("Affected entities & blast radius")
        for entity in report.affected_entities:
            bullet(entity)
        if report.blast_radius:
            paragraph(f"Blast radius: {report.blast_radius}")
    if report.attack_techniques:
        heading("MITRE ATT&CK")
        for technique in report.attack_techniques:
            name = f" — {technique.technique_name}" if technique.technique_name else ""
            bullet(f"{technique.technique_id}{name}")
    if report.timeline:
        heading("Timeline")
        for event in report.timeline:
            bullet(_timeline_line(event))
    if report.evidence:
        heading("Evidence")
        for item in report.evidence:
            source = f" — {item.source_ref}" if item.source_ref else ""
            bullet(f"{item.ref} ({item.tool}) {item.summary}{source}")
    if report.recommended_actions:
        heading("Recommended actions")
        for action in report.recommended_actions:
            rationale = f" — {action.rationale}" if action.rationale else ""
            gate = " (requires human approval)" if action.requires_approval else ""
            bullet(f"{action.action}{rationale}{gate}")
    if report.unresolved_questions:
        heading("Unresolved questions")
        for question in report.unresolved_questions:
            bullet(question)

    return bytes(pdf.output())
