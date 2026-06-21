"""Seed a local database with realistic demo data so the portal isn't an empty shell.

Loads the 30 labelled eval cases (`eval/cases.py`) across two demo tenants, runs them through the
**deterministic** pipeline (no API key, no network), and persists real cases + reports +
recommended actions for the founder to click through.

Why timestamps are shifted per case: correlation merges two alerts only if they share an
entity/indicator AND are within a 60-minute window (`core/triage/correlate.py`). Each case is given
its own day-slot, so a case's own alerts stay grouped (their relative spacing is preserved) while
DIFFERENT cases never merge — the portal shows ~30 distinct, faithfully-triaged cases.

Run standalone against an existing DB:
    DATABASE_URL=… DB_SESSION_ROLE=aisoc_app uv run python -m scripts.seed_demo
(normally invoked by scripts/run_local.py, which provisions the DB first).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from core.schema import (
    Alert,
    AttackTechnique,
    Entity,
    EntityType,
    Indicator,
    IndicatorType,
    Severity,
)

logger = logging.getLogger("scripts.seed_demo")


@dataclass(frozen=True)
class DemoTenant:
    tenant_id: str
    name: str


ACME = DemoTenant("acme-corp", "Acme Corporation")
GLOBEX = DemoTenant("globex", "Globex Industries")

# Reversible write scopes we grant on the CLIENT-facing demo tenant so the operator can approve an
# action and watch it execute (simulated — REPLAY_MODE never touches a real environment). The other
# tenant is left default-deny so the contrast (approve → execution refused) is visible too.
_ACME_WRITE_GRANTS = ("isolate_host", "revoke_session", "block_ip", "disable_user")

# Days between case slots — comfortably larger than the 60-minute correlation window.
_SLOT_DAYS = 2


def _build_alert(spec: dict, tenant_id: str, *, shift: timedelta) -> Alert:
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
    # Shift created_at back by the case's slot, preserving intra-case relative spacing.
    created = datetime.fromisoformat(spec["created_at"]) - shift if spec.get("created_at") else None
    return Alert(
        tenant_id=tenant_id,
        source=spec["source"],
        source_alert_id=spec["source_alert_id"],
        title=spec["title"],
        description=spec.get("description"),
        severity=Severity(spec["severity"]),
        created_at=created,
        entities=entities,
        indicators=indicators,
        attack_techniques=techniques,
    )


def _seed_baseline(spec: dict, tenant_id: str) -> None:
    from core.baseline.profiles import EntityProfile
    from db.repository import save_profile

    baseline = spec.get("baseline")
    if not baseline:
        return
    save_profile(
        EntityProfile(
            tenant_id=tenant_id,
            entity_type=EntityType(baseline["entity_type"]),
            entity=baseline["entity"],
            event_count=baseline.get("event_count", 30.0),
            countries=baseline.get("countries", {}),
            asns=baseline.get("asns", {}),
            ips=baseline.get("ips", {}),
            hours=baseline.get("hours", {}),
            services=baseline.get("services", {}),
        )
    )


def create_demo_tenants() -> None:
    """Create the two demo tenants (operator-managed config table; superuser path)."""
    from db.session import connect

    with connect() as conn, conn.cursor() as cur:
        for tenant in (ACME, GLOBEX):
            cur.execute(
                "insert into tenants (id, name) values (%s, %s) on conflict (id) do nothing",
                (tenant.tenant_id, tenant.name),
            )
        conn.commit()


def seed() -> dict[str, int]:
    """Seed both tenants and run deterministic triage. Returns {tenant_id: case_count}."""
    from core.assets.service import refresh_assets
    from core.recommend.service import refresh_recommendations
    from core.triage.engine import triage_run
    from db.repository import save_alert, set_write_grant
    from eval.cases import CASES

    create_demo_tenants()

    # Balanced split: alternate cases so each tenant gets a TP/FP/uncertain mix.
    assignment = {ACME.tenant_id: CASES[::2], GLOBEX.tenant_id: CASES[1::2]}

    counts: dict[str, int] = {}
    for tenant_id, specs in assignment.items():
        for slot, spec in enumerate(specs):
            shift = timedelta(days=_SLOT_DAYS * (slot + 1))
            _seed_baseline(spec, tenant_id)
            for alert_spec in spec["alerts"]:
                save_alert(_build_alert(alert_spec, tenant_id, shift=shift))
        # Refresh the asset inventory + exposure BEFORE triage so the Stage 2 exposure signal is
        # available to scoring (a case on an internet-facing host gets the bump).
        asset_result = refresh_assets(tenant_id)
        logger.info(
            "seeded %s assets: %d (exposure_available=%s, newly_exposed=%d)",
            tenant_id,
            asset_result.saved,
            asset_result.exposure_available,
            len(asset_result.newly_internet_facing),
        )
        cases = triage_run(tenant_id)
        counts[tenant_id] = len(cases)
        logger.info("seeded %s: %d cases from %d specs", tenant_id, len(cases), len(specs))
        # Evidence-grounded posture recommendations from the just-seeded cases + assets (S3).
        recs = refresh_recommendations(tenant_id)
        logger.info("seeded %s recommendations: %d", tenant_id, len(recs))

    # Grant reversible write scopes on the client tenant so approvals can execute (simulated).
    for action_type in _ACME_WRITE_GRANTS:
        set_write_grant(ACME.tenant_id, action_type, True)

    return counts


def main() -> int:  # pragma: no cover - thin CLI
    logging.basicConfig(level="INFO")
    counts = seed()
    when = datetime.now(UTC).isoformat()
    print(f"Demo seed complete at {when}:")
    for tenant_id, n in counts.items():
        print(f"  {tenant_id}: {n} cases")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
