"""Maintain per-tenant asset inventory + exposure as **state** (DASHBOARD-S2).

Asset/exposure data is state, not events: it must refresh on a schedule and reflect changes (a
device newly exposed, a server decommissioned). :func:`refresh_assets` pulls the current picture
from the connector, reconciles it against what OwlSOC already stored, and:

* carries forward the earliest ``first_internet_facing_at`` so "newly internet-facing since X" is
  honest across refreshes;
* appends an immutable :data:`asset_exposure_history` row whenever an asset's internet-facing state
  changes — the evidence behind a "newly exposed" claim;
* records freshness (``observed_at``) and which feeds were available, so a missing licence/API is
  reported as "not available" rather than fabricated.

Read-only throughout — nothing here acts on an asset (CLAUDE.md §7).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime

from connectors.base import AssetConnector
from connectors.microsoft_defender import MicrosoftDefenderConnector
from core.assets.signal import AssetSignal
from core.config import get_settings
from core.normalize.microsoft_assets import MicrosoftAssetNormalizer
from core.schema import Alert, Asset, EntityType, InternetFacing, utcnow
from db import repository

logger = logging.getLogger(__name__)


@dataclass
class AssetRefreshResult:
    """Outcome of one asset refresh for a tenant."""

    source: str
    saved: int
    skipped: int
    assets_available: bool
    exposure_available: bool
    newly_internet_facing: list[str] = field(default_factory=list)  # names that became exposed
    unavailable_feeds: list[str] = field(default_factory=list)


def _reconcile(asset: Asset, prior: Asset | None, now: datetime) -> bool:
    """Reconcile a freshly-built asset against its stored predecessor. Returns True on an
    internet-facing state change (the transition that becomes a history row + a "newly" flag)."""
    prior_facing = prior.exposure.internet_facing if prior else None
    new_facing = asset.exposure.internet_facing
    if prior is not None:
        asset.first_observed_at = prior.first_observed_at  # keep the true first-seen
        asset.id = prior.id  # keep a stable identity across refreshes

    if asset.is_internet_facing:
        if prior is not None and prior.is_internet_facing and prior.first_internet_facing_at:
            # Already exposed before — keep the EARLIEST observation so "newly" stays honest.
            asset.first_internet_facing_at = prior.first_internet_facing_at
        else:
            asset.first_internet_facing_at = asset.first_internet_facing_at or now
    else:
        asset.first_internet_facing_at = None

    # A change is: the confident internet-facing value differs from what we last stored (including
    # first-ever observation of a confident value).
    return new_facing != prior_facing and new_facing is not InternetFacing.unknown


def refresh_assets(
    tenant_id: str,
    *,
    connector: AssetConnector | None = None,
    now: datetime | None = None,
) -> AssetRefreshResult:
    """Pull, reconcile, and persist the tenant's current asset inventory + exposure.

    Degrades gracefully: a feed the tenant lacks (no EASM licence) is recorded as "not available"
    and simply contributes no records — never an error, never fabricated.
    """
    now = now or utcnow()
    connector = connector or MicrosoftDefenderConnector.from_settings()
    caps = connector.capabilities()
    assets_available = bool(caps.get("assets"))
    exposure_available = bool(caps.get("exposure"))
    actor = f"connector:{connector.source}"

    devices = list(connector.fetch_assets()) if assets_available else []
    exposure = list(connector.fetch_exposure()) if exposure_available else []
    inventory = MicrosoftAssetNormalizer().build_inventory(
        devices, exposure, tenant_id=tenant_id, now=now
    )

    saved = skipped = 0
    newly: list[str] = []
    for asset in inventory:
        try:
            prior = repository.get_asset_by_source_id(
                tenant_id, asset.source, asset.source_asset_id
            )
            changed = _reconcile(asset, prior, now)
            repository.save_asset(asset)
            if changed:
                repository.append_asset_exposure_change(
                    tenant_id,
                    source=asset.source,
                    source_asset_id=asset.source_asset_id,
                    internet_facing=asset.exposure.internet_facing.value,
                    exposure_source=asset.exposure.source.value,
                    observed_at=asset.exposure.observed_at,
                    detail=asset.exposure.details,
                )
            # "Newly internet-facing" = a confident transition INTO internet-facing this refresh.
            if changed and asset.is_internet_facing:
                newly.append(asset.name)
        except Exception as exc:  # isolate one bad asset; never abort the whole refresh
            skipped += 1
            logger.exception("failed to persist asset %s", asset.source_asset_id)
            repository.record_audit(
                tenant_id,
                actor=actor,
                action="asset_refresh_failed",
                target=asset.source_asset_id,
                detail={"error": str(exc)},
            )
            continue
        saved += 1

    unavailable = [
        name
        for name, ok in (("assets", assets_available), ("exposure", exposure_available))
        if not ok
    ]
    repository.record_audit(
        tenant_id,
        actor=actor,
        action="assets_refreshed",
        detail={
            "saved": saved,
            "skipped": skipped,
            "exposure_available": exposure_available,
            "newly_internet_facing": newly,
            "unavailable_feeds": unavailable,
        },
    )
    logger.info(
        "asset refresh for %s: saved=%d skipped=%d newly_exposed=%d exposure_available=%s",
        tenant_id,
        saved,
        skipped,
        len(newly),
        exposure_available,
    )
    return AssetRefreshResult(
        source=connector.source,
        saved=saved,
        skipped=skipped,
        assets_available=assets_available,
        exposure_available=exposure_available,
        newly_internet_facing=newly,
        unavailable_feeds=unavailable,
    )


def assets_for_entities(tenant_id: str, entity_values: list[str]) -> list[Asset]:
    """Return stored assets matching any of ``entity_values`` by hostname/name (RLS-scoped).

    Used to enrich investigation + triage with exposure context for a case's host entities.
    """
    seen: set[str] = set()
    out: list[Asset] = []
    for value in entity_values:
        if not value or value.lower() in seen:
            continue
        asset = repository.get_asset_by_name(tenant_id, value)
        if asset is not None and asset.source_asset_id not in seen:
            seen.add(asset.source_asset_id)
            seen.add(value.lower())
            out.append(asset)
    return out


def stale_assets(tenant_id: str, *, now: datetime | None = None) -> list[Asset]:
    """Return assets whose last observation is older than the configured staleness threshold."""
    now = now or utcnow()
    threshold = get_settings().asset_staleness_hours
    return [
        a
        for a in repository.get_assets(tenant_id, limit=1000)
        if a.is_stale(now=now, threshold_hours=threshold)
    ]


def _host_entity_values(alerts: list[Alert]) -> list[str]:
    """Candidate hostnames/asset names from a case's host/asset entities."""
    values: list[str] = []
    for alert in alerts:
        for entity in alert.entities:
            if entity.type in (EntityType.host, EntityType.asset):
                values.append(entity.value)
                if entity.name:
                    values.append(entity.name)
    return values


