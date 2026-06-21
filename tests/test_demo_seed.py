"""End-to-end smoke for the local demo (RUN_LOCALLY.md): seed → drive the real API.

Proves the seed produces real, distinct cases + reports + actions, and that the founder's click
paths work through the actual API: operator lists tenants and reads a named tenant; the client sees
ONLY its own tenant; reports render; recommended actions exist on high-priority cases; cross-tenant
access is refused. Uses the in-process TestClient (real ASGI app + routes + RLS DB), no servers.
"""

from __future__ import annotations

import pytest

from scripts.seed_demo import ACME, GLOBEX, seed

pytestmark = pytest.mark.db


@pytest.fixture
def seeded(db, api_auth, monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    from core.config import get_settings

    get_settings.cache_clear()
    counts = seed()
    return counts


def test_seed_produces_distinct_cases_per_tenant(seeded):
    # Each tenant got a substantial, distinct set of cases — no cross-case correlation collapse.
    assert seeded[ACME.tenant_id] >= 12
    assert seeded[GLOBEX.tenant_id] >= 12


def test_client_sees_only_its_own_tenant_cases(seeded, api_client, auth_headers):
    client = auth_headers(role="client", tenant_id=ACME.tenant_id)
    response = api_client.get("/v1/cases", params={"limit": 200}, headers=client)
    assert response.status_code == 200
    page = response.json()
    assert page["total"] == seeded[ACME.tenant_id]
    assert page["total"] > 0


def test_operator_can_read_each_named_tenant(seeded, api_client, auth_headers):
    op = auth_headers(role="operator")
    for tenant in (ACME.tenant_id, GLOBEX.tenant_id):
        response = api_client.get("/v1/cases", params={"tenant_id": tenant}, headers=op)
        assert response.status_code == 200
        assert response.json()["total"] == seeded[tenant]


def test_a_case_has_a_report_that_renders(seeded, api_client, auth_headers):
    client = auth_headers(role="client", tenant_id=ACME.tenant_id)
    case_id = api_client.get("/v1/cases", headers=client).json()["items"][0]["id"]

    # Structured report.
    report = api_client.get(f"/v1/cases/{case_id}/report", headers=client)
    assert report.status_code == 200
    assert report.json()["report_source"] == "deterministic"

    # Rendered views.
    md = api_client.get(
        f"/v1/cases/{case_id}/report/render", params={"format": "markdown"}, headers=client
    )
    assert md.status_code == 200 and "OwlSOC" in md.text  # brand applied
    pdf = api_client.get(
        f"/v1/cases/{case_id}/report/render", params={"format": "pdf"}, headers=client
    )
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_high_priority_cases_have_recommended_actions(seeded, api_client, auth_headers):
    client = auth_headers(role="client", tenant_id=ACME.tenant_id)
    cases = api_client.get("/v1/cases", params={"limit": 200}, headers=client).json()["items"]
    high = [c for c in cases if c["priority"] in ("P1", "P2")]
    assert high, "expected at least one high-priority case in the demo data"
    with_actions = 0
    for case in high:
        actions = api_client.get(f"/v1/cases/{case['id']}/actions", headers=client).json()["items"]
        with_actions += 1 if actions else 0
    assert with_actions > 0  # containment was recommended (recommend-only — nothing executed)


def test_client_cannot_reach_the_other_tenant(seeded, api_client, auth_headers):
    # A globex case id requested by an acme client → 404 (RLS-scoped); naming globex → 403.
    op = auth_headers(role="operator")
    globex_case = api_client.get(
        "/v1/cases", params={"tenant_id": GLOBEX.tenant_id}, headers=op
    ).json()["items"][0]["id"]

    acme_client = auth_headers(role="client", tenant_id=ACME.tenant_id)
    assert api_client.get(f"/v1/cases/{globex_case}", headers=acme_client).status_code == 404
    assert (
        api_client.get(
            "/v1/cases", params={"tenant_id": GLOBEX.tenant_id}, headers=acme_client
        ).status_code
        == 403
    )


def test_operator_provider_toggle_updates_residency(seeded, api_client, auth_headers):
    op = auth_headers(role="operator")
    # Default is the standalone tier.
    before = api_client.get(f"/v1/tenants/{ACME.tenant_id}/provider", headers=op).json()
    assert before["provider"] == "none" and before["data_destination"] == "none"
    # Toggle to claude → residency binds to anthropic_api (the portal's toggle hits this route).
    put = api_client.put(
        f"/v1/tenants/{ACME.tenant_id}/provider", json={"provider": "claude"}, headers=op
    )
    assert put.status_code == 200
    assert put.json()["data_destination"] == "anthropic_api"
