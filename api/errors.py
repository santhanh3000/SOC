"""Consistent, non-leaky error envelope + security headers (Phase 6 hardening, CLAUDE.md §7).

Clients get a stable ``{"error": {"type", "message"}}`` shape and never a stack trace, internal
ID, or raw exception text. Validation errors report only the request location/type, not internals.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    # HSTS pins TLS for any direct browser hop. The API is normally consumed server-side by the
    # portal BFF (so this is belt-and-suspenders behind the TLS-terminating edge), and browsers
    # ignore it over plain HTTP, so it is inert in local dev — but it makes TLS ownership explicit
    # rather than implicitly delegated to the edge (OWLSOC_SECURITY_AUDIT HDR-API-01).
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
}


def _envelope(error_type: str, message: object, **extra: object) -> dict:
    body: dict = {"error": {"type": error_type, "message": message}}
    body["error"].update(extra)
    return body


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        # Access-control denials (401 unauthenticated, 403 forbidden incl. cross-tenant, 429 rate
        # limited) are logged so tenant-boundary probing / credential-stuffing / escalation are
        # VISIBLE, not silent (GAP-HUNT LOG-DENIALS-01). The response is unchanged — observability
        # only. `exc.detail` is already a generic, non-leaky message; the log filters scrub secrets.
        if exc.status_code in (401, 403, 429):
            client = request.client.host if request.client else "unknown"
            logger.warning(
                "access denied: %s %s -> %s (%s) from %s",
                request.method,
                request.url.path,
                exc.status_code,
                exc.detail,
                client,
            )
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope("http_error", exc.detail),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Surface only safe, request-shaped details — never the raw input or exception context.
        details = [
            {"loc": list(err.get("loc", [])), "msg": err.get("msg"), "type": err.get("type")}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_envelope("validation_error", "Request validation failed.", details=details),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # Log the detail server-side; return an opaque message to the caller. This handler runs in
        # Starlette's OUTERMOST middleware, so the security-header middleware never sees its
        # response — set the headers here explicitly (LAUNCH_REVIEW IR-01).
        logger.exception("unhandled error on %s %s", request.method, request.url.path)
        # Surface the failure to the OPERATOR dashboard too (LAUNCH_FINAL Phase A): an application
        # exception is OwlSOC-is-sick news, not just a log line. De-duplicated per route while open;
        # strictly best-effort — alerting must never deepen the failure (e.g. when the DB itself is
        # the problem). Sentry (if configured) captures the full exception independently.
        try:
            from db.repository import raise_operator_alert

            raise_operator_alert(
                "app_exception",
                severity="critical",
                source=request.url.path,
                summary=(
                    f"Unhandled {type(exc).__name__} on {request.method} {request.url.path} — "
                    "clients received an opaque 500."
                ),
                detail={"method": request.method},
            )
        except Exception:  # pragma: no cover - best-effort by design
            logger.warning("could not record operator alert for the unhandled error")
        return JSONResponse(
            status_code=500,
            content=_envelope("internal_error", "Internal server error."),
            headers=dict(_SECURITY_HEADERS),
        )


def install_security_headers(app: FastAPI) -> None:
    @app.middleware("http")
    async def _add_headers(request: Request, call_next):
        response = await call_next(request)
        for header, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        return response


def install_body_size_limit(app: FastAPI, max_bytes: int) -> None:
    """Reject an oversized request body before it is buffered (GAP-HUNT BODY-CAP-01).

    Defence-in-depth against a memory-exhaustion attempt: every OwlSOC API body is small
    control-plane JSON (ingestion is a PULL from the connectors, never pushed through the request
    body), so a generous cap costs nothing legitimate. The declared ``Content-Length`` is checked
    first — that rejects the common case without reading a byte. A chunked request omits it, so the
    body is then read in bounded slices and aborted the moment it exceeds the cap, rather than
    trusting the header.
    """

    @app.middleware("http")
    async def _cap_body(request: Request, call_next):
        declared = request.headers.get("content-length")
        if declared is not None and declared.isdigit() and int(declared) > max_bytes:
            return _too_large()

        if request.headers.get("transfer-encoding", "").lower().find("chunked") != -1:
            # No trustworthy Content-Length: measure as we read, capped.
            total = 0
            chunks: list[bytes] = []
            async for chunk in request.stream():
                total += len(chunk)
                if total > max_bytes:
                    return _too_large()
                chunks.append(chunk)
            body = b"".join(chunks)

            # Re-serve the buffered body to the route (the stream is single-use).
            async def _receive() -> dict:
                return {"type": "http.request", "body": body, "more_body": False}

            request._receive = _receive  # noqa: SLF001 - the documented way to replay a body

        return await call_next(request)


def _too_large() -> JSONResponse:
    return JSONResponse(
        status_code=413,
        content=_envelope("payload_too_large", "Request body too large."),
        headers=dict(_SECURITY_HEADERS),
    )
