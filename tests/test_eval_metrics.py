"""Guard: the eval ``grounding_integrity`` metric must surface investigation attempted-vs-attached.

A live run where the agentic investigation degrades to None for every high-priority case must read
as "0 of N attached" — never as a bare, ambiguous ``evidence_chain = 0`` that gets misread as a
counter quirk (the CHECK_EVIDENCE_CHAIN finding). These tests pin that distinction.
"""

from __future__ import annotations

from eval.harness import CaseResult, _metrics


def _case(
    case_id: str,
    category: str,
    *,
    priority: str,
    has_investigation: bool,
    evidence_count: int,
    techniques: list[str],
) -> CaseResult:
    return CaseResult(
        case_id=case_id,
        category=category,
        description="",
        expected_label="malicious" if category == "TP" else "benign",
        expected_priority=["P1", "P2"] if category == "TP" else ["P3", "P4"],
        expected_techniques=[],
        elapsed_seconds=1.0,
        produced=True,
        emitted_priority=priority,
        emitted_severity="high",
        is_true_positive=(category == "TP"),
        confidence=0.9,
        techniques=techniques,
        evidence_count=evidence_count,
        has_report=True,
        has_investigation=has_investigation,
    )


def _mix() -> list[CaseResult]:
    # A complete category mix so every metric denominator is satisfied.
    return [
        _case(
            "fp-1", "FP", priority="P4", has_investigation=False, evidence_count=0, techniques=[]
        ),
        _case(
            "un-1",
            "uncertain",
            priority="P3",
            has_investigation=False,
            evidence_count=0,
            techniques=[],
        ),
    ]


def test_grounding_integrity_surfaces_attempted_vs_attached() -> None:
    attached = _case(
        "tp-a", "TP", priority="P1", has_investigation=True, evidence_count=3, techniques=["T1078"]
    )
    degraded = _case(
        "tp-b", "TP", priority="P1", has_investigation=False, evidence_count=0, techniques=["T1110"]
    )
    gi = _metrics([attached, degraded, *_mix()])["grounding_integrity"]

    assert gi["cases_investigation_attempted"] == 2  # only the P1/P2 cases
    assert gi["cases_investigation_attached"] == 1  # the degraded one is NOT counted
    assert gi["cases_with_evidence_chain"] == 1
    # The invariant that makes a silent total degradation impossible:
    assert gi["cases_investigation_attached"] <= gi["cases_investigation_attempted"]


def test_total_investigation_degradation_is_visible() -> None:
    # Mirror the real live run: every attempted investigation degraded -> 0 attached, not a bare 0.
    degraded = [
        _case(
            f"tp-{i}",
            "TP",
            priority="P2",
            has_investigation=False,
            evidence_count=0,
            techniques=["T1078"],
        )
        for i in range(5)
    ]
    gi = _metrics([*degraded, *_mix()])["grounding_integrity"]

    assert gi["cases_investigation_attempted"] == 5
    assert gi["cases_investigation_attached"] == 0  # reads "0 of 5", not an ambiguous zero
    assert gi["cases_with_evidence_chain"] == 0
