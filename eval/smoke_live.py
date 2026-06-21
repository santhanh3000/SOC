"""One-call LIVE Anthropic smoke test — the cheapest possible proof the real wiring works.

This makes a SINGLE, smallest-viable real API call through the actual live path
(`ClaudeProvider._call_anthropic`) — not a stub — and asserts the response parses, token usage is
captured non-zero, and the £ cost computes via ``core.judgement.pricing``. It prints the exact
spend it incurred.

It is **impossible to run by accident**: it requires BOTH

    ANTHROPIC_API_KEY=sk-…           (a dedicated test key with a console spend cap)
    DEOWL_LIVE_SMOKE=1               (explicit opt-in flag)

Run:
    ANTHROPIC_API_KEY=sk-… DEOWL_LIVE_SMOKE=1 uv run python -m eval.smoke_live

It is deliberately NOT a pytest test, so `pytest` can never collect/trigger it. The unit tests stay
stub-based (no key, no network); live-path hardening is covered by tests/test_live_paths.py.
"""

from __future__ import annotations

import os

from core.config import load_env_file

# Smallest-viable prompt: a one-word reply keeps output tokens ~1-2; input is a few dozen tokens.
_SMOKE_SYSTEM = "You are a connectivity probe. Reply with exactly the word: OK"
_SMOKE_USER = "Reply now."


def main() -> int:
    # Bridge .env -> os.environ so ANTHROPIC_API_KEY / ANTHROPIC_MODEL load from the file too.
    # The DEOWL_LIVE_SMOKE opt-in is still required and is not overridden if set inline.
    load_env_file()
    if os.environ.get("DEOWL_LIVE_SMOKE") != "1":
        print(
            "Refusing to run: set DEOWL_LIVE_SMOKE=1 to make a REAL (paid) Anthropic call.\n"
            "  ANTHROPIC_API_KEY=sk-… DEOWL_LIVE_SMOKE=1 uv run python -m eval.smoke_live"
        )
        return 2
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Refusing to run: ANTHROPIC_API_KEY is not set.")
        return 2

    from core.judgement.claude import ClaudeProvider
    from core.judgement.pricing import USD_GBP_RATE, cost_gbp, cost_usd, is_priced

    model = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    provider = ClaudeProvider(api_key=os.environ["ANTHROPIC_API_KEY"], model=model, timeout=30.0)

    print(f"Live smoke test → model={model}  (one minimal call via _call_anthropic)")
    try:
        text = provider._call_anthropic(_SMOKE_SYSTEM, _SMOKE_USER)
    except Exception as exc:  # noqa: BLE001 - smoke test surfaces the exact failure
        print(f"FAIL: live call raised {type(exc).__name__}: {exc}")
        return 1

    # 1) The call returned a parsed string.
    if not isinstance(text, str):
        print(f"FAIL: expected a string response, got {type(text).__name__}")
        return 1
    print(f"  response text: {text!r}")

    # 2) Usage was captured, non-zero input tokens.
    records = provider.take_usage()
    warnings = provider.take_usage_warnings()
    for warning in warnings:
        print(f"  WARNING: {warning}")
    if not records:
        print("FAIL: no usage record captured — cost cannot be measured (see warnings above).")
        return 1
    usage = records[0]
    print(f"  usage: input={usage.input_tokens} output={usage.output_tokens} tokens")
    if usage.input_tokens <= 0:
        print("FAIL: input token count was not positive — usage capture is broken.")
        return 1

    # 3) Cost computes via the pricing table.
    if not is_priced(model):
        print(
            f"FAIL: model {model!r} is not in core/judgement/pricing.py — add it before the eval."
        )
        return 1
    usd = cost_usd(model, usage.input_tokens, usage.output_tokens)
    gbp = cost_gbp(model, usage.input_tokens, usage.output_tokens)
    print(f"  SPEND: ${usd:.6f}  (£{gbp:.6f} at USD_GBP_RATE={USD_GBP_RATE})")
    print("PASS: live wiring works — response parsed, usage captured, cost computed.")
    print(
        "Next: REPLAY_MODE=true uv run python -m eval.harness --provider claude --preflight "
        "--cap-gbp 5.00"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
