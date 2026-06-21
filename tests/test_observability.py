"""Structured logging is wired + secrets never leak into logs (OPERATIONAL_HARDENING §3)."""

from __future__ import annotations

import logging

import core.observability as obs
from core.config import get_settings
from core.observability import RedactionFilter, configure_logging, redact


def test_redact_strips_secret_shaped_content():
    assert "sk-abc12345" not in redact("api_key=sk-abc12345")
    assert "REDACTED" in redact("api_key=sk-abc12345")
    assert "supersecret" not in redact("client_secret: supersecret")
    assert "[REDACTED_JWT]" in redact("session token eyJhbGc.eyJzdWI.sIgNeD")
    assert "hunter2" not in redact("password=hunter2")
    # ordinary text is untouched
    assert redact("ingest saved=5 skipped=0") == "ingest saved=5 skipped=0"


def test_redaction_filter_cleans_log_records():
    record = logging.LogRecord(
        "n", logging.INFO, "f", 1, "Authorization: Bearer eyJhbGc.eyJzdWI.sIgNeD ok", None, None
    )
    assert RedactionFilter().filter(record) is True
    assert "eyJhbGc.eyJzdWI.sIgNeD" not in record.getMessage()


def test_configure_logging_wires_the_level_and_attaches_redaction(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    get_settings.cache_clear()
    obs._CONFIGURED = False
    try:
        configure_logging(force=True)
        assert logging.getLogger().level == logging.WARNING  # previously-dead level is now wired
        handlers = logging.getLogger().handlers
        assert handlers, "a handler should be present"
        assert any(
            any(isinstance(flt, RedactionFilter) for flt in h.filters) for h in handlers
        ), "the redaction filter must be attached to a handler"
    finally:
        # Restore default logging so we don't affect the rest of the suite.
        get_settings.cache_clear()
        obs._CONFIGURED = False
        configure_logging(force=True)
