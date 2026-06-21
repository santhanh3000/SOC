"""Response/SOAR through the authenticated API (Phase 8) — human-gated, default-deny, audited.

Replay mode: the write connector SIMULATES the action (no real environment is ever touched).
"""

from __future__ import annotations

import pytest

from core.config import get_settings
from core.respond.actions import ActionType, ResponseAction
from core.schema import Case, Entity, EntityType, Priority, Severity, TriageVerdict
from db.repository import (
    fetch_audit,
    get_response_action,
    save_case,
    save_response_action,
    set_write_grant,
)

pytestmark = pytest.mark.db


@pytest.fixture
def replay(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _seed_action(
    tenant: str = "tenant-a",
    *,
    action_type: ActionType = ActionType.isolate_host,
    reversible: bool = True,
) -> ResponseAction:
    case = Case(
        tenant_id=tenant,
        title="Suspicious host",
        severity=Severity.high,
        priority=Priority.p2,
        entities=[Entity(type=EntityType.host, value="host-7")],
        triage=TriageVerdict(
            severity=Severity.high, priority=Priority.p2, score=50.0, dedup_key="dk-1"
        ),
    )
    save_case(case)
    action = ResponseAction(
        case_id=case.id,
        tenant_id=tenant,
        type=action_type,
        target_entity="host-7",
        source="azure_sentinel",
        reversible=reversible,
    )
    save_response_action(action)
    return action


def _approve(api_client, action_id, headers, *, tenant="tenant-a", confirm=False):
    return api_client.post(
        f"/v1/actions/{action_id}/approve",
        params={"tenant_id": tenant},
        json={"confirm": confirm},
        headers=headers,
    )


def test_action_executes_only_after_human_approval(
    replay, api_client, db, seed_tenants, auth_headers
):
    action = _seed_action()
    set_write_grant("tenant-a", ActionType.isolate_host.value, True)

    response = _approve(api_client, action.id, auth_headers(role="operator", subject="op-1"))
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["result"]["simulated"] is True  # replay: simulated, never a real action

    stored = get_response_action("tenant-a", action.id)
    assert stored.status.value == "done"
    actions_audited = {row["action"] for row in fetch_audit("tenant-a")}
    assert {"action_approved", "action_executed"} <= actions_audited


def test_execution_is_default_deny_without_grant(
    replay, api_client, db, seed_tenants, auth_headers
):
    action = _seed_action()  # no write grant set
    response = _approve(api_client, action.id, auth_headers(role="operator"))
    assert response.status_code == 403  # execution refused — no write scope
    # The action was approved (human authority) but never executed (capability denied).
    assert get_response_action("tenant-a", action.id).status.value == "approved"


def test_read_only_client_cannot_approve(replay, api_client, db, seed_tenants, auth_headers):
    action = _seed_action()
    set_write_grant("tenant-a", ActionType.isolate_host.value, True)
    response = _approve(
        api_client, action.id, auth_headers(role="client", tenant_id="tenant-a"), tenant="tenant-a"
    )
    assert response.status_code == 403


def test_client_approver_can_approve_reversible(replay, api_client, db, seed_tenants, auth_headers):
    action = _seed_action()
    set_write_grant("tenant-a", ActionType.isolate_host.value, True)
    response = api_client.post(
        f"/v1/actions/{action.id}/approve",
        json={"confirm": False},
        headers=auth_headers(role="client_approver", tenant_id="tenant-a"),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_kill_switch_halts_execution(
    replay, api_client, db, seed_tenants, auth_headers, monkeypatch
):
    action = _seed_action()
    set_write_grant("tenant-a", ActionType.isolate_host.value, True)
    monkeypatch.setenv("RESPONSE_KILL_SWITCH", "true")
    get_settings.cache_clear()

    response = _approve(api_client, action.id, auth_headers(role="operator"))
    assert response.status_code == 503  # execution globally halted
    assert get_response_action("tenant-a", action.id).status.value == "approved"


def test_double_approve_is_idempotent(replay, api_client, db, seed_tenants, auth_headers):
    action = _seed_action()
    set_write_grant("tenant-a", ActionType.isolate_host.value, True)
    headers = auth_headers(role="operator")
    assert _approve(api_client, action.id, headers).status_code == 200
    # The action is now done; a second approval is refused, not re-executed.
    assert _approve(api_client, action.id, headers).status_code == 409


def test_grants_admin_is_operator_only(api_client, db, seed_tenants, auth_headers):
    op = auth_headers(role="operator")
    # default deny: every action type starts false
    grants = api_client.get("/v1/tenants/tenant-a/response-grants", headers=op).json()
    assert grants["grants"]["isolate_host"] is False
    # operator grants one scope
    updated = api_client.put(
        "/v1/tenants/tenant-a/response-grants",
        json={"action_type": "isolate_host", "granted": True},
        headers=op,
    ).json()
    assert updated["grants"]["isolate_host"] is True
    # a client cannot read or change grants
    client = auth_headers(role="client", tenant_id="tenant-a")
    assert api_client.get("/v1/tenants/tenant-a/response-grants", headers=client).status_code == 403
