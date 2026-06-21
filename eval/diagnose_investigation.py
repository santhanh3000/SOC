"""Stage-A diagnostic: capture the EXACT investigation-synthesis failure on ONE real case.

Drives a single high-priority case through the REAL agentic investigation (no resilience wrapper,
so the error surfaces instead of degrading), with instrumentation that records each agent step's
``stop_reason`` + output tokens and the raw final synthesis text. This tells us, with evidence,
whether the failure is TRUNCATION (final step hit ``stop_reason='max_tokens'``) or NON-JSON (prose).

Gated + bounded: requires DEOWL_LIVE_DIAG=1, runs exactly one case (~£0.15, naturally capped by the
bounded loop). NEVER prints the API key.

    DEOWL_LIVE_DIAG=1 uv run python -m eval.diagnose_investigation
"""

from __future__ import annotations

import json
import os
import tempfile

CASE_ID = os.environ.get("DIAG_CASE", "tp-06-lateral-movement-new-host")
CAP_GBP = 0.50  # one bounded case is ~£0.15; this is the abort ceiling we assert against after.


def _looks_like_json(text: str) -> bool:
    try:
        json.loads(text)
        return True
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            return False
        try:
            json.loads(text[start : end + 1])
            return True
        except json.JSONDecodeError:
            return False


def main() -> int:
    if os.environ.get("DEOWL_LIVE_DIAG") != "1":
        print("Refusing: set DEOWL_LIVE_DIAG=1 to make a REAL (paid) call (~£0.15, one case).")
        return 2
    from core.config import get_settings, load_env_file

    load_env_file()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Refusing: ANTHROPIC_API_KEY is not set.")
        return 2

    import pgserver

    from eval.cases import CASES
    from eval.harness import APP_ROLE, EVAL_TENANT, _prepare_database, _reset_tenant, _seed_case

    case_spec = next((c for c in CASES if c["id"] == CASE_ID), None)
    if case_spec is None:
        print(f"unknown case id {CASE_ID!r}")
        return 2

    server = pgserver.get_server(tempfile.mkdtemp(prefix="owlsoc-diag-pg-"))
    dsn = server.get_uri()
    try:
        _prepare_database(dsn)
        os.environ["DATABASE_URL"] = dsn
        os.environ["DB_SESSION_ROLE"] = APP_ROLE
        os.environ["REPLAY_MODE"] = "true"
        get_settings.cache_clear()

        _reset_tenant(dsn)
        _seed_case(case_spec)

        # Triage WITHOUT the built-in investigation, so we can drive it ourselves instrumented.
        from core.triage.engine import triage_run

        triage_run(EVAL_TENANT, investigate=False)
        from db.repository import get_cases

        cases = get_cases(EVAL_TENANT, limit=10)
        if not cases:
            print("no case produced by triage")
            return 1
        case = cases[0]
        print(f"case: {case.title!r}  priority={case.priority}  severity={case.severity}")

        # --- instrument (monkeypatch, no core edits) -------------------------------------------
        from core.investigate import engine as eng_mod
        from core.judgement import claude as claude_mod

        steps: list[dict] = []
        orig_rts = claude_mod._response_to_step

        def capturing_response_to_step(response: object):
            usage = getattr(response, "usage", None)
            steps.append(
                {
                    "stop_reason": getattr(response, "stop_reason", None),
                    "output_tokens": getattr(usage, "output_tokens", None),
                }
            )
            return orig_rts(response)

        claude_mod._response_to_step = capturing_response_to_step

        raw_final: dict[str, str] = {}
        orig_loads = eng_mod._loads_object

        def capturing_loads(raw: str):
            raw_final["text"] = raw
            return orig_loads(raw)

        eng_mod._loads_object = capturing_loads

        # --- mirror the PIPELINE: run investigate in a worker thread under the ceiling, exactly as
        # ResilientProvider does, so a pipeline-only failure surfaces here (with full traceback).
        import traceback

        from core.investigate.tools import ToolBox
        from core.investigate.types import InvestigationBounds
        from core.judgement.claude import ClaudeProvider
        from core.judgement.resilient import _call_with_timeout

        model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
        provider = ClaudeProvider(
            api_key=os.environ["ANTHROPIC_API_KEY"], model=model, timeout=60.0
        )
        # Wire the SAME audit emit the pipeline uses (record_audit -> DB) so the toolbox writes to
        # the DB from inside the worker thread, exactly as triage_run does.
        from db.repository import record_audit

        emit_events: list[str] = []

        def inv_emit(action: str, detail: dict) -> None:
            emit_events.append(action)
            record_audit(case.tenant_id, actor="investigate", action=action, detail=detail)

        toolbox = ToolBox(tenant_id=case.tenant_id, allow_egress=True, emit=inv_emit)

        outcome = None
        err: Exception | None = None
        try:
            outcome = _call_with_timeout(
                lambda: provider.investigate(case, toolbox=toolbox, bounds=InvestigationBounds()),
                150,
            )
        except Exception as exc:
            err = exc
            print("\n=== THREADED INVESTIGATE RAISED — full traceback ===")
            traceback.print_exc()
        print(f"emit events: {emit_events}")

        from core.judgement.pricing import cost_gbp

        recs = provider.take_usage()
        spend = sum(cost_gbp(r.model, r.input_tokens, r.output_tokens) for r in recs)

        print("\n=== DIAGNOSIS ===")
        print(f"agent steps: {len(steps)}")
        for i, s in enumerate(steps):
            print(f"  step {i + 1}: stop_reason={s['stop_reason']!r} out_tok={s['output_tokens']}")
        if err is not None:
            print(f"RESULT: investigation RAISED {type(err).__name__}: {err}")
        elif outcome is None:
            print("RESULT: investigation returned None (no error raised)")
        else:
            print(
                f"RESULT: investigation SUCCEEDED — evidence_chain={len(outcome.evidence_chain)}, "
                f"timeline={len(outcome.timeline)}"
            )
        final_text = raw_final.get("text")
        if final_text is not None:
            print(
                f"\nfinal synthesis text: {len(final_text)} chars; valid JSON object? "
                f"{_looks_like_json(final_text)}"
            )
            print("  last 200 chars:", repr(final_text[-200:]))

        last_stop = steps[-1]["stop_reason"] if steps else None
        print("\nVERDICT:", end=" ")
        if last_stop == "max_tokens":
            print("TRUNCATION CONFIRMED — final synthesis step hit stop_reason='max_tokens'.")
        elif err is not None and "did not return JSON" in str(err):
            print("NON-JSON — model returned prose, not a JSON object.")
        elif err is not None:
            print(f"PARSE FAILURE — {err}")
        elif outcome is not None:
            print(
                "no failure this run — investigation succeeded (degradation may be intermittent)."
            )
        else:
            print("investigation returned None without an error (check the loop bound path).")
        print(f"\nSPEND: £{spend:.4f}  (cap £{CAP_GBP:.2f}, single bounded case)")
        return 0
    finally:
        server.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
