"""External error monitoring (LAUNCH_FINAL Phase A — closes GAP-04), config-gated and fail-open.

Captures unhandled production exceptions to Sentry when ``SENTRY_DSN`` is set, and does NOTHING
when it isn't — dev/test/CI run cleanly with monitoring unconfigured, and a broken/missing
sentry-sdk can never take the app down. Every event passes through a ``before_send`` scrubber that
applies the same secret-redaction rules as the logs (CLAUDE.md §7), so no token/DSN/secret-shaped
content leaves in telemetry. No alert/case/tenant payloads are ever attached — only the exception
and its (redacted) message/stack.
"""

from __future__ import annotations

import logging

from core.config import Settings, get_settings
from core.observability import redact

logger = logging.getLogger(__name__)

_INITIALISED = False


def _scrub_event(event: dict, hint: dict) -> dict:  # noqa: ARG001 - sentry hook signature
    """Redact secret-shaped strings everywhere they can appear in a Sentry event."""
    try:
        for exc in (event.get("exception") or {}).get("values") or []:
            if exc.get("value"):
                exc["value"] = redact(str(exc["value"]))
            # Defense-in-depth (MON-LOCALS-01): strip stack-frame LOCAL VARIABLES outright — they
            # can carry raw secrets/tenant payloads that string redaction cannot enumerate. The
            # init also sets include_local_variables=False; this guards a misconfigured init too.
            for frame in (exc.get("stacktrace") or {}).get("frames") or []:
                frame.pop("vars", None)
        message = event.get("message")
        if isinstance(message, str):
            event["message"] = redact(message)
        logentry = event.get("logentry")
        if isinstance(logentry, dict) and logentry.get("message"):
            logentry["message"] = redact(str(logentry["message"]))
            logentry.pop("params", None)  # params may carry raw values — drop, keep the message
        # Defensive: never ship request bodies/headers even if an integration attached them.
        event.pop("request", None)
    except Exception:  # pragma: no cover - scrubbing must never break event delivery
        logger.exception("monitoring scrub failed; dropping event")
        return {}  # an unscrubbable event is dropped, never sent raw
    return event


def init_monitoring(settings: Settings | None = None, *, force: bool = False) -> bool:
    """Initialise Sentry if (and only if) a DSN is configured. Returns True when active.

    Safe to call from every entrypoint (API, scheduler); idempotent; never raises — monitoring is
    an observability aid, not a dependency the app can crash on.
    """
    global _INITIALISED
    if _INITIALISED and not force:
        return True
    settings = settings or get_settings()
    dsn = settings.sentry_dsn.get_secret_value() if settings.sentry_dsn else ""
    if not dsn:
        logger.info("error monitoring disabled (SENTRY_DSN not set)")
        return False
    try:
        import sentry_sdk

        sentry_sdk.init(
            dsn=dsn,
            environment=settings.environment,
            release=_release(),
            before_send=_scrub_event,
            send_default_pii=False,  # never user/IP PII in telemetry
            include_local_variables=False,  # frame locals carry secrets/payloads (MON-LOCALS-01)
            traces_sample_rate=0.0,  # error capture only; no performance tracing by default
        )
    except Exception:  # pragma: no cover - a broken monitoring setup must never stop the app
        logger.exception("error monitoring failed to initialise; continuing without it")
        return False
    _INITIALISED = True
    logger.info("error monitoring active (environment=%s)", settings.environment)
    return True


def _release() -> str:
    from core.brand import SERVICE_VERSION

    return f"aisoc@{SERVICE_VERSION}"
