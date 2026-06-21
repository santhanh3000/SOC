"""The human approval gate (Phase 8) — the hard safety boundary, NON-NEGOTIABLE (CLAUDE.md §1, §7).

A containment action moves toward execution ONLY when an authenticated **human** with an authorised
role approves it through the API. Enforced here, in code:

* the AI/engine can recommend but can **never** approve (separation of authority);
* untrusted alert/investigation content can never reach this function — approval is only ever an
  explicit, authenticated API call by a human principal;
* non-reversible actions require a second, explicit confirmation;
* a per-tenant policy decides which roles may approve which action types (default: conservative —
  client approvers may approve reversible actions only; operators may approve any).

The gate authorises; it does not execute. Execution (write-scope grant + kill-switch + idempotency)
is the executor's separate responsibility, so approval authority and write capability never collapse
into one step.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from core.respond.actions import ActionStatus, ActionType, ResponseAction

# Roles permitted to make an approval decision at all. Read-only clients are deliberately excluded.
APPROVER_ROLES = frozenset({"operator", "client_approver"})

# Subjects that must NEVER be accepted as an approver — the engine's own recommender identities.
_NON_HUMAN_SUBJECTS = frozenset({"engine", "engine:deterministic", "judgement", "report", "system"})

_DECIDABLE = frozenset({ActionStatus.recommended, ActionStatus.pending_approval})


class GateError(Exception):
    """Base class for approval-gate refusals."""


class ApprovalDenied(GateError):
    """The principal is not allowed to approve/reject this action."""


class ConfirmationRequired(GateError):
    """A non-reversible action needs an explicit second confirmation."""


class InvalidActionState(GateError):
    """The action is not in a state where it can be approved/rejected."""


@dataclass(frozen=True)
class Approver:
    """The human making the decision. Built by the API from the authenticated principal ONLY."""

    subject: str
    role: str
    is_human: bool = True


@dataclass(frozen=True)
class ApprovalPolicy:
    """Per-tenant policy for who may approve what. Default is conservative."""

    # action types a client_approver may approve (operators may approve anything allowlisted).
    client_approver_allowed: frozenset[ActionType] = frozenset(
        {
            ActionType.isolate_host,
            ActionType.disable_user,
            ActionType.block_ip,
            ActionType.revoke_session,
        }
    )

    def can_approve(self, role: str, action: ResponseAction) -> bool:
        if role == "operator":
            return True
        if role == "client_approver":
            # never non-reversible, and only the explicitly allowed types
            return action.reversible and action.type in self.client_approver_allowed
        return False


DEFAULT_POLICY = ApprovalPolicy()


def _now() -> datetime:
    return datetime.now(UTC)


def _ensure_human_authorised(approver: Approver, action: ResponseAction) -> None:
    # 1) The AI can NEVER approve. Reject any non-human or engine-identity approver outright.
    if not approver.is_human:
        raise ApprovalDenied("approvals require a human principal; the AI cannot approve")
    subject = (approver.subject or "").strip().lower()
    if not subject or subject in _NON_HUMAN_SUBJECTS:
        raise ApprovalDenied("invalid or non-human approver identity")
    # 2) Separation of authority: the recommender can never also be the approver.
    if subject == (action.recommended_by or "").strip().lower():
        raise ApprovalDenied("the recommender cannot approve its own recommendation")
    # 3) Role must be an authorised approver role (read-only clients excluded).
    if approver.role not in APPROVER_ROLES:
        raise ApprovalDenied(f"role {approver.role!r} may not approve actions")


def approve(
    action: ResponseAction,
    *,
    approver: Approver,
    confirm: bool = False,
    policy: ApprovalPolicy = DEFAULT_POLICY,
) -> ResponseAction:
    """Authorise an action for execution. Raises on any policy/safety violation.

    Returns a copy with status ``approved`` and the human decider recorded. Does NOT execute.
    """
    if action.status not in _DECIDABLE:
        raise InvalidActionState(f"action is {action.status}, not awaiting approval")
    _ensure_human_authorised(approver, action)
    if not policy.can_approve(approver.role, action):
        raise ApprovalDenied(
            f"{approver.role} may not approve {action.type} (policy / non-reversible)"
        )
    if not action.reversible and not confirm:
        raise ConfirmationRequired(
            f"{action.type} is non-reversible and requires an explicit second confirmation"
        )
    return action.model_copy(
        update={
            "status": ActionStatus.approved,
            "decided_by": approver.subject,
            "decided_at": _now(),
        }
    )


def reject(
    action: ResponseAction, *, approver: Approver, reason: str | None = None
) -> ResponseAction:
    """Reject an action. Only authorised humans may reject (read-only clients cannot)."""
    if action.status not in _DECIDABLE:
        raise InvalidActionState(f"action is {action.status}, not awaiting a decision")
    _ensure_human_authorised(approver, action)
    return action.model_copy(
        update={
            "status": ActionStatus.rejected,
            "decided_by": approver.subject,
            "decided_at": _now(),
            "reason": reason,
        }
    )
