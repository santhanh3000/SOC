"""The human approval gate + executor safety properties (Phase 8) — pure, no DB, no network.

These encode the NON-NEGOTIABLE rules: the AI can never approve, untrusted/non-human identities are
rejected, non-reversible actions need a second confirmation, and execution is default-deny on the
write grant, halted by the kill-switch, and idempotent (CLAUDE.md §1, §7).
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from core.respond.actions import (
    ActionStatus,
    ActionType,
    ResponseAction,
    recommend_actions,
)
from core.respond.executor import ExecutionDenied, ExecutionHalted, execute_action
from core.respond.gate import (
    ApprovalDenied,
    Approver,
    ConfirmationRequired,
    InvalidActionState,
    approve,
    reject,
)
from core.schema import (
    Case,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Priority,
    Severity,
)


def _action(
    *,
    action_type: ActionType = ActionType.isolate_host,
    reversible: bool = True,
    status: ActionStatus = ActionStatus.pending_approval,
) -> ResponseAction:
    return ResponseAction(
        case_id=uuid4(),
        tenant_id="tenant-a",
        type=action_type,
        target_entity="host-7",
        reversible=reversible,
        status=status,
    )


# --- The gate: who may approve --------------------------------------------------------------------


def test_ai_can_never_approve():
    action = _action()
    with pytest.raises(ApprovalDenied):  # engine identity
        approve(action, approver=Approver("engine:deterministic", "operator", is_human=True))
    with pytest.raises(ApprovalDenied):  # non-human flag
        approve(action, approver=Approver("bot", "operator", is_human=False))


def test_read_only_client_cannot_approve():
    with pytest.raises(ApprovalDenied):
        approve(_action(), approver=Approver("alice", "client"))


def test_operator_approves_reversible_action():
    approved = approve(_action(), approver=Approver("ops", "operator"))
    assert approved.status is ActionStatus.approved
    assert approved.decided_by == "ops"


def test_client_approver_cannot_approve_non_reversible():
    action = _action(action_type=ActionType.quarantine_file, reversible=False)
    with pytest.raises(ApprovalDenied):
        approve(action, approver=Approver("alice", "client_approver"), confirm=True)


def test_non_reversible_requires_explicit_confirmation():
    action = _action(action_type=ActionType.quarantine_file, reversible=False)
    with pytest.raises(ConfirmationRequired):
        approve(action, approver=Approver("ops", "operator"))
    assert approve(action, approver=Approver("ops", "operator"), confirm=True).status is (
        ActionStatus.approved
    )


def test_cannot_approve_an_already_decided_action():
    with pytest.raises(InvalidActionState):
        approve(_action(status=ActionStatus.approved), approver=Approver("ops", "operator"))


def test_reject_requires_authorised_human():
    with pytest.raises(ApprovalDenied):
        reject(_action(), approver=Approver("alice", "client"))
    rejected = reject(_action(), approver=Approver("ops", "operator"), reason="benign")
    assert rejected.status is ActionStatus.rejected
    assert rejected.reason == "benign"


# --- The executor: default-deny write scope, kill-switch, idempotency, safe-fail ----------------


class _MockConnector:
    source = "azure_sentinel"

    def __init__(self) -> None:
        self.calls = 0

    def supports(self, action_type: ActionType) -> bool:
        return True

    def execute(self, action: ResponseAction) -> dict:
        self.calls += 1
        return {"simulated": True}


def _approved() -> ResponseAction:
    return _action(status=ActionStatus.approved)


def test_execution_is_default_deny_without_a_write_grant():
    with pytest.raises(ExecutionDenied):
        execute_action(_approved(), connector=_MockConnector(), has_grant=False, kill_switch=False)


def test_kill_switch_halts_execution():
    with pytest.raises(ExecutionHalted):
        execute_action(_approved(), connector=_MockConnector(), has_grant=True, kill_switch=True)


def test_unapproved_action_cannot_execute():
    with pytest.raises(InvalidActionState):
        execute_action(_action(), connector=_MockConnector(), has_grant=True, kill_switch=False)


def test_execution_runs_once_and_is_idempotent():
    connector = _MockConnector()
    done = execute_action(_approved(), connector=connector, has_grant=True, kill_switch=False)
    assert done.status is ActionStatus.done
    assert connector.calls == 1
    # Re-submitting the executed action does not act again.
    again = execute_action(done, connector=connector, has_grant=True, kill_switch=False)
    assert again.status is ActionStatus.done
    assert connector.calls == 1


def test_execution_failure_is_safe_and_recorded():
    class _Boom:
        source = "azure_sentinel"

        def supports(self, action_type: ActionType) -> bool:
            return True

        def execute(self, action: ResponseAction) -> dict:
            raise RuntimeError("connector down")

    failed = execute_action(_approved(), connector=_Boom(), has_grant=True, kill_switch=False)
    assert failed.status is ActionStatus.failed
    assert "connector down" in (failed.reason or "")


# --- The recommender: deterministic, allowlisted, recommend-only --------------------------------


def test_recommender_maps_entities_and_indicators_to_allowlisted_actions():
    case = Case(
        tenant_id="tenant-a",
        title="case",
        severity=Severity.high,
        priority=Priority.p2,
        entities=[Entity(type=EntityType.host, value="host-7")],
        indicators=[
            Indicator(type=IndicatorType.ipv4, value="203.0.113.5"),
            Indicator(type=IndicatorType.sha256, value="abc123"),
        ],
    )
    actions = recommend_actions(case)
    by_type = {a.type: a for a in actions}
    assert by_type[ActionType.isolate_host].target_entity == "host-7"
    assert by_type[ActionType.block_ip].target_entity == "203.0.113.5"
    # the file action is non-reversible and every recommendation is pending (never auto-approved)
    assert by_type[ActionType.quarantine_file].reversible is False
    assert all(a.status is ActionStatus.pending_approval for a in actions)
