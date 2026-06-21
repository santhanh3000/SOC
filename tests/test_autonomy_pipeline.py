"""Autonomy through the live pipeline (Phase 9) — DB-backed, master switch flipped on in-test.

Autonomy is OFF by default everywhere; here we set AUTONOMY_ENABLED=true for the test process only,
to prove the wired path: a confirmed-TP, high-confidence, pre-authorised, reversible action
auto-executes (simulated in replay), notifies + audits, and is undo-able — while the rails
(critical asset, kill-switch, no pre-auth, disruptive) hold through the real pipeline.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from core.config import get_settings
from core.respond.actions import ActionStatus, ActionType
from core.respond.executor import resolve_responder, undo_action
from core.schema import (
    Case,
    Indicator,
    IndicatorType,
    Priority,
    Severity,
    SourceRef,
    TriageVerdict,
)
from core.triage.engine import _recommend_and_maybe_autonomous
from db.repository import (
    add_critical_asset,
    fetch_audit,
    get_actions_for_case,
    record_audit,
    save_case,
    set_autonomy_grant,
    set_write_grant,
)

pytestmark = pytest.mark.db

TENANT = "tenant-a"


@pytest.fixture
def autonomy_on(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    monkeypatch.setenv("AUTONOMY_ENABLED", "true")
    monkeypatch.setenv("AUTONOMY_CONFIDENCE_FLOOR", "0.9")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _confirmed_tp_case(*, target_ip: str = "203.0.113.5", confidence: float = 0.99) -> Case:
    """A confirmed-TP, high-confidence case with a reversible (block_ip) action available."""
    case = Case(
        tenant_id=TENANT,
        title="Confident malicious IP",
        severity=Severity.high,
        priority=Priority.p2,
        alert_ids=[uuid4()],
        # A source is needed so a write connector resolves; AWS supports block_ip.
        source_refs=[SourceRef(source="aws_securityhub", source_alert_id="SA-1")],
        indicators=[Indicator(type=IndicatorType.ipv4, value=target_ip)],
        triage=TriageVerdict(
            severity=Severity.high,
            priority=Priority.p2,
            score=60.0,
            dedup_key=f"dk-{target_ip}",
            is_true_positive=True,  # only the LLM tier sets this; we simulate a confident TP
            confidence=confidence,
        ),
    )
    save_case(case)
    return case


def _preauthorise(action_type: ActionType = ActionType.block_ip) -> None:
    set_autonomy_grant(TENANT, action_type.value, mode="auto_notify", authorized_by="ciso")
    set_write_grant(TENANT, action_type.value, True)  # write scope is a separate grant


def test_autonomous_execution_happy_path(autonomy_on, db, seed_tenants):
    case = _confirmed_tp_case()
    _preauthorise()

    recommended, auto = _recommend_and_maybe_autonomous(TENANT, [case], audit=record_audit)
    assert recommended >= 1
    assert auto == 1  # the block_ip action auto-executed (simulated)

    actions = get_actions_for_case(TENANT, case.id)
    block = next(a for a in actions if a.type is ActionType.block_ip)
    assert block.status is ActionStatus.done
    assert block.autonomous is True
    assert block.result and block.result.get("simulated") is True
    assert block.decided_by and block.decided_by.startswith("autonomy:")

    audited = {row["action"] for row in fetch_audit(TENANT)}
    assert {"autonomy_decision", "autonomous_executed"} <= audited


def test_undo_reverses_an_autonomous_action(autonomy_on, db, seed_tenants):
    case = _confirmed_tp_case()
    _preauthorise()
    _recommend_and_maybe_autonomous(TENANT, [case], audit=record_audit)
    block = next(a for a in get_actions_for_case(TENANT, case.id) if a.type is ActionType.block_ip)
    undone = undo_action(block, connector=resolve_responder(block.source))
    assert undone.status is ActionStatus.undone
    assert undone.undone_at is not None


def test_critical_asset_blocks_autonomy_through_the_pipeline(autonomy_on, db, seed_tenants):
    case = _confirmed_tp_case(target_ip="203.0.113.9")
    _preauthorise()
    add_critical_asset(TENANT, "203.0.113.9", note="payment gateway IP")

    recommended, auto = _recommend_and_maybe_autonomous(TENANT, [case], audit=record_audit)
    assert recommended >= 1 and auto == 0  # blocked by the critical-asset rail
    block = next(a for a in get_actions_for_case(TENANT, case.id) if a.type is ActionType.block_ip)
    assert block.status is ActionStatus.pending_approval  # fell back to the human gate
    decisions = [row for row in fetch_audit(TENANT) if row["action"] == "autonomy_decision"]
    assert any(d["detail"].get("rail") == "critical_asset" for d in decisions)


def test_no_preauthorisation_means_recommend_only(autonomy_on, db, seed_tenants):
    case = _confirmed_tp_case()
    # write scope granted but NO autonomy pre-authorisation → never auto-acts.
    set_write_grant(TENANT, ActionType.block_ip.value, True)

    recommended, auto = _recommend_and_maybe_autonomous(TENANT, [case], audit=record_audit)
    assert recommended >= 1 and auto == 0
    block = next(a for a in get_actions_for_case(TENANT, case.id) if a.type is ActionType.block_ip)
    assert block.status is ActionStatus.pending_approval


def test_kill_switch_halts_autonomy_through_the_pipeline(
    autonomy_on, db, seed_tenants, monkeypatch
):
    case = _confirmed_tp_case()
    _preauthorise()
    monkeypatch.setenv("RESPONSE_KILL_SWITCH", "true")
    get_settings.cache_clear()

    recommended, auto = _recommend_and_maybe_autonomous(TENANT, [case], audit=record_audit)
    assert recommended >= 1 and auto == 0  # kill-switch stopped execution; recommendations flow


def test_default_pipeline_never_auto_acts(db, seed_tenants, monkeypatch):
    """With the master switch OFF (the default), a confident-TP pre-authorised case still does not
    auto-act — autonomy is off by default."""
    monkeypatch.setenv("REPLAY_MODE", "true")
    monkeypatch.delenv("AUTONOMY_ENABLED", raising=False)
    get_settings.cache_clear()
    case = _confirmed_tp_case()
    _preauthorise()
    recommended, auto = _recommend_and_maybe_autonomous(TENANT, [case], audit=record_audit)
    assert recommended >= 1 and auto == 0
    get_settings.cache_clear()
