"""Structured logging that is actually wired, with secret/PII redaction (OPERATIONAL_HARDENING §3).

The configured ``log_level`` was previously dead. :func:`configure_logging` wires it into the root
logger and attaches a redaction filter so a secret/token/JWT can never reach the logs even by
accidental interpolation (CLAUDE.md §7). Call it from the API app factory, the scheduler, and the
CLIs. It is additive and idempotent so it never fights pytest's log capture.
"""

from __future__ import annotations

import logging
import re

from core.config import Settings, get_settings

# Defensive redactions. OwlSOC never logs request bodies or credentials; this is belt-and-suspenders
# for any accidental interpolation of a secret into a message. Order matters (JWT before generic).
_REDACTIONS: list[tuple[re.Pattern[str], str]] = [
    # JSON Web Tokens (Supabase/platform access tokens).
    (re.compile(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+"), "[REDACTED_JWT]"),
    # Authorization: Bearer <token>.
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-]+"), r"\1 [REDACTED]"),
    # DSN/URL password: scheme://user:PASSWORD@host -> redact the password (e.g. DATABASE_URL).
    (re.compile(r"(?i)\b([a-z][a-z0-9+.\-]*://[^:/@\s]+:)[^@\s]+@"), r"\1[REDACTED]@"),
    # key=value / key: value for any secret-shaped key. The leading [\w.\-]* lets it catch the
    # project's OWN underscore/dot-joined config names (auth_jwt_secret, connector_secret_key,
    # anthropic_api_key, aws_external_id, fernet keys), which a bare \bsecret\b would miss
    # (DEOWL_REVIEW ERR-SEC-02).
    (
        re.compile(
            r"(?i)([\w.\-]*(?:api[_-]?key|secret|password|passwd|token|external[_-]?id|fernet)"
            r"[\w.\-]*)[\"']?\s*[=:]\s*[\"']?\S+"
        ),
        r"\1=[REDACTED]",
    ),
]


def redact(text: str) -> str:
    """Return ``text`` with any secret-shaped substring redacted. Pure + safe to call anywhere."""
    out = text
    for pattern, replacement in _REDACTIONS:
        out = pattern.sub(replacement, out)
    return out


class RedactionFilter(logging.Filter):
    """A logging filter that redacts secret-shaped content from every emitted record's message."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # pragma: no cover - never let logging itself crash
            return True
        redacted = redact(message)
        if redacted != message:
            record.msg = redacted
            record.args = ()  # message is now fully interpolated + cleaned
        return True


class RedactingFormatter(logging.Formatter):
    """Formatter that redacts secrets from the FULLY-FORMATTED record — including the exception
    TRACEBACK. The plain RedactionFilter only sees the message; a secret that reaches a log via
    ``str(exc)`` / ``logger.exception`` rides in on the traceback the formatter appends afterwards,
    so it is scrubbed here at the last moment (DEOWL_REVIEW ERR-SEC-01)."""

    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


_CONFIGURED = False


def configure_logging(settings: Settings | None = None, *, force: bool = False) -> None:
    """Wire the configured log level into the root logger and attach the redaction filter.

    Additive + idempotent: it adds a stream handler only if the root has none (so it never clobbers
    pytest's handlers), always ensures the redaction filter is present on every handler, and sets
    the previously-dead level. Safe to call from multiple entrypoints.
    """
    global _CONFIGURED
    if _CONFIGURED and not force:
        return
    settings = settings or get_settings()
    level = getattr(logging, str(settings.log_level).upper(), logging.INFO)
    root = logging.getLogger()
    if not any(isinstance(h, logging.StreamHandler) for h in root.handlers):
        handler = logging.StreamHandler()
        # RedactingFormatter scrubs the whole formatted line incl. the traceback (ERR-SEC-01).
        handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        root.addHandler(handler)
    for handler in root.handlers:
        if not any(isinstance(f, RedactionFilter) for f in handler.filters):
            handler.addFilter(RedactionFilter())
    root.setLevel(level)
    _CONFIGURED = True
