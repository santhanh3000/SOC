"""The asset/exposure signal that amplifies a case's deterministic score (DASHBOARD-S2).

A pure value object (no I/O) so the triage scoring engine can depend on it without pulling in the
database. Like the baseline deviation signal, it only *amplifies* a case that already exists from an
alert — a newly-internet-facing asset is a signal, never a standalone alarm (the same anti-fatigue
rule as baselining). Provenance is carried so the score breakdown stays explainable.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AssetSignal:
    """Exposure context for the assets a case touches — feeds one explainable score contribution."""

    assets: tuple[str, ...]  # asset names the case touches that are in the inventory
    internet_facing: bool  # any touched asset is confirmed internet-facing
    newly_internet_facing: bool  # any touched asset became internet-facing within the window
    sources: tuple[str, ...]  # which posture tool(s) asserted the exposure (provenance)

    def summary(self) -> str:
        names = ", ".join(self.assets[:3]) + ("…" if len(self.assets) > 3 else "")
        src = "/".join(self.sources) if self.sources else "unknown"
        return f"{names} — per {src}"
