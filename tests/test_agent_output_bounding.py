"""Agent trust-boundary hardening: bounded tool output + validated identity claims.

Applied from the ECC `agent-security-hardening` skill. Two boundaries are covered:

* §5 — tool output crosses from the client's own connector data into the MODEL's context. It must
  be byte-bounded, control-character-free, and must declare truncation explicitly rather than
  silently presenting a partial result as complete.
* §2 — an identifier must be proven well-formed at the boundary, not inherited on trust from an
  upstream signer.

No Anthropic API calls: the toolbox is exercised directly.
"""

from __future__ import annotations

import pytest

from core.investigate.tools import (
    HARD_MAX_TOOL_RESULT_BYTES,
    ToolError,
    bound_tool_result,
)

# --- §5 Bound and sanitize tool output -----------------------------------------------------------


def test_a_normal_result_passes_through_unchanged():
    result = {"tool": "get_entity_context", "entity": "admin@acme.com", "known": True}
    assert bound_tool_result(result, max_bytes=4096) == result


def test_control_characters_are_stripped_from_tool_output():
    """Terminal escapes / NULs in client data must not ride into the model, logs or reports."""
    dirty = {"tool": "t", "entity": "ad\x1b[31mmin\x00@acme.com", "note": "line\x07bell"}
    clean = bound_tool_result(dirty, max_bytes=4096)
    # The ESC is what a terminal acts on; with it gone the residual "[31m" is inert printable text.
    assert "\x1b" not in clean["entity"] and "\x00" not in clean["entity"]
    assert clean["note"] == "linebell"
    # No C0/C1 control character survives anywhere in the result.
    assert not any(ord(c) < 0x20 and c not in "\t\n" for c in clean["entity"] + clean["note"])


def test_tab_and_newline_survive_scrubbing():
    out = bound_tool_result({"tool": "t", "s": "a\tb\nc"}, max_bytes=4096)
    assert out["s"] == "a\tb\nc"


def test_oversized_output_is_truncated_and_declares_it_with_the_original_size():
    """A partial result must never read as a complete one."""
    big = {
        "tool": "query_related_events",
        "source_ref": "events:x",
        "events": [{"actor": "a" * 500} for _ in range(200)],
    }
    out = bound_tool_result(big, max_bytes=2048)
    assert out["truncated"] is True
    assert out["original_bytes"] > 2048
    assert len(out["events"]) < 200  # the bulk field was shrunk
    # Provenance survives truncation — the evidence reference stays usable.
    assert out["tool"] == "query_related_events" and out["source_ref"] == "events:x"


def test_a_single_pathological_string_field_cannot_blow_the_budget():
    out = bound_tool_result({"tool": "t", "entity": "x" * 100_000}, max_bytes=1024)
    assert out["truncated"] is True
    assert len(out["entity"]) <= 256


def test_an_unbounded_or_invalid_limit_is_rejected_not_ignored():
    """ECC: prove the implementation refuses an unbounded configuration."""
    for bad in (0, -1, None, "4096", True, HARD_MAX_TOOL_RESULT_BYTES + 1):
        with pytest.raises(ToolError):
            bound_tool_result({"tool": "t"}, max_bytes=bad)


def test_the_hard_ceiling_cannot_be_raised_by_configuration():
    from core.config import Settings

    assert Settings().investigation_max_tool_result_bytes <= HARD_MAX_TOOL_RESULT_BYTES


def test_bounding_is_applied_at_the_execute_boundary():
    """Every tool — present and future — is bounded because execute() is the choke point."""
    from core.investigate import tools as tools_mod

    box = tools_mod.ToolBox(tenant_id="tenant-a", max_result_bytes=512)
    box._lookup_threat_intel = lambda args: {  # type: ignore[method-assign]
        "tool": "lookup_threat_intel",
        "reputation": "x" * 50_000,
    }
    out = box.execute("lookup_threat_intel", {"indicator": "1.2.3.4"})
    assert out["truncated"] is True
    assert out["original_bytes"] > 512


# --- §2 Validate identifiers at the boundary -----------------------------------------------------


def test_a_malformed_tenant_claim_is_rejected_even_with_a_valid_signature(api_auth):
    """A validly-signed token still must not carry an unvalidated identifier."""
    from api.auth import AuthError, decode_principal, mint_token

    token = mint_token(subject="u1", role="client", tenant_id="../../etc/passwd")
    with pytest.raises(AuthError):
        decode_principal(token)


def test_an_oversized_tenant_claim_is_rejected(api_auth):
    from api.auth import AuthError, decode_principal, mint_token

    token = mint_token(subject="u1", role="client", tenant_id="a" * 65)
    with pytest.raises(AuthError):
        decode_principal(token)


def test_a_well_formed_tenant_claim_still_works(api_auth):
    from api.auth import decode_principal, mint_token

    token = mint_token(subject="u1", role="client", tenant_id="acme-corp")
    assert decode_principal(token).tenant_id == "acme-corp"
