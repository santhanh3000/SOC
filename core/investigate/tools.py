"""Read-only, tenant-scoped investigation tools — the agent's only way to gather evidence.

EVERY tool here is read-only and HARD-SCOPED to one ``tenant_id`` that is injected from trusted
case context — never taken from model output or alert content. Cross-tenant access is impossible:
DB-backed tools run under RLS for the injected tenant, and no tool accepts a tenant argument (any
``tenant_id`` in the model's arguments is stripped). The toolset is an allowlist; arguments are
schema-validated and rejected if malformed. No tool ever writes, acts, or contains — read-only,
always (CLAUDE.md §7).
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from typing import Protocol

from core.investigate.types import ToolSpec
from core.schema import EntityType

logger = logging.getLogger(__name__)

_ALLOWED_TOOLS = (
    "query_related_events",
    "get_entity_context",
    "get_baseline_context",
    "lookup_threat_intel",
)


# --- Output bounding (ECC agent-security-hardening §5) -------------------------------------------
# Tool output crosses a trust boundary: it is assembled from the CLIENT'S OWN connector data and
# then placed into the model's context. The tools already project to a fixed set of scalar fields
# and cap the row count, but the individual field VALUES are unbounded strings — a pathological or
# hostile event can therefore inflate the model context (cost + a lost investigation) and carry
# terminal-control sequences onward into logs and reports. Bound it at the producing boundary.

# Ceiling no deployment may raise. The default below is derived from the real projection
# (query_related_events returns <=50 rows x 6 short scalar fields); the ceiling leaves headroom for
# a future, wider tool without ever becoming "unbounded".
HARD_MAX_TOOL_RESULT_BYTES = 256 * 1024

# C0/C1 control characters except tab and newline — never meaningful in these scalar fields, and
# actively harmful downstream (terminal escapes, log forging).
_DISALLOWED_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def _scrub(value: str) -> str:
    return _DISALLOWED_CONTROL.sub("", value)


def _measure(result: dict) -> int:
    return len(json.dumps(result, default=str).encode("utf-8"))


def bound_tool_result(result: dict, *, max_bytes: int) -> dict:
    """Return ``result`` with control characters removed and its size bounded to ``max_bytes``.

    Structure is preserved (keys survive; only oversized string values are shortened), and a
    truncation is always declared explicitly with the ORIGINAL byte count so neither the model nor
    an auditor silently reads a partial result as a complete one.

    An unbounded or nonsensical configured limit is rejected rather than quietly ignored.
    """
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int):
        raise ToolError("tool-result byte limit must be an integer")
    if not 1 <= max_bytes <= HARD_MAX_TOOL_RESULT_BYTES:
        raise ToolError(
            f"tool-result byte limit must be between 1 and {HARD_MAX_TOOL_RESULT_BYTES}"
        )

    def clean(value):
        if isinstance(value, str):
            return _scrub(value)
        if isinstance(value, dict):
            return {key: clean(item) for key, item in value.items()}
        if isinstance(value, list):
            return [clean(item) for item in value]
        return value

    cleaned = clean(result)
    original_bytes = _measure(cleaned)
    if original_bytes <= max_bytes:
        return cleaned

    # Too large: shrink the list field carrying the bulk (the row projections), then clamp any
    # remaining oversized scalar. The small identifying fields (tool, source_ref) are left intact
    # so the evidence reference and provenance survive truncation.
    bounded = dict(cleaned)
    for key, value in list(bounded.items()):
        if isinstance(value, list):
            while value and _measure(bounded) > max_bytes:
                value = value[: max(0, len(value) // 2)]
                bounded[key] = value
        elif isinstance(value, str) and len(value) > 256 and _measure(bounded) > max_bytes:
            bounded[key] = value[:256]
    bounded["truncated"] = True
    bounded["original_bytes"] = original_bytes
    return bounded


class ToolError(ValueError):
    """Raised when a tool call is not on the allowlist or its arguments are malformed."""


class ThreatIntelClient(Protocol):
    name: str

    def lookup(self, indicator: str) -> dict: ...


class LocalThreatIntel:
    """No-egress threat intel: answers from local data only — nothing leaves the platform."""

    name = "local"

    def lookup(self, indicator: str) -> dict:
        return {
            "reputation": "unknown",
            "note": "external threat-intel disabled by residency policy; local intel only",
        }


def _default_connectors() -> list:
    from connectors.aws_securityhub import AwsSecurityHubConnector
    from connectors.sentinel import SentinelConnector

    return [SentinelConnector.from_settings(), AwsSecurityHubConnector.from_settings()]


class ToolBox:
    """The agent's read-only, tenant-scoped tools. ``tenant_id`` is trusted and injected."""

    def __init__(
        self,
        *,
        tenant_id: str,
        allow_egress: bool = False,
        threat_intel: ThreatIntelClient | None = None,
        emit: Callable[[str, dict], None] | None = None,
        connectors_factory: Callable[[], list] | None = None,
        max_result_bytes: int | None = None,
    ) -> None:
        self._tenant_id = tenant_id  # TRUSTED — injected from case context, never from the model
        self._allow_egress = allow_egress
        self._threat_intel = threat_intel
        self._emit = emit or (lambda action, detail: None)
        self._connectors_factory = connectors_factory or _default_connectors
        # Deployment may tighten this, never raise it past HARD_MAX_TOOL_RESULT_BYTES.
        if max_result_bytes is None:
            from core.config import get_settings

            max_result_bytes = get_settings().investigation_max_tool_result_bytes
        self._max_result_bytes = max_result_bytes

    def specs(self) -> list[ToolSpec]:
        entity_arg = {
            "type": "object",
            "properties": {"entity": {"type": "string"}},
            "required": ["entity"],
        }
        return [
            ToolSpec(
                "query_related_events",
                "Read related supporting-telemetry events for an entity (read-only).",
                {
                    "type": "object",
                    "properties": {
                        "entity": {"type": "string"},
                        "window_hours": {"type": "integer"},
                    },
                    "required": ["entity"],
                },
            ),
            ToolSpec(
                "get_entity_context", "Read what we already know about an entity.", entity_arg
            ),
            ToolSpec("get_baseline_context", "Read an entity's behavioural baseline.", entity_arg),
            ToolSpec(
                "lookup_threat_intel",
                "Look up reputation for an indicator (external egress is residency-gated).",
                {
                    "type": "object",
                    "properties": {"indicator": {"type": "string"}},
                    "required": ["indicator"],
                },
            ),
        ]

    def execute(self, name: str, arguments: dict) -> dict:
        if name not in _ALLOWED_TOOLS:
            raise ToolError(f"tool not allowed: {name!r}")
        if not isinstance(arguments, dict):
            raise ToolError("tool arguments must be an object")
        # The tenant is NEVER taken from the model — strip any tenant_id it tries to pass.
        arguments = {key: value for key, value in arguments.items() if key != "tenant_id"}
        dispatch = {
            "query_related_events": self._query_related_events,
            "get_entity_context": self._get_entity_context,
            "get_baseline_context": self._get_baseline_context,
            "lookup_threat_intel": self._lookup_threat_intel,
        }
        result = dispatch[name](arguments)
        # Bound at the producing boundary so EVERY tool — present and future — is covered.
        return bound_tool_result(result, max_bytes=self._max_result_bytes)

    def _require_str(self, arguments: dict, key: str) -> str:
        value = arguments.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ToolError(f"missing or invalid '{key}'")
        return value.strip()

    def _query_related_events(self, arguments: dict) -> dict:
        from core.normalize.events import normalize_event

        entity = self._require_str(arguments, "entity")
        window_hours = arguments.get("window_hours", 168)
        if not isinstance(window_hours, int) or window_hours <= 0:
            raise ToolError("window_hours must be a positive integer")
        events: list[dict] = []
        for connector in self._connectors_factory():
            # One source's failure (live feed not implemented, down, throttled) must never abort
            # the investigation — skip that source and keep the others (LAUNCH_REVIEW GAP-03:
            # NotImplementedError previously escaped both the ToolError and ProviderError catches).
            try:
                raw_events = list(connector.fetch_events())
            except Exception as exc:
                logger.warning(
                    "events feed %s unavailable for %s: %s; continuing without it",
                    connector.source,
                    self._tenant_id,
                    exc,
                )
                continue
            for raw in raw_events:
                event = normalize_event(raw, source=connector.source, tenant_id=self._tenant_id)
                if event is not None and event.actor == entity:
                    events.append(
                        {
                            "timestamp": event.occurred_at.isoformat(),
                            "actor": event.actor,
                            "country": event.country,
                            "ip": event.ip,
                            "service": event.service,
                            "source": event.source,
                        }
                    )
        return {
            "tool": "query_related_events",
            "entity": entity,
            "count": len(events),
            "events": events[:50],
            "source_ref": f"events:{entity}",
        }

    def _get_entity_context(self, arguments: dict) -> dict:
        from db.repository import get_profile

        entity = self._require_str(arguments, "entity")
        asset = self._asset_context(entity)  # Stage 2: exposure context (provenance + freshness)
        for entity_type in (EntityType.account, EntityType.identity, EntityType.host):
            profile = get_profile(self._tenant_id, entity_type, entity)  # RLS: tenant-scoped
            if profile is not None:
                return {
                    "tool": "get_entity_context",
                    "entity": entity,
                    "entity_type": entity_type.value,
                    "known": True,
                    "event_count": profile.event_count,
                    "source_ref": f"entity:{entity}",
                    **asset,
                }
        return {
            "tool": "get_entity_context",
            "entity": entity,
            "known": bool(asset),
            "source_ref": f"entity:{entity}",
            **asset,
        }

    def _asset_context(self, entity: str) -> dict:
        """Asset/exposure context for an entity, or {} if it is not a known device (Stage 2).

        Honest by construction: every exposure value carries the source that asserted it and when
        it was observed, so the investigation never claims "internet-facing" without provenance.
        """
        from db.repository import get_asset_by_name

        asset = get_asset_by_name(self._tenant_id, entity)  # RLS: tenant-scoped
        if asset is None:
            return {}
        exposure = asset.exposure
        return {
            "is_asset": True,
            "asset_type": asset.asset_type.value,
            "internet_facing": exposure.internet_facing.value,
            "exposure_source": exposure.source.value,
            "exposure_observed_at": (
                exposure.observed_at.isoformat() if exposure.observed_at else None
            ),
            "asset_source_ref": f"{asset.source}:{asset.source_asset_id}",
        }

    def _get_baseline_context(self, arguments: dict) -> dict:
        from core.baseline.service import get_baseline_context

        entity = self._require_str(arguments, "entity")
        for entity_type in (EntityType.account, EntityType.identity, EntityType.host):
            context = get_baseline_context(self._tenant_id, entity_type, entity)  # RLS-scoped
            if context is not None:
                serialisable = {
                    key: (value.isoformat() if hasattr(value, "isoformat") else value)
                    for key, value in context.items()
                }
                return {
                    "tool": "get_baseline_context",
                    "source_ref": f"baseline:{entity}",
                    **serialisable,
                }
        return {
            "tool": "get_baseline_context",
            "entity": entity,
            "baseline": None,
            "source_ref": f"baseline:{entity}",
        }

    def _lookup_threat_intel(self, arguments: dict) -> dict:
        indicator = self._require_str(arguments, "indicator")
        if self._allow_egress and self._threat_intel is not None:
            self._emit("ti_egress", {"indicator": indicator, "service": self._threat_intel.name})
            result = self._threat_intel.lookup(indicator)
        else:
            self._emit("ti_local_only", {"indicator": indicator})
            result = LocalThreatIntel().lookup(indicator)
        return {
            "tool": "lookup_threat_intel",
            "indicator": indicator,
            "egress": bool(self._allow_egress and self._threat_intel is not None),
            "source_ref": f"ti:{indicator}",
            **result,
        }
