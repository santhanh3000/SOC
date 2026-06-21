"""The source-agnostic connector interface + a shared replay-events reader (CLAUDE.md §2, §7)."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

logger = logging.getLogger(__name__)


@runtime_checkable
class Connector(Protocol):
    """Pulls raw alert payloads from a client's security tool.

    Connectors are **read-only** by default and authenticate with least-privilege scopes
    (CLAUDE.md §2, §7). Write/respond scopes are a separate, explicitly-granted permission added
    only in the response phase. A connector yields raw vendor payloads; mapping to the canonical
    :class:`~core.schema.Alert` is the normalizer's job.
    """

    source: str

    def fetch_new_alerts(self, *, since: datetime | None = None) -> Iterable[dict]:
        """Yield raw alert payloads created since ``since`` (or all available)."""
        ...


@runtime_checkable
class AssetConnector(Protocol):
    """Pulls raw device-inventory + exposure payloads from a client's posture tooling (S2).

    Like :class:`Connector` it is **read-only**, least-privilege, and yields *raw* vendor dicts —
    mapping to the canonical :class:`~core.schema.Asset` is the normalizer's job. Asset/exposure
    data is more sensitive than alert read (it is the client's whole estate), so the extra scopes
    are documented and minimal. ``capabilities`` reports which feeds the tenant actually has, so a
    missing licence/API degrades to "not available" rather than failing or being fabricated.
    """

    source: str

    def capabilities(self) -> dict[str, bool]:
        """Report which feeds are available, e.g. ``{"assets": True, "exposure": False}``."""
        ...

    def fetch_assets(self) -> Iterable[dict]:
        """Yield raw device-inventory payloads (read-only)."""
        ...

    def fetch_exposure(self) -> Iterable[dict]:
        """Yield raw exposure / externally-discovered-asset payloads (read-only)."""
        ...


def read_record_fixtures(directory: Path) -> Iterator[dict[str, Any]]:
    """Yield raw records from ``directory`` (each ``*.json`` a dict or a list of dicts).

    Read-only and defensive: an unreadable fixture is skipped, never fatal (CLAUDE.md §7). A
    missing directory yields nothing — the honest "not available" signal for a feed a tenant lacks.
    """
    if not directory.exists():
        return
    for path in sorted(directory.glob("*.json")):
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("skipping unreadable fixture %s: %s", path.name, exc)
            continue
        yield from records if isinstance(records, list) else [records]


def read_event_fixtures(events_dir: Path) -> Iterator[dict[str, Any]]:
    """Yield raw supporting-telemetry records from ``events_dir`` (each ``*.json`` a list).

    Read-only and defensive: an unreadable fixture is skipped, never fatal (CLAUDE.md §7).
    """
    if not events_dir.exists():
        return
    for path in sorted(events_dir.glob("*.json")):
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("skipping unreadable event fixture %s: %s", path.name, exc)
            continue
        yield from records if isinstance(records, list) else [records]
