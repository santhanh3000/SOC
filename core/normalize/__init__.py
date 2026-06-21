"""Source -> canonical mappers.

Concrete vendor normalizers (Azure Sentinel, AWS Security Hub) arrive in Phase 1; this
package defines only the source-agnostic interface for now (CLAUDE.md §8).
"""

from __future__ import annotations

from .base import Normalizer

__all__ = ["Normalizer"]
