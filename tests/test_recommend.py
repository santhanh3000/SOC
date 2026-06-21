"""Tests for evidence-grounded posture recommendations (DASHBOARD-S3).

Pure tests cover the evidence-or-nothing invariant, the LLM phrase-not-invent rule, and ranking.
DB-marked tests cover derivation from real fixture patterns, the acknowledge/resolve lifecycle, RLS
isolation, and the read-only API — all in replay mode with no network.
"""

from __future__ import annotations

import json

import psycopg
import pytest

from connectors.microsoft_defender import MicrosoftDefenderConnector
from core.judgement.base import ProviderInvalidOutput
from core.judgement.claude import ClaudeProvider
from core.recommend.enrich import enrich_recommendations
from core.recommend.ranking import RiskTally
from core.schema import (
    Alert,
    AttackTechnique,
    Entity,
    EntityType,
    EvidenceRef,
    Priority,
    Recommendation,
    RecommendationKind,
    RecommendationSource,
    RecommendationStatus,
    Severity,
)

APP_ROLE = "aisoc_app"


def _rec(**over) -> Recommendation:
    base = {
        "tenant_id": "tenant-a",
        "kind": RecommendationKind.exposed_asset,
        "dedup_key": "k",
        "title": "t",
        "why_it_matters": "y",
        "recommended_action": "a",
        "priority": Priority.p2,
        "risk_score": 50.0,
        "ranking_rationale": "r",
        "evidence": [EvidenceRef(ref_type="asset", label="WEB", pivot="microsoft_defender:mde-1")],
    }
    base.update(over)
    return Recommendation(**base)


# --- Invariant: evidence-or-nothing ------------------------------------------------------------


def test_recommendation_without_evidence_is_rejected():
    with pytest.raises(ValueError):
        _rec(evidence=[])


def test_grounded_recommendation_carries_pivot_ids():
    rec = _rec()
    assert rec.evidence[0].pivot == "microsoft_defender:mde-1"


# --- Ranking -----------------------------------------------------------------------------------


def test_risk_tally_priority_and_rationale():
    t = RiskTally()
    t.add(50, "exposed")
    t.add(20, "linked case")
    t.add(20, "high-priority case")
    assert t.score == 90
    assert t.priority() is Priority.p1
    assert "exposed (+50)" in t.rationale()


# --- LLM phrasing: phrase, never invent --------------------------------------------------------


def test_llm_phrasing_rewords_but_never_invents():
    rec = _rec(
        title="Reduce exposure of WEB",
        why_it_matters="it is exposed",
        recommended_action="restrict it",
        priority=Priority.p2,
    )

    def fake_complete(system: str, user: str) -> str:
        return json.dumps(
            {
                "recommendations": [
                    {
                        "id": str(rec.id),
                        "title": "Lock down internet-facing WEB",
                        "why_it_matters": "Exposed servers are prime targets.",
                        "recommended_action": "Place WEB behind the VPN.",
                        "priority": "P1",  # the model must NOT be able to change this
                        "evidence": ["FAKE-INVENTED"],  # nor this
                    },
                    {"id": "invented", "title": "Generic: enable MFA everywhere"},  # ignored
                ]
            }
        )

    out = enrich_recommendations([rec], provider=ClaudeProvider(complete=fake_complete))
    assert len(out) == 1  # the invented recommendation was not added
    assert out[0].title == "Lock down internet-facing WEB"  # prose refined
    assert out[0].priority is Priority.p2  # fact preserved (model tried P1)
    assert [e.label for e in out[0].evidence] == ["WEB"]  # evidence preserved
    assert out[0].source == RecommendationSource.llm_enriched


def test_claude_rejects_malformed_phrasing_output():
    rec = _rec()
    with pytest.raises(ProviderInvalidOutput):
        ClaudeProvider(complete=lambda s, u: "not json").refine_recommendations([rec])


def test_standalone_no_provider_returns_deterministic():
    rec = _rec()
    out = enrich_recommendations([rec], provider=None)
    assert out == [rec]
    assert out[0].source == RecommendationSource.deterministic


# --- Derivation from real data (DB) ------------------------------------------------------------


def _save_case(tenant_id: str, *, source_alert_id: str, **alert_over) -> object:
    """Build one alert through the real triage engine into a saved Case (gives a real dedup_key)."""
    from core.triage.engine import build_cases
    from db.repository import save_case

    alert = Alert(
        tenant_id=tenant_id,
        source=alert_over.pop("source", "azure_sentinel"),
        source_alert_id=source_alert_id,
        title=alert_over.pop("title", "Suspicious activity"),
        severity=alert_over.pop("severity", Severity.medium),
        entities=alert_over.pop("entities", []),
        attack_techniques=alert_over.pop("attack_techniques", []),
    )
    cases = build_cases([alert])
    for case in cases:
        save_case(case)
    return cases[0]


