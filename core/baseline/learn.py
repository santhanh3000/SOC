"""Deterministic baseline learning: build profiles from events, update incrementally with decay.

Strictly per-tenant — events are keyed by ``tenant_id`` and one tenant's events can never alter
another's profile (security + correctness, CLAUDE.md §7). No LLM, no network.
"""

from __future__ import annotations

from core.baseline.profiles import EntityProfile
from core.schema import Event


def _bump(counter: dict[str, float], key: str | None, weight: float = 1.0) -> None:
    if key:
        counter[key] = counter.get(key, 0.0) + weight


def apply_decay(profile: EntityProfile, factor: float) -> None:
    """Decay all weights so baselines track gradual legitimate change and don't ossify."""
    for counter in (profile.countries, profile.asns, profile.ips, profile.hours, profile.services):
        for key in list(counter):
            counter[key] *= factor
    profile.event_count *= factor


def update_profile(profile: EntityProfile, event: Event) -> EntityProfile:
    """Fold one event into a profile (caller applies any decay beforehand)."""
    _bump(profile.countries, event.country)
    _bump(profile.asns, event.asn)
    _bump(profile.ips, event.ip)
    _bump(profile.hours, str(event.occurred_at.hour))
    _bump(profile.services, event.service)
    profile.event_count += 1.0
    if profile.first_seen is None or event.occurred_at < profile.first_seen:
        profile.first_seen = event.occurred_at
    if profile.last_seen is None or event.occurred_at > profile.last_seen:
        profile.last_seen = event.occurred_at
    return profile


def build_profiles(events: list[Event]) -> dict[tuple[str, str, str], EntityProfile]:
    """Batch-build fresh profiles from events, grouped by (tenant, entity_type, entity)."""
    profiles: dict[tuple[str, str, str], EntityProfile] = {}
    for event in sorted(events, key=lambda e: e.occurred_at):
        key = (event.tenant_id, event.actor_type.value, event.actor)
        profile = profiles.get(key)
        if profile is None:
            profile = EntityProfile(
                tenant_id=event.tenant_id, entity_type=event.actor_type, entity=event.actor
            )
            profiles[key] = profile
        update_profile(profile, event)
    return profiles
