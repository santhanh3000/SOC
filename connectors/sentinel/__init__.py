"""Azure Sentinel connector (read-only)."""

from __future__ import annotations

from .client import LogAnalyticsClient, SentinelAuthError, SentinelQueryError
from .connector import SentinelConnector

__all__ = [
    "LogAnalyticsClient",
    "SentinelAuthError",
    "SentinelConnector",
    "SentinelQueryError",
]
