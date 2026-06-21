"""Microsoft Defender asset/exposure connector: read-only device inventory + internet-facing status.

This is the "Microsoft connector" extended for DASHBOARD-S2. It pulls **state** (what devices exist,
which are exposed) from the Defender stack — different APIs from the Sentinel alert connector. In
``REPLAY_MODE`` it reads ``fixtures/microsoft/assets`` and ``fixtures/microsoft/exposure``; live
mode reuses the Azure app registration with the extra READ scopes in this package's README.

Graceful degradation is a first-class behaviour: when a tenant lacks a feed (e.g. no EASM licence),
``capabilities()`` reports it as unavailable and ``fetch_exposure()`` yields nothing — the asset
service records "not available" rather than failing or fabricating exposure (CLAUDE.md §7).
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from connectors.base import read_record_fixtures
from core.config import Settings, get_settings
from fixtures import MICROSOFT_FIXTURES_DIR

from .client import DefenderApiClient

logger = logging.getLogger(__name__)


def _has_json(directory: Path) -> bool:
    return directory.exists() and any(directory.glob("*.json"))


class MicrosoftDefenderConnector:
    """Read-only connector for Microsoft Defender asset inventory + exposure (live or replay)."""

    source = "microsoft_defender"

    def __init__(
        self,
        *,
        replay: bool,
        client: DefenderApiClient | None = None,
        fixtures_dir: Path | None = None,
        exposure_enabled: bool = True,
    ) -> None:
        self._replay = replay
        self._client = client
        self._fixtures_dir = fixtures_dir or MICROSOFT_FIXTURES_DIR
        # Whether the tenant has the exposure/EASM feed at all (licence-gated). When False, exposure
        # degrades to "not available" honestly rather than being inferred.
        self._exposure_enabled = exposure_enabled

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> MicrosoftDefenderConnector:
        """Build from config: replay if REPLAY_MODE, else a live Defender client (azure app reg)."""
        settings = settings or get_settings()
        if settings.replay_mode:
            return cls(replay=True, exposure_enabled=settings.microsoft_easm_enabled)
        missing = [
            name
            for name, value in {
                "AZURE_TENANT_ID": settings.azure_tenant_id,
                "AZURE_CLIENT_ID": settings.azure_client_id,
                "AZURE_CLIENT_SECRET": settings.azure_client_secret,
            }.items()
            if not value
        ]
        if missing:
            raise RuntimeError(
                "Microsoft Defender live mode is missing config: " + ", ".join(missing)
            )
        client = DefenderApiClient(
            tenant_id=settings.azure_tenant_id,
            client_id=settings.azure_client_id,
            client_secret=settings.azure_client_secret.get_secret_value(),
            easm_enabled=settings.microsoft_easm_enabled,
        )
        return cls(replay=False, client=client, exposure_enabled=settings.microsoft_easm_enabled)

    def _assets_dir(self) -> Path:
        return self._fixtures_dir / "assets"

    def _exposure_dir(self) -> Path:
        return self._fixtures_dir / "exposure"

    def capabilities(self) -> dict[str, bool]:
        """Report which feeds this tenant actually has (drives honest "not available")."""
        if self._replay:
            return {
                "assets": _has_json(self._assets_dir()),
                "exposure": self._exposure_enabled and _has_json(self._exposure_dir()),
            }
        # Live: device inventory needs only Machine.Read.All; exposure needs the EASM licence.
        return {"assets": True, "exposure": self._exposure_enabled}

    def fetch_assets(self) -> Iterator[dict[str, Any]]:
        """Yield raw Defender device records (read-only)."""
        if self._replay:
            yield from read_record_fixtures(self._assets_dir())
        else:  # pragma: no cover - network
            assert self._client is not None
            yield from self._client.list_machines()

    def fetch_exposure(self) -> Iterator[dict[str, Any]]:
        """Yield raw exposure / EASM records (read-only). Empty when the feed is unavailable."""
        if not self._exposure_enabled:
            return
        if self._replay:
            yield from read_record_fixtures(self._exposure_dir())
        else:  # pragma: no cover - network
            assert self._client is not None
            yield from self._client.list_exposure()
