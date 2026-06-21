"""Deterministic correlation and deduplication of alerts into case groups (CLAUDE.md §3).

No LLM, no guesswork — just transparent, unit-tested rules:

* :func:`dedup_key` collapses identical observations (same source + finding type + primary entity
  + time bucket).
* :func:`correlate` groups *related* alerts that share an entity or indicator within a
  configurable time window, using union-find. Correlation never crosses tenants.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from core.schema import Alert, Entity, EntityType

# Order in which an alert's entities are considered its "primary" subject.
_ENTITY_PRIORITY = (
    EntityType.account,
    EntityType.identity,
    EntityType.host,
    EntityType.ip,
    EntityType.domain,
    EntityType.url,
    EntityType.file,
    EntityType.hash,
    EntityType.process,
    EntityType.asset,
    EntityType.other,
)


@dataclass(frozen=True)
class CorrelationConfig:
    window: timedelta = timedelta(minutes=60)  # max gap to correlate related alerts
    dedup_bucket: timedelta = timedelta(minutes=60)  # time bucket used in dedup_key


DEFAULT_CONFIG = CorrelationConfig()


def _alert_time(alert: Alert) -> datetime:
    return alert.created_at or alert.received_at


def primary_entity(alert: Alert) -> Entity | None:
    """The alert's main subject, chosen by a stable priority order."""
    for etype in _ENTITY_PRIORITY:
        for entity in alert.entities:
            if entity.type is etype:
                return entity
    return alert.entities[0] if alert.entities else None


def _canonical_kind(kind: str) -> str:
    # Treat every IP representation as one correlation kind so an `ip` entity and an `ipv4`
    # indicator carrying the same address correlate.
    if kind in ("ip", "ipv4", "ipv6"):
        return "ip"
    return kind


def _signals(alert: Alert) -> set[tuple[str, str]]:
    signals = {(_canonical_kind(e.type.value), e.value.strip().lower()) for e in alert.entities}
    signals |= {(_canonical_kind(i.type.value), i.value.strip().lower()) for i in alert.indicators}
    return signals


def _within(earlier: datetime, later: datetime, window_seconds: float) -> bool:
    return abs((earlier - later).total_seconds()) <= window_seconds


def dedup_key(alert: Alert, config: CorrelationConfig = DEFAULT_CONFIG) -> str:
    """A stable key; identical-key alerts are treated as the same observation."""
    moment = _alert_time(alert)
    bucket = int(moment.timestamp() // config.dedup_bucket.total_seconds())
    entity = primary_entity(alert)
    entity_part = f"{entity.type.value}:{entity.value.strip().lower()}" if entity else "none"
    title = (alert.title or "").strip().lower()
    return f"{alert.source}|{title}|{entity_part}|{bucket}"


def correlate(alerts: list[Alert], config: CorrelationConfig = DEFAULT_CONFIG) -> list[list[Alert]]:
    """Group alerts into correlated case-candidates. Caller must pass a single tenant's alerts."""
    if len({a.tenant_id for a in alerts}) > 1:
        raise ValueError("correlate() must be called with a single tenant's alerts")
    count = len(alerts)
    parent = list(range(count))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        parent[find(i)] = find(j)

    keys = [dedup_key(a, config) for a in alerts]
    signals = [_signals(a) for a in alerts]
    times = [_alert_time(a) for a in alerts]
    window = config.window.total_seconds()
    for i in range(count):
        for j in range(i + 1, count):
            if keys[i] == keys[j]:
                union(i, j)
                continue
            if signals[i] & signals[j] and _within(times[i], times[j], window):
                union(i, j)

    groups: dict[int, list[Alert]] = {}
    for idx, alert in enumerate(alerts):
        groups.setdefault(find(idx), []).append(alert)
    # Deterministic ordering for stable output/tests.
    ordered = [sorted(group, key=lambda a: a.source_alert_id) for group in groups.values()]
    ordered.sort(key=lambda group: dedup_key(group[0], config))
    return ordered
