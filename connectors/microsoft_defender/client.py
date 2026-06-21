"""Minimal read-only client for Microsoft Defender device-inventory + exposure APIs (S2).

Live mode only — in ``REPLAY_MODE`` the connector reads fixtures and this client is never built.
It reuses the same Azure AD app registration as the Sentinel connector, with the ADDITIONAL,
minimal READ scopes documented in this package's README:

  * ``Machine.Read.All``  — Defender for Endpoint device inventory + exposure level.
  * EASM reader (Defender External Attack Surface Management) — externally-discovered assets.

No write scope is ever requested. Credentials are never logged (CLAUDE.md §7).
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

logger = logging.getLogger(__name__)

# Microsoft Defender for Endpoint API surface (documented for the live implementation).
_MACHINES_URL = "https://api.securitycenter.microsoft.com/api/machines"
_AUTHORITY = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
_SCOPE = "https://api.securitycenter.microsoft.com/.default"  # read-only role assignment


class DefenderAuthError(RuntimeError):
    """Raised when the Defender API rejects our credentials (never echoes the secret)."""


class DefenderApiClient:
    """Read-only client over the Defender for Endpoint + EASM APIs (live mode)."""

    def __init__(
        self,
        *,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        easm_enabled: bool = True,
    ) -> None:
        self._tenant_id = tenant_id
        self._client_id = client_id
        self._client_secret = client_secret
        self._easm_enabled = easm_enabled

    def list_machines(self) -> Iterator[dict[str, Any]]:  # pragma: no cover - network
        """Yield raw Defender for Endpoint machine records (paginated, read-only)."""
        raise NotImplementedError(
            "Live Defender ingestion is documented but not wired in S2 — replay only. "
            f"Implement against {_MACHINES_URL} with Machine.Read.All."
        )

    def list_exposure(self) -> Iterator[dict[str, Any]]:  # pragma: no cover - network
        """Yield raw exposure / EASM externally-discovered-asset records (read-only)."""
        raise NotImplementedError(
            "Live Defender/EASM exposure ingestion is documented but not wired in S2 — replay only."
        )