@pytest.mark.db
def test_exposed_asset_recommendation_is_evidence_grounded(seed_tenants):
    from core.assets.service import refresh_assets
    from core.recommend.engine import generate_recommendations

    refresh_assets("tenant-a", connector=MicrosoftDefenderConnector(replay=True))
    _save_case(
        "tenant-a",
        source_alert_id="ALERT-WS",
        title="Encoded PowerShell on ws-finance-12",
        severity=Severity.high,
        entities=[Entity(type=EntityType.host, value="ws-finance-12")],
    )
    recs = generate_recommendations("tenant-a")
    exposed = [r for r in recs if r.kind == RecommendationKind.exposed_asset]
    assert (
        exposed
    ), "an internet-facing asset with a case must yield an exposed-asset recommendation"
    rec = exposed[0]
    # Cites the asset (with its Defender pivot) AND the case (with its source alert id).
    pivots = {e.pivot for e in rec.evidence}
    assert "microsoft_defender:mde-0001" in pivots  # ws-finance-12 pivot
    assert "ALERT-WS" in pivots  # the case's source finding id
    assert rec.ranking_rationale  # transparent ranking


@pytest.mark.db
def test_no_recommendations_without_evidence(seed_tenants):
    from core.recommend.engine import generate_recommendations

    # A tenant with nothing observed must yield NOTHING — never padded generic advice.
    assert generate_recommendations("tenant-a") == []


@pytest.mark.db
def test_recurring_entity_recommendation(seed_tenants):
    from core.recommend.engine import generate_recommendations

    for i in range(3):
        _save_case(
            "tenant-a",
            source_alert_id=f"R-{i}",
            title=f"Distinct incident {i} on svc-backup",  # distinct titles -> distinct cases
            entities=[Entity(type=EntityType.account, value="svc-backup@acme")],
        )
    recs = generate_recommendations("tenant-a")
    recurring = [r for r in recs if r.kind == RecommendationKind.recurring_entity]
    assert recurring
    assert any("svc-backup@acme" in (e.label or "") for e in recurring[0].evidence)


@pytest.mark.db
def test_noisy_source_requires_confirmed_feedback(seed_tenants):
    from core.recommend.engine import generate_recommendations
    from db.repository import save_feedback_signal

    cases = [
        _save_case(
            "tenant-a",
            source_alert_id=f"N-{i}",
            entities=[Entity(type=EntityType.host, value=f"h{i}")],
        )
        for i in range(3)
    ]
    # No feedback yet → no noisy-source recommendation (no evidence of noise).
    assert not [
        r for r in generate_recommendations("tenant-a") if r.kind == RecommendationKind.noisy_source
    ]
    # Confirm all three as false positives → now there is evidence.
    for case in cases:
        save_feedback_signal("tenant-a", dedup_key=case.triage.dedup_key, is_true_positive=False)
    noisy = [
        r for r in generate_recommendations("tenant-a") if r.kind == RecommendationKind.noisy_source
    ]
    assert noisy and noisy[0].evidence


@pytest.mark.db
def test_unprotected_identity_recommendation(seed_tenants):
    from core.recommend.engine import generate_recommendations

    for i in range(2):
        _save_case(
            "tenant-a",
            source_alert_id=f"AUTH-{i}",
            title=f"Repeated failed sign-in attempt {i}",  # distinct titles -> distinct cases
            entities=[Entity(type=EntityType.account, value="jdoe@acme")],
            attack_techniques=[AttackTechnique(technique_id="T1110.001")],
        )
    recs = generate_recommendations("tenant-a")
    auth = [r for r in recs if r.kind == RecommendationKind.unprotected_identity]
    assert auth
    assert "jdoe@acme" in auth[0].dedup_key


# --- Lifecycle + persistence (DB) --------------------------------------------------------------


@pytest.mark.db
def test_lifecycle_acknowledge_resolve_persists(seed_tenants):
    from db.repository import (
        get_recommendation,
        save_recommendation,
        set_recommendation_status,
    )

    rec = save_recommendation(_rec(dedup_key="lifecycle-1"))
    assert rec.status == RecommendationStatus.open
    set_recommendation_status("tenant-a", rec.id, RecommendationStatus.acknowledged)
    assert get_recommendation("tenant-a", rec.id).status == RecommendationStatus.acknowledged
    set_recommendation_status("tenant-a", rec.id, RecommendationStatus.resolved)
    assert get_recommendation("tenant-a", rec.id).status == RecommendationStatus.resolved


