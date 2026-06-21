"""Microsoft Defender asset/exposure connector (read-only, DASHBOARD-S2)."""

from __future__ import annotations

from .client import DefenderApiClient, DefenderAuthError
from .connector import MicrosoftDefenderConnector

__all__ = [
    "DefenderApiClient",
    "DefenderAuthError",
    "MicrosoftDefenderConnector",
]
