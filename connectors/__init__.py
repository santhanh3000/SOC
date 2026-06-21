"""Read-only source connectors. Concrete connectors (Sentinel, AWS) arrive in Phase 1."""

from __future__ import annotations

from .base import Connector

__all__ = ["Connector"]
