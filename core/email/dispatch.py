"""Dispatch outbound email for finished cases — the safety-critical orchestrator.

Called once per tenant at the end of ``triage_run`` (after reports are persisted). For each
qualifying case it decides whether to email per-case or batch into a digest, claims an idempotent
ledger slot, sends via the tenant's transport with bounded retry, and records the outcome.

Every guarantee is enforced here, and NOTHING here is allowed to raise into the pipeline — a send
problem degrades to a recorded failure + an operator alert; the case always still exists in the
portal (CLAUDE.md §2, §7):

* Master gate — ``settings.email_enabled`` False ⇒ a no-op (existing deployments/tests unaffected).
* Default-deny — no recipients / channel off / below threshold ⇒ nothing sent.
* Residency — outbound to a third-party relay is egress, operator-granted + default-deny
  (``allow_external_egress``); an ungranted external send is BLOCKED + audited, never sent.
* No flooding — a per-tenant hourly cap; overflow / a storm collapses into a single digest.
* Idempotent — a finding is emailed at most once per channel per recipient (stable dedup key), so a
  retry or a re-run never double-sends.
* Audit — every outcome records channel (= recipient TYPE), case/severity, and result, never the
  body, the recipient address, or any secret.
"""

from __future__ import annotations

import hashlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

from core.config import Settings, get_settings
from core.email import compose
from core.email.config import (
    CHANNEL_SERVICE_DESK,
    CHANNEL_STAFF,
    EmailConfig,
    from_row,
)
from core.email.transport import (
    EmailMessage,
    EmailSendError,
    EmailTransport,
    EmailTransportError,
    resolve_transport,
    transport_destination,
)
from core.judgement.base import DataDestination
from core.schema import Case, Severity
from db import repository

logger = logging.getLogger(__name__)

_RATE_WINDOW_SECONDS = 3600
_SEND_RETRIES = 2  # extra attempts after the first (bounded retry with backoff)
_CHANNELS = (CHANNEL_SERVICE_DESK, CHANNEL_STAFF)

_SEVERITY_RANK = {
    Severity.informational: 0,
    Severity.low: 1,
    Severity.medium: 2,
    Severity.high: 3,
    Severity.critical: 4,
}


@dataclass
class EmailDispatchResult:
    """What a dispatch did — returned for logging/tests; never the email content itself."""

    sent: int = 0
    digested: int = 0
    failed: int = 0
    blocked: int = 0
    skipped: int = 0
    reason: str | None = None  # why nothing was sent (disabled / no_recipients / below_threshold)


def _audit(tenant_id: str, action: str, detail: dict) -> None:
    """Best-effort audit; an audit write failing must never break dispatch (caught by caller)."""
    repository.record_audit(tenant_id, actor="email", action=action, detail=detail)


def _case_severity(case: Case) -> Severity | None:
    report = case.report
    return (report.severity if report and report.severity else case.severity) or None


def _max_severity(cases: list[Case]) -> str | None:
    sevs = [s for s in (_case_severity(c) for c in cases) if s is not None]
    if not sevs:
        return None
    return max(sevs, key=lambda s: _SEVERITY_RANK[s]).value


def _dedup_key(case: Case) -> str:
    """The stable per-finding anchor (survives re-runs), used to dedupe email idempotently."""
    return case.triage.dedup_key if case.triage else str(case.id)


def _qualifying(cases: list[Case], config: EmailConfig) -> list[Case]:
    """Cases with a report that meet the tenant's severity threshold (highest severity first)."""
    out = [c for c in cases if c.report is not None and config.meets_threshold(_case_severity(c))]
    out.sort(
        key=lambda c: _SEVERITY_RANK.get(_case_severity(c) or Severity.informational, 0),
        reverse=True,
    )
    return out


