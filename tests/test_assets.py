"""Tests for the asset inventory + exposure capability (DASHBOARD-S2).

Pure tests (connector replay, normalizer mapping, honest degradation) need no database. DB-marked
tests cover persistence, maintenance/transitions, RLS isolation, the triage/investigation
integration, and the read-only API — all in replay mode with no network.
"""

from __future__ import annotations

import json
from datetime import timedelta

import psycopg
import pytest

from connectors.microsoft_defender import MicrosoftDefenderConnector
from core.normalize.microsoft_assets import MicrosoftAssetNormalizer
from core.schema import (
    Alert,
    Asset,
    AssetExposure,
    Entity,
    EntityType,
    ExposureSource,
    InternetFacing,
    Severity,
    utcnow,
)

APP_ROLE = "aisoc_app"


def _replay_connector(*, exposure_enabled: bool = True) -> MicrosoftDefenderConnector:
    return MicrosoftDefenderConnector(replay=True, exposure_enabled=exposure_enabled)


# --- Connector (replay) ------------------------------------------------------------------------


def test_connector_replay_reads_devices_and_exposure():
    conn = _replay_connector()
    assert conn.capabilities() == {"assets": True, "exposure": True}
    assert len(list(conn.fetch_assets())) == 5
    assert len(list(conn.fetch_exposure())) == 5


def test_connector_missing_exposure_degrades_without_failing():
    # A tenant without the EASM/exposure licence: capability is False and the feed is simply empty.
    conn = _replay_connector(exposure_enabled=False)
    assert conn.capabilities()["exposure"] is False
    assert list(conn.fetch_exposure()) == []
    # Device inventory still works — degradation is partial and honest, never a crash.
    assert len(list(conn.fetch_assets())) == 5


# --- Normalizer (mapping + provenance + honesty) -----------------------------------------------


def _inventory(*, exposures: bool = True) -> dict[str, Asset]:
    conn = _replay_connector()
    devices = list(conn.fetch_assets())
    exp = list(conn.fetch_exposure()) if exposures else []
    assets = MicrosoftAssetNormalizer().build_inventory(devices, exp, tenant_id="t", now=utcnow())
    return {a.name: a for a in assets}


def test_exposure_is_provenanced_with_source_and_time():
    by_name = _inventory()
    web = by_name["fs-payroll-01"]
    assert web.is_internet_facing
    assert web.exposure.source is ExposureSource.defender_easm  # provenance
    assert web.exposure.observed_at is not None  # freshness/provenance
    assert web.source_asset_id == "mde-0002"  # pivot id preserved


def test_unknown_exposure_is_preserved_not_fabricated():
    by_name = _inventory()
    app = by_name["backup-orch-01"]  # no exposure record, no device-level flag
    assert app.exposure.internet_facing is InternetFacing.unknown
    assert app.exposure.source is ExposureSource.unavailable
    assert app.is_internet_facing is False


def test_easm_record_creates_new_externally_discovered_asset():
    by_name = _inventory()
    assert "vpn.acme.example" in by_name  # discovered only via EASM, no device record
    vpn = by_name["vpn.acme.example"]
    assert vpn.exposure.source is ExposureSource.defender_easm
    assert vpn.is_internet_facing
    assert vpn.attributes.get("externally_discovered") is True


def test_without_exposure_feed_internet_facing_is_unknown_not_no():
    # Honest degradation: with no exposure feed, we do not claim a confident "no".
    by_name = _inventory(exposures=False)
    web = by_name["fs-payroll-01"]
    assert web.exposure.internet_facing in (InternetFacing.unknown,)
    assert web.is_internet_facing is False


def test_bad_device_record_is_skipped_not_fatal():
    devices = [{"computerDnsName": "no-id-host"}, {"id": "ok-1", "computerDnsName": "OK-1"}]
    assets = MicrosoftAssetNormalizer().build_inventory(devices, [], tenant_id="t", now=utcnow())
    assert [a.name for a in assets] == ["OK-1"]


# --- Persistence + maintenance (DB) ------------------------------------------------------------

pytestmark_db = pytest.mark.db


@pytest.mark.db
def test_save_and_get_asset_roundtrip(seed_tenants):
    from db.repository import get_asset_by_name, save_asset

    asset = Asset(
        tenant_id="tenant-a",
        source="microsoft_defender",
        source_asset_id="m-1",
        name="HOST-1",
        exposure=AssetExposure(
            internet_facing=InternetFacing.yes, source=ExposureSource.defender_easm
        ),
    )
    save_asset(asset)
    fetched = get_asset_by_name("tenant-a", "host-1")  # case-insensitive
    assert fetched is not None
    assert fetched.is_internet_facing
    assert fetched.exposure.source is ExposureSource.defender_easm


