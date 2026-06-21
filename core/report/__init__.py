"""Reporting (Phase 5): a structured analyst-grade Report, built from a Case and rendered to text.

``build_report`` produces the deterministic report (no LLM); ``report_for_case`` optionally refines
its narrative through the resilient provider seam; ``render_*`` turn the structured report into
Markdown, HTML, or PDF (CLAUDE.md §10).
"""

from __future__ import annotations

from core.report.build import build_report, report_for_case
from core.report.render import render_html, render_markdown, render_pdf

__all__ = [
    "build_report",
    "report_for_case",
    "render_html",
    "render_markdown",
    "render_pdf",
]
