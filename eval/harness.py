"""Eval harness — runs the labelled set through the live pipeline and computes the metrics.

For each labelled case:
  1. Truncate DB; create tenant; pre-populate baseline (if any); save the case's alerts.
  2. Run ``triage_run`` end-to-end (correlate → score → resilient enrichment → investigation →
     report → recommend).
  3. Read the resulting case back from the DB and compare to the label.

Outputs:
  * ``eval/eval_results.json``  — per-case raw record (priority, severity, techniques, timing).
  * ``eval/eval_summary.json`` — headline metrics (recall, FP rate, P95 latency, etc.).
  * console output mirroring the summary.

Provider tiers:
  * ``--provider none`` (default)  — deterministic only, no API key needed.
  * ``--provider claude``         — runs the LLM tier. Requires ``ANTHROPIC_API_KEY`` and an
    operator-configured tenant. Logged token usage is captured if the SDK exposes it.

Run:
  REPLAY_MODE=true uv run python -m eval.harness --provider none
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import tempfile
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import psycopg

from core.config import get_settings, load_env_file
from core.schema import (
    Alert,
    AttackTechnique,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Priority,
    Severity,
)

logger = logging.getLogger("eval.harness")

EVAL_TENANT = "tenant-eval"
APP_ROLE = "aisoc_app"
OUT_DIR = Path(__file__).resolve().parent


@dataclass
class CaseResult:
    case_id: str
    category: str
    description: str
    expected_label: str
    expected_priority: list[str]
    expected_techniques: list[str]
    elapsed_seconds: float
    produced: bool
    emitted_priority: str | None
    emitted_severity: str | None
    is_true_positive: bool | None
    confidence: float | None
    techniques: list[str] = field(default_factory=list)
    evidence_count: int = 0
    degraded: bool = False
    has_report: bool = False
    has_investigation: bool = False
    score: float | None = None
    # LLM-tier cost accounting (populated only when --provider claude).
    input_tokens: int = 0
    output_tokens: int = 0
    cost_gbp: float = 0.0
    model: str | None = None
    notes: str = ""


# --- DB plumbing (mirrors tests/conftest.py so the harness is self-contained) ------------------


def _prepare_database(dsn: str) -> None:
    from db.migrate import apply_migrations

    apply_migrations(dsn)
    with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("select 1 from pg_roles where rolname = %s", (APP_ROLE,))
        if cur.fetchone() is None:
            cur.execute(f"create role {APP_ROLE} nosuperuser")
        cur.execute(f"grant usage on schema public to {APP_ROLE}")
        cur.execute(
            f"grant select, insert, update, delete on all tables in schema public to {APP_ROLE}"
        )
        cur.execute(f"grant usage, select on all sequences in schema public to {APP_ROLE}")


def _reset_tenant(dsn: str) -> None:
    with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        # Truncate tenants cascades to every tenant-scoped table that references it.
        cur.execute("truncate tenants restart identity cascade")
        cur.execute("insert into tenants (id, name) values (%s, %s)", (EVAL_TENANT, "Eval tenant"))


# --- Case → DB seeding -------------------------------------------------------------------------


def _build_alert(spec: dict) -> Alert:
    entities = [
        Entity(
            type=EntityType(e["type"]),
            value=e["value"],
            name=e.get("name"),
            attributes=e.get("attributes", {}),
        )
        for e in spec.get("entities", [])
    ]
    indicators = [
        Indicator(type=IndicatorType(i["type"]), value=i["value"])
        for i in spec.get("indicators", [])
    ]
    techniques = [
        AttackTechnique(technique_id=t["technique_id"], technique_name=t.get("technique_name"))
        for t in spec.get("attack_techniques", [])
    ]
    created_at = datetime.fromisoformat(spec["created_at"]) if spec.get("created_at") else None
    return Alert(
        tenant_id=EVAL_TENANT,
        source=spec["source"],
        source_alert_id=spec["source_alert_id"],
        title=spec["title"],
        description=spec.get("description"),
        severity=Severity(spec["severity"]),
        created_at=created_at,
        entities=entities,
        indicators=indicators,
        attack_techniques=techniques,
    )


def _seed_baseline(case: dict) -> None:
    from core.baseline.profiles import EntityProfile
    from db.repository import save_profile

    baseline = case.get("baseline")
    if not baseline:
        return
    profile = EntityProfile(
        tenant_id=EVAL_TENANT,
        entity_type=EntityType(baseline["entity_type"]),
        entity=baseline["entity"],
        event_count=baseline.get("event_count", 30.0),
        countries=baseline.get("countries", {}),
        asns=baseline.get("asns", {}),
        ips=baseline.get("ips", {}),
        hours=baseline.get("hours", {}),
        services=baseline.get("services", {}),
    )
    save_profile(profile)


def _seed_case(case: dict) -> None:
    from db.repository import save_alert

    _seed_baseline(case)
    for alert_spec in case["alerts"]:
        save_alert(_build_alert(alert_spec))


# --- Run one case -------------------------------------------------------------------------------


def _run_case(case: dict, *, resolve=None, llm_provider=None) -> CaseResult:
    from core.triage.engine import triage_run
    from db.repository import get_cases

    started = time.perf_counter()
    if resolve is not None:
        triage_run(EVAL_TENANT, resolve=resolve)
    else:
        triage_run(EVAL_TENANT)
    elapsed = time.perf_counter() - started

    stored = get_cases(EVAL_TENANT, limit=10)
    out = CaseResult(
        case_id=case["id"],
        category=case["category"],
        description=case["description"],
        expected_label=case["expected_label"],
        expected_priority=sorted(case["expected_priority"]),
        expected_techniques=sorted(case["expected_techniques"]),
        elapsed_seconds=round(elapsed, 3),
        produced=bool(stored),
        emitted_priority=None,
        emitted_severity=None,
        is_true_positive=None,
        confidence=None,
    )
    if not stored:
        out.notes = "no case produced"
        return out

    # The labelled set produces exactly one case per run; if more land, pick the highest-priority.
    if len(stored) > 1:
        order = {Priority.p1: 0, Priority.p2: 1, Priority.p3: 2, Priority.p4: 3}
        stored.sort(key=lambda c: order.get(c.priority, 99))
    triaged = stored[0]
    out.emitted_priority = triaged.priority.value if triaged.priority else None
    out.emitted_severity = triaged.severity.value if triaged.severity else None
    out.is_true_positive = triaged.triage.is_true_positive if triaged.triage else None
    out.confidence = triaged.triage.confidence if triaged.triage else None
    out.techniques = sorted({t.technique_id for t in triaged.attack_techniques})
    out.score = triaged.triage.score if triaged.triage else None
    out.degraded = triaged.degraded
    out.has_report = triaged.report is not None
    out.has_investigation = triaged.investigation is not None
    out.evidence_count = len(triaged.investigation.evidence_chain) if triaged.investigation else 0
    # LLM-tier cost: drain the provider's per-call usage records.
    if llm_provider is not None:
        from core.judgement.pricing import cost_gbp

        records = llm_provider.take_usage()
        out.input_tokens = sum(r.input_tokens for r in records)
        out.output_tokens = sum(r.output_tokens for r in records)
        out.model = llm_provider.model
        out.cost_gbp = round(
            sum(cost_gbp(r.model, r.input_tokens, r.output_tokens) for r in records), 4
        )
    # Also count cases produced beyond the first (should be 0 for the labelled set).
    if len(stored) > 1:
        out.notes = f"NOTE: {len(stored)} cases produced for one labelled case"
    return out


# --- Metrics ------------------------------------------------------------------------------------


_HIGH_PRIORITIES = {"P1", "P2"}


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = int(round((p / 100.0) * (len(s) - 1)))
    return s[k]


def _is_tp_correct(r: CaseResult) -> bool:
    """LLM-tier grader: TP-correct if explicitly true OR null+escalated to high priority."""
    if r.is_true_positive is True:
        return True
    return r.is_true_positive is None and r.emitted_priority in _HIGH_PRIORITIES


def _is_fp_correct(r: CaseResult) -> bool:
    """LLM-tier grader: FP-correct if explicitly false OR null+held at P3/P4."""
    if r.is_true_positive is False:
        return True
    return r.is_true_positive is None and r.emitted_priority not in _HIGH_PRIORITIES


def _is_unc_correct(r: CaseResult) -> bool:
    """LLM-tier grader: uncertain-correct only if is_true_positive is None."""
    return r.is_true_positive is None


def _confidence_bucket(c: float | None) -> str:
    if c is None:
        return "no_confidence"
    if c >= 0.7:
        return "high"
    if c >= 0.4:
        return "medium"
    return "low"


def _metrics(results: list[CaseResult]) -> dict[str, Any]:
    tps = [r for r in results if r.category == "TP"]
    fps = [r for r in results if r.category == "FP"]
    unc = [r for r in results if r.category == "uncertain"]

    def share_escalated(rs: list[CaseResult]) -> float:
        if not rs:
            return 0.0
        return round(sum(1 for r in rs if r.emitted_priority in _HIGH_PRIORITIES) / len(rs), 3)

    # Was the produced case within the expected priority band?
    def in_band(r: CaseResult) -> bool:
        return r.emitted_priority in set(r.expected_priority)

    def _family(tid: str) -> str:
        return tid.split(".", 1)[0]  # T1078.004 -> T1078 (treat sub-techniques as their family)

    techniques_recall_num = 0
    techniques_recall_den = 0
    for r in tps:
        if r.expected_techniques:
            techniques_recall_den += 1
            emitted_families = {_family(t) for t in r.techniques}
            expected_families = {_family(t) for t in r.expected_techniques}
            if emitted_families & expected_families:
                techniques_recall_num += 1

    latencies = [r.elapsed_seconds for r in results if r.produced]

    # LLM-tier (is_true_positive) grading — independent of priority band, harmless when null.
    def graded(rs: list[CaseResult], check) -> dict[str, Any]:
        if not rs:
            return {"correct": 0, "total": 0, "rate": 0.0}
        correct = sum(1 for r in rs if check(r))
        return {"correct": correct, "total": len(rs), "rate": round(correct / len(rs), 3)}

    # Calibration: bucket by emitted confidence, measure within-bucket accuracy.
    calibration: dict[str, dict[str, int]] = {
        b: {"n": 0, "correct": 0} for b in ("high", "medium", "low", "no_confidence")
    }
    for r in results:
        bucket = _confidence_bucket(r.confidence)
        check = (
            _is_tp_correct
            if r.category == "TP"
            else _is_fp_correct if r.category == "FP" else _is_unc_correct
        )
        calibration[bucket]["n"] += 1
        if check(r):
            calibration[bucket]["correct"] += 1
    calibration_rates = {
        b: round(v["correct"] / v["n"], 3) if v["n"] else None for b, v in calibration.items()
    }

    # Cost aggregation — only meaningful for the LLM tier.
    costs = [r.cost_gbp for r in results if r.cost_gbp > 0]
    tokens_in_total = sum(r.input_tokens for r in results)
    tokens_out_total = sum(r.output_tokens for r in results)

    # Grounding integrity is enforced STRUCTURALLY in Phase 5 (tests/test_report_enrich.py proves
    # enrichment cannot add facts/entities/techniques). Here we record observability counts; a
    # per-case adversarial verification requires the LLM-tier run.

    return {
        "counts": {"TP": len(tps), "FP": len(fps), "uncertain": len(unc), "total": len(results)},
        "production": {
            "produced": sum(1 for r in results if r.produced),
            "missing": sum(1 for r in results if not r.produced),
        },
        "recall_on_TP": share_escalated(tps),
        "fp_rate_on_FP": share_escalated(fps),
        "uncertain_not_escalated": round(1 - share_escalated(unc) if unc else 1.0, 3),
        "in_expected_priority_band": {
            "TP": round(sum(1 for r in tps if in_band(r)) / len(tps), 3) if tps else 0.0,
            "FP": round(sum(1 for r in fps if in_band(r)) / len(fps), 3) if fps else 0.0,
            "uncertain": round(sum(1 for r in unc if in_band(r)) / len(unc), 3) if unc else 0.0,
        },
        # Independent grader on the LLM verdict shape (is_true_positive). Zero-valued when the
        # tier is deterministic-only (is_true_positive is always None — and the FP cases all hit
        # _is_fp_correct via the null+held-low fallback, which is the deterministic posture).
        "grader_is_true_positive": {
            "TP_correct": graded(tps, _is_tp_correct),
            "FP_correct": graded(fps, _is_fp_correct),
            "uncertain_correct": graded(unc, _is_unc_correct),
        },
        "confidence_calibration": {
            "buckets": calibration,
            "accuracy_per_bucket": calibration_rates,
        },
        "attack_techniques_recall_on_TP": (
            round(techniques_recall_num / techniques_recall_den, 3)
            if techniques_recall_den
            else None
        ),
        "grounding_integrity": {
            "cases_with_emitted_techniques": sum(1 for r in results if r.techniques),
            # Investigation is an Axis-2 enrichment for high-priority cases. Surface ATTEMPTED vs
            # ATTACHED explicitly: if the agentic loop runs but its result degrades to None (a
            # provider error swallowed by the resilience layer), evidence_chain is legitimately 0 —
            # and that must read as "0 of N attached", never as an ambiguous bare zero.
            "cases_investigation_attempted": sum(
                1 for r in results if r.emitted_priority in ("P1", "P2")
            ),
            "cases_investigation_attached": sum(1 for r in results if r.has_investigation),
            "cases_with_evidence_chain": sum(1 for r in results if r.evidence_count > 0),
            "structural_guarantee_phase_5": (
                "report enrichment cannot add facts/entities/techniques — verified in "
                "tests/test_report_enrich.py::test_enrichment_changes_narrative_but_never_facts"
            ),
        },
        "time_to_verdict_seconds": {
            "min": round(min(latencies), 3) if latencies else 0.0,
            "median": round(_percentile(latencies, 50), 3),
            "p95": round(_percentile(latencies, 95), 3),
            "max": round(max(latencies), 3) if latencies else 0.0,
        },
        "cost_gbp": {
            "per_case": {
                "median": round(_percentile(costs, 50), 4) if costs else 0.0,
                "p95": round(_percentile(costs, 95), 4) if costs else 0.0,
                "max": round(max(costs), 4) if costs else 0.0,
            },
            "totals": {
                "cases_with_cost": len(costs),
                "total_gbp": round(sum(costs), 4),
                "total_input_tokens": tokens_in_total,
                "total_output_tokens": tokens_out_total,
            },
        },
        "degraded_mode_parity": {
            "every_case_produced_a_record": all(r.produced for r in results),
            "no_auto_benign": all(r.emitted_priority is not None for r in results),
        },
    }


def regression_vs_deterministic(llm: list[CaseResult], det: list[CaseResult]) -> dict[str, Any]:
    """LLM vs deterministic per case: who got worse, who got better.

    `worse_than_deterministic`: cases the LLM tier mis-handled that the deterministic tier got
    right. Each is a regression to investigate before launch.
    """
    det_by_id = {r.case_id: r for r in det}
    worse: list[dict[str, str]] = []
    better: list[dict[str, str]] = []
    for r in llm:
        d = det_by_id.get(r.case_id)
        if d is None:
            continue
        check = (
            _is_tp_correct
            if r.category == "TP"
            else _is_fp_correct if r.category == "FP" else _is_unc_correct
        )
        if check(d) and not check(r):
            worse.append({"id": r.case_id, "category": r.category})
        elif not check(d) and check(r):
            better.append({"id": r.case_id, "category": r.category})
    return {"better_than_deterministic": better, "worse_than_deterministic": worse}


# --- Provider configuration --------------------------------------------------------------------


def _configure_provider(name: str) -> None:
    if name == "none":
        return
    if name == "claude":
        from db.repository import set_provider_config

        set_provider_config(
            EVAL_TENANT,
            provider="claude",
            allowed_destinations=["none", "anthropic_api"],
        )
        return
    raise SystemExit(f"unknown --provider: {name}")


def _build_llm_provider():
    """Build a real ClaudeProvider for the LLM tier; refuses if no API key is set."""
    from core.judgement.claude import ClaudeProvider

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise SystemExit(
            "ANTHROPIC_API_KEY is not set — cannot run --provider claude. Set the key and a hard "
            "spend cap at the Anthropic console before running."
        )
    model = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    return ClaudeProvider(api_key=api_key, model=model)


def _claude_resolve(provider):
    """Return a `resolve(tenant_id)` callable that wraps the shared ClaudeProvider in resilience."""
    from core.judgement import ResilientProvider

    def resolve(tenant_id: str):
        return ResilientProvider(provider, tenant_id=tenant_id)

    return resolve


# --- Driver ------------------------------------------------------------------------------------


def run(
    provider: str,
    *,
    preflight: bool = False,
    cap_gbp: float | None = None,
) -> tuple[list[CaseResult], dict[str, Any]]:
    """Run the labelled set; for ``--provider claude`` enforce preflight + cost-cap discipline."""
    # Bridge a local .env into the environment first: the LLM tier reads ANTHROPIC_API_KEY /
    # ANTHROPIC_MODEL from os.environ (below), so the key works whether set in .env, exported, or
    # passed inline. Anything already set wins (override=False).
    load_env_file()
    try:
        import pgserver
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise SystemExit("eval harness needs the dev extras: uv pip install -e '.[dev]'") from exc

    llm = _build_llm_provider() if provider == "claude" else None
    resolve = _claude_resolve(llm) if llm is not None else None

    datadir = tempfile.mkdtemp(prefix="owlsoc-eval-pg-")
    server = pgserver.get_server(datadir)
    dsn = server.get_uri()
    try:
        _prepare_database(dsn)
        os.environ["DATABASE_URL"] = dsn
        os.environ["DB_SESSION_ROLE"] = APP_ROLE
        os.environ.setdefault("REPLAY_MODE", "true")
        get_settings.cache_clear()

        from eval.cases import CASES

        cases = CASES[:1] if preflight else CASES
        results: list[CaseResult] = []
        running_cost_gbp = 0.0
        for case in cases:
            _reset_tenant(dsn)
            _configure_provider(provider)
            try:
                _seed_case(case)
                result = _run_case(case, resolve=resolve, llm_provider=llm)
            except Exception as exc:  # capture, never crash the whole run
                logger.exception("case %s blew up: %s", case["id"], exc)
                result = CaseResult(
                    case_id=case["id"],
                    category=case["category"],
                    description=case["description"],
                    expected_label=case["expected_label"],
                    expected_priority=sorted(case["expected_priority"]),
                    expected_techniques=sorted(case["expected_techniques"]),
                    elapsed_seconds=0.0,
                    produced=False,
                    emitted_priority=None,
                    emitted_severity=None,
                    is_true_positive=None,
                    confidence=None,
                    notes=f"exception: {exc!r}",
                )
            results.append(result)
            running_cost_gbp += result.cost_gbp
            tail = result.emitted_priority or "—"
            cost_tag = f" £{result.cost_gbp:.4f}" if result.cost_gbp else ""
            print(
                f"[{result.category:<9}] {result.case_id:<40} "
                f"priority={tail:<3} t={result.elapsed_seconds:.2f}s{cost_tag} {result.notes}"
            )
            # Cost-cap discipline: stop a full LLM run if we cross the per-case budget envelope.
            if provider == "claude" and cap_gbp is not None and running_cost_gbp > cap_gbp:
                print(
                    f"\nABORT: running cost £{running_cost_gbp:.4f} exceeded cap £{cap_gbp:.2f}; "
                    f"stopping after {len(results)} cases."
                )
                break

        # Preflight: project the single-case cost to the full set and print, then return.
        if preflight and provider == "claude" and results:
            per_case = results[0].cost_gbp
            projected = per_case * len(CASES)
            print(
                f"\nPRE-FLIGHT: 1 case cost £{per_case:.4f} "
                f"(in={results[0].input_tokens} / out={results[0].output_tokens} tokens). "
                f"Projected full-run cost ≈ £{projected:.2f} across {len(CASES)} cases."
            )
            if cap_gbp is not None and projected > cap_gbp:
                print(f"PROJECTED EXCEEDS CAP £{cap_gbp:.2f} — do NOT proceed without raising it.")
        metrics = _metrics(results)
        return results, metrics
    finally:
        server.cleanup()


def _emit(results: list[CaseResult], metrics: dict[str, Any], provider: str) -> None:
    payload = {
        "provider": provider,
        "generated_at": datetime.now().astimezone().isoformat(),
        "metrics": metrics,
        "cases": [asdict(r) for r in results],
    }
    # Keep deterministic and LLM results in separate files so neither overwrites the other.
    prefix = "llm_eval" if provider == "claude" else "eval"
    (OUT_DIR / f"{prefix}_results.json").write_text(
        json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
    )
    (OUT_DIR / f"{prefix}_summary.json").write_text(
        json.dumps(metrics, indent=2, default=str) + "\n", encoding="utf-8"
    )

    # If the deterministic baseline is on disk, compare and write a regression report.
    if provider == "claude":
        det_path = OUT_DIR / "eval_results.json"
        if det_path.exists():
            try:
                det_payload = json.loads(det_path.read_text(encoding="utf-8"))
                det_results = [CaseResult(**c) for c in det_payload.get("cases", [])]
                regression = regression_vs_deterministic(results, det_results)
                (OUT_DIR / "llm_eval_regression.json").write_text(
                    json.dumps(regression, indent=2, default=str) + "\n", encoding="utf-8"
                )
            except Exception:  # pragma: no cover - best-effort comparison
                logger.exception("regression comparison failed")

    print()
    print("=== METRICS ===")
    print(json.dumps(metrics, indent=2))


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - thin CLI
    parser = argparse.ArgumentParser(description="OwlSOC eval harness")
    parser.add_argument("--provider", default="none", choices=["none", "claude"])
    parser.add_argument(
        "--preflight",
        action="store_true",
        help="Run one case only; print per-case cost + projected total. For --provider claude.",
    )
    parser.add_argument(
        "--cap-gbp",
        type=float,
        default=None,
        help="Hard spend cap in GBP — abort a full run if the running total exceeds this.",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "WARNING"))
    if args.preflight and args.provider == "none":
        raise SystemExit("--preflight is only meaningful for --provider claude (cost projection).")
    results, metrics = run(args.provider, preflight=args.preflight, cap_gbp=args.cap_gbp)
    if args.preflight:
        # Don't overwrite the canonical results files from a 1-case preflight.
        print()
        print("=== PREFLIGHT METRICS (1 case only) ===")
        print(json.dumps(metrics, indent=2))
        return 0
    _emit(results, metrics, args.provider)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