@pytest.mark.db
def test_refresh_persists_inventory_and_flags_newly_exposed(seed_tenants):
    from core.assets.service import refresh_assets
    from db.repository import get_assets

    result = refresh_assets("tenant-a", connector=_replay_connector())
    assert result.assets_available and result.exposure_available
    assert result.saved == 6  # 5 devices + 1 EASM-discovered
    assert "fs-payroll-01" in result.newly_internet_facing
    assert "vpn.acme.example" in result.newly_internet_facing

    assets = {a.name: a for a in get_assets("tenant-a")}
    assert assets["fs-payroll-01"].is_internet_facing
    assert assets["fs-payroll-01"].is_newly_internet_facing(window_hours=168)


@pytest.mark.db
def test_refresh_appends_history_on_transition_only(seed_tenants):
    from core.assets.service import refresh_assets
    from db.repository import get_asset_exposure_history

    refresh_assets("tenant-a", connector=_replay_connector())
    first = get_asset_exposure_history(
        "tenant-a", source="microsoft_defender", source_asset_id="mde-0002"
    )
    assert len(first) == 1  # unknown -> yes transition recorded once
    # A second identical refresh is not a change -> no new history row.
    refresh_assets("tenant-a", connector=_replay_connector())
    second = get_asset_exposure_history(
        "tenant-a", source="microsoft_defender", source_asset_id="mde-0002"
    )
    assert len(second) == 1


@pytest.mark.db
def test_refresh_missing_exposure_records_not_available(seed_tenants):
    from core.assets.service import refresh_assets
    from db.repository import get_assets

    result = refresh_assets("tenant-a", connector=_replay_connector(exposure_enabled=False))
    assert result.exposure_available is False
    assert "exposure" in result.unavailable_feeds
    # No asset is confidently internet-facing without the exposure feed (honest, not fabricated).
    assert all(not a.is_internet_facing for a in get_assets("tenant-a"))


@pytest.mark.db
def test_staleness_flagged_past_threshold(seed_tenants):
    from core.assets.service import stale_assets
    from db.repository import save_asset

    old = Asset(
        tenant_id="tenant-a",
        source="microsoft_defender",
        source_asset_id="old-1",
        name="OLD-1",
        observed_at=utcnow() - timedelta(hours=72),
    )
    save_asset(old)
    stale_names = {a.name for a in stale_assets("tenant-a")}
    assert "OLD-1" in stale_names


# --- RLS isolation (DB) ------------------------------------------------------------------------


@pytest.mark.db
def test_assets_are_tenant_isolated(seed_tenants):
    from core.assets.service import refresh_assets
    from db.repository import get_assets

    refresh_assets("tenant-a", connector=_replay_connector())
    refresh_assets("tenant-b", connector=_replay_connector())
    assert len(get_assets("tenant-a")) == 6
    assert len(get_assets("tenant-b")) == 6
    # Each tenant sees only its own rows (same names, different tenant_id + id).
    a_ids = {a.id for a in get_assets("tenant-a")}
    b_ids = {a.id for a in get_assets("tenant-b")}
    assert a_ids.isdisjoint(b_ids)


@pytest.mark.db
def test_assets_denied_without_tenant_scope(db, seed_tenants):
    from core.assets.service import refresh_assets

    refresh_assets("tenant-a", connector=_replay_connector())
    with psycopg.connect(db) as conn, conn.cursor() as cur:
        cur.execute(f"set local role {APP_ROLE}")  # non-superuser -> RLS applies
        cur.execute("select count(*) from assets")
        (count,) = cur.fetchone()
    assert count == 0  # RLS denies by default with no app.current_tenant


@pytest.mark.db
def test_asset_exposure_history_is_tenant_isolated(db, seed_tenants):
    # PRELAUNCH TI-L1: the append-only exposure-change trail must be RLS-isolated like every other
    # tenant table. Refresh creates history rows; confirm cross-tenant reads see nothing and the
    # default (no tenant scope) denies all.
    from core.assets.service import refresh_assets
    from db.repository import get_asset_exposure_history

    refresh_assets("tenant-a", connector=_replay_connector())
    a_hist = get_asset_exposure_history(
        "tenant-a", source="microsoft_defender", source_asset_id="mde-0002"
    )
    assert a_hist  # tenant-a has its own history
    # tenant-b sees none of tenant-a's exposure history.
    b_hist = get_asset_exposure_history(
        "tenant-b", source="microsoft_defender", source_asset_id="mde-0002"
    )
    assert b_hist == []
    # RLS denies by default with no app.current_tenant.
    with psycopg.connect(db) as conn, conn.cursor() as cur:
        cur.execute(f"set local role {APP_ROLE}")
        cur.execute("select count(*) from asset_exposure_history")
        (count,) = cur.fetchone()
    assert count == 0


# --- Integration: triage score + investigation context (DB) ------------------------------------


def _host_alert(host: str) -> Alert:
    return Alert(
        tenant_id="tenant-a",
        source="azure_sentinel",
        source_alert_id=f"A-{host}",
        title=f"Suspicious activity on {host}",
        severity=Severity.medium,
        entities=[Entity(type=EntityType.host, value=host)],
    )


