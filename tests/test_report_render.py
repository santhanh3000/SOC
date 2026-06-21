"""Rendering (Phase 5): Markdown / HTML / PDF are pure views over the structured Report."""

from __future__ import annotations

from uuid import uuid4

from core.report.render import render_html, render_markdown, render_pdf
from core.schema import (
    AttackTechnique,
    EvidenceItem,
    InvestigationTimelineEvent,
    Priority,
    RecommendedAction,
    Report,
    ReportSource,
    Severity,
)


def _report(**overrides) -> Report:
    base = Report(
        case_id=uuid4(),
        tenant_id="tenant-a",
        report_source=ReportSource.deterministic,
        severity=Severity.high,
        priority=Priority.p2,
        confidence=0.4,
        confidence_rationale="Single inconclusive signal.",
        blast_radius="Account jdoe@contoso.com only.",
        affected_entities=["jdoe@contoso.com"],
        attack_techniques=[AttackTechnique(technique_id="T1078", technique_name="Valid Accounts")],
        evidence=[
            EvidenceItem(
                ref="S1",
                tool="source_alert",
                source_ref="azure_sentinel:alert-1",
                summary="Source finding alert-1 from azure_sentinel",
            )
        ],
        timeline=[InvestigationTimelineEvent(what="Alert alert-1 ingested.", source_id="alert-1")],
        recommended_actions=[
            RecommendedAction(action="Review sign-in history.", requires_approval=True)
        ],
        unresolved_questions=["Was MFA satisfied?"],
        executive_summary="An em-dash — and unicode café/☠ in the prose.",
        technical_summary="Correlates 1 alert from azure_sentinel. Finding IDs: alert-1.",
    )
    return base.model_copy(update=overrides)


def test_render_markdown_includes_facts_and_pivot_data():
    from core.brand import REPORT_HEADING

    md = render_markdown(_report())
    assert md.startswith(f"# {REPORT_HEADING}")
    assert "## Executive summary" in md
    assert "T1078" in md
    assert "azure_sentinel:alert-1" in md  # pivot data preserved
    assert "alert-1" in md
    assert "_(requires human approval)_" in md
    assert "Was MFA satisfied?" in md
    assert "Deterministic report (no AI enrichment)." in md


def test_render_markdown_shows_degraded_banner():
    md = render_markdown(_report(degraded=True))
    assert "**Degraded:**" in md
    assert "deterministic report shown" in md


def test_render_markdown_marks_ai_enriched():
    md = render_markdown(_report(report_source=ReportSource.llm_enriched))
    assert "Narrative AI-enriched" in md


def test_render_html_is_escaped_standalone_document():
    html_out = render_html(_report(executive_summary="<script>alert(1)</script>"))
    assert html_out.startswith("<!doctype html>")
    from core.brand import REPORT_HEADING

    assert f"<h1>{REPORT_HEADING}</h1>" in html_out
    # Untrusted-looking content is escaped, never emitted as live markup.
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;" in html_out


def test_render_html_degraded_banner():
    html_out = render_html(_report(degraded=True))
    assert 'class="degraded"' in html_out


def test_render_pdf_returns_pdf_bytes_and_survives_unicode():
    # The summary deliberately contains an em-dash and non-latin-1 glyphs; rendering must not raise.
    pdf = render_pdf(_report())
    assert isinstance(pdf, bytes)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 500
