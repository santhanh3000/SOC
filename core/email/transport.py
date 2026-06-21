"""Pluggable email transport — the seam between "compose a message" and "actually send it".

The dispatcher depends only on the :class:`EmailTransport` protocol; concrete transports are
resolved by :func:`resolve_transport`, mirroring the read/respond connector factories
(``connectors.*.from_settings`` / ``core.respond.executor.resolve_responder``). In replay mode and
tests a :class:`CapturingTransport` records messages instead of sending — there is NEVER a real send
without explicit live configuration. A live transport that is mis/under-configured fails CLOSED
(raises :class:`EmailTransportUnavailable`) so the dispatcher records a failure and surfaces it to
the operator, rather than silently dropping a notification.

Each transport declares a :class:`~core.judgement.base.DataDestination` so the dispatcher can apply
the SAME data-residency check the AI provider path uses (CLAUDE.md §7): outbound email is egress.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from core.config import Settings, get_settings
from core.judgement.base import DataDestination

logger = logging.getLogger(__name__)


class EmailTransportError(RuntimeError):
    """Base class for transport problems the dispatcher degrades on (recorded, never crashes)."""


class EmailTransportUnavailable(EmailTransportError):
    """The transport is not configured (fail closed — never silently skip a send)."""


class EmailSendError(EmailTransportError):
    """A send was attempted but failed (network/auth/relay error). Eligible for bounded retry."""


@dataclass(frozen=True)
class EmailMessage:
    """A composed, ready-to-send message. ``to`` is the tenant's OWN configured recipient.

    The body is already rendered (plain text always; HTML optional). No secrets or cross-tenant data
    are ever placed here — composition guarantees a single tenant's case content only.
    """

    to: str
    subject: str
    text_body: str
    html_body: str | None = None
    headers: dict[str, str] = field(default_factory=dict)


@runtime_checkable
class EmailTransport(Protocol):
    name: str
    data_destination: DataDestination

    def send(self, message: EmailMessage) -> dict:
        """Send a message. Returns a small non-secret result dict, or raises EmailSendError."""
        ...


# The data destination each transport implies — the residency basis (CLAUDE.md §7). Both the mock
# and a generic SMTP relay represent third-party email egress; a future on-prem-only relay could be
# registered as ``self_hosted`` so a residency-restricted tenant could still be notified in-house.
_TRANSPORT_DESTINATIONS: dict[str, DataDestination] = {
    "mock": DataDestination.email_relay,
    "smtp": DataDestination.email_relay,
}


def transport_destination(transport: str) -> DataDestination:
    """The data destination a named transport sends to (unknown -> email_relay, the safe assumption
    that it egresses to a third party, so residency is never under-applied)."""
    return _TRANSPORT_DESTINATIONS.get(transport, DataDestination.email_relay)


class CapturingTransport:
    """A transport that records messages instead of sending them (replay mode + tests).

    Captured messages are inspectable via :attr:`sent`. ``fail_times`` makes the first N sends raise
    :class:`EmailSendError` (to exercise the retry / safe-degrade path) before succeeding; set it to
    a very large number to simulate a hard-down relay. NO network is ever touched.
    """

    def __init__(
        self,
        *,
        data_destination: DataDestination = DataDestination.email_relay,
        fail_times: int = 0,
    ) -> None:
        self.name = "mock"
        self.data_destination = data_destination
        self.sent: list[EmailMessage] = []
        self._fail_times = fail_times
        self._attempts = 0

    def send(self, message: EmailMessage) -> dict:
        self._attempts += 1
        if self._attempts <= self._fail_times:
            raise EmailSendError(f"simulated transport failure (attempt {self._attempts})")
        self.sent.append(message)
        return {"transport": self.name, "captured": True}


class SmtpTransport:
    """A live SMTP relay transport (stdlib ``smtplib`` — no extra dependency).

    Built from settings; fails CLOSED if the host or From address is missing so a half-configured
    deployment never silently drops alerts. A send error raises :class:`EmailSendError` for the
    dispatcher's bounded retry. Credentials come from settings (env / secrets manager), never code,
    and are never logged.
    """

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender: str,
        username: str | None = None,
        password: str | None = None,
        use_tls: bool = True,
    ) -> None:
        self.name = "smtp"
        self.data_destination = DataDestination.email_relay
        self._host = host
        self._port = port
        self._sender = sender
        self._username = username
        self._password = password
        self._use_tls = use_tls

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> SmtpTransport:
        settings = settings or get_settings()
        host = (settings.email_smtp_host or "").strip()
        sender = (settings.email_from or "").strip()
        if not host or not sender:
            raise EmailTransportUnavailable(
                "SMTP transport is not configured (EMAIL_SMTP_HOST and EMAIL_FROM are required)."
            )
        password = (
            settings.email_smtp_password.get_secret_value()
            if settings.email_smtp_password is not None
            else None
        )
        return cls(
            host=host,
            port=settings.email_smtp_port,
            sender=sender,
            username=settings.email_smtp_username,
            password=password,
            use_tls=settings.email_smtp_use_tls,
        )

    def send(self, message: EmailMessage) -> dict:
        import smtplib
        from email.message import EmailMessage as MimeMessage

        mime = MimeMessage()
        mime["From"] = self._sender
        mime["To"] = message.to
        mime["Subject"] = message.subject
        for key, value in message.headers.items():
            mime[key] = value
        mime.set_content(message.text_body)
        if message.html_body:
            mime.add_alternative(message.html_body, subtype="html")
        try:
            with smtplib.SMTP(self._host, self._port, timeout=30) as smtp:
                if self._use_tls:
                    smtp.starttls()
                if self._username and self._password:
                    smtp.login(self._username, self._password)
                smtp.send_message(mime)
        except (OSError, smtplib.SMTPException) as exc:
            # Never include the message body or credentials in the error surfaced upward.
            raise EmailSendError(f"SMTP send failed: {type(exc).__name__}") from exc
        return {"transport": self.name, "host": self._host}


def resolve_transport(
    transport: str = "mock", *, settings: Settings | None = None
) -> EmailTransport:
    """Return the email transport for a tenant's configured ``transport`` name.

    Replay mode ALWAYS yields a :class:`CapturingTransport` (no real egress in fixtures/tests),
    regardless of the configured name. Otherwise ``"smtp"`` builds a live relay (fail-closed) and
    anything else (incl. ``"mock"``) captures. Mirrors the read/respond connector factories.
    """
    settings = settings or get_settings()
    if settings.replay_mode:
        return CapturingTransport(data_destination=transport_destination(transport))
    if transport == "smtp":
        return SmtpTransport.from_settings(settings)
    return CapturingTransport(data_destination=transport_destination(transport))