def dispatch_for_cases(
    tenant_id: str,
    cases: list[Case],
    *,
    transport: EmailTransport | None = None,
    settings: Settings | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> EmailDispatchResult:
    """Send outbound email for the qualifying cases of ONE tenant. Never raises into triage."""
    settings = settings or get_settings()
    result = EmailDispatchResult()
    if not settings.email_enabled:
        result.reason = "disabled"
        return result
    try:
        return _dispatch(tenant_id, cases, transport=transport, settings=settings, sleep=sleep)
    except (
        Exception
    ) as exc:  # pragma: no cover - last-resort guard: dispatch must never crash triage
        logger.exception("email dispatch failed for tenant %s; pipeline continues", tenant_id)
        try:
            repository.raise_operator_alert(
                "email_dispatch_error",
                summary=f"Email dispatch raised for tenant {tenant_id}: {type(exc).__name__}",
                severity="warning",
                tenant_id=tenant_id,
            )
        except Exception:  # noqa: BLE001 - even the alert path must not crash the pipeline
            logger.exception("could not raise operator alert for email dispatch failure")
        result.reason = "error"
        return result


def _dispatch(
    tenant_id: str,
    cases: list[Case],
    *,
    transport: EmailTransport | None,
    settings: Settings,
    sleep: Callable[[float], None],
) -> EmailDispatchResult:
    result = EmailDispatchResult()
    config = from_row(tenant_id, repository.get_email_config(tenant_id))
    if not config.any_channel_on:
        result.reason = "no_recipients"
        return result

    qualifying = _qualifying(cases, config)
    if not qualifying:
        result.reason = "below_threshold"
        return result

    # Residency (CLAUDE.md §7): outbound email to a third-party relay is data egress. It is
    # operator-granted, DEFAULT-DENY (``allow_external_egress``). A destination that does not leave
    # to a third party (none / self_hosted, e.g. an on-prem relay) is always allowed; an external
    # relay sends ONLY when the tenant has been explicitly granted egress. Blocked ⇒ nothing sent.
    destination = transport_destination(config.transport)
    external = destination not in (DataDestination.none, DataDestination.self_hosted)
    if external and not config.allow_external_egress:
        return _block_for_residency(tenant_id, config, qualifying, destination, result)

    # Build the transport (fail-closed). A mis/under-configured live transport surfaces as a failure
    # + operator alert, never a silent skip and never a crash.
    if transport is None:
        try:
            transport = resolve_transport(config.transport, settings=settings)
        except EmailTransportError as exc:
            _transport_unavailable(tenant_id, config, qualifying, exc, result)
            return result

    recent_delivered = repository.count_recent_email_sends(
        tenant_id, window_seconds=_RATE_WINDOW_SECONDS
    )
    budget = max(0, config.max_emails_per_hour - recent_delivered)
    portal = settings.portal_base_url

    # ONE digest decision for the whole dispatch, accounting for the recipient fan-out: a per-case
    # send goes to EVERY enabled recipient, so real volume is len(qualifying) * total recipients.
    # Deciding per-channel on len(qualifying) alone let multiple recipients multiply past the hourly
    # cap (a flood). When the per-case volume is large or would breach the budget, collapse to a
    # digest (one per recipient — the irreducible floor), never per-case (CLAUDE.md §10).
    total_recipients = sum(len(config.recipients_for(channel)) for channel in _CHANNELS)
    per_case_volume = len(qualifying) * total_recipients
    use_digest = len(qualifying) > config.digest_threshold or per_case_volume > budget

    for channel in _CHANNELS:
        recipients = config.recipients_for(channel)
        for recipient in recipients:
            if use_digest:
                _send_digest(
                    tenant_id, qualifying, channel, recipient, transport, portal, sleep, result
                )
            else:
                for case in qualifying:
                    _send_one(tenant_id, case, channel, recipient, transport, portal, sleep, result)
    return result


def _block_for_residency(
    tenant_id: str,
    config: EmailConfig,
    qualifying: list[Case],
    destination,
    result: EmailDispatchResult,
) -> EmailDispatchResult:
    """Record a residency block for every configured recipient — audited, never sent."""
    detail = {
        "transport": config.transport,
        "destination": destination.value,
        "allow_external_egress": config.allow_external_egress,
        "qualifying_cases": len(qualifying),
    }
    logger.warning("email residency-blocked for tenant %s: %s", tenant_id, detail)
    for channel in _CHANNELS:
        for recipient in config.recipients_for(channel):
            key = f"residency:{_batch_key(qualifying)}:{channel}:{recipient}"
            ledger_id, owns = repository.claim_email_send(
                tenant_id,
                key,
                channel=channel,
                recipient=recipient,
                severity=_max_severity(qualifying),
                case_count=len(qualifying),
            )
            if owns:
                repository.finalize_email_send(
                    tenant_id, ledger_id, status="blocked", attempts=0, error="residency_blocked"
                )
                result.blocked += 1
            else:
                result.skipped += 1
    _audit(tenant_id, "email_residency_blocked", detail)
    result.reason = "residency_blocked"
    return result


def _transport_unavailable(
    tenant_id: str,
    config: EmailConfig,
    qualifying: list[Case],
    exc: Exception,
    result: EmailDispatchResult,
) -> None:
    error = type(exc).__name__
    logger.error("email transport unavailable for tenant %s: %s", tenant_id, error)
    repository.raise_operator_alert(
        "email_transport_unavailable",
        summary=f"Email transport for tenant {tenant_id} is not configured ({error}).",
        severity="warning",
        tenant_id=tenant_id,
        detail={"transport": config.transport},
    )
    _audit(
        tenant_id,
        "email_delivery_failed",
        {"reason": "transport_unavailable", "transport": config.transport, "error": error},
    )
    result.failed += 1
    result.reason = "transport_unavailable"


def _batch_key(cases: list[Case]) -> str:
    digest = hashlib.sha256("|".join(sorted(_dedup_key(c) for c in cases)).encode()).hexdigest()
    return digest[:16]


def _attempt_send(
    transport: EmailTransport, message: EmailMessage, sleep: Callable[[float], None]
) -> tuple[bool, int, str | None]:
    """Send with bounded retry/backoff. Returns (ok, attempts, error). Never raises."""
    from core.resilience import RetryPolicy, retry_call

    attempts = 0

    def _once() -> dict:
        nonlocal attempts
        attempts += 1
        return transport.send(message)

    try:
        retry_call(
            _once,
            policy=RetryPolicy(max_retries=_SEND_RETRIES, backoff_base=0.05, max_backoff=1.0),
            retry_on=(EmailSendError,),
            sleep=sleep,
        )
        return True, attempts, None
    except EmailSendError as exc:
        return False, attempts, type(exc).__name__
    except Exception as exc:  # noqa: BLE001 - any transport bug becomes a recorded failure
        return False, attempts, type(exc).__name__


def _record_failure(
    tenant_id: str, channel: str, recipient_count: int, severity: str | None, error: str | None
) -> None:
    repository.raise_operator_alert(
        "email_delivery_failed",
        summary=f"Email delivery to a {channel} recipient failed for tenant {tenant_id}.",
        severity="warning",
        tenant_id=tenant_id,
        detail={"channel": channel, "error": error},
    )
    _audit(
        tenant_id,
        "email_delivery_failed",
        {"channel": channel, "severity": severity, "error": error, "recipients": recipient_count},
    )


def _send_one(
    tenant_id: str,
    case: Case,
    channel: str,
    recipient: str,
    transport: EmailTransport,
    portal: str | None,
    sleep: Callable[[float], None],
    result: EmailDispatchResult,
) -> None:
    key = f"{_dedup_key(case)}:{channel}:{recipient}"
    ledger_id, owns = repository.claim_email_send(
        tenant_id,
        key,
        channel=channel,
        recipient=recipient,
        severity=(_case_severity(case).value if _case_severity(case) else None),
        case_count=1,
    )
    if not owns:
        result.skipped += 1  # another caller owns it / already delivered — idempotent no-op
        return
    message = compose.compose_case_email(
        case, channel=channel, recipient=recipient, portal_base_url=portal
    )
    ok, attempts, error = _attempt_send(transport, message, sleep)
    severity = _case_severity(case).value if _case_severity(case) else None
    if ok:
        repository.finalize_email_send(
            tenant_id, ledger_id, status="sent", attempts=attempts, sent=True
        )
        _audit(
            tenant_id,
            "email_sent",
            {"channel": channel, "case_id": str(case.id), "severity": severity},
        )
        result.sent += 1
    else:
        repository.finalize_email_send(
            tenant_id, ledger_id, status="failed", attempts=attempts, error=error
        )
        _record_failure(tenant_id, channel, 1, severity, error)
        result.failed += 1


def _send_digest(
    tenant_id: str,
    cases: list[Case],
    channel: str,
    recipient: str,
    transport: EmailTransport,
    portal: str | None,
    sleep: Callable[[float], None],
    result: EmailDispatchResult,
) -> None:
    key = f"digest:{_batch_key(cases)}:{channel}:{recipient}"
    severity = _max_severity(cases)
    ledger_id, owns = repository.claim_email_send(
        tenant_id,
        key,
        channel=channel,
        recipient=recipient,
        severity=severity,
        case_count=len(cases),
    )
    if not owns:
        result.skipped += 1
        return
    message = compose.compose_digest_email(
        cases, channel=channel, recipient=recipient, portal_base_url=portal
    )
    ok, attempts, error = _attempt_send(transport, message, sleep)
    if ok:
        repository.finalize_email_send(
            tenant_id, ledger_id, status="digested", attempts=attempts, sent=True
        )
        _audit(
            tenant_id,
            "email_sent",
            {"channel": channel, "digest": True, "case_count": len(cases), "severity": severity},
        )
        result.digested += 1
    else:
        repository.finalize_email_send(
            tenant_id, ledger_id, status="failed", attempts=attempts, error=error
        )
        _record_failure(tenant_id, channel, len(cases), severity, error)
        result.failed += 1
