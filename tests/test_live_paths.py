"""Hardening tests for the live Anthropic paths (DERISK_LIVE_PATHS.md).

These exercise the PARSING + USAGE + ERROR-MAPPING helpers that the live network methods delegate
to — with stub response/exception objects, so they run with **no API key and no network**. They
prove a real-but-surprising API response can't crash the run, a malformed one degrades cleanly, and
a missing/odd usage object becomes a visible warning rather than a silent £0.00.

The thin network shells (`_call_anthropic`, `_anthropic_agent_step`) remain the only uncovered code
— they just build the client, call it, map errors via the tested mapper, and delegate to the tested
parsers. The real one-call proof of those shells is the gated `eval/smoke_live.py`.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.judgement.base import ProviderInvalidOutput, ProviderTimeout, ProviderUnavailable
from core.judgement.claude import (
    ClaudeProvider,
    _map_provider_error,
    _response_to_step,
    _safe_int,
    _text_from_response,
    _usage_from_response,
)


def _block(**kw) -> SimpleNamespace:
    return SimpleNamespace(**kw)


def _response(content, usage=None) -> SimpleNamespace:
    return SimpleNamespace(content=content, usage=usage)


# --- _response_to_step: agent-loop response parsing --------------------------------------------


def test_response_to_step_parses_a_tool_use_block():
    resp = _response(
        [_block(type="tool_use", id="t1", name="get_entity_context", input={"e": "x"})]
    )
    step = _response_to_step(resp)
    assert step.tool_calls and step.tool_calls[0].name == "get_entity_context"
    assert step.tool_calls[0].arguments == {"e": "x"}


def test_response_to_step_concatenates_multiple_text_blocks():
    resp = _response([_block(type="text", text="hello "), _block(type="text", text="world")])
    step = _response_to_step(resp)
    assert step.final_text == "hello world"
    assert not step.tool_calls


def test_response_to_step_ignores_unknown_block_types_forward_compatible():
    resp = _response([_block(type="thinking", thinking="…"), _block(type="text", text="ok")])
    assert _response_to_step(resp).final_text == "ok"


def test_response_to_step_handles_none_content_without_crashing():
    assert _response_to_step(_response(None)).final_text == ""


def test_response_to_step_handles_missing_content_attribute():
    assert _response_to_step(SimpleNamespace()).final_text == ""


def test_response_to_step_empty_content_is_valid_but_empty():
    assert _response_to_step(_response([])).final_text == ""


def test_response_to_step_non_list_content_raises_invalid_output():
    with pytest.raises(ProviderInvalidOutput):
        _response_to_step(_response("not a list"))


def test_response_to_step_tool_use_missing_name_raises_invalid_output():
    with pytest.raises(ProviderInvalidOutput):
        _response_to_step(_response([_block(type="tool_use", id="t1", name=None, input={})]))


def test_response_to_step_tool_use_none_input_becomes_empty_args():
    resp = _response([_block(type="tool_use", id="t1", name="x", input=None)])
    assert _response_to_step(resp).tool_calls[0].arguments == {}


def test_response_to_step_tool_use_non_mapping_input_raises():
    with pytest.raises(ProviderInvalidOutput):
        _response_to_step(_response([_block(type="tool_use", id="t1", name="x", input=42)]))


# --- _text_from_response: enrichment/report response parsing -----------------------------------


def test_text_from_response_joins_text_blocks():
    resp = _response([_block(type="text", text='{"severity":"high"}')])
    assert _text_from_response(resp) == '{"severity":"high"}'


def test_text_from_response_none_content_is_empty_string():
    assert _text_from_response(_response(None)) == ""


def test_text_from_response_non_list_content_raises():
    with pytest.raises(ProviderInvalidOutput):
        _text_from_response(_response(123))


def test_text_from_response_ignores_tool_use_blocks():
    resp = _response(
        [_block(type="tool_use", id="1", name="x", input={}), _block(type="text", text="t")]
    )
    assert _text_from_response(resp) == "t"


# --- usage capture: missing/odd usage is a flagged finding, never a silent zero ----------------


def test_usage_from_response_captures_clean_tokens():
    record, warning = _usage_from_response(
        _response([], usage=_block(input_tokens=120, output_tokens=45)), "claude-x", "complete"
    )
    assert warning is None
    assert record.input_tokens == 120 and record.output_tokens == 45 and record.kind == "complete"


def test_usage_from_response_missing_usage_object_warns_and_records_nothing():
    record, warning = _usage_from_response(_response([], usage=None), "claude-x", "agent_step")
    assert record is None
    assert warning and "no usage object" in warning


def test_usage_from_response_unparseable_tokens_warn_but_do_not_crash():
    record, warning = _usage_from_response(
        _response([], usage=_block(input_tokens="abc", output_tokens=None)), "claude-x", "complete"
    )
    assert record is not None and record.input_tokens == 0 and record.output_tokens == 0
    assert warning and "UNDERSTATED" in warning


def test_safe_int_rejects_bools_and_negatives_and_garbage():
    assert _safe_int(10) == 10
    assert _safe_int("12") == 12
    assert _safe_int(3.9) == 3
    assert _safe_int(True) is None
    assert _safe_int(-1) is None
    assert _safe_int("nope") is None
    assert _safe_int(None) is None


def test_record_usage_surfaces_warning_on_provider():
    provider = ClaudeProvider(api_key=None, model="claude-3-5-sonnet-latest")
    provider._record_usage(_response([], usage=None), "complete")  # missing usage
    assert provider.take_usage() == []  # nothing recorded
    warnings = provider.take_usage_warnings()
    assert warnings and "no usage object" in warnings[0]
    assert provider.take_usage_warnings() == []  # drained


def test_record_usage_records_clean_usage():
    provider = ClaudeProvider(api_key=None, model="claude-3-5-sonnet-latest")
    provider._record_usage(
        _response([], usage=_block(input_tokens=50, output_tokens=10)), "complete"
    )
    records = provider.take_usage()
    assert len(records) == 1 and records[0].input_tokens == 50
    assert provider.take_usage_warnings() == []


# --- error mapping: every SDK/network error → a typed error the seam degrades on ----------------


@pytest.mark.parametrize(
    "name", ["APITimeoutError", "APIConnectionError", "RateLimitError", "InternalServerError"]
)
def test_map_provider_error_transient_names_become_timeout(name):
    exc = type(name, (Exception,), {})("boom")
    assert isinstance(_map_provider_error(exc), ProviderTimeout)


@pytest.mark.parametrize("status", [429, 500, 503])
def test_map_provider_error_transient_status_codes_become_timeout(status):
    class _StatusErr(Exception):
        status_code = status

    assert isinstance(_map_provider_error(_StatusErr("x")), ProviderTimeout)


@pytest.mark.parametrize("status", [400, 401, 403, 404])
def test_map_provider_error_client_errors_become_unavailable(status):
    class _AuthErr(Exception):
        status_code = status

    assert isinstance(_map_provider_error(_AuthErr("denied")), ProviderUnavailable)


def test_map_provider_error_unknown_exception_becomes_unavailable():
    assert isinstance(_map_provider_error(ValueError("weird parse bug")), ProviderUnavailable)


def test_map_provider_error_message_includes_class_name():
    err = _map_provider_error(ValueError("the detail"))
    assert "ValueError" in str(err) and "the detail" in str(err)
