"""Recompute the eval summary metrics from a saved ``*_results.json`` — no paid re-run.

The per-case records persisted by the harness contain everything ``_metrics`` needs, so the summary
(including any newly-added counters) can be re-derived offline from a prior run. Use this after
improving a metric, instead of spending another paid eval.

    uv run python -m eval.recompute_summary eval/llm_eval_results.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from eval.harness import CaseResult, _metrics


def recompute(results_path: str) -> dict:
    payload = json.loads(Path(results_path).read_text(encoding="utf-8"))
    results = [CaseResult(**case) for case in payload["cases"]]
    return _metrics(results)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("usage: python -m eval.recompute_summary <results.json>")
        return 2
    metrics = recompute(argv[0])
    print(json.dumps(metrics["grounding_integrity"], indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover - thin CLI
    raise SystemExit(main())
