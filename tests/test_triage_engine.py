from __future__ import annotations

from datetime import UTC, datetime

from core.judgement import NullProvider
from core.schema import Alert, CaseStatus, Entity, EntityType, Severity, VerdictSource
from core.triage.engine import build_cases, triage_deterministic

_T = datetime(2026, 5, 22, 12, 0, tzinfo=UTC)


def _alert(sid, *, sev=Severity.high, entities=(), source="azure_sentinel"):
    return Alert(
        tenant_id="tenant-a",
        source=source,
        source_alert_id=sid,
        title="Test alert",
        severity=sev,
        created_at=_T,
        entities=list(entities),
    )


def test_triage_deterministic_verdict_shape():
    verdict = triage_deterministic([_alert("A", sev=Severity.high)])
    assert verdict.verdict_source is VerdictSource.deterministic
    assert verdict.severity is Severity.high
    assert verdict.score == 50.0
    assert verdict.is_true_positive is None  # never guessed by rules
    assert verdict.dedup_key
    assert verdict.summary
    assert verdict.score_breakdown


def test_build_cases_groups_related_and_sets_needs_confirmation():
    host = [Entity(type=EntityType.host, value="h1")]
    cases = build_cases([_alert("A", entities=host), _alert("B", entities=host)])
    assert len(cases) == 1
    case = cases[0]
    assert case.status is CaseStatus.needs_confirmation
    assert len(case.alert_ids) == 2
    assert len(case.source_refs) == 2  # pivot data carried through
    assert case.triage is not None


def test_nullprovider_returns_deterministic_verdict_unchanged():
    from core.judgement import DataDestination

    case = build_cases([_alert("A")])[0]
    provider = NullProvider()
    assert provider.data_destination is DataDestination.none
    # the standalone tier returns the deterministic verdict unchanged (same object)
    assert provider.triage_enrich(case) is case.triage
    assert provider.investigate(case) is None  # Axis 2 (AI) only — no-LLM tier doesn't investigate
    # write_report is narrative enrichment only: the no-LLM tier doesn't enrich, so it returns None
    # (the deterministic Report is produced by core.report.build, not the provider).
    assert provider.write_report(case) is None


def test_default_provider_matches_pure_deterministic():
    alerts = [_alert("A", sev=Severity.high)]
    case = build_cases(alerts)[0]
    assert case.triage.model_dump() == triage_deterministic(alerts).model_dump()
