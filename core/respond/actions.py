"""Containment action model + allowlisted catalogue + the deterministic recommender (Phase 8).

A ``ResponseAction`` is a **recommendation** until a human approves it (``core.respond.gate``);
constructing one never executes anything. The catalogue is a hard allowlist — only these action
types exist, each marked reversible-or-not and bound to the specific write scope it needs
(least-privilege). Recommendations are produced deterministically from case data (no LLM), so an
analyst always sees exactly why an action was proposed (CLAUDE.md §1, §7, §10).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from core.schema import Case, EntityType, IndicatorType, utcnow


class ActionType(StrEnum):
    isolate_host = "isolate_host"
    disable_user = "disable_user"
    block_ip = "block_ip"
    revoke_session = "revoke_session"
    quarantine_file = "quarantine_file"
    quarantine_email = "quarantine_email"  # pull a phishing message (restorable)
    block_sender = "block_sender"  # block one sender address (restorable)
    block_domain = "block_domain"  # block a whole domain (broad blast)


class Reversibility(StrEnum):
    """How cheaply a wrong action can be undone (Phase 9 autonomy classification)."""

    reversible = (
        "reversible"  # instantly restorable, low harm in the gap (block IP, revoke session)
    )
    disruptive = "disruptive"  # restorable but high harm before a human notices (isolate host)


class BlastRadius(StrEnum):
    """Scope of who/what is affected if the action is wrong."""

    low = "low"
    medium = "medium"
    high = "high"


class ActionStatus(StrEnum):
    recommended = "recommended"  # produced by the engine
    pending_approval = "pending_approval"  # awaiting a human decision
    approved = "approved"  # a human approved; ready to execute
    rejected = "rejected"  # a human rejected
    executing = "executing"
    done = "done"
    failed = "failed"
    undone = "undone"  # a completed action that was reversed (Phase 9 undo)


@dataclass(frozen=True)
class ActionSpec:
    """Static facts about an allowlisted action type.

    ``reversibility`` + ``blast_radius`` decide autonomy-eligibility (Phase 9): ONLY a reversible,
    low-blast action can ever be executed autonomously. ``reversible`` (bool) is retained for the
    Phase 8 gate's non-reversible double-confirm rule.
    """

    action_type: ActionType
    reversible: bool
    required_scope: str  # the per-tenant write grant this action needs (least-privilege)
    description: str
    reversibility: Reversibility = Reversibility.disruptive
    blast_radius: BlastRadius = BlastRadius.high

    @property
    def autonomy_eligible(self) -> bool:
        """Eligible for autonomy ONLY if reversible AND low blast radius (CLAUDE.md §1, Phase 9)."""
        return (
            self.reversibility is Reversibility.reversible and self.blast_radius is BlastRadius.low
        )


# The ONLY actions the platform can ever take. Reversible-first: the non-reversible action
# (quarantine_file) requires a second explicit confirmation at approval time (see gate). Autonomy-
# eligibility is the conjunction of reversibility + low blast — disruptive/high-blast actions
# (isolate host, disable user, block domain, quarantine file) are NEVER autonomous by default.
ACTION_CATALOGUE: dict[ActionType, ActionSpec] = {
    ActionType.isolate_host: ActionSpec(
        ActionType.isolate_host,
        True,
        "isolate_host",
        "Network-isolate a host (re-connectable).",
        reversibility=Reversibility.disruptive,  # takes a host offline — high harm in the gap
        blast_radius=BlastRadius.high,
    ),
    ActionType.disable_user: ActionSpec(
        ActionType.disable_user,
        True,
        "disable_user",
        "Disable a user account (re-enableable).",
        reversibility=Reversibility.disruptive,  # locks a person out
        blast_radius=BlastRadius.high,
    ),
    ActionType.block_ip: ActionSpec(
        ActionType.block_ip,
        True,
        "block_ip",
        "Block an IP at the perimeter (un-blockable).",
        reversibility=Reversibility.reversible,
        blast_radius=BlastRadius.low,
    ),
    ActionType.revoke_session: ActionSpec(
        ActionType.revoke_session,
        True,
        "revoke_session",
        "Revoke active sessions (user re-auths).",
        reversibility=Reversibility.reversible,
        blast_radius=BlastRadius.low,
    ),
    ActionType.quarantine_file: ActionSpec(
        ActionType.quarantine_file,
        False,  # destructive — non-reversible, needs double confirmation
        "quarantine_file",
        "Quarantine a file (NON-reversible).",
        reversibility=Reversibility.disruptive,
        blast_radius=BlastRadius.high,
    ),
    ActionType.quarantine_email: ActionSpec(
        ActionType.quarantine_email,
        True,
        "quarantine_email",
        "Pull a phishing email from mailboxes (restorable).",
        reversibility=Reversibility.reversible,
        blast_radius=BlastRadius.low,
    ),
    ActionType.block_sender: ActionSpec(
        ActionType.block_sender,
        True,
        "block_sender",
        "Block a single sender address (restorable).",
        reversibility=Reversibility.reversible,
        blast_radius=BlastRadius.low,
    ),
    ActionType.block_domain: ActionSpec(
        ActionType.block_domain,
        True,
        "block_domain",
        "Block an entire sender domain (broad blast).",
        reversibility=Reversibility.disruptive,  # blocks every address at the domain
        blast_radius=BlastRadius.high,
    ),
}


class ResponseAction(BaseModel):
    """A recommended containment action. It executes ONLY after human approval (CLAUDE.md §1)."""

    id: UUID = Field(default_factory=uuid4)
    case_id: UUID
    tenant_id: str
    type: ActionType
    target_entity: str
    source: str | None = None  # which tool the write connector acts through (pivot/routing)
    params: dict = Field(default_factory=dict)
    reversible: bool = True
    status: ActionStatus = ActionStatus.pending_approval

    recommended_by: str = "engine:deterministic"  # NEVER a human; the engine only recommends
    requested_at: datetime = Field(default_factory=utcnow)
    decided_by: str | None = None  # the HUMAN principal who approved/rejected
    decided_at: datetime | None = None
    executed_at: datetime | None = None
    result: dict | None = None
    reason: str | None = None  # rejection reason / failure detail

    # Phase 9 autonomy: True only if executed autonomously (under a client pre-authorisation +
    # all rails). The human-gated default leaves this False.
    autonomous: bool = False
    undone_at: datetime | None = None

    def spec(self) -> ActionSpec:
        return ACTION_CATALOGUE[self.type]


def _dedup_key(action_type: ActionType, target: str) -> tuple[str, str]:
    return (action_type.value, target.strip().lower())


def recommend_actions(case: Case) -> list[ResponseAction]:
    """Propose allowlisted containment actions from the case's entities/indicators (no LLM).

    Recommendations only — nothing is executed. Mapping is deterministic and explainable:
    host→isolate_host, account/identity→revoke_session, external IP→block_ip, file/hash→quarantine.
    """
    source = case.source_refs[0].source if case.source_refs else None
    proposals: list[ResponseAction] = []
    seen: set[tuple[str, str]] = set()

    def add(action_type: ActionType, target: str, params: dict | None = None) -> None:
        target = target.strip()
        if not target:
            return
        key = _dedup_key(action_type, target)
        if key in seen:
            return
        seen.add(key)
        spec = ACTION_CATALOGUE[action_type]
        proposals.append(
            ResponseAction(
                case_id=case.id,
                tenant_id=case.tenant_id,
                type=action_type,
                target_entity=target,
                source=source,
                params=params or {},
                reversible=spec.reversible,
                status=ActionStatus.pending_approval,
            )
        )

    for entity in case.entities:
        if entity.type is EntityType.host:
            add(ActionType.isolate_host, entity.value)
        elif entity.type in (EntityType.account, EntityType.identity):
            add(ActionType.revoke_session, entity.value)

    for indicator in case.indicators:
        if indicator.type in (IndicatorType.ipv4, IndicatorType.ipv6):
            add(ActionType.block_ip, indicator.value)
        elif indicator.type in (IndicatorType.md5, IndicatorType.sha1, IndicatorType.sha256):
            add(ActionType.quarantine_file, indicator.value, {"hash_type": indicator.type.value})
        elif indicator.type is IndicatorType.email:
            add(ActionType.block_sender, indicator.value)
        elif indicator.type is IndicatorType.domain:
            add(ActionType.block_domain, indicator.value)

    return proposals
