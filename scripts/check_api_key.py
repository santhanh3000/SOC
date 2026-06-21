"""Confirm the Anthropic API key is wired — WITHOUT ever printing it (SETUP_API_KEY).

Loads ``.env`` exactly as the eval harness and live smoke test do (``core.config.load_env_file`` ->
``os.environ``), then reports only SAFE facts: is the key set, is it still the placeholder, its
length and last 4 characters, the model, and whether that model is priced (so the cost cap works).
It NEVER prints the key. Run after pasting your real key into ``.env``:

    uv run python -m scripts.check_api_key
"""

from __future__ import annotations

import os

from core.config import load_env_file

PLACEHOLDER = "PASTE_YOUR_KEY_HERE"
DEFAULT_MODEL = "claude-3-5-sonnet-latest"


def main() -> int:
    load_env_file()  # same .env -> os.environ bridge the harness/smoke use
    key = os.environ.get("ANTHROPIC_API_KEY")
    model = os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL)

    if not key or not key.strip():
        print("key loaded: NO — ANTHROPIC_API_KEY is unset or empty. Check .env at the repo root.")
        return 1
    if key.strip() == PLACEHOLDER:
        print(
            "key loaded: NO — still the placeholder. Open .env and replace "
            "ANTHROPIC_API_KEY=PASTE_YOUR_KEY_HERE with your real key, then re-run this."
        )
        return 1

    # Safe to show: length + last 4 only (sanctioned by SETUP_API_KEY) — never the full value.
    print(f"key loaded: YES — length {len(key)}, ends …{key[-4:]}")
    print(f"model: {model}")

    from core.judgement.pricing import is_priced

    if is_priced(model):
        print("model priced: YES — the £ cost cap can compute per-call spend.")
        return 0
    print(f"model priced: NO — add {model!r} to core/judgement/pricing.py before the eval.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
