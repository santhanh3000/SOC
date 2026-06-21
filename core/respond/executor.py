"""Execution of an APPROVED containment action (Phase 8). Separate from the approval gate.

By the time anything here runs, a human has already approved (``core.respond.gate``). Execution adds
the *capability* checks that approval deliberately does not: the tenant's per-action **write grant**
(default-deny), the global **kill-switch**, **idempotency** (never double-act), and **safe failure**
(a failed action is recorded, never silently retried). Reversible actions carry a recorded undo path
from the connector (CLAUDE.md §7).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from core.respond.actions import ActionStatus, ActionType, ResponseAction
from core.respond.gate import InvalidActionState


class ExecutionDenied(Exception):
    """Execution refused for a capability reason (no write grant / unsupported), not a failure."""


class ExecutionHalted(Exception):
    """The kill-switch is engaged; execution is globally disabled (recommendations still flow)."""


@runtime_checkable
class ResponseConnector(Protocol):
    source: str

    def supports(self, action_type: ActionType) -> bool: ...

    def execute(self, action: ResponseAction) -> dict: ...

    def undo(self, action: ResponseAction) -> dict: ...


def resolve_responder(source: str | None) -> ResponseConnector | None:
    """Map a source to its write connector (lazy import; mirrors the read-connector factory)."""
    if source == "azure_sentinel":
        from connectors.sentinel.respond import SentinelResponder

        return SentinelResponder.from_settings()
    if source == "aws_securityhub":
        from connectors.aws_securityhub.respond import AwsResponder

        return AwsResponder.from_settings()
    return None


def execute_action(
    action: ResponseAction,
    *,
    connector: ResponseConnector | None,
    has_grant: bool,
    kill_switch: bool,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> ResponseAction:
    """Execute an approved action. Returns the updated action (done/failed); raises on refusal.

    Idempotent: a re-submitted action that already executed is returned unchanged (no double-act).
    """
    # Idempotency: never act twice. An already-acting/acted action is a no-op.
    if action.status in (ActionStatus.executing, ActionStatus.done):
        return action
    if action.status is not ActionStatus.approved:
        raise InvalidActionState(f"action is {action.status}, not approved for execution")

    # Global safety override: nothing executes while the kill-switch is engaged.
    if kill_switch:
        raise ExecutionHalted("response execution is disabled by the kill-switch")

    # Write scope is default-deny and per-action: a tenant without the grant can recommend/approve
    # but never execute.
    if not has_grant:
        raise ExecutionDenied(f"write scope not granted for {action.type.value}")
    if connector is None or not connector.supports(action.type):
        raise ExecutionDenied(f"no write connector supports {action.type.value}")

    timestamp = now()
    try:
        result = connector.execute(action)
    except Exception as exc:  # safe failure: record it, never silently retry a containment action
        return action.model_copy(
            update={
                "status": ActionStatus.failed,
                "reason": f"execution failed: {exc}",
                "executed_at": timestamp,
            }
        )
    return action.model_copy(
        update={"status": ActionStatus.done, "result": result, "executed_at": timestamp}
    )


def execute_autonomous(
    action: ResponseAction,
    *,
    decided_by: str,
    connector: ResponseConnector | None,
    has_grant: bool,
    kill_switch: bool,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> ResponseAction:
    """Execute an action AUTONOMOUSLY under a client pre-authorisation (Phase 9).

    The "approver" is the client's prior human pre-authorisation (``decided_by`` records who granted
    it) — NOT the AI. This bypasses the interactive human gate but goes through the SAME executor
    rails (write grant, kill-switch, idempotency, safe-fail). The decision to call this is made by
    ``decide_autonomy``, which is rail-guarded; this function just performs the approved-by-grant
    execution and marks the action ``autonomous``.
    """
    approved = action.model_copy(
        update={
            "status": ActionStatus.approved,
            "autonomous": True,
            "decided_by": decided_by,
            "decided_at": now(),
        }
    )
    return execute_action(
        approved, connector=connector, has_grant=has_grant, kill_switch=kill_switch, now=now
    )


def undo_action(
    action: ResponseAction,
    *,
    connector: ResponseConnector | None,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> ResponseAction:
    """Reverse a completed action via the connector's recorded undo path (Phase 9).

    Idempotent (an already-undone action is a no-op). Undo is intentionally NOT blocked by the
    kill-switch — halting response must never trap a client in a containment they want lifted.
    """
    if action.status is ActionStatus.undone:
        return action
    if action.status is not ActionStatus.done:
        raise InvalidActionState(f"action is {action.status}, only a done action can be undone")
    if connector is None or not connector.supports(action.type):
        raise ExecutionDenied(f"no write connector supports undo of {action.type.value}")
    timestamp = now()
    try:
        result = connector.undo(action)
    except Exception as exc:  # safe failure — record, never silently retry
        return action.model_copy(
            update={"status": ActionStatus.failed, "reason": f"undo failed: {exc}"}
        )
    return action.model_copy(
        update={"status": ActionStatus.undone, "result": result, "undone_at": timestamp}
    )
