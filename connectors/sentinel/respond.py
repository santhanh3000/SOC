"""Azure Sentinel/Defender WRITE connector (Phase 8) — separate and opt-in (CLAUDE.md §2, §7).

This is a distinct write path from the read-only ingestion connector. It is least-privilege: each
action needs only its specific Graph/Defender permission, documented per action below. It NEVER
runs unless the tenant has been granted the matching write scope (enforced upstream by the executor
against the per-tenant grant) — the connector is the last mile, not the policy.

In replay/test mode no real call is made: the action is simulated and clearly flagged, so tests
never touch a real environment.
"""

from __future__ import annotations

from core.config import get_settings
from core.respond.actions import ActionType, ResponseAction

# Least-privilege: the minimal vendor permission each action needs (documented, requested per type).
_REQUIRED_PERMISSION = {
    ActionType.isolate_host: "Machine.Isolate (Defender for Endpoint)",
    ActionType.disable_user: "User.EnableDisableAccount.All (Entra ID)",
    ActionType.revoke_session: "User.RevokeSessions.All (Entra ID)",
}


class SentinelResponder:
    source = "azure_sentinel"
    supported = frozenset(_REQUIRED_PERMISSION)

    def __init__(self, *, live: bool = False) -> None:
        self._live = live

    @classmethod
    def from_settings(cls) -> SentinelResponder:
        settings = get_settings()
        # Live write needs real (write-scoped) creds AND replay disabled. Default: not live.
        live = not settings.replay_mode and bool(settings.azure_client_secret)
        return cls(live=live)

    def supports(self, action_type: ActionType) -> bool:
        return action_type in self.supported

    def execute(self, action: ResponseAction) -> dict:
        if self._live:  # pragma: no cover - real vendor write path, never exercised in tests
            raise RuntimeError("live Sentinel response not enabled in this build")
        # Replay/test: simulate only — no real action against any environment.
        return {
            "simulated": True,
            "connector": self.source,
            "action": action.type.value,
            "target": action.target_entity,
            "reversible": action.reversible,
            "required_permission": _REQUIRED_PERMISSION[action.type],
            "undo": _undo(action) if action.reversible else None,
        }

    def undo(self, action: ResponseAction) -> dict:
        if self._live:  # pragma: no cover - real vendor write path, never exercised in tests
            raise RuntimeError("live Sentinel response not enabled in this build")
        return {"simulated": True, "connector": self.source, "undone": _undo(action)}


def _undo(action: ResponseAction) -> dict:
    inverse = {
        ActionType.isolate_host: "unisolate_host",
        ActionType.disable_user: "enable_user",
        ActionType.revoke_session: "none (sessions re-establish on next sign-in)",
    }
    return {"inverse": inverse.get(action.type, "unknown"), "target": action.target_entity}
