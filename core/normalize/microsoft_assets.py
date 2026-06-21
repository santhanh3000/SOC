"""Map raw Microsoft Defender device + exposure payloads into canonical :class:`Asset` models.

Two raw feeds are joined here (DASHBOARD-S2):

* **device inventory** (Defender for Endpoint machines) -> one ``Asset`` each;
* **exposure** (Defender device exposure + EASM externally-discovered assets) -> merged onto the
  matching asset by machine id or hostname, with full **provenance** (which source said so, when).
  An EASM record that matches no known device becomes a new externally-discovered asset — exactly
  the kind of attack-surface finding a SOC wants surfaced.

Honesty is enforced here, not assumed downstream: ``internet_facing`` is only ``yes``/``no`` when a
source actually said so; otherwise it stays ``unknown`` with source ``unavailable``. Nothing is
inferred. Defensive throughout — one bad record is skipped, never fatal (CLAUDE.md §7).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from core.schema import Asset, AssetExposure, AssetType, ExposureSource, InternetFacing, utcnow

logger = logging.getLogger(__name__)

SOURCE = "microsoft_defender"

_DEVICE_TYPE_MAP = {
    "server": AssetType.server,
    "workstation": AssetType.workstation,
    "client": AssetType.workstation,
    "mobile": AssetType.mobile,
    "smartphone": AssetType.mobile,
    "network": AssetType.network,
    "networkdevice": AssetType.network,
    "appliance": AssetType.network,
    "vm": AssetType.cloud,
    "cloud": AssetType.cloud,
}

_EASM_KIND_MAP = {
    "host": AssetType.server,
    "domain": AssetType.network,
    "ipaddress": AssetType.network,
    "page": AssetType.cloud,
}


def _first(raw: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in raw and raw[key] not in (None, ""):
            return raw[key]
    return None


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _map_asset_type(value: Any) -> AssetType:
    if not isinstance(value, str):
        return AssetType.unknown
    return _DEVICE_TYPE_MAP.get(value.strip().lower(), AssetType.unknown)


def _map_internet_facing(value: Any) -> InternetFacing:
    # Tri-state and honest: only a real boolean maps to yes/no; anything else is unknown.
    if value is True:
        return InternetFacing.yes
    if value is False:
        return InternetFacing.no
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("true", "yes", "internet-facing", "internet_facing", "exposed"):
            return InternetFacing.yes
        if low in ("false", "no", "internal", "not-exposed"):
            return InternetFacing.no
    return InternetFacing.unknown


def _map_exposure_source(value: Any) -> ExposureSource:
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("easm", "defender_easm", "external"):
            return ExposureSource.defender_easm
        if low in ("defender", "defender_endpoint", "mde", "endpoint"):
            return ExposureSource.defender_endpoint
    return ExposureSource.defender_endpoint


@dataclass
class _Observation:
    """A parsed exposure record before it is merged onto an asset."""

    machine_id: str | None
    name: str | None
    internet_facing: InternetFacing
    exposure_level: str | None
    source: ExposureSource
    observed_at: datetime | None
    kind: str | None
    details: dict[str, Any] = field(default_factory=dict)


class MicrosoftAssetNormalizer:
    """Join Defender device + exposure records into canonical :class:`Asset` models."""

    source = SOURCE

    def to_asset(self, raw: dict[str, Any], *, tenant_id: str, now: datetime) -> Asset | None:
        """Map one raw device record to an Asset (no exposure yet), or None if unmappable."""
        if not isinstance(raw, dict):
            logger.warning("skipping non-dict Defender device record: %s", type(raw).__name__)
            return None
        source_asset_id = _first(raw, "id", "machineId", "source_asset_id")
        name = _first(raw, "computerDnsName", "hostname", "name")
        if not source_asset_id or not name:
            logger.warning("skipping Defender device with no id/name: %s", raw.get("id"))
            return None
        os_name = _first(raw, "osPlatform", "os")
        os_version = _first(raw, "osVersion", "version")
        tags = _first(raw, "machineTags", "tags") or []
        if not isinstance(tags, list):
            tags = [str(tags)]
        identities = _first(raw, "identities") or []
        if not isinstance(identities, list):
            identities = [str(identities)]
        exposure = self._device_exposure(raw, now)
        return Asset(
            tenant_id=tenant_id,
            source=SOURCE,
            source_asset_id=str(source_asset_id),
            source_query="defender/machines",
            name=str(name),
            asset_type=_map_asset_type(_first(raw, "deviceType", "machineType", "type")),
            os=f"{os_name} {os_version}".strip() if os_name else None,
            role=_first(raw, "rbacGroupName", "role"),
            tags=[str(t) for t in tags],
            owner=_first(raw, "owner", "aadDeviceId"),
            identities=[str(i) for i in identities],
            last_seen=_parse_time(_first(raw, "lastSeen", "lastSeenTime")),
            health=_first(raw, "healthStatus", "onboardingStatus"),
            exposure=exposure,
            # When OwlSOC first observed it facing (= this refresh). The vendor's own observation
            # time lives on exposure.observed_at as provenance; this is our discovery time.
            first_internet_facing_at=(
                now if exposure.internet_facing is InternetFacing.yes else None
            ),
            first_observed_at=now,
            observed_at=now,
            attributes={
                k: raw[k] for k in ("riskScore", "exposureLevel", "isInternetFacing") if k in raw
            },
            raw=raw,
        )

    def _device_exposure(self, raw: dict[str, Any], now: datetime) -> AssetExposure:
        """Device-level exposure carried on the machine record itself (Defender for Endpoint)."""
        facing_raw = _first(raw, "isInternetFacing", "internetFacing")
        if facing_raw is None and "exposureLevel" not in raw:
            return AssetExposure()  # unknown / unavailable — honest default
        facing = _map_internet_facing(facing_raw)
        if facing is InternetFacing.unknown and "exposureLevel" not in raw:
            return AssetExposure()
        return AssetExposure(
            internet_facing=facing,
            exposure_level=_first(raw, "exposureLevel"),
            source=ExposureSource.defender_endpoint,
            observed_at=_parse_time(_first(raw, "lastSeen", "lastSeenTime")) or now,
        )

    def _parse_exposure(self, raw: dict[str, Any], now: datetime) -> _Observation | None:
        if not isinstance(raw, dict):
            logger.warning("skipping non-dict exposure record: %s", type(raw).__name__)
            return None
        machine_id = _first(raw, "machineId", "id", "deviceId")
        name = _first(raw, "assetName", "hostname", "name", "computerDnsName")
        if not machine_id and not name:
            logger.warning("skipping exposure record with no machine id/name")
            return None
        ports = _first(raw, "ports", "openPorts")
        details: dict[str, Any] = {}
        if ports is not None:
            details["ports"] = ports
        return _Observation(
            machine_id=str(machine_id) if machine_id else None,
            name=str(name) if name else None,
            internet_facing=_map_internet_facing(
                _first(raw, "internetFacing", "isInternetFacing", "exposed")
            ),
            exposure_level=_first(raw, "exposureLevel", "level"),
            source=_map_exposure_source(_first(raw, "source", "kind_source")),
            observed_at=_parse_time(_first(raw, "observedAt", "lastSeen", "discoveredAt")),
            kind=_first(raw, "kind", "assetType"),
            details=details,
        )

    def build_inventory(
        self,
        devices: list[dict[str, Any]],
        exposures: list[dict[str, Any]],
        *,
        tenant_id: str,
        now: datetime | None = None,
    ) -> list[Asset]:
        """Map device + exposure records to a deduplicated list of canonical Assets.

        Exposure is merged onto the matching device by machine id or hostname; an EASM observation
        with no matching device becomes a new externally-discovered asset.
        """
        now = now or utcnow()
        assets: list[Asset] = []
        by_id: dict[str, Asset] = {}
        by_name: dict[str, Asset] = {}
        for raw in devices:
            asset = self.to_asset(raw, tenant_id=tenant_id, now=now)
            if asset is None:
                continue
            assets.append(asset)
            by_id[asset.source_asset_id] = asset
            by_name[asset.name.lower()] = asset

        for raw in exposures:
            obs = self._parse_exposure(raw, now)
            if obs is None:
                continue
            target = None
            if obs.machine_id and obs.machine_id in by_id:
                target = by_id[obs.machine_id]
            elif obs.name and obs.name.lower() in by_name:
                target = by_name[obs.name.lower()]
            if target is not None:
                self._merge_exposure(target, obs, now)
            elif obs.source is ExposureSource.defender_easm:
                new_asset = self._easm_asset(obs, tenant_id=tenant_id, now=now)
                assets.append(new_asset)
                if new_asset.name:
                    by_name[new_asset.name.lower()] = new_asset
            else:
                logger.warning(
                    "exposure record for unknown device %s/%s skipped (no fabricated asset)",
                    obs.machine_id,
                    obs.name,
                )
        return assets

    def _merge_exposure(self, asset: Asset, obs: _Observation, now: datetime) -> None:
        """Apply an exposure observation, preferring a confident claim and recording provenance."""
        current = asset.exposure
        # A confident 'yes' (e.g. EASM external observation) wins over unknown/no; else keep the
        # more recent observation. Either way the asserting source is recorded for provenance.
        prefer_new = obs.internet_facing is InternetFacing.yes or (
            current.internet_facing is InternetFacing.unknown
        )
        if not prefer_new:
            return
        asset.exposure = AssetExposure(
            internet_facing=obs.internet_facing,
            exposure_level=obs.exposure_level or current.exposure_level,
            source=obs.source,
            observed_at=obs.observed_at or now,
            details={**current.details, **obs.details},
        )
        if obs.internet_facing is InternetFacing.yes:
            asset.first_internet_facing_at = now  # our discovery time (not the vendor's)

    def _easm_asset(self, obs: _Observation, *, tenant_id: str, now: datetime) -> Asset:
        """Build a new externally-discovered asset from an EASM observation with no known device."""
        name = obs.name or obs.machine_id or "unknown-external-asset"
        return Asset(
            tenant_id=tenant_id,
            source=SOURCE,
            source_asset_id=obs.machine_id or f"easm:{name}",
            source_query="defender/easm",
            name=name,
            asset_type=_EASM_KIND_MAP.get((obs.kind or "").strip().lower(), AssetType.unknown),
            exposure=AssetExposure(
                internet_facing=obs.internet_facing,
                exposure_level=obs.exposure_level,
                source=ExposureSource.defender_easm,
                observed_at=obs.observed_at or now,
                details={**obs.details, "externally_discovered": True},
            ),
            first_internet_facing_at=(now if obs.internet_facing is InternetFacing.yes else None),
            first_observed_at=now,
            observed_at=now,
            attributes={"externally_discovered": True},
            raw={"_easm": True, "kind": obs.kind, "name": name},
        )
