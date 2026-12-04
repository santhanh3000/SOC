"""Scheduler resilience + observability (OPERATIONAL_HARDENING §1) — deterministic, no real time.

The clock is injected so cadence is exact; jobs are trivial callables (a counter or a raise) so
NO ingestion, NO connectors, and NO API calls happen. DB-backed cases assert the run is recorded
and a persistently-failing job raises (then resolves) an operator alert.
"""

from __future__ import annotations

import pytest

from core.scheduler import ScheduledJob, Scheduler, default_jobs
from db.repository import latest_scheduler_runs, list_operator_alerts
from db.session import DatabaseUnavailable


def _clock():
    t = [0.0]
    return t, (lambda: t[0])


def test_due_jobs_respects_the_interval():
    t, clock = _clock()
    calls = {"n": 0}
    job = ScheduledJob("ingest", lambda tenant: calls.__setitem__("n", calls["n"] + 1), 10.0)
    sched = Scheduler([job], tenants_provider=lambda: ["t1"], clock=clock, persist=False)

    assert [j.name for j in sched.due_jobs(clock())] == ["ingest"]  # never run → due
    sched.run_job(job)  # records last_start = 0
    t[0] = 5.0
    assert sched.due_jobs(clock()) == []  # 5s < 10s interval
    t[0] = 10.0
    assert [j.name for j in sched.due_jobs(clock())] == ["ingest"]  # interval elapsed
    assert calls["n"] == 1


def test_per_tenant_failure_does_not_stall_the_others():
    ran: list[str] = []

    def job_fn(tenant: str) -> None:
        if tenant == "t2":
            raise RuntimeError("boom for t2")
        ran.append(tenant)

    sched = Scheduler(
        [ScheduledJob("ingest", job_fn, 10.0)],
        tenants_provider=lambda: ["t1", "t2", "t3"],
        persist=False,
    )
    result = sched.run_job(sched._jobs[0])
    assert result.status == "partial"
    assert result.tenants_ok == 2 and result.tenants_failed == 1
    assert "t2" in result.failures
    assert ran == ["t1", "t3"]  # the other tenants still ran despite t2 failing


def test_all_tenants_failing_is_status_failed():
    sched = Scheduler(
        [ScheduledJob("ingest", lambda t: (_ for _ in ()).throw(RuntimeError("down")), 10.0)],
        tenants_provider=lambda: ["t1", "t2"],
        persist=False,
    )
    result = sched.run_job(sched._jobs[0])
    assert result.status == "failed" and result.tenants_ok == 0


def test_overrun_does_not_overlap_destructively():
    calls = {"n": 0}
    job = ScheduledJob("ingest", lambda t: calls.__setitem__("n", calls["n"] + 1), 10.0)
    sched = Scheduler([job], tenants_provider=lambda: ["t1"], persist=False)
    # Simulate a previous run still in flight by holding the job's lock.
    sched._locks["ingest"].acquire()
    try:
        result = sched.run_job(job)
    finally:
        sched._locks["ingest"].release()
    assert result.status == "skipped_overlap"
    assert calls["n"] == 0  # the overlapping run did NOT execute the job body


def test_consecutive_failures_tracked_then_reset_on_success():
    flip = {"fail": True}

    def job_fn(tenant: str) -> None:
        if flip["fail"]:
            raise RuntimeError("down")

    job = ScheduledJob("ingest", job_fn, 10.0)
    sched = Scheduler([job], tenants_provider=lambda: ["t1"], persist=False)
    sched.run_job(job)
    sched.run_job(job)
    assert sched.status()["jobs"][0]["consecutive_failures"] == 2
    flip["fail"] = False
    sched.run_job(job)
    assert sched.status()["jobs"][0]["consecutive_failures"] == 0


def test_scheduler_survives_inability_to_list_tenants():
    # A DB blip when listing tenants fails the run but never crashes the scheduler.
    def boom():
        raise DatabaseUnavailable("db down")

    sched = Scheduler(
        [ScheduledJob("ingest", lambda t: None, 10.0)], tenants_provider=boom, persist=False
    )
    result = sched.run_job(sched._jobs[0])
    assert result.status == "failed" and result.error and "DatabaseUnavailable" in result.error


def test_default_jobs_use_configured_cadences():
    jobs = {j.name: j for j in default_jobs()}
    assert set(jobs) == {"ingest", "baseline", "assets", "retention"}
    assert jobs["ingest"].interval_seconds == 300.0
    assert jobs["baseline"].interval_seconds == 3600.0
    assert jobs["assets"].enabled is False  # assets off by default (needs a Defender licence)
    assert jobs["retention"].enabled is False  # retention DELETES data — opt-in per deployment


# --- DB-backed: persistence + operator alerting ------------------------------------------------


@pytest.mark.db
def test_run_is_recorded_to_scheduler_runs(db, seed_tenants):
    sched = Scheduler(
        [ScheduledJob("ingest", lambda t: None, 10.0)], tenants_provider=lambda: ["tenant-a"]
    )
    sched.run_job(sched._jobs[0])
    runs = {r["job"]: r for r in latest_scheduler_runs()}
    assert "ingest" in runs and runs["ingest"]["status"] == "ok"
    assert runs["ingest"]["tenants_ok"] == 1


@pytest.mark.db
def test_persistently_failing_job_alerts_then_auto_resolves(db, seed_tenants):
    flip = {"fail": True}

    def job_fn(tenant: str) -> None:
        if flip["fail"]:
            raise RuntimeError("ingest down")

    sched = Scheduler(
        [ScheduledJob("ingest", job_fn, 10.0)],
        tenants_provider=lambda: ["tenant-a"],
        alert_after_failures=2,
    )
    sched.run_job(sched._jobs[0])
    sched.run_job(sched._jobs[0])  # second consecutive failure → alert
    alerts = [a for a in list_operator_alerts() if a["kind"] == "scheduler_failing"]
    assert alerts and alerts[0]["source"] == "ingest" and alerts[0]["severity"] == "critical"

    flip["fail"] = False
    sched.run_job(sched._jobs[0])  # recovery → alert resolved
    assert not [a for a in list_operator_alerts() if a["kind"] == "scheduler_failing"]
