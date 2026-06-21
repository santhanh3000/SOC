"""Transparent risk ranking for recommendations (DASHBOARD-S3).

Priority is derived from evidenced impact × exposure — never a vibe. The drivers are accumulated as
human-readable strings so the portal can show *why* a recommendation ranks where it does, mirroring
the explainable-scoring ethos used in triage.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.schema import Priority

# Risk -> priority thresholds (chosen so an exposed asset with active high-priority cases lands P1).
_THRESHOLDS: tuple[tuple[float, Priority], ...] = (
    (80.0, Priority.p1),
    (60.0, Priority.p2),
    (40.0, Priority.p3),
    (0.0, Priority.p4),
)


@dataclass
class RiskTally:
    """Accumulates the evidenced drivers of a recommendation's risk, with a readable rationale."""

    score: float = 0.0
    drivers: list[str] = field(default_factory=list)

    def add(self, points: float, reason: str) -> None:
        self.score += points
        self.drivers.append(f"{reason} (+{points:g})")

    def priority(self) -> Priority:
        for threshold, priority in _THRESHOLDS:
            if self.score >= threshold:
                return priority
        return Priority.p4

    def rationale(self) -> str:
        return "; ".join(self.drivers) if self.drivers else "no risk drivers"