@pytest.mark.db
def test_newly_exposed_asset_raises_case_score(seed_tenants):
    from core.assets.service import asset_signal_for_case, refresh_assets
    from core.triage.engine import triage_deterministic

    refresh_assets("tenant-a", connector=_replay_connector())
    alerts = [_host_alert("fs-payroll-01")]
    signal = asset_signal_for_case("tenant-a", alerts)
    assert signal is not None and signal.newly_internet_facing

    base = triage_deterministic(alerts)
    amped = triage_deterministic(alerts, asset_signal=signal)
    assert amped.score > base.score
    assert any(c.rule_id == "newly_exposed_asset" for c in amped.score_breakdown)


@pytest.mark.db
def test_no_asset_signal_for_unknown_host(seed_tenants):
    from core.assets.service import asset_signal_for_case, refresh_assets

    refresh_assets("tenant-a", connector=_replay_connector())
    assert asset_signal_for_case("tenant-a", [_host_alert("UNKNOWN-HOST")]) is None


@pytest.mark.db
def test_get_entity_context_includes_exposure_with_provenance(seed_tenants):
    from core.assets.service import refresh_assets
    from core.investigate.tools import ToolBox

    refresh_assets("tenant-a", connector=_replay_connector())
    box = ToolBox(tenant_id="tenant-a")
    ctx = box.execute("get_entity_context", {"entity": "fs-payroll-01"})
    assert ctx["is_asset"] is True
    assert ctx["internet_facing"] == "yes"
    assert ctx["exposure_source"] == "defender_easm"  # provenance present
    assert ctx["exposure_observed_at"] is not None  # freshness present


# --- API (DB) ----------------------------------------------------------------------------------


@pytest.fixture
def replay_mode(monkeypatch):
    from core.config import get_settings

    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.db
def test_api_list_and_summary_client_scoped(seed_tenants, api_client, auth_headers):
    from core.assets.service import refresh_assets

    refresh_assets("tenant-a", connector=_replay_connector())
    headers = auth_headers(role="client", tenant_id="tenant-a")

    listing = api_client.get("/v1/assets", headers=headers)
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] == 6
    names = {a["name"] for a in body["items"]}
    assert "fs-payroll-01" in names
    web = next(a for a in body["items"] if a["name"] == "fs-payroll-01")
    assert web["internet_facing"] == "yes"
    assert web["exposure_source"] == "defender_easm"  # provenance on every row
    assert web["newly_internet_facing"] is True

    summary = api_client.get("/v1/assets/summary", headers=headers).json()
    assert summary["internet_facing"] >= 2
    assert "fs-payroll-01" in summary["newly_internet_facing_names"]
    assert summary["exposure_available"] is True
    assert summary["last_refreshed_at"] is not None  # freshness stamp


@pytest.mark.db
def test_api_asset_detail_has_history_and_links(seed_tenants, api_client, auth_headers):
    from core.assets.service import refresh_assets
    from db.repository import get_assets

    refresh_assets("tenant-a", connector=_replay_connector())
    web = next(a for a in get_assets("tenant-a") if a.name == "fs-payroll-01")
    headers = auth_headers(role="client", tenant_id="tenant-a")

    detail = api_client.get(f"/v1/assets/{web.id}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["exposure"]["source"] == "defender_easm"
    assert body["exposure"]["observed_at"] is not None
    assert len(body["exposure_history"]) >= 1  # the unknown->yes transition


@pytest.mark.db
def test_api_assets_cross_tenant_isolation(seed_tenants, api_client, auth_headers):
    from core.assets.service import refresh_assets

    refresh_assets("tenant-b", connector=_replay_connector())
    # A tenant-a client may not read tenant-b's estate, even by naming it.
    headers = auth_headers(role="client", tenant_id="tenant-a")
    resp = api_client.get("/v1/assets", headers=headers, params={"tenant_id": "tenant-b"})
    assert resp.status_code == 403
    # And its own (empty) view shows nothing of tenant-b.
    own = api_client.get("/v1/assets", headers=headers).json()
    assert own["total"] == 0


@pytest.mark.db
def test_api_refresh_is_operator_only(seed_tenants, api_client, auth_headers, replay_mode):
    client_headers = auth_headers(role="client", tenant_id="tenant-a")
    denied = api_client.post(
        "/v1/assets/refresh", headers=client_headers, json={"tenant_id": "tenant-a"}
    )
    assert denied.status_code == 403

    op_headers = auth_headers(role="operator")
    ok = api_client.post("/v1/assets/refresh", headers=op_headers, json={"tenant_id": "tenant-a"})
    assert ok.status_code == 200
    assert ok.json()["saved"] == 6
    assert ok.json()["exposure_available"] is True


@pytest.mark.db
def test_api_operator_must_name_tenant(seed_tenants, api_client, auth_headers):
    headers = auth_headers(role="operator")
    resp = api_client.get("/v1/assets", headers=headers)  # no tenant_id
    assert resp.status_code == 400


def test_fixtures_are_valid_json():
    # Guard: the replay fixtures must stay loadable (one bad file would silently shrink coverage).
    from fixtures import MICROSOFT_FIXTURES_DIR

    for sub in ("assets", "exposure"):
        for path in (MICROSOFT_FIXTURES_DIR / sub).glob("*.json"):
            json.loads(path.read_text(encoding="utf-8"))
