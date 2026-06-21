"""Outbound email alerts: notify a client's own intake addresses when an investigation completes.

OwlSOC stays an AI analyst layer — this does NOT change a client's environment. It sends the
finished, structured report to the client's configured service-desk and/or SOC-staff addresses so a
finding lands in their existing workflow (a ticket, an inbox). Every guarantee that governs the
rest of the platform holds here and is, if anything, stricter because data leaves the platform:

* Tenant isolation — config + ledger are RLS-isolated; an email only ever carries ONE tenant's case.
* Residency — outbound email is egress; the transport's destination is checked against the tenant's
  ``allowed_destinations`` exactly like an AI provider (CLAUDE.md §7). Default-deny.
* Audit — every send/blocked/failed outcome is recorded (channel, recipient-type, case, severity,
  outcome) WITHOUT the body, secrets, or recipient address.
* Safe-degrade — a send failure is retried, surfaced to the operator, and recorded; it never crashes
  the pipeline or loses the case (the case still exists in the portal).
* No flooding — a per-tenant rate cap and storm→digest batching.
* Idempotent — a given (report version, channel, recipient) is emailed at most once.
"""

from __future__ import annotations

from core.email.transport import (
    CapturingTransport,
    EmailMessage,
    EmailSendError,
    EmailTransport,
    EmailTransportError,
    EmailTransportUnavailable,
    resolve_transport,
    transport_destination,
)

__all__ = [
    "CapturingTransport",
    "EmailMessage",
    "EmailSendError",
    "EmailTransport",
    "EmailTransportError",
    "EmailTransportUnavailable",
    "resolve_transport",
    "transport_destination",
]
