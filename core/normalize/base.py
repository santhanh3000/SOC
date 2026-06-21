"""The source-agnostic normalization interface (CLAUDE.md §3, §6)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from core.schema import Alert


@runtime_checkable
class Normalizer(Protocol):
    """Maps a raw vendor payload into a canonical :class:`~core.schema.Alert`.

    Concrete implementations live under this package, one per source (Phase 1+). They must
    preserve pivot data — ``source_alert_id`` and any originating query — so analysts can pivot
    back into the origin tool (CLAUDE.md §10). Nothing downstream touches raw vendor formats.
    """

    source: str

    def normalize(self, raw: dict, *, tenant_id: str) -> Alert:
        """Return a canonical Alert for ``raw``, tagged with ``tenant_id``."""
        ...


class NormalizationError(ValueError):
    """Raised when a raw payload cannot be mapped into a canonical Alert.

    Shared across all normalizers so the orchestrator catches one type regardless of source.
    ``source_ref`` carries the source's own id for the offending payload when it can be
    extracted, giving the orchestrator a useful audit target even on failure.
    """

    def __init__(self, message: str, *, source_ref: str | None = None) -> None:
        super().__init__(message)
        self.source_ref = source_ref
