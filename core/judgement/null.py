"""The NullProvider: the standalone deterministic tier and the universal fallback.

Returns the deterministic Phase 2a verdict unchanged, sends data nowhere, and never fails. Every
tenant defaults to this, and the resilience layer degrades to it on any provider problem.
"""

from __future__ import annotations

from core.judgement.base import DataDestination
from core.schema import Case, Recommendation, Report, TriageVerdict


class NullProvider:
    name = "none"
    data_destination = DataDestination.none

    def triage_enrich(self, case: Case) -> TriageVerdict:
        if case.triage is None:
            raise ValueError("NullProvider needs a deterministic verdict on the case")
        return case.triage  # unchanged — verdict_source stays "deterministic"

    def investigate(self, case: Case, *, toolbox=None, bounds=None) -> None:
        return None  # Axis 2 (AI) only — the no-LLM tier does not investigate

    def write_report(self, case: Case, *, report: Report | None = None) -> None:
        return None  # no-LLM tier: the deterministic report (built upstream) is the product

    def refine_recommendations(self, recommendations: list[Recommendation]) -> None:
        return None  # no-LLM tier: the deterministic wording is the product
