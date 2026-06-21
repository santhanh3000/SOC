"""Outbound email alerts: dispatcher, transport, config, residency, rate-limit/digest, idempotency.

Everything here runs against a CAPTURING transport — no real SMTP/network send ever happens, and no
Anthropic API call is made. The tests assert the safety guarantees the feature must hold: tenant
isolation, residency (default-deny external egress), no-flooding (cap + digest), resilience (retry +
operator alert + never crash/lose the case), idempotency, and that an email carries only the one
tenant's case with no secrets.
"""

from __future__ import annotations

from uuid import uuid4

import psycopg
import pytest

from core.config import get_settings
from core.email import dispatch
from core.email.config import (
    EmailConfigError,
    from_row,
    validate_update,
)
from core.email.dispatch import dispatch_for_cases
from core.email.transport import (
    CapturingTransport,
    EmailTransportUnavailable,
    SmtpTransport,
    resolve_transport,
    transport_destination,
)
from core.judgement.base import DataDestination
from core.schema import Case, Priority, Report, Severity, TriageVerdict
from core.schema.case import (
    EvidenceItem,
    InvestigationTimelineEvent,
    RecommendedAction,
    SourceRef,
)
from db import repository


def NO_SLEEP(_seconds: float) -> None:  # keep bounded-retry tests instant (no real backoff wait)
    return None


def _make_case(
    tenant_id: str,
    *,
    severity: Severity = Severity.high,
    title: str = "Unfamiliar sign-in for admin",
    dedup_key: str | None = None,
    exec_summary: str = "An administrator signed in from an unfamiliar location.",
) -> Case:
    cid = uuid4()
    report = Report(
        case_id=cid,
        tenant_id=tenant_id,
        severity=severity,
        priority=Priority.p1,
        confidence=0.7,
        executive_summary=exec_summary,
        technical_summary="Sign-in from a new ASN; MFA was satisfied.",
        timeline=[
            InvestigationTimelineEvent(
                what="Interactive sign-in", entity="admin@contoso.com", source_id="S-1"
            )
        ],
        evidence=[
            EvidenceItem(ref="E1", tool="sentinel", summary="SigninLogs row", source_ref="aad:1")
        ],
        recommended_actions=[
            RecommendedAction(action="Reset the admin credential", requires_approval=True)
        ],
        affected_entities=["admin@contoso.com"],
    )
    return Case(
        id=cid,
        tenant_id=tenant_id,
        title=title,
        severity=severity,
        priority=Priority.p1,
        triage=TriageVerdict(
            severity=severity, priority=Priority.p1, score=70.0, dedup_key=dedup_key or f"dk-{cid}"
        ),
        source_refs=[SourceRef(source="azure_sentinel", source_alert_id="abc123")],
        report=report,
    )


def _configure_email(
    tenant_id: str,
    *,
    service_desk: str | None = "desk@acme.test",
    service_desk_enabled: bool = True,
    staff: list[str] | None = None,
    staff_enabled: bool = True,
    threshold: str = "high",
    allow_external_egress: bool = True,
    transport: str = "mock",
    max_per_hour: int = 20,
    digest_threshold: int = 5,
) -> None:
    repository.set_email_config(
        tenant_id,
        service_desk_email=service_desk,
        service_desk_enabled=service_desk_enabled,
        soc_staff_emails=staff if staff is not None else ["soc@acme.test"],
        staff_enabled=staff_enabled,
        severity_threshold=threshold,
        transport=transport,
        allow_external_egress=allow_external_egress,
        max_emails_per_hour=max_per_hour,
        digest_threshold=digest_threshold,
    )


