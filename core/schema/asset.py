"""Canonical asset-inventory + exposure model (DASHBOARD-S2).

OwlSOC learns the client's *environment* — which devices/servers exist and which are
internet-facing — as **state**, distinct from the alerts/events it ingests. Two honesty rules are
baked into the shape itself:

* **Exposure is provenanced.** Every internet-facing/exposure value carries the posture tool that
  asserted it (``ExposureSource``) and *when* it observed it (``observed_at``). A claim with no
  source is not a claim.
* **``unknown`` is a first-class value.** ``internet_facing`` is tri-state (yes/no/unknown). OwlSOC
  reports what Microsoft's posture data says and never defaults to a confident ``no`` — a false
  "safe" hides a real hole (DASHBOARD-S2).

Pivot data (``source``, ``source_asset_id``) is preserved so the portal/investigation can link
back into the Microsoft console to verify. Nothing here is ever acted on — assets are read-only in
this stage; containment stays the Phase 8 (human-gated) / Phase 9 (autonomy, post-eval) path.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .common import utcnow
from .enums import AssetType, ExposureSource, InternetFacing


class AssetExposure(BaseModel):
    """The exposure / internet-facing status of an asset, with provenance + freshness.

    Every value is attributed to ``source`` (which Microsoft posture tool said so) and
    ``observed_at`` (when). ``internet_facing`` defaults to ``unknown`` and ``source`` to
    ``unavailable`` — OwlSOC never fabricates a confident answer where the data is missing.
    """

    internet_facing: InternetFacing = InternetFacing.unknown
    exposure_level: str | None = None  # vendor's level label, e.g. "high"/"medium"/"low"
    exposure_score: float | None = None  # vendor's numeric score, when provided
    source: ExposureSource = ExposureSource.unavailable
    observed_at: datetime | None = None  # when the source observed this (freshness/provenance)
    details: dict[str, Any] = Field(default_factory=dict)  # e.g. public ports, discovered names

    @property
    def is_provenanced(self) -> bool:
        """True only when a real posture source asserted this exposure (not ``unavailable``)."""
        return self.source is not ExposureSource.unavailable


class Asset(BaseModel):
    """A single device/server in the client's estate, plus its exposure status.

    State, not events: re-ingested on a schedule and overwritten with the latest observation, with
    history kept separately for "newly internet-facing since X". ``observed_at`` is the freshness
    stamp surfaced everywhere the asset is shown.
    """

    id: UUID = Field(default_factory=uuid4)
    tenant_id: str

    # Pivot data back to the originating Microsoft tool (so an analyst can verify in-console).
    source: str  # e.g. "microsoft_defender"
    source_asset_id: str  # the Defender machine id / EASM asset id
    source_query: str | None = None  # originating API/query, where the source exposes it

    name: str  # hostname / display name
    asset_type: AssetType = AssetType.unknown
    os: str | None = None
    role: str | None = None  # server role/function where known
    tags: list[str] = Field(default_factory=list)
    owner: str | None = None  # owning team/person where known
    identities: list[str] = Field(default_factory=list)  # linked accounts/identities

    last_seen: datetime | None = None  # last-seen at the source (device check-in)
    health: str | None = None  # onboarding/health state, e.g. "Active"/"Inactive"

    exposure: AssetExposure = Field(default_factory=AssetExposure)
    # When OwlSOC FIRST observed this asset internet-facing — drives "newly exposed since X".
    first_internet_facing_at: datetime | None = None

    first_observed_at: datetime = Field(default_factory=utcnow)  # first time OwlSOC saw this asset
    observed_at: datetime = Field(default_factory=utcnow)  # last refresh (the freshness stamp)

    attributes: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)  # original payload, retained as evidence

    @property
    def is_internet_facing(self) -> bool:
        """Confident yes only. ``unknown`` is NOT internet-facing-confirmed (honesty rule)."""
        return self.exposure.internet_facing is InternetFacing.yes

    def is_stale(self, *, now: datetime | None = None, threshold_hours: int) -> bool:
        """True when the last observation is older than ``threshold_hours`` — exposure state that
        old must be flagged as stale rather than presented as current truth (DASHBOARD-S2)."""
        now = now or utcnow()
        return (now - self.observed_at) > timedelta(hours=threshold_hours)

    def is_newly_internet_facing(self, *, now: datetime | None = None, window_hours: int) -> bool:
        """True when OwlSOC first saw this asset internet-facing within ``window_hours`` — the kind
        of change a SOC should flag. Confident-yes only; ``unknown`` never qualifies."""
        if not self.is_internet_facing or self.first_internet_facing_at is None:
            return False
        now = now or utcnow()
        return (now - self.first_internet_facing_at) <= timedelta(hours=window_hours)
