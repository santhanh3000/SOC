"""Anthropic token pricing — verify against the live console before each eval run.

This is a deliberate, inspectable table — NOT scraped at runtime, because cost is the kind of
thing you want a human to look at before a spend-capped run. Numbers below are USD per **million**
tokens, taken from Anthropic's published pricing for the listed models. They must be
**re-checked before each LLM evaluation**: a stale table prints the wrong cost-per-case figure.

The functions return GBP using a fixed FX rate kept here for the same reason — eval reports cite
this constant so it's never silently changed.
"""

from __future__ import annotations

# USD per 1,000,000 tokens. Update whenever Anthropic prices change.
PRICING_USD_PER_MTOK: dict[str, dict[str, float]] = {
    "claude-3-5-sonnet-latest": {"input": 3.0, "output": 15.0},
    "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
    "claude-3-5-haiku-latest": {"input": 0.80, "output": 4.0},
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
    "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
    "claude-opus-4-latest": {"input": 15.0, "output": 75.0},
    "claude-sonnet-4-latest": {"input": 3.0, "output": 15.0},
    "claude-sonnet-4-6": {
        "input": 3.0,
        "output": 15.0,
    },  # Sonnet 4.6 — verify vs console before run
    "claude-haiku-4-latest": {"input": 0.80, "output": 4.0},
}

# Conservative USD→GBP rate used in the eval report so swings don't change the headline figure.
# Verify before each run; eval reports should cite this constant.
USD_GBP_RATE: float = 0.78


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """USD cost for one call; 0.0 when the model is unknown (caller should warn loudly)."""
    rates = PRICING_USD_PER_MTOK.get(model)
    if rates is None:
        return 0.0
    return input_tokens / 1_000_000 * rates["input"] + output_tokens / 1_000_000 * rates["output"]


def cost_gbp(model: str, input_tokens: int, output_tokens: int) -> float:
    return cost_usd(model, input_tokens, output_tokens) * USD_GBP_RATE


def is_priced(model: str) -> bool:
    return model in PRICING_USD_PER_MTOK