@pytest.fixture
def email_enabled(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("EMAIL_ENABLED", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


# --- Transport (no DB, no network) --------------------------------------------------------------


def test_replay_mode_always_captures_no_real_send(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    get_settings.cache_clear()
    # Even when 'smtp' is requested, replay yields a capturing transport — never a live relay.
    transport = resolve_transport("smtp")
    assert isinstance(transport, CapturingTransport)


def test_smtp_transport_fails_closed_when_unconfigured(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("EMAIL_SMTP_HOST", raising=False)
    monkeypatch.delenv("EMAIL_FROM", raising=False)
    get_settings.cache_clear()
    with pytest.raises(EmailTransportUnavailable):
        SmtpTransport.from_settings()


def test_transport_destination_is_external_email_relay():
    assert transport_destination("smtp") is DataDestination.email_relay
    assert transport_destination("mock") is DataDestination.email_relay


# --- Config + validation + RLS isolation --------------------------------------------------------


def test_config_roundtrip(db: str, seed_tenants: list[str]):
    _configure_email("tenant-a", threshold="medium", staff=["a@x.test", "b@x.test"])
    cfg = from_row("tenant-a", repository.get_email_config("tenant-a"))
    assert cfg.service_desk_email == "desk@acme.test"
    assert cfg.service_desk_enabled is True
    assert cfg.soc_staff_emails == ("a@x.test", "b@x.test")
    assert cfg.severity_threshold is Severity.medium
    assert cfg.allow_external_egress is True


def test_validate_update_normalises_and_rejects():
    clean = validate_update(
        service_desk_email="  Desk@Acme.TEST ",
        soc_staff_emails=["A@x.test", "a@x.test", "b@x.test"],
        severity_threshold="critical",
        max_emails_per_hour=10,
        digest_threshold=3,
    )
    assert clean["service_desk_email"] == "desk@acme.test"
    assert clean["soc_staff_emails"] == ["a@x.test", "b@x.test"]  # lowercased + de-duped
    assert clean["severity_threshold"] == "critical"
    for bad in ("not-an-email", "a@b", "a b@c.test"):
        with pytest.raises(EmailConfigError):
            validate_update(
                service_desk_email=bad,
                soc_staff_emails=None,
                severity_threshold=None,
                max_emails_per_hour=None,
                digest_threshold=None,
            )
    with pytest.raises(EmailConfigError):
        validate_update(
            service_desk_email=None,
            soc_staff_emails=None,
            severity_threshold="screaming",
            max_emails_per_hour=None,
            digest_threshold=None,
        )
    with pytest.raises(EmailConfigError):
        validate_update(
            service_desk_email=None,
            soc_staff_emails=None,
            severity_threshold=None,
            max_emails_per_hour=0,
            digest_threshold=None,
        )


def test_config_is_tenant_isolated(db: str, seed_tenants: list[str]):
    _configure_email("tenant-a")
    # tenant-b has no config of its own and cannot see tenant-a's (RLS-scoped read).
    assert repository.get_email_config("tenant-b") is None
    assert repository.get_email_config("tenant-a") is not None
    # Defence-in-depth: directly under tenant-b's RLS context, tenant-a's row is invisible.
    with psycopg.connect(db) as conn, conn.cursor() as cur:
        cur.execute("set role aisoc_app")  # the least-privilege app role (RLS is FORCEd)
        cur.execute("select set_config('app.current_tenant', 'tenant-b', false)")
        cur.execute("select count(*) from tenant_email_config")
        assert cur.fetchone()[0] == 0


# --- Triggering / gating ------------------------------------------------------------------------


def test_dispatch_noop_when_globally_disabled(db: str, seed_tenants: list[str]):
    # EMAIL_ENABLED is not set -> master gate off -> nothing happens, no transport needed.
    _configure_email("tenant-a")
    transport = CapturingTransport()
    result = dispatch_for_cases(
        "tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP
    )
    assert result.reason == "disabled"
    assert transport.sent == []


def test_dispatch_sends_nothing_below_threshold(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a", threshold="critical")
    transport = CapturingTransport()
    result = dispatch_for_cases(
        "tenant-a",
        [_make_case("tenant-a", severity=Severity.high)],
        transport=transport,
        sleep=NO_SLEEP,
    )
    assert result.reason == "below_threshold"
    assert transport.sent == []


def test_dispatch_sends_nothing_when_channels_off(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a", service_desk_enabled=False, staff_enabled=False)
    transport = CapturingTransport()
    result = dispatch_for_cases(
        "tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP
    )
    assert result.reason == "no_recipients"
    assert transport.sent == []


def test_dispatch_sends_to_enabled_channels(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a")  # both channels on, egress granted
    transport = CapturingTransport()
    result = dispatch_for_cases(
        "tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP
    )
    assert result.sent == 2  # service desk + staff
    recipients = {m.to for m in transport.sent}
    assert recipients == {"desk@acme.test", "soc@acme.test"}
    ledger = repository.list_email_ledger("tenant-a")
    assert sorted(r["status"] for r in ledger) == ["sent", "sent"]
    audit = {row["action"] for row in repository.fetch_audit("tenant-a")}
    assert "email_sent" in audit


# --- Content: only this tenant, variants, no secrets --------------------------------------------


def test_email_contains_only_this_tenant_and_no_secrets(
    db: str, seed_tenants: list[str], email_enabled
):
    _configure_email("tenant-a")
    other = _make_case("tenant-b", title="TENANT-B SECRET INCIDENT")
    transport = CapturingTransport()
    dispatch_for_cases("tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP)
    blob = "\n".join(m.subject + m.text_body + (m.html_body or "") for m in transport.sent)
    assert "Unfamiliar sign-in for admin" in blob
    assert "An administrator signed in" in blob
    assert "human approval" in blob  # the recommended-actions safety note
    assert other.title not in blob  # never another tenant's data
    assert "BEGIN" not in blob and "PRIVATE KEY" not in blob


def test_service_desk_and_staff_variants_differ(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a")
    transport = CapturingTransport()
    dispatch_for_cases("tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP)
    by_to = {m.to: m for m in transport.sent}
    sd, staff = by_to["desk@acme.test"], by_to["soc@acme.test"]
    assert sd.subject.startswith("[OwlSOC][HIGH]")  # severity up front for ticket routing
    assert "KEY TIMELINE" not in sd.text_body  # service desk is concise
    assert "KEY TIMELINE" in staff.text_body  # staff is richer


# --- Residency (default-deny external egress) ---------------------------------------------------


def test_external_egress_blocked_without_grant(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a", allow_external_egress=False)  # residency: not granted
    transport = CapturingTransport()
    result = dispatch_for_cases(
        "tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP
    )
    assert transport.sent == []  # NOTHING leaves
    assert result.blocked > 0 and result.sent == 0
    ledger = repository.list_email_ledger("tenant-a")
    assert all(r["status"] == "blocked" for r in ledger) and ledger
    audit = {row["action"] for row in repository.fetch_audit("tenant-a")}
    assert "email_residency_blocked" in audit


# --- Idempotency --------------------------------------------------------------------------------


def test_idempotent_no_duplicate_on_redispatch(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a", staff_enabled=False)  # one channel keeps the assertion simple
    case = _make_case("tenant-a", dedup_key="stable-finding")
    transport = CapturingTransport()
    first = dispatch_for_cases("tenant-a", [case], transport=transport, sleep=NO_SLEEP)
    second = dispatch_for_cases("tenant-a", [case], transport=transport, sleep=NO_SLEEP)
    assert first.sent == 1
    assert second.sent == 0 and second.skipped == 1  # the re-run sends nothing
    assert len(transport.sent) == 1  # exactly one email ever left
    ledger = repository.list_email_ledger("tenant-a")
    assert len(ledger) == 1 and ledger[0]["status"] == "sent"


def test_claim_email_send_has_a_single_owner(db: str, seed_tenants: list[str]):
    # The race fix: only ONE caller may ever own a send slot. A second claim on a still-pending row
    # does NOT win (the old bug let it proceed and double-send under concurrency).
    def _claim():
        return repository.claim_email_send(
            "tenant-a",
            "k",
            channel="soc_staff",
            recipient="a@x.test",
            severity="high",
            case_count=1,
        )

    id1, owns1 = _claim()
    id2, owns2 = _claim()
    assert owns1 is True and owns2 is False and id1 == id2  # pending row is not re-claimable
    # A delivered row is never re-claimed (no re-send).
    repository.finalize_email_send("tenant-a", id1, status="sent", attempts=1, sent=True)
    _, owns3 = _claim()
    assert owns3 is False
    # A FAILED send may be reclaimed for retry — exactly once.
    repository.finalize_email_send("tenant-a", id1, status="failed", attempts=1, error="boom")
    _, owns4 = _claim()
    _, owns5 = _claim()
    assert owns4 is True and owns5 is False  # one retrier wins, the next is locked out


def test_multiple_recipients_do_not_flood_the_cap(db: str, seed_tenants: list[str], email_enabled):
    # 2 staff recipients × 3 cases would be 6 per-case emails > the cap of 4 — it must collapse to a
    # digest (one per recipient), not flood. This is the recipient-multiplier bug the review caught.
    _configure_email(
        "tenant-a",
        service_desk_enabled=False,
        staff=["a@x.test", "b@x.test"],
        max_per_hour=4,
        digest_threshold=100,
    )
    cases = [_make_case("tenant-a", dedup_key=f"dk-{i}") for i in range(3)]
    transport = CapturingTransport()
    result = dispatch_for_cases("tenant-a", cases, transport=transport, sleep=NO_SLEEP)
    assert result.digested == 2 and result.sent == 0  # one digest per recipient, not 6 emails
    assert len(transport.sent) == 2


def test_subject_is_header_injection_safe(db: str, seed_tenants: list[str], email_enabled):
    # Untrusted alert content flows into the subject (case.title). A CRLF must never split a header.
    _configure_email("tenant-a", service_desk_enabled=False)
    case = _make_case("tenant-a", title="Breach\r\nBcc: attacker@evil.test")
    transport = CapturingTransport()
    dispatch_for_cases("tenant-a", [case], transport=transport, sleep=NO_SLEEP)
    assert transport.sent, "an email should have been sent"
    subject = transport.sent[0].subject
    assert "\n" not in subject and "\r" not in subject  # collapsed — no header injection


# --- Resilience: retry, operator alert, never crash ---------------------------------------------


def test_failed_send_retries_surfaces_alert_and_never_crashes(
    db: str, seed_tenants: list[str], email_enabled
):
    _configure_email("tenant-a", staff_enabled=False)
    transport = CapturingTransport(fail_times=99)  # a hard-down relay
    result = dispatch_for_cases(
        "tenant-a", [_make_case("tenant-a")], transport=transport, sleep=NO_SLEEP
    )
    assert result.failed == 1 and result.sent == 0
    assert transport.sent == []  # nothing delivered
    ledger = repository.list_email_ledger("tenant-a")
    assert ledger[0]["status"] == "failed"
    assert ledger[0]["attempts"] == 3  # 1 initial + 2 bounded retries
    alerts = {a["kind"] for a in repository.list_operator_alerts()}
    assert "email_delivery_failed" in alerts


# --- No flooding: storm -> digest, and the hourly cap -------------------------------------------


def test_storm_collapses_into_a_single_digest(db: str, seed_tenants: list[str], email_enabled):
    _configure_email("tenant-a", service_desk_enabled=False, digest_threshold=2)
    cases = [_make_case("tenant-a", dedup_key=f"dk-{i}", title=f"Finding {i}") for i in range(5)]
    transport = CapturingTransport()
    result = dispatch_for_cases("tenant-a", cases, transport=transport, sleep=NO_SLEEP)
    assert result.digested == 1 and result.sent == 0
    assert len(transport.sent) == 1  # one digest, not five emails
    assert "5 new security findings" in transport.sent[0].subject
    ledger = repository.list_email_ledger("tenant-a")
    assert ledger[0]["status"] == "digested" and ledger[0]["case_count"] == 5


def test_hourly_cap_overflow_digests_instead_of_flooding(
    db: str, seed_tenants: list[str], email_enabled
):
    # Cap of 1, a big per-case digest threshold: 3 individual sends would breach the cap, so the
    # batch collapses into one digest instead of flooding.
    _configure_email("tenant-a", service_desk_enabled=False, max_per_hour=1, digest_threshold=100)
    cases = [_make_case("tenant-a", dedup_key=f"dk-{i}") for i in range(3)]
    transport = CapturingTransport()
    result = dispatch_for_cases("tenant-a", cases, transport=transport, sleep=NO_SLEEP)
    assert result.digested == 1
    assert len(transport.sent) == 1


# --- Wiring: triage_run invokes dispatch, and it is a no-op when disabled -----------------------


def test_triage_run_invokes_dispatch(db: str, seed_tenants: list[str], monkeypatch):
    calls: list[tuple[str, int]] = []

    def _spy(tenant_id, cases, **kwargs):
        calls.append((tenant_id, len(cases)))
        return dispatch.EmailDispatchResult(reason="spy")

    monkeypatch.setattr(dispatch, "dispatch_for_cases", _spy)
    from core.triage.engine import triage_run

    triage_run("tenant-a")  # no alerts seeded -> empty case list, but dispatch must still be called
    assert calls == [("tenant-a", 0)]
