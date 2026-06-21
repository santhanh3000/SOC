"""Response / SOAR (Phase 8): human-gated containment.

The engine only ever *recommends* containment; a containment action executes ONLY after an explicit
human approval (``core.respond.gate``), and only through an opt-in, least-privilege write connector
that has been granted the specific scope for that tenant + action type. The AI can never approve its
own recommendation, and untrusted alert/investigation content can never trigger or approve an action
(CLAUDE.md §1, §7).
"""

from __future__ import annotations

from core.respond.actions import (
    ACTION_CATALOGUE,
    ActionSpec,
    ActionStatus,
    ActionType,
    BlastRadius,
    ResponseAction,
    Reversibility,
    recommend_actions,
)
from core.respond.autonomy import (
    AutonomyConfig,
    AutonomyDecision,
    AutonomyGrant,
    ResponseMode,
    decide_autonomy,
)

__all__ = [
    "ACTION_CATALOGUE",
    "ActionSpec",
    "ActionStatus",
    "ActionType",
    "AutonomyConfig",
    "AutonomyDecision",
    "AutonomyGrant",
    "BlastRadius",
    "ResponseAction",
    "ResponseMode",
    "Reversibility",
    "decide_autonomy",
    "recommend_actions",
]