@pytest.mark.db
def test_regeneration_preserves_status_and_prunes_stale(seed_tenants):
    from db.repository import get_recommendations, save_recommendations, set_recommendation_status

    a = save_recommendations("tenant-a", [_rec(dedup_key="keep"), _rec(dedup_key="stale")])
    keep_id = next(r.id for r in a if r.dedup_key == "keep")
    set_recommendation_status("tenant-a", keep_id, RecommendationStatus.acknowledged)
    # Regenerate with only "keep" still evidenced → "stale" (open) is pruned, "keep" status kept.
    save_recommendations("tenant-a", [_rec(dedup_key="keep", title="reworded")])
    remaining = {r.dedup_key: r for r in get_recommendations("tenant-a")}
    assert set(remaining) == {"keep"}
    assert remaining["keep"].status == RecommendationStatus.acknowledged  # preserved
    assert remaining["keep"].title == "reworded"  # content refreshed


# --- RLS isolation + no cross-tenant derivation (DB) -------------------------------------------


@pytest.mark.db
def test_recommendations_are_tenant_isolated(seed_tenants):
    from db.repository import get_recommendations, save_recommendation

    save_recommendation(_rec(tenant_id="tenant-a", dedup_key="a"))
    save_recommendation(_rec(tenant_id="tenant-b", dedup_key="b"))
    assert {r.dedup_key for r in get_recommendations("tenant-a")} == {"a"}
    assert {r.dedup_key for r in get_recommendations("tenant-b")} == {"b"}


@pytest.mark.db
def test_recommendations_denied_without_tenant_scope(db, seed_tenants):
    from db.repository import save_recommendation

    save_recommendation(_rec(tenant_id="tenant-a", dedup_key="a"))
    with psycopg.connect(db) as conn, conn.cursor() as cur:
        cur.execute(f"set local role {APP_ROLE}")
        cur.execute("select count(*) from recommendations")
        (count,) = cur.fetchone()
    assert count == 0


@pytest.mark.db
def test_no_cross_tenant_derivation(seed_tenants):
    from core.assets.service import refresh_assets
    from core.recommend.engine import generate_recommendations

    # tenant-a has assets + a case; tenant-b has nothing.
    refresh_assets("tenant-a", connector=MicrosoftDefenderConnector(replay=True))
    _save_case(
        "tenant-a",
        source_alert_id="X",
        entities=[Entity(type=EntityType.host, value="ws-finance-12")],
    )
    # tenant-b must derive NOTHING from tenant-a's data.
    assert generate_recommendations("tenant-b") == []


# --- API (DB) ----------------------------------------------------------------------------------


@pytest.mark.db
def test_api_list_and_lifecycle(seed_tenants, api_client, auth_headers):
    from db.repository import save_recommendations

    save_recommendations(
        "tenant-a",
        [_rec(dedup_key="api-1", priority=Priority.p1, risk_score=90), _rec(dedup_key="api-2")],
    )
    headers = auth_headers(role="client", tenant_id="tenant-a")

    listing = api_client.get("/v1/recommendations", headers=headers)
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] == 2
    assert body["items"][0]["risk_score"] == 90  # highest risk first
    assert body["items"][0]["evidence"]  # every item carries evidence

    rec_id = body["items"][0]["id"]
    ack = api_client.post(f"/v1/recommendations/{rec_id}/acknowledge", headers=headers)
    assert ack.status_code == 200 and ack.json()["status"] == "acknowledged"
    resolved = api_client.post(f"/v1/recommendations/{rec_id}/resolve", headers=headers)
    assert resolved.json()["status"] == "resolved"


@pytest.mark.db
def test_api_generate_is_operator_only(seed_tenants, api_client, auth_headers):
    client_headers = auth_headers(role="client", tenant_id="tenant-a")
    denied = api_client.post(
        "/v1/recommendations/generate", headers=client_headers, json={"tenant_id": "tenant-a"}
    )
    assert denied.status_code == 403

    op_headers = auth_headers(role="operator")
    ok = api_client.post(
        "/v1/recommendations/generate", headers=op_headers, json={"tenant_id": "tenant-a"}
    )
    assert ok.status_code == 200  # empty tenant → 0 recs, but the call succeeds (no padding)


@pytest.mark.db
def test_api_recommendations_cross_tenant_isolation(seed_tenants, api_client, auth_headers):
    from db.repository import save_recommendation

    save_recommendation(_rec(tenant_id="tenant-b", dedup_key="b"))
    headers = auth_headers(role="client", tenant_id="tenant-a")
    denied = api_client.get(
        "/v1/recommendations", headers=headers, params={"tenant_id": "tenant-b"}
    )
    assert denied.status_code == 403
    own = api_client.get("/v1/recommendations", headers=headers).json()
    assert own["total"] == 0