def asset_signal_for_case(
    tenant_id: str, alerts: list[Alert], *, now: datetime | None = None
) -> AssetSignal | None:
    """Build the exposure signal for a case's host entities, or None if none are known assets.

    Looks up the case's host/asset entities in the inventory and reports whether any is confirmed
    internet-facing (and whether any became so within the "newly exposed" window). Used to amplify
    the deterministic triage score — a signal, never a standalone alarm.
    """
    now = now or utcnow()
    window = get_settings().asset_newly_exposed_window_hours
    assets = assets_for_entities(tenant_id, _host_entity_values(alerts))
    facing = [a for a in assets if a.is_internet_facing]
    if not facing:
        return None
    newly = [a for a in facing if a.is_newly_internet_facing(now=now, window_hours=window)]
    return AssetSignal(
        assets=tuple(a.name for a in facing),
        internet_facing=True,
        newly_internet_facing=bool(newly),
        sources=tuple(sorted({a.exposure.source.value for a in facing})),
    )


def critical_asset_candidates(tenant_id: str) -> list[str]:
    """Internet-facing asset names — candidates for the Phase 9 critical-asset rail.

    Read-only seam: an internet-facing production server is exactly what autonomy must human-gate.
    OwlSOC surfaces these; promoting one to the enforced ``critical_assets`` list stays an operator
    (written-client-decision) action, and live autonomy gating is the post-eval Phase 9 path.
    """
    return [a.name for a in repository.internet_facing_assets(tenant_id)]
