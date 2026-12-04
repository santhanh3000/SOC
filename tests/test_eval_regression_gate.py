"""The LLM-eval calibration gate (eval.check_regression) — pure JSON logic, no DB, no API calls.

These prove the gate actually FAILS on the two regression shapes it exists to catch, and PASSES on a
clean report, so a silent calibration regression can no longer slip through unnoticed.
"""

from __future__ import annotations

import json
from pathlib import Path

from eval.check_regression import check_regression, main

_BASELINE = {
    "better_than_deterministic": [
        {"id": "fp-17-admin-bulk-operation", "category": "FP"},
        {"id": "fp-23-routine-admin-login-known-country", "category": "FP"},
    ],
    "worse_than_deterministic": [],
}


def test_clean_report_passes():
    # Same shape as the baseline: nothing worse, both wins held → no problems.
    assert check_regression(dict(_BASELINE), dict(_BASELINE)) == []


def test_any_worse_than_deterministic_is_a_failure():
    report = {
        "better_than_deterministic": _BASELINE["better_than_deterministic"],
        "worse_than_deterministic": [{"id": "tp-04-impossible-travel", "category": "TP"}],
    }
    problems = check_regression(report, _BASELINE)
    assert problems and any("WORSE than the deterministic floor" in p for p in problems)
    assert "tp-04-impossible-travel" in problems[0]


def test_losing_a_baseline_win_is_a_failure():
    # The LLM no longer beats the floor on fp-23 → a calibration regression on a marketed metric.
    report = {
        "better_than_deterministic": [{"id": "fp-17-admin-bulk-operation", "category": "FP"}],
        "worse_than_deterministic": [],
    }
    problems = check_regression(report, _BASELINE)
    assert problems and any("lost the LLM advantage" in p for p in problems)
    assert "fp-23-routine-admin-login-known-country" in problems[0]


def test_extra_new_win_is_not_a_failure():
    # Gaining an additional better-than-deterministic case is an improvement, not a regression.
    report = {
        "better_than_deterministic": _BASELINE["better_than_deterministic"]
        + [{"id": "fp-31-new-win", "category": "FP"}],
        "worse_than_deterministic": [],
    }
    assert check_regression(report, _BASELINE) == []


def test_committed_baseline_artifact_satisfies_its_own_gate():
    # The committed eval/llm_eval_regression.json must itself pass the gate (self-consistency).
    path = Path(__file__).resolve().parent.parent / "eval" / "llm_eval_regression.json"
    committed = json.loads(path.read_text(encoding="utf-8"))
    assert committed.get("worse_than_deterministic") == []
    assert check_regression(committed, committed) == []


def test_cli_exit_codes(tmp_path):
    clean = tmp_path / "clean.json"
    clean.write_text(json.dumps(_BASELINE), encoding="utf-8")
    assert main(["--report", str(clean), "--baseline", str(clean)]) == 0

    regressed = tmp_path / "regressed.json"
    regressed.write_text(
        json.dumps(
            {
                "better_than_deterministic": [],
                "worse_than_deterministic": [{"id": "tp-04", "category": "TP"}],
            }
        ),
        encoding="utf-8",
    )
    assert main(["--report", str(regressed), "--baseline", str(clean)]) == 1

    # A missing file is a usage error (exit 2), never a silent pass.
    assert main(["--report", str(tmp_path / "nope.json"), "--baseline", str(clean)]) == 2
