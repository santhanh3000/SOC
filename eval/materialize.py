"""Write each labelled case to ``eval/cases/<id>/`` for human inspection / review.

Each per-case directory contains:
  * ``alerts.json``  — the alert spec
  * ``baseline.json`` (when present) — the entity baseline pre-populated for the case
  * ``label.json``   — the expected verdict + analyst notes

Run with:  uv run python -m eval.materialize
"""

from __future__ import annotations

import json
from pathlib import Path

from eval.cases import CASES, summary

OUT_DIR = Path(__file__).resolve().parent / "cases"


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str) + "\n", encoding="utf-8")


def materialize() -> None:
    for case in CASES:
        case_dir = OUT_DIR / case["id"]
        case_dir.mkdir(parents=True, exist_ok=True)
        _write_json(case_dir / "alerts.json", case["alerts"])
        if case.get("baseline"):
            _write_json(case_dir / "baseline.json", case["baseline"])
        _write_json(
            case_dir / "label.json",
            {
                "id": case["id"],
                "category": case["category"],
                "description": case["description"],
                "expected_label": case["expected_label"],
                "expected_priority": sorted(case["expected_priority"]),
                "expected_techniques": sorted(case["expected_techniques"]),
                "analyst_notes": case["analyst_notes"],
            },
        )
    print(f"Materialised {len(CASES)} cases → {OUT_DIR}")
    print("Summary:", summary())


if __name__ == "__main__":  # pragma: no cover
    materialize()
