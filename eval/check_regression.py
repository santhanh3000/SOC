"""Fail-the-build gate for the LLM-tier calibration claim.

The product markets a calibration property: on the labelled eval set the LLM tier is never WORSE
than the deterministic floor, and it is strictly BETTER on specific false-positive cases.
`eval.harness` (``regression_vs_deterministic``) already computes that comparison and writes it to
``eval/llm_eval_regression.json``; what was missing was an automated *gate* that turns the committed
snapshot into an enforced invariant. This is that gate.

It is pure JSON logic — no DB, no network, no Anthropic API call — so it is unit-tested without
spend. A CI job (scheduled / pre-release, NOT per-PR, because the live eval costs money) runs the
eval to regenerate the report, then runs this checker against the committed baseline.

Invariant enforced:
  1. HARD — ``worse_than_deterministic`` must be empty: no labelled case may regress below the
     deterministic floor (that would be a safety-relevant *and* quality regression).
  2. SOFT-but-failing — no case in the committed baseline's ``better_than_deterministic`` may drop
     out: losing an advertised "LLM beats the floor" win is a calibration regression on a marketed
     metric.

Exit code 0 = invariant holds; 1 = a regression was detected (with a human-readable reason); 2 = a
usage / file error.

Run (after an eval run has regenerated the report):
    uv run python -m eval.check_regression \
        --report eval/llm_eval_regression.json --baseline <committed-baseline.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_DEFAULT = Path(__file__).resolve().parent / "llm_eval_regression.json"


def _ids(entries: list[dict[str, Any]] | None) -> set[str]:
    return {str(e.get("id")) for e in (entries or []) if e.get("id") is not None}


def check_regression(report: dict[str, Any], baseline: dict[str, Any]) -> list[str]:
    """Return a list of human-readable regression reasons (empty list = the invariant holds).

    ``report`` is a freshly-generated regression comparison; ``baseline`` is the committed snapshot
    the report is measured against. Both have the shape produced by
    ``eval.harness.regression_vs_deterministic``:
    ``{better_than_deterministic, worse_than_deterministic}``.
    """
    problems: list[str] = []

    worse = report.get("worse_than_deterministic") or []
    if worse:
        ids = ", ".join(sorted(_ids(worse))) or "(unnamed)"
        problems.append(
            f"{len(worse)} case(s) are now WORSE than the deterministic floor: {ids}. "
            "The LLM tier must never underperform the deterministic verdict on the labelled set."
        )

    lost = _ids(baseline.get("better_than_deterministic")) - _ids(
        report.get("better_than_deterministic")
    )
    if lost:
        problems.append(
            f"lost the LLM advantage on {len(lost)} case(s) that beat the deterministic floor in "
            f"the baseline: {', '.join(sorted(lost))}. This is a calibration regression on a "
            "marketed metric."
        )

    return problems


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LLM-eval calibration regression gate.")
    parser.add_argument(
        "--report",
        type=Path,
        default=_DEFAULT,
        help="Freshly-generated regression report (default: eval/llm_eval_regression.json).",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=_DEFAULT,
        help="Committed baseline to measure against (default: the same file — pass a saved copy in "
        "CI, since the eval run overwrites the report in place).",
    )
    args = parser.parse_args(argv)

    try:
        report = _load(args.report)
        baseline = _load(args.baseline)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"eval-gate: could not read report/baseline: {exc}", file=sys.stderr)
        return 2

    problems = check_regression(report, baseline)
    if problems:
        print("eval-gate: CALIBRATION REGRESSION DETECTED", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    better = len(report.get("better_than_deterministic") or [])
    print(f"eval-gate: OK — 0 worse-than-deterministic, {better} better-than-deterministic held.")
    return 0


if __name__ == "__main__":  # pragma: no cover - thin CLI
    raise SystemExit(main())
