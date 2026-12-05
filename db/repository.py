"""Repository for persisting and reading canonical models, tenant-scoped via RLS.

Every function routes through :func:`db.session.tenant_transaction`, so Postgres RLS confines
reads and writes to a single tenant regardless of any application-layer bug (CLAUDE.md §7).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from psycopg import sql
from psycopg.types.json import Json

from core.baseline.profiles import EntityProfile
from core.respond.actions import ResponseAction
from core.schema import Alert, Asset, Case, EntityType, Recommendation, Report
from db.session import (
    auth_lookup_transaction,
    connect,
    operator_transaction,
    tenant_transaction,
)

_ALERT_COLUMNS = (
    "id, tenant_id, source, source_alert_id, source_query, source_product, title, description, "
    "severity, status, created_at, received_at, entities, indicators, attack_techniques, raw"
)


def save_alert(alert: Alert) -> None:
    """Upsert a canonical Alert (idempotent on tenant_id + source + source_alert_id)."""
    params = {
        "id": alert.id,
        "tenant_id": alert.tenant_id,
        "source": alert.source,
        "source_alert_id": alert.source_alert_id,
        "source_query": alert.source_query,
        "source_product": alert.source_product,
        "title": alert.title,
        "description": alert.description,
        "severity": alert.severity.value,
        "status": alert.status.value,
        "created_at": alert.created_at,
        "received_at": alert.received_at,
        "entities": Json([e.model_dump(mode="json") for e in alert.entities]),
        "indicators": Json([i.model_dump(mode="json") for i in alert.indicators]),
        "attack_techniques": Json([t.model_dump(mode="json") for t in alert.attack_techniques]),
        "raw": Json(alert.raw),
    }
    with tenant_transaction(alert.tenant_id) as cur:
        cur.execute(
            """
            insert into alerts (id, tenant_id, source, source_alert_id, source_query,
                source_product, title, description, severity, status, created_at, received_at,
                entities, indicators, attack_techniques, raw)
            values (%(id)s, %(tenant_id)s, %(source)s, %(source_alert_id)s, %(source_query)s,
                %(source_product)s, %(title)s, %(description)s, %(severity)s, %(status)s,
                %(created_at)s, %(received_at)s, %(entities)s, %(indicators)s,
                %(attack_techniques)s, %(raw)s)
            on conflict (tenant_id, source, source_alert_id) do update set
                source_query = excluded.source_query,
                source_product = excluded.source_product,
                title = excluded.title,
                description = excluded.description,
                severity = excluded.severity,
                status = excluded.status,
                created_at = excluded.created_at,
                received_at = excluded.received_at,
                entities = excluded.entities,
                indicators = excluded.indicators,
                attack_techniques = excluded.attack_techniques,
                raw = excluded.raw
            """,
            params,
        )


def get_alerts(tenant_id: str, *, limit: int = 100) -> list[Alert]:
    """Return alerts for ``tenant_id``, newest first. RLS guarantees tenant isolation."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_ALERT_COLUMNS} from alerts order by received_at desc limit %s",
            (limit,),
        )
        rows = cur.fetchall()
    return [Alert.model_validate(row) for row in rows]


def get_alert(tenant_id: str, alert_id: UUID | str) -> Alert | None:
    """Return one alert by id for ``tenant_id``, or None. RLS-isolated to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_ALERT_COLUMNS} from alerts where id = %s",
            (str(alert_id),),
        )
        row = cur.fetchone()
    return Alert.model_validate(row) if row is not None else None


# --- Assets & exposure (DASHBOARD-S2) ----------------------------------------------------------
# State, not events: `save_asset` overwrites the current row per (tenant, source, source_asset_id);
# the full canonical Asset is stored in `asset` jsonb with a few columns denormalised for filtering
# and freshness. Exposure changes are appended to `asset_exposure_history` by the asset service.


def save_asset(asset: Asset) -> None:
    """Upsert an Asset's current state (idempotent on tenant_id + source + source_asset_id)."""
    params = {
        "id": str(asset.id),
        "tenant_id": asset.tenant_id,
        "source": asset.source,
        "source_asset_id": asset.source_asset_id,
        "name": asset.name,
        "asset_type": asset.asset_type.value,
        "internet_facing": asset.exposure.internet_facing.value,
        "exposure_source": asset.exposure.source.value,
        "observed_at": asset.observed_at,
        "first_internet_facing_at": asset.first_internet_facing_at,
        "asset": Json(asset.model_dump(mode="json")),
    }
    with tenant_transaction(asset.tenant_id) as cur:
        cur.execute(
            """
            insert into assets (id, tenant_id, source, source_asset_id, name, asset_type,
                internet_facing, exposure_source, observed_at, first_internet_facing_at, asset)
            values (%(id)s, %(tenant_id)s, %(source)s, %(source_asset_id)s, %(name)s,
                %(asset_type)s, %(internet_facing)s, %(exposure_source)s, %(observed_at)s,
                %(first_internet_facing_at)s, %(asset)s)
            on conflict (tenant_id, source, source_asset_id) do update set
                name = excluded.name,
                asset_type = excluded.asset_type,
                internet_facing = excluded.internet_facing,
                exposure_source = excluded.exposure_source,
                observed_at = excluded.observed_at,
                first_internet_facing_at = excluded.first_internet_facing_at,
                asset = excluded.asset
            """,
            params,
        )


def _asset_filters(internet_facing: str | None, asset_type: str | None) -> tuple[str, list[object]]:
    clauses: list[str] = []
    params: list[object] = []
    if internet_facing is not None:
        clauses.append("internet_facing = %s")
        params.append(internet_facing)
    if asset_type is not None:
        clauses.append("asset_type = %s")
        params.append(asset_type)
    where = (" where " + " and ".join(clauses)) if clauses else ""
    return where, params


def get_assets(
    tenant_id: str,
    *,
    limit: int = 100,
    offset: int = 0,
    internet_facing: str | None = None,
    asset_type: str | None = None,
) -> list[Asset]:
    """Return assets for ``tenant_id``, most-recently-observed first, optionally filtered.

    RLS guarantees tenant isolation; filters/pagination back the attack-surface list view.
    """
    where, params = _asset_filters(internet_facing, asset_type)
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select asset from assets{where} order by observed_at desc limit %s offset %s",
            (*params, limit, offset),
        )
        rows = cur.fetchall()
    return [Asset.model_validate(row["asset"]) for row in rows]


def count_assets(
    tenant_id: str,
    *,
    internet_facing: str | None = None,
    asset_type: str | None = None,
) -> int:
    """Count assets for ``tenant_id`` matching the optional filters (for paginated totals)."""
    where, params = _asset_filters(internet_facing, asset_type)
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select count(*) as n from assets{where}", tuple(params))
        return cur.fetchone()["n"]


def get_asset(tenant_id: str, asset_id: UUID | str) -> Asset | None:
    """Return one asset by id for ``tenant_id``, or None. RLS-isolated to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select asset from assets where id = %s", (str(asset_id),))
        row = cur.fetchone()
    return Asset.model_validate(row["asset"]) if row is not None else None


def get_asset_by_source_id(tenant_id: str, source: str, source_asset_id: str) -> Asset | None:
    """Return the current stored asset for a source id (used by refresh to diff exposure)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select asset from assets where source = %s and source_asset_id = %s",
            (source, source_asset_id),
        )
        row = cur.fetchone()
    return Asset.model_validate(row["asset"]) if row is not None else None


def get_asset_by_name(tenant_id: str, name: str) -> Asset | None:
    """Return an asset by hostname/name (case-insensitive) for ``tenant_id``, or None.

    Used to enrich entity context: when a case entity is a known device, link its exposure.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select asset from assets where lower(name) = lower(%s) order by observed_at desc "
            "limit 1",
            (name,),
        )
        row = cur.fetchone()
    return Asset.model_validate(row["asset"]) if row is not None else None


def internet_facing_assets(tenant_id: str, *, limit: int = 500) -> list[Asset]:
    """Return the tenant's confirmed internet-facing assets (feeds the critical-asset concept)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select asset from assets where internet_facing = 'yes' "
            "order by observed_at desc limit %s",
            (limit,),
        )
        rows = cur.fetchall()
    return [Asset.model_validate(row["asset"]) for row in rows]


def latest_asset_observed_at(tenant_id: str) -> str | None:
    """Return the most recent asset-refresh timestamp (ISO) for a tenant, or None — freshness."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select max(observed_at) as last_at from assets")
        row = cur.fetchone()
    last_at = row["last_at"] if row else None
    return last_at.isoformat() if last_at is not None else None


def append_asset_exposure_change(
    tenant_id: str,
    *,
    source: str,
    source_asset_id: str,
    internet_facing: str,
    exposure_source: str,
    observed_at: object | None,
    detail: dict | None = None,
) -> None:
    """Append an immutable exposure-change row (evidences "newly internet-facing since X")."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "insert into asset_exposure_history (tenant_id, source, source_asset_id, "
            "internet_facing, exposure_source, observed_at, detail) "
            "values (%s, %s, %s, %s, %s, %s, %s)",
            (
                tenant_id,
                source,
                source_asset_id,
                internet_facing,
                exposure_source,
                observed_at,
                Json(detail or {}),
            ),
        )


def get_cases_referencing_asset(
    tenant_id: str, name: str, *, scan_limit: int = 500, limit: int = 25
) -> list[Case]:
    """Return cases whose entities reference an asset by hostname/name (case-insensitive).

    Lets the portal link an asset to the cases that touch it. Scans a bounded recent window and
    filters in-process (case entities are small); RLS keeps it tenant-scoped.
    """
    low = name.strip().lower()
    out: list[Case] = []
    for case in get_cases(tenant_id, limit=scan_limit):
        if any(e.value.lower() == low or (e.name and e.name.lower() == low) for e in case.entities):
            out.append(case)
            if len(out) >= limit:
                break
    return out


def get_asset_exposure_history(
    tenant_id: str, *, source: str, source_asset_id: str, limit: int = 50
) -> list[dict]:
    """Return an asset's exposure-change history, newest first. RLS-isolated to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select internet_facing, exposure_source, observed_at, recorded_at, detail "
            "from asset_exposure_history where source = %s and source_asset_id = %s "
            "order by recorded_at desc limit %s",
            (source, source_asset_id, limit),
        )
        rows = cur.fetchall()
    return [
        {
            "internet_facing": r["internet_facing"],
            "exposure_source": r["exposure_source"],
            "observed_at": r["observed_at"].isoformat() if r["observed_at"] else None,
            "recorded_at": r["recorded_at"].isoformat() if r["recorded_at"] else None,
            "detail": r["detail"] or {},
        }
        for r in rows
    ]


# --- Recommendations (DASHBOARD-S3) ------------------------------------------------------------
# Evidence-grounded posture recommendations, tenant-scoped via RLS. `save_recommendations` is the
# idempotent regeneration entry point: it upserts the current evidenced set (preserving the client's
# acknowledge/resolve status per dedup_key) and removes stale OPEN ones no longer evidenced.


def _recommendation_with_state(
    rec: Recommendation, existing: Recommendation | None
) -> Recommendation:
    if existing is None:
        return rec
    # Preserve identity + lifecycle across regeneration; refresh the evidenced content/wording.
    return rec.model_copy(
        update={
            "id": existing.id,
            "status": existing.status,
            "created_at": existing.created_at,
        }
    )


def save_recommendation(rec: Recommendation) -> Recommendation:
    """Upsert one recommendation on (tenant, dedup_key), preserving an existing lifecycle status."""
    existing = get_recommendation_by_dedup(rec.tenant_id, rec.dedup_key)
    stored = _recommendation_with_state(rec, existing)
    with tenant_transaction(stored.tenant_id) as cur:
        cur.execute(
            """
            insert into recommendations (id, tenant_id, dedup_key, kind, priority, risk_score,
                status, source, recommendation, data_as_of, created_at, updated_at)
            values (%(id)s, %(tenant_id)s, %(dedup_key)s, %(kind)s, %(priority)s, %(risk_score)s,
                %(status)s, %(source)s, %(recommendation)s, %(data_as_of)s, %(created_at)s, now())
            on conflict (tenant_id, dedup_key) do update set
                kind = excluded.kind,
                priority = excluded.priority,
                risk_score = excluded.risk_score,
                source = excluded.source,
                recommendation = excluded.recommendation,
                data_as_of = excluded.data_as_of,
                updated_at = now()
            """,
            {
                "id": str(stored.id),
                "tenant_id": stored.tenant_id,
                "dedup_key": stored.dedup_key,
                "kind": stored.kind,
                "priority": stored.priority.value,
                "risk_score": stored.risk_score,
                "status": stored.status,
                "source": stored.source,
                "recommendation": Json(stored.model_dump(mode="json")),
                "data_as_of": stored.data_as_of,
                "created_at": stored.created_at,
            },
        )
    return stored


def save_recommendations(tenant_id: str, recs: list[Recommendation]) -> list[Recommendation]:
    """Persist the current evidenced set; drop OPEN ones no longer evidenced (keep ack/resolved)."""
    keep = [r.dedup_key for r in recs]
    with tenant_transaction(tenant_id) as cur:
        if keep:
            cur.execute(
                "delete from recommendations where status = 'open' and dedup_key <> all(%s)",
                (keep,),
            )
        else:
            cur.execute("delete from recommendations where status = 'open'")
    return [save_recommendation(r) for r in recs]


def get_recommendations(
    tenant_id: str,
    *,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Recommendation]:
    """Return recommendations for ``tenant_id``, highest risk first, optionally status-filtered."""
    where = " where status = %s" if status else ""
    params: tuple = (status, limit, offset) if status else (limit, offset)
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select recommendation from recommendations{where} "
            "order by risk_score desc, created_at desc limit %s offset %s",
            params,
        )
        rows = cur.fetchall()
    return [Recommendation.model_validate(row["recommendation"]) for row in rows]


def count_recommendations(tenant_id: str, *, status: str | None = None) -> int:
    """Count recommendations for ``tenant_id`` (optionally by status), for paginated totals."""
    where = " where status = %s" if status else ""
    params: tuple = (status,) if status else ()
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select count(*) as n from recommendations{where}", params)
        return cur.fetchone()["n"]


def get_recommendation(tenant_id: str, rec_id: UUID | str) -> Recommendation | None:
    """Return one recommendation by id for ``tenant_id``, or None. RLS-isolated."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select recommendation from recommendations where id = %s", (str(rec_id),))
        row = cur.fetchone()
    return Recommendation.model_validate(row["recommendation"]) if row is not None else None


def get_recommendation_by_dedup(tenant_id: str, dedup_key: str) -> Recommendation | None:
    """Return the recommendation for a dedup_key, or None (used by idempotent regeneration)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select recommendation from recommendations where dedup_key = %s", (dedup_key,))
        row = cur.fetchone()
    return Recommendation.model_validate(row["recommendation"]) if row is not None else None


def set_recommendation_status(
    tenant_id: str, rec_id: UUID | str, status: str
) -> Recommendation | None:
    """Advance a recommendation's lifecycle (acknowledge/resolve). Returns the rec, or None."""
    current = get_recommendation(tenant_id, rec_id)
    if current is None:
        return None
    updated = current.model_copy(update={"status": status})
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "update recommendations set status = %s, recommendation = %s, updated_at = now() "
            "where id = %s",
            (status, Json(updated.model_dump(mode="json")), str(rec_id)),
        )
    return updated


def record_audit(
    tenant_id: str,
    actor: str,
    action: str,
    *,
    target: str | None = None,
    detail: dict | None = None,
) -> None:
    """Append an immutable audit record (CLAUDE.md §7)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "insert into audit_log (tenant_id, actor, action, target, detail) "
            "values (%s, %s, %s, %s, %s)",
            (tenant_id, actor, action, target, Json(detail or {})),
        )


_AUDIT_COLUMNS = "tenant_id, actor, action, target, occurred_at, detail"


def fetch_audit(tenant_id: str, *, limit: int = 100, offset: int = 0) -> list[dict]:
    """Return audit records for ``tenant_id`` (newest first), RLS-scoped to that tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_AUDIT_COLUMNS} from audit_log order by occurred_at desc limit %s offset %s",
            (limit, offset),
        )
        return cur.fetchall()


def count_audit(tenant_id: str) -> int:
    """Count audit records for ``tenant_id`` (paginated totals)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select count(*) as n from audit_log")
        return cur.fetchone()["n"]


def fetch_audit_all(*, limit: int = 100, offset: int = 0) -> list[dict]:
    """Return audit records across ALL tenants (operator-only), newest first.

    Reads under :func:`operator_transaction`, so cross-tenant visibility is granted by the operator
    RLS policy (migration 0008) — never by bypassing RLS. Callers MUST enforce the operator role.
    """
    with operator_transaction() as cur:
        cur.execute(
            f"select {_AUDIT_COLUMNS} from audit_log order by occurred_at desc limit %s offset %s",
            (limit, offset),
        )
        return cur.fetchall()


def count_audit_all() -> int:
    """Count audit records across all tenants (operator-only; see :func:`fetch_audit_all`)."""
    with operator_transaction() as cur:
        cur.execute("select count(*) as n from audit_log")
        return cur.fetchone()["n"]


def _audit_range_where(start, end) -> tuple[str, list]:
    """Build a date-range WHERE clause on occurred_at (inclusive bounds). Tenant scoping is via RLS,
    not this clause — never put tenant_id here."""
    clauses: list[str] = []
    params: list = []
    if start is not None:
        clauses.append("occurred_at >= %s")
        params.append(start)
    if end is not None:
        clauses.append("occurred_at <= %s")
        params.append(end)
    return (" where " + " and ".join(clauses)) if clauses else "", params


def count_audit_for_export(tenant_id: str, *, start=None, end=None) -> int:
    """Count a tenant's audit rows in a date range (for the export's audit record). RLS-scoped."""
    where, params = _audit_range_where(start, end)
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select count(*) as n from audit_log{where}", params)
        return int(cur.fetchone()["n"])


def iter_audit_for_export(tenant_id: str, *, start=None, end=None, batch: int = 1000):
    """Yield a tenant's audit rows in chronological order for export, paged so a huge range never
    loads fully into memory (compliance pulls can be large).

    KEYSET pagination on the monotonic ``id`` (not OFFSET): each page is its own short, RLS-scoped
    transaction, and because the log is append-only and we page by ``id``, concurrent inserts can
    never shift or duplicate a row mid-export — the export is a faithful, stable snapshot of the
    immutable log (CLAUDE.md §7). The internal ``id`` is used only to page; it is not emitted.
    """
    where, base_params = _audit_range_where(start, end)
    keyset = (where + " and " if where else " where ") + "id > %s"
    cols = "id, occurred_at, actor, action, target, detail"
    last_id = 0
    while True:
        with tenant_transaction(tenant_id) as cur:
            cur.execute(
                f"select {cols} from audit_log{keyset} order by id asc limit %s",
                (*base_params, last_id, batch),
            )
            rows = cur.fetchall()
        if not rows:
            return
        for row in rows:
            last_id = row["id"]
            yield row
        if len(rows) < batch:
            return


# Columns that map directly onto Case fields (dedup_key/score are denormalised into columns for
# indexing but also live inside the triage verdict, so they are not re-read here).
_CASE_COLUMNS = (
    "id, tenant_id, title, status, severity, priority, degraded, created_at, updated_at, "
    "alert_ids, source_refs, entities, indicators, attack_techniques, triage, "
    "deterministic_triage, investigation, report, feedback"
)


def save_case(case: Case) -> UUID:
    """Upsert a triaged Case (idempotent on tenant_id + dedup_key).

    Returns the **stored** row's id, which may differ from ``case.id`` on an update (the in-memory
    Case mints a fresh UUID, but the DB row keeps its original id). Callers that write child rows
    (reports, response actions) keyed on ``case_id`` MUST use the returned id, not ``case.id``.
    """
    verdict = case.triage
    params = {
        "id": case.id,
        "tenant_id": case.tenant_id,
        "dedup_key": verdict.dedup_key if verdict else str(case.id),
        "title": case.title,
        "status": case.status.value,
        "severity": case.severity.value if case.severity else None,
        "priority": case.priority.value if case.priority else None,
        "score": verdict.score if verdict else None,
        "degraded": case.degraded,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "alert_ids": Json([str(a) for a in case.alert_ids]),
        "source_refs": Json([s.model_dump(mode="json") for s in case.source_refs]),
        "entities": Json([e.model_dump(mode="json") for e in case.entities]),
        "indicators": Json([i.model_dump(mode="json") for i in case.indicators]),
        "attack_techniques": Json([t.model_dump(mode="json") for t in case.attack_techniques]),
        "triage": Json(verdict.model_dump(mode="json")) if verdict else None,
        "deterministic_triage": (
            Json(case.deterministic_triage.model_dump(mode="json"))
            if case.deterministic_triage
            else None
        ),
        "investigation": (
            Json(case.investigation.model_dump(mode="json")) if case.investigation else None
        ),
        "report": Json(case.report.model_dump(mode="json")) if case.report else None,
        "feedback": Json(case.feedback.model_dump(mode="json")) if case.feedback else None,
    }
    with tenant_transaction(case.tenant_id) as cur:
        cur.execute(
            """
            insert into cases (id, tenant_id, dedup_key, title, status, severity, priority,
                score, degraded, created_at, updated_at, alert_ids, source_refs, entities,
                indicators, attack_techniques, triage, deterministic_triage, investigation,
                report, feedback)
            values (%(id)s, %(tenant_id)s, %(dedup_key)s, %(title)s, %(status)s, %(severity)s,
                %(priority)s, %(score)s, %(degraded)s, %(created_at)s, %(updated_at)s,
                %(alert_ids)s, %(source_refs)s, %(entities)s, %(indicators)s,
                %(attack_techniques)s, %(triage)s, %(deterministic_triage)s, %(investigation)s,
                %(report)s, %(feedback)s)
            on conflict (tenant_id, dedup_key) do update set
                title = excluded.title,
                status = excluded.status,
                severity = excluded.severity,
                priority = excluded.priority,
                score = excluded.score,
                degraded = excluded.degraded,
                updated_at = excluded.updated_at,
                alert_ids = excluded.alert_ids,
                source_refs = excluded.source_refs,
                entities = excluded.entities,
                indicators = excluded.indicators,
                attack_techniques = excluded.attack_techniques,
                triage = excluded.triage,
                deterministic_triage = excluded.deterministic_triage,
                investigation = excluded.investigation,
                report = excluded.report,
                feedback = excluded.feedback
            returning id
            """,
            params,
        )
        row = cur.fetchone()
    return UUID(str(row["id"])) if row else case.id


def _case_filters(
    status: str | None, priority: str | None, severity: str | None
) -> tuple[str, list]:
    """Build a parameterised WHERE clause for the optional case filters (values are bound)."""
    clauses: list[str] = []
    params: list = []
    for column, value in (("status", status), ("priority", priority), ("severity", severity)):
        if value is not None:
            clauses.append(f"{column} = %s")
            params.append(value)
    where = f" where {' and '.join(clauses)}" if clauses else ""
    return where, params


def get_cases(
    tenant_id: str,
    *,
    limit: int = 100,
    offset: int = 0,
    status: str | None = None,
    priority: str | None = None,
    severity: str | None = None,
) -> list[Case]:
    """Return cases for ``tenant_id``, newest first, optionally filtered/paginated.

    RLS guarantees tenant isolation; the optional filters/pagination support the API list view.
    """
    where, params = _case_filters(status, priority, severity)
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_CASE_COLUMNS} from cases{where} "
            "order by created_at desc limit %s offset %s",
            (*params, limit, offset),
        )
        rows = cur.fetchall()
    return [Case.model_validate(row) for row in rows]


def count_cases(
    tenant_id: str,
    *,
    status: str | None = None,
    priority: str | None = None,
    severity: str | None = None,
) -> int:
    """Count cases for ``tenant_id`` matching the optional filters (for paginated totals)."""
    where, params = _case_filters(status, priority, severity)
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select count(*) as n from cases{where}", tuple(params))
        return cur.fetchone()["n"]


def get_case(tenant_id: str, case_id: UUID | str) -> Case | None:
    """Return one case by id for ``tenant_id``, or None. RLS-isolated to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select {_CASE_COLUMNS} from cases where id = %s", (str(case_id),))
        row = cur.fetchone()
    return Case.model_validate(row) if row is not None else None


def save_report(report: Report) -> Report:
    """Append a new, immutable report version for a case; return it with its assigned version.

    Versions are monotonic per (tenant, case) and never overwritten — the history of what the SOC
    reported is preserved (CLAUDE.md §7). Tenant isolation is enforced by RLS on every statement.
    """
    with tenant_transaction(report.tenant_id) as cur:
        cur.execute(
            "select coalesce(max(version), 0) as v from reports "
            "where tenant_id = %s and case_id = %s",
            (report.tenant_id, str(report.case_id)),
        )
        next_version = cur.fetchone()["v"] + 1
        stored = report.model_copy(update={"version": next_version})
        cur.execute(
            """
            insert into reports (id, tenant_id, case_id, version, report_source, degraded,
                generated_at, report)
            values (%(id)s, %(tenant_id)s, %(case_id)s, %(version)s, %(report_source)s,
                %(degraded)s, %(generated_at)s, %(report)s)
            """,
            {
                "id": uuid4(),
                "tenant_id": stored.tenant_id,
                "case_id": str(stored.case_id),
                "version": stored.version,
                "report_source": stored.report_source.value,
                "degraded": stored.degraded,
                "generated_at": stored.generated_at,
                "report": Json(stored.model_dump(mode="json")),
            },
        )
    return stored


def get_reports(tenant_id: str, case_id: UUID | str, *, limit: int = 50) -> list[Report]:
    """Return a case's report versions, newest version first. RLS-isolated to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select report from reports where tenant_id = %s and case_id = %s "
            "order by version desc limit %s",
            (tenant_id, str(case_id), limit),
        )
        rows = cur.fetchall()
    return [Report.model_validate(row["report"]) for row in rows]


def get_provider_config(tenant_id: str) -> dict | None:
    """Return a tenant's judgement provider config row, or None if unset. Operator-managed.

    Includes ``ai_provider`` (the operator-configured AI identity) alongside the ACTIVE ``provider``
    so the registry/API can tell "what would AI use if switched on" apart from "what runs now".
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select provider, ai_provider, allowed_destinations, timeout_seconds "
            "from tenant_provider_config where tenant_id = %s",
            (tenant_id,),
        )
        return cur.fetchone()


def set_provider_config(
    tenant_id: str,
    *,
    provider: str,
    allowed_destinations: list[str],
    timeout_seconds: float = 20.0,
    ai_provider: str | None = None,
) -> None:
    """Upsert a tenant's judgement provider config (operator-managed; admin UI is Phase 6/7).

    ``provider`` is the ACTIVE provider the pipeline uses now. ``ai_provider`` is the operator's
    configured AI identity — the residency source-of-truth a client on/off toggle restores. When
    omitted it is derived from ``provider`` (a real provider configures itself as the identity;
    'none' configures no identity). Clients NEVER call this: they may only flip the active provider
    via :func:`set_active_provider`, which cannot touch the identity or the allowed destinations.
    """
    identity = (
        ai_provider if ai_provider is not None else (provider if provider != "none" else "none")
    )
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into tenant_provider_config
                (tenant_id, provider, ai_provider, allowed_destinations, timeout_seconds)
            values (%s, %s, %s, %s, %s)
            on conflict (tenant_id) do update set
                provider = excluded.provider,
                ai_provider = excluded.ai_provider,
                allowed_destinations = excluded.allowed_destinations,
                timeout_seconds = excluded.timeout_seconds,
                updated_at = now()
            """,
            (tenant_id, provider, identity, Json(allowed_destinations), timeout_seconds),
        )


def set_active_provider(tenant_id: str, *, provider: str) -> bool:
    """Flip ONLY the active provider — the client-facing AI on/off switch.

    This is the sole provider-config mutation a client can cause, and it updates the ``provider``
    column and NOTHING else: the operator-configured ``ai_provider`` identity, the
    ``allowed_destinations`` residency set, and the timeout are all left untouched. A client can
    therefore never choose, change, reset, or reveal which provider runs — only enable/disable
    sending to the one the operator already configured (CLAUDE.md §7). Returns ``False`` when the
    tenant has no config row (the operator has configured nothing), so the caller refuses to
    fabricate a destination rather than defaulting one in.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "update tenant_provider_config set provider = %s, updated_at = now() "
            "where tenant_id = %s",
            (provider, tenant_id),
        )
        return cur.rowcount > 0


def list_tenants(*, limit: int | None = None, offset: int = 0) -> list[dict]:
    """Return the tenant registry (operator-only). ``tenants`` is config, not tenant data.

    Without ``limit`` returns everything (the scheduler iterates the whole fleet); the API passes
    LIMIT/OFFSET so the route never pages in memory (LAUNCH_REVIEW IR-04).
    """
    with connect() as conn, conn.cursor() as cur:
        if limit is None:
            cur.execute("select id, name, created_at from tenants order by created_at, id")
        else:
            cur.execute(
                "select id, name, created_at from tenants order by created_at, id "
                "limit %s offset %s",
                (limit, offset),
            )
        return cur.fetchall()


def count_tenants() -> int:
    """Total registered tenants — the honest `total` for the paginated registry."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select count(*) as n from tenants")
        row = cur.fetchone()
        return int(row["n"]) if row else 0


def get_tenant(tenant_id: str) -> dict | None:
    """Return one tenant registry row, or None (operator-only)."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select id, name, created_at from tenants where id = %s", (tenant_id,))
        return cur.fetchone()


def create_tenant(tenant_id: str, name: str) -> dict | None:
    """Create a tenant in the operator-managed registry. Returns the row, or None if it exists."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "insert into tenants (id, name) values (%s, %s) "
            "on conflict (id) do nothing returning id, name, created_at",
            (tenant_id, name),
        )
        return cur.fetchone()


# --- Per-tenant connector credentials (A4): ENCRYPTED at rest, tenant-isolated via RLS -----------
# The application encrypts before calling these and decrypts after reading; this layer only ever
# sees ciphertext. All access is RLS-scoped through tenant_transaction, so a tenant's secrets are
# never reachable from another tenant — even an operator onboarding tenant B writes within B's
# scope (CLAUDE.md §7). Plaintext is NEVER stored, logged, or selected here.


def upsert_connector_credentials(
    tenant_id: str,
    source: str,
    *,
    ciphertext: bytes,
    residency: str,
    key_fields: list[str],
    fingerprint: str,
) -> dict:
    """Upsert a tenant's encrypted connector credentials (RLS-scoped). Returns masked metadata."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into connector_credentials
                (tenant_id, source, residency, ciphertext, key_fields, fingerprint)
            values (%s, %s, %s, %s, %s, %s)
            on conflict (tenant_id, source) do update set
                residency = excluded.residency,
                ciphertext = excluded.ciphertext,
                key_fields = excluded.key_fields,
                fingerprint = excluded.fingerprint,
                updated_at = now()
            returning source, residency, key_fields, fingerprint, created_at, updated_at
            """,
            (tenant_id, source, residency, ciphertext, Json(key_fields), fingerprint),
        )
        return cur.fetchone()


def get_connector_credentials(tenant_id: str, source: str) -> dict | None:
    """Return a tenant's encrypted credential row (incl. ciphertext), or None. RLS-scoped."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select source, residency, ciphertext, key_fields, fingerprint, created_at, updated_at "
            "from connector_credentials where tenant_id = %s and source = %s",
            (tenant_id, source),
        )
        return cur.fetchone()


def list_connector_credentials(tenant_id: str) -> list[dict]:
    """Return masked metadata (NO ciphertext) for a tenant's configured connectors. RLS-scoped."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select source, residency, key_fields, fingerprint, created_at, updated_at "
            "from connector_credentials where tenant_id = %s order by source",
            (tenant_id,),
        )
        return cur.fetchall()


# --- Tenant membership registry (A4): operator-managed, RLS-backstopped since migration 0022 -----


def provision_tenant_user(tenant_id: str, email: str, role: str) -> dict:
    """Provision (or update) a client user's role within a tenant. Operator-managed registry.

    Runs in the tenant's RLS context so the write is confined to that tenant by the database
    (migration 0022 `with check`), not merely by this query's WHERE clause.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "insert into tenant_users (tenant_id, email, role) values (%s, %s, %s) "
            "on conflict (tenant_id, email) do update set role = excluded.role "
            "returning tenant_id, email, role, created_at",
            (tenant_id, email.strip().lower(), role),
        )
        return cur.fetchone()


def list_tenant_users(tenant_id: str) -> list[dict]:
    """Return the client users provisioned for a tenant (operator-only registry)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select tenant_id, email, role, created_at from tenant_users "
            "where tenant_id = %s order by email",
            (tenant_id,),
        )
        return cur.fetchall()


def find_tenant_user(email: str) -> dict | None:
    """Resolve a user's tenant + role by email at SIGN-IN — the one pre-auth read of this table.

    No tenant context exists yet, so this uses the single-purpose ``auth_lookup`` grant (migration
    0022): SELECT on this table only, with no visibility of any other tenant data. See
    :func:`db.session.auth_lookup_transaction`.
    """
    with auth_lookup_transaction() as cur:
        cur.execute(
            "select tenant_id, email, role from tenant_users "
            "where lower(email) = lower(%s) limit 1",
            (email.strip(),),
        )
        return cur.fetchone()


def latest_ingest_by_source(tenant_id: str) -> dict[str, str]:
    """Map each connector source to its most recent successful-ingest timestamp (ISO) for a tenant.

    Derived from the audit log (actor ``connector:<source>``, action ``alert_ingested``) so
    connector health needs no extra store. RLS-scoped to the tenant.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select actor, max(occurred_at) as last_at from audit_log "
            "where action = 'alert_ingested' and actor like 'connector:%' group by actor",
        )
        rows = cur.fetchall()
    result: dict[str, str] = {}
    for row in rows:
        source = row["actor"].split("connector:", 1)[-1]
        last_at = row["last_at"]
        result[source] = last_at.isoformat() if last_at is not None else None
    return result


_RESPONSE_ACTION_COLUMNS = (
    "id, tenant_id, case_id, type, target_entity, source, params, reversible, status, "
    "recommended_by, requested_at, decided_by, decided_at, executed_at, result, reason, "
    "autonomous, undone_at"
)


def save_response_action(action: ResponseAction) -> None:
    """Upsert a containment action. RLS-scoped; mutable decision/execution fields update by id."""
    params = {
        "id": action.id,
        "tenant_id": action.tenant_id,
        "case_id": str(action.case_id),
        "type": action.type.value,
        "target_entity": action.target_entity,
        "source": action.source,
        "params": Json(action.params),
        "reversible": action.reversible,
        "status": action.status.value,
        "recommended_by": action.recommended_by,
        "requested_at": action.requested_at,
        "decided_by": action.decided_by,
        "decided_at": action.decided_at,
        "executed_at": action.executed_at,
        "result": Json(action.result) if action.result is not None else None,
        "reason": action.reason,
        "autonomous": action.autonomous,
        "undone_at": action.undone_at,
    }
    with tenant_transaction(action.tenant_id) as cur:
        cur.execute(
            """
            insert into response_actions (id, tenant_id, case_id, type, target_entity, source,
                params, reversible, status, recommended_by, requested_at, decided_by, decided_at,
                executed_at, result, reason, autonomous, undone_at)
            values (%(id)s, %(tenant_id)s, %(case_id)s, %(type)s, %(target_entity)s, %(source)s,
                %(params)s, %(reversible)s, %(status)s, %(recommended_by)s, %(requested_at)s,
                %(decided_by)s, %(decided_at)s, %(executed_at)s, %(result)s, %(reason)s,
                %(autonomous)s, %(undone_at)s)
            on conflict (tenant_id, case_id, type, target_entity) do update set
                id = excluded.id,
                source = excluded.source,
                params = excluded.params,
                reversible = excluded.reversible,
                status = excluded.status,
                recommended_by = excluded.recommended_by,
                decided_by = excluded.decided_by,
                decided_at = excluded.decided_at,
                executed_at = excluded.executed_at,
                result = excluded.result,
                reason = excluded.reason,
                autonomous = excluded.autonomous,
                undone_at = excluded.undone_at
            """,
            params,
        )


def get_response_action(tenant_id: str, action_id: UUID | str) -> ResponseAction | None:
    """Return one action by id for ``tenant_id``, or None. RLS-isolated."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_RESPONSE_ACTION_COLUMNS} from response_actions where id = %s",
            (str(action_id),),
        )
        row = cur.fetchone()
    return ResponseAction.model_validate(row) if row is not None else None


def get_actions_for_case(
    tenant_id: str, case_id: UUID | str, *, limit: int = 500
) -> list[ResponseAction]:
    """Return a case's containment actions (oldest first), bounded. RLS-isolated.

    A defensive LIMIT (DEOWL_REVIEW DS-05) so a case with a pathological number of actions can never
    return an unbounded list to the API/portal. 500 comfortably exceeds any real case's count.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_RESPONSE_ACTION_COLUMNS} from response_actions "
            "where case_id = %s order by requested_at limit %s",
            (str(case_id), limit),
        )
        rows = cur.fetchall()
    return [ResponseAction.model_validate(row) for row in rows]


def get_write_grant(tenant_id: str, action_type: str) -> bool:
    """Whether a tenant has opted into the write scope for an action type (default deny)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select granted from response_grants where tenant_id = %s and action_type = %s",
            (tenant_id, action_type),
        )
        row = cur.fetchone()
    return bool(row and row["granted"])


def set_write_grant(tenant_id: str, action_type: str, granted: bool) -> None:
    """Operator-managed: opt a tenant into/out of a write scope (least-privilege, per action)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into response_grants (tenant_id, action_type, granted)
            values (%s, %s, %s)
            on conflict (tenant_id, action_type) do update set
                granted = excluded.granted, updated_at = now()
            """,
            (tenant_id, action_type, granted),
        )


def list_write_grants(tenant_id: str) -> dict[str, bool]:
    """Return the tenant's per-action write grants."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select action_type, granted from response_grants where tenant_id = %s",
            (tenant_id,),
        )
        return {row["action_type"]: row["granted"] for row in cur.fetchall()}


# --- Autonomy pre-authorisation + critical assets (Phase 9; operator-managed config) ----------


def get_autonomy_grant(tenant_id: str, action_type: str) -> dict | None:
    """Return one autonomy pre-authorisation row, or None (default = recommend-only)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select tenant_id, action_type, mode, allow_disruptive, confidence_floor, "
            "authorized_by, version from autonomy_grants where tenant_id = %s and action_type = %s",
            (tenant_id, action_type),
        )
        return cur.fetchone()


def list_autonomy_grants(tenant_id: str) -> list[dict]:
    """Return all autonomy pre-authorisations for a tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select tenant_id, action_type, mode, allow_disruptive, confidence_floor, "
            "authorized_by, version from autonomy_grants where tenant_id = %s order by action_type",
            (tenant_id,),
        )
        return cur.fetchall()


def set_autonomy_grant(
    tenant_id: str,
    action_type: str,
    *,
    mode: str,
    allow_disruptive: bool = False,
    confidence_floor: float | None = None,
    authorized_by: str | None = None,
) -> dict:
    """Upsert a per-tenant, per-action autonomy pre-authorisation; bumps the version. Returns it."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into autonomy_grants
                (tenant_id, action_type, mode, allow_disruptive, confidence_floor, authorized_by)
            values (%s, %s, %s, %s, %s, %s)
            on conflict (tenant_id, action_type) do update set
                mode = excluded.mode,
                allow_disruptive = excluded.allow_disruptive,
                confidence_floor = excluded.confidence_floor,
                authorized_by = excluded.authorized_by,
                version = autonomy_grants.version + 1,
                updated_at = now()
            returning tenant_id, action_type, mode, allow_disruptive, confidence_floor,
                authorized_by, version
            """,
            (tenant_id, action_type, mode, allow_disruptive, confidence_floor, authorized_by),
        )
        return cur.fetchone()


def list_critical_assets(tenant_id: str) -> set[str]:
    """Return the per-tenant set of assets OwlSOC may NEVER autonomously act on (Phase 9 §4)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select asset from critical_assets where tenant_id = %s", (tenant_id,))
        return {row["asset"] for row in cur.fetchall()}


def add_critical_asset(tenant_id: str, asset: str, note: str | None = None) -> None:
    """Tag an asset critical for a tenant (idempotent)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "insert into critical_assets (tenant_id, asset, note) values (%s, %s, %s) "
            "on conflict (tenant_id, asset) do update set note = excluded.note",
            (tenant_id, asset, note),
        )


def remove_critical_asset(tenant_id: str, asset: str) -> None:
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "delete from critical_assets where tenant_id = %s and asset = %s", (tenant_id, asset)
        )


def count_recent_autonomous_actions(tenant_id: str, *, window_seconds: int) -> int:
    """Count autonomous executions for a tenant within the trailing window (circuit breaker)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select count(*) as n from response_actions where autonomous is true "
            "and executed_at is not null "
            "and executed_at >= now() - make_interval(secs => %s)",
            (window_seconds,),
        )
        return cur.fetchone()["n"]


def save_feedback_signal(
    tenant_id: str,
    *,
    dedup_key: str,
    is_true_positive: bool | None,
    submitted_by: str | None = None,
    note: str | None = None,
) -> None:
    """Record an IT-team verdict signal for a tenant (per-tenant; never read cross-tenant)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "insert into feedback_signals (tenant_id, dedup_key, is_true_positive, submitted_by, "
            "note) values (%s, %s, %s, %s, %s)",
            (tenant_id, dedup_key, is_true_positive, submitted_by, note),
        )


def get_confirmed_false_positive_keys(tenant_id: str) -> set[str]:
    """Dedup keys the tenant's IT team confirmed as false positives (for scoring suppression)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select distinct dedup_key from feedback_signals " "where is_true_positive is false",
        )
        return {row["dedup_key"] for row in cur.fetchall()}


def save_profile(profile: EntityProfile) -> None:
    """Upsert a per-tenant entity baseline profile. Tenant-isolated by RLS (CLAUDE.md §7)."""
    feature_maps = {
        "countries": profile.countries,
        "asns": profile.asns,
        "ips": profile.ips,
        "hours": profile.hours,
        "services": profile.services,
    }
    params = {
        "tenant_id": profile.tenant_id,
        "entity_type": profile.entity_type.value,
        "entity": profile.entity,
        "event_count": profile.event_count,
        "first_seen": profile.first_seen,
        "last_seen": profile.last_seen,
        "profile": Json(feature_maps),
    }
    with tenant_transaction(profile.tenant_id) as cur:
        cur.execute(
            """
            insert into entity_profiles
                (tenant_id, entity_type, entity, event_count, first_seen, last_seen, profile)
            values (%(tenant_id)s, %(entity_type)s, %(entity)s, %(event_count)s,
                %(first_seen)s, %(last_seen)s, %(profile)s)
            on conflict (tenant_id, entity_type, entity) do update set
                event_count = excluded.event_count,
                first_seen = excluded.first_seen,
                last_seen = excluded.last_seen,
                profile = excluded.profile,
                updated_at = now()
            """,
            params,
        )


def get_profile(tenant_id: str, entity_type: EntityType, entity: str) -> EntityProfile | None:
    """Return one entity's baseline profile for a tenant, or None. RLS-isolated."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select tenant_id, entity_type, entity, event_count, first_seen, last_seen, profile "
            "from entity_profiles where tenant_id = %s and entity_type = %s and entity = %s",
            (tenant_id, entity_type.value, entity),
        )
        row = cur.fetchone()
    if row is None:
        return None
    features = row["profile"] or {}
    return EntityProfile(
        tenant_id=row["tenant_id"],
        entity_type=row["entity_type"],
        entity=row["entity"],
        event_count=row["event_count"],
        first_seen=row["first_seen"],
        last_seen=row["last_seen"],
        countries=features.get("countries", {}),
        asns=features.get("asns", {}),
        ips=features.get("ips", {}),
        hours=features.get("hours", {}),
        services=features.get("services", {}),
    )


# --- Operational health (OPERATIONAL_HARDENING): connector health, scheduler runs, operator alerts
# connector_health is tenant data (RLS-isolated); scheduler_runs + operator_alerts are operator-only
# operational metadata reached from operator-gated routes + the trusted scheduler process.

_CONNECTOR_HEALTH_COLUMNS = (
    "source, status, consecutive_failures, last_attempt_at, last_success_at, last_error, updated_at"
)


def record_connector_attempt(
    tenant_id: str,
    source: str,
    *,
    ok: bool,
    throttled: bool = False,
    error: str | None = None,
) -> dict:
    """Record the outcome of one connector pull and return the updated health row (RLS-scoped).

    Success → status ``healthy``, failure counter reset, last-success stamped. Failure → status
    ``throttled`` (429/rate-limited) or ``down``, the consecutive-failure counter incremented, the
    error captured. The caller uses ``consecutive_failures`` to decide when to raise an operator
    alert. Never stores secrets — ``error`` is a short classified message, not a payload.
    """
    status_value = "healthy" if ok else ("throttled" if throttled else "down")
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"""
            insert into connector_health
                (tenant_id, source, status, consecutive_failures, last_attempt_at,
                 last_success_at, last_error)
            values (
                %(tenant_id)s, %(source)s, %(status)s,
                case when %(ok)s then 0 else 1 end,
                now(),
                case when %(ok)s then now() else null end,
                case when %(ok)s then null else %(err)s end
            )
            on conflict (tenant_id, source) do update set
                status = excluded.status,
                consecutive_failures =
                    case when %(ok)s then 0 else connector_health.consecutive_failures + 1 end,
                last_attempt_at = now(),
                last_success_at =
                    case when %(ok)s then now() else connector_health.last_success_at end,
                last_error = case when %(ok)s then null else %(err)s end,
                updated_at = now()
            returning {_CONNECTOR_HEALTH_COLUMNS}
            """,
            {
                "tenant_id": tenant_id,
                "source": source,
                "status": status_value,
                "ok": ok,
                "err": error,
            },
        )
        return cur.fetchone()  # type: ignore[return-value]


def get_connector_health(tenant_id: str) -> list[dict]:
    """A tenant's per-source connector health (RLS-scoped to the tenant)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select {_CONNECTOR_HEALTH_COLUMNS} from connector_health order by source")
        return cur.fetchall()


def get_all_connector_health() -> list[dict]:
    """Connector health across ALL tenants (operator-only cross-tenant read)."""
    with operator_transaction() as cur:
        cur.execute(
            "select tenant_id, source, status, consecutive_failures, last_attempt_at, "
            "last_success_at, last_error, updated_at from connector_health "
            "order by tenant_id, source"
        )
        return cur.fetchall()


def record_scheduler_run(
    job: str,
    *,
    status: str,
    started_at,
    finished_at=None,
    tenants_total: int = 0,
    tenants_ok: int = 0,
    tenants_failed: int = 0,
    error: str | None = None,
    detail: dict | None = None,
) -> None:
    """Persist one scheduler job-run so the health surface (a different process) can read it."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            insert into scheduler_runs
                (job, status, started_at, finished_at, tenants_total, tenants_ok,
                 tenants_failed, error, detail)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                job,
                status,
                started_at,
                finished_at,
                tenants_total,
                tenants_ok,
                tenants_failed,
                error,
                Json(detail or {}),
            ),
        )


def latest_scheduler_runs() -> list[dict]:
    """The most recent run per job (operator-only) — drives "scheduler running + last run"."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "select distinct on (job) job, status, started_at, finished_at, tenants_total, "
            "tenants_ok, tenants_failed, error, detail from scheduler_runs "
            "order by job, started_at desc"
        )
        return cur.fetchall()


def raise_operator_alert(
    kind: str,
    *,
    summary: str,
    severity: str = "warning",
    tenant_id: str | None = None,
    source: str | None = None,
    detail: dict | None = None,
) -> dict:
    """Raise (or bump) an operator-facing alert about OwlSOC's own health.

    De-duplicated while open: an existing OPEN alert for the same (kind, tenant, source) has its
    occurrence count + last-seen bumped instead of spawning a duplicate row, so a persistent fault
    does not spam the operator. Operator-only table.
    """
    payload = {
        "kind": kind,
        "tenant_id": tenant_id,
        "source": source,
        "severity": severity,
        "summary": summary,
        "detail": Json(detail or {}),
    }
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            update operator_alerts set
                occurrences = occurrences + 1,
                last_seen_at = now(),
                severity = %(severity)s,
                summary = %(summary)s,
                detail = %(detail)s
            where status = 'open' and kind = %(kind)s
              and coalesce(tenant_id, '') = coalesce(%(tenant_id)s, '')
              and coalesce(source, '') = coalesce(%(source)s, '')
            returning id, kind, tenant_id, source, severity, status, summary, occurrences,
                first_seen_at, last_seen_at
            """,
            payload,
        )
        row = cur.fetchone()
        if row is None:
            cur.execute(
                """
                insert into operator_alerts (kind, tenant_id, source, severity, summary, detail)
                values (%(kind)s, %(tenant_id)s, %(source)s, %(severity)s, %(summary)s, %(detail)s)
                returning id, kind, tenant_id, source, severity, status, summary, occurrences,
                    first_seen_at, last_seen_at
                """,
                payload,
            )
            row = cur.fetchone()
        return row  # type: ignore[return-value]


def resolve_operator_alert(
    kind: str, *, tenant_id: str | None = None, source: str | None = None
) -> int:
    """Resolve any OPEN operator alert(s) matching (kind, tenant, source). Returns the count."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            update operator_alerts set status = 'resolved', resolved_at = now()
            where status = 'open' and kind = %(kind)s
              and coalesce(tenant_id, '') = coalesce(%(tenant_id)s, '')
              and coalesce(source, '') = coalesce(%(source)s, '')
            """,
            {"kind": kind, "tenant_id": tenant_id, "source": source},
        )
        return cur.rowcount


def list_operator_alerts(*, status: str = "open", limit: int = 100, offset: int = 0) -> list[dict]:
    """List operator alerts (default: open) newest-activity first (operator-only).

    LIMIT/OFFSET are pushed into the SQL (LAUNCH_REVIEW IR-04) — the API never pages in memory.
    """
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "select id, kind, tenant_id, source, severity, status, summary, detail, occurrences, "
            "first_seen_at, last_seen_at, resolved_at from operator_alerts "
            "where status = %s order by last_seen_at desc limit %s offset %s",
            (status, limit, offset),
        )
        return cur.fetchall()


def count_operator_alerts(*, status: str = "open") -> int:
    """Total operator alerts in a status — the honest `total` for the paginated list."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select count(*) as n from operator_alerts where status = %s", (status,))
        row = cur.fetchone()
        return int(row["n"]) if row else 0


# --- Enterprise SSO config (DEOWL_REVIEW §4): per-tenant sign-in routing, operator-managed --------
# Operator-only config (no tenant data). The authenticated identity still flows into the existing
# authz layer unchanged; this only governs which sign-in method a tenant uses.

_SSO_COLUMNS = "tenant_id, sso_required, provider, idp_domain, sso_satisfies_mfa, updated_at"


def get_tenant_sso(tenant_id: str) -> dict | None:
    """Return a tenant's SSO config row, or None if unset (defaults to password+MFA)."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"select {_SSO_COLUMNS} from tenant_sso_config where tenant_id = %s", (tenant_id,)
        )
        return cur.fetchone()


def set_tenant_sso(
    tenant_id: str,
    *,
    sso_required: bool,
    provider: str,
    idp_domain: str | None,
    sso_satisfies_mfa: bool,
) -> dict:
    """Upsert a tenant's SSO config (operator-managed). Returns the stored row."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            insert into tenant_sso_config
                (tenant_id, sso_required, provider, idp_domain, sso_satisfies_mfa)
            values (%s, %s, %s, %s, %s)
            on conflict (tenant_id) do update set
                sso_required = excluded.sso_required,
                provider = excluded.provider,
                idp_domain = excluded.idp_domain,
                sso_satisfies_mfa = excluded.sso_satisfies_mfa,
                updated_at = now()
            returning {_SSO_COLUMNS}
            """,
            (tenant_id, sso_required, provider, idp_domain, sso_satisfies_mfa),
        )
        return cur.fetchone()  # type: ignore[return-value]


def find_sso_by_domain(domain: str) -> dict | None:
    """Look up the SSO config for an email domain (case-insensitive), or None.

    Used by the PRE-AUTH discovery endpoint, which exposes only whether SSO is in use + the
    provider type — never the ``tenant_id`` returned here, so no tenant identity leaks pre-auth.
    """
    if not domain:
        return None
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"select {_SSO_COLUMNS} from tenant_sso_config "
            "where idp_domain is not null and lower(idp_domain) = lower(%s) and provider <> 'none'",
            (domain,),
        )
        return cur.fetchone()


# --- Outbound email alerts: per-tenant config + send ledger (RLS-isolated) ----------------------
# Both tables are tenant-isolated with RLS (migration 0019). Unlike the operator-only config tables,
# email config is CLIENT-accessible and holds the tenant's own intake addresses, so every read/write
# routes through `tenant_transaction` and Postgres confines it to one tenant (CLAUDE.md §7). The
# `recipient` lives only in this RLS-isolated ledger — it is never written to the audit log.

_EMAIL_CONFIG_COLUMNS = (
    "tenant_id, service_desk_email, service_desk_enabled, soc_staff_emails, staff_enabled, "
    "severity_threshold, transport, allow_external_egress, max_emails_per_hour, digest_threshold, "
    "version, updated_at"
)


def get_email_config(tenant_id: str) -> dict | None:
    """Return a tenant's email-alert config row, or None if unset. RLS-scoped to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            f"select {_EMAIL_CONFIG_COLUMNS} from tenant_email_config where tenant_id = %s",
            (tenant_id,),
        )
        return cur.fetchone()


def set_email_config(
    tenant_id: str,
    *,
    service_desk_email: str | None,
    service_desk_enabled: bool,
    soc_staff_emails: list[str],
    staff_enabled: bool,
    severity_threshold: str,
    transport: str,
    allow_external_egress: bool,
    max_emails_per_hour: int,
    digest_threshold: int,
) -> dict:
    """Upsert a tenant's email-alert config (RLS-scoped); bumps the version. Returns the row."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into tenant_email_config
                (tenant_id, service_desk_email, service_desk_enabled, soc_staff_emails,
                 staff_enabled, severity_threshold, transport, allow_external_egress,
                 max_emails_per_hour, digest_threshold)
            values (%(tenant_id)s, %(service_desk_email)s, %(service_desk_enabled)s,
                %(soc_staff_emails)s, %(staff_enabled)s, %(severity_threshold)s, %(transport)s,
                %(allow_external_egress)s, %(max_emails_per_hour)s, %(digest_threshold)s)
            on conflict (tenant_id) do update set
                service_desk_email = excluded.service_desk_email,
                service_desk_enabled = excluded.service_desk_enabled,
                soc_staff_emails = excluded.soc_staff_emails,
                staff_enabled = excluded.staff_enabled,
                severity_threshold = excluded.severity_threshold,
                transport = excluded.transport,
                allow_external_egress = excluded.allow_external_egress,
                max_emails_per_hour = excluded.max_emails_per_hour,
                digest_threshold = excluded.digest_threshold,
                version = tenant_email_config.version + 1,
                updated_at = now()
            returning """ + _EMAIL_CONFIG_COLUMNS,
            {
                "tenant_id": tenant_id,
                "service_desk_email": service_desk_email,
                "service_desk_enabled": service_desk_enabled,
                "soc_staff_emails": Json(soc_staff_emails),
                "staff_enabled": staff_enabled,
                "severity_threshold": severity_threshold,
                "transport": transport,
                "allow_external_egress": allow_external_egress,
                "max_emails_per_hour": max_emails_per_hour,
                "digest_threshold": digest_threshold,
            },
        )
        return cur.fetchone()  # type: ignore[return-value]


def claim_email_send(
    tenant_id: str,
    idempotency_key: str,
    *,
    channel: str,
    recipient: str,
    severity: str | None,
    case_count: int,
) -> tuple[str, bool]:
    """Atomically claim a send slot for ``idempotency_key``. Returns (ledger_id, owns).

    ``owns`` is True iff THIS caller may send — and exactly one caller ever can, even under
    concurrent dispatch. Ownership is won in one of two atomic ways:

    * the INSERT ... ON CONFLICT DO NOTHING succeeds (a fresh send), or
    * an UPDATE flips a prior ``failed`` row back to ``pending`` (a retry) — the row lock means only
      one concurrent caller wins this transition.

    A row already ``pending`` (another caller is mid-send), ``sent``/``digested`` (delivered) or
    ``blocked`` yields ``owns=False`` — so a retry or a concurrent run never double-sends. This is
    the idempotency guarantee (a finding is emailed at most once per channel per recipient).
    """
    new_id = str(uuid4())
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into email_send_ledger
                (id, tenant_id, idempotency_key, channel, recipient, severity, case_count,
                 status, attempts)
            values (%s, %s, %s, %s, %s, %s, %s, 'pending', 0)
            on conflict (tenant_id, idempotency_key) do nothing
            returning id
            """,
            (new_id, tenant_id, idempotency_key, channel, recipient, severity, case_count),
        )
        row = cur.fetchone()
        if row is not None:
            return str(row["id"]), True  # we inserted the slot — ours to send
        # The slot exists. Atomically claim it ONLY if a prior attempt FAILED (a retry); the row
        # lock guarantees a single winner. Anything else (pending/delivered/blocked) is not ours.
        cur.execute(
            "update email_send_ledger set status = 'pending' "
            "where tenant_id = %s and idempotency_key = %s and status = 'failed' returning id",
            (tenant_id, idempotency_key),
        )
        retry = cur.fetchone()
        if retry is not None:
            return str(retry["id"]), True
        cur.execute(
            "select id from email_send_ledger where tenant_id = %s and idempotency_key = %s",
            (tenant_id, idempotency_key),
        )
        existing = cur.fetchone()
        return str(existing["id"]), False  # type: ignore[index]


def finalize_email_send(
    tenant_id: str,
    ledger_id: str,
    *,
    status: str,
    attempts: int,
    error: str | None = None,
    sent: bool = False,
) -> None:
    """Record the outcome of a claimed send (RLS-scoped). ``error`` is non-secret (no body/PII)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "update email_send_ledger set status = %s, attempts = %s, error = %s, "
            "sent_at = case when %s then now() else sent_at end "
            "where tenant_id = %s and id = %s",
            (status, attempts, error, sent, tenant_id, ledger_id),
        )


def count_recent_email_sends(tenant_id: str, *, window_seconds: int) -> int:
    """Count DELIVERED emails (sent or digested) for a tenant within the trailing window.

    The basis for the per-tenant rate cap / digest decision — blocked and failed attempts do not
    count against the cap (only deliveries do). RLS-scoped to the tenant.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select count(*) as n from email_send_ledger "
            "where status in ('sent', 'digested') "
            "and created_at >= now() - make_interval(secs => %s)",
            (window_seconds,),
        )
        return int(cur.fetchone()["n"])


def list_email_ledger(tenant_id: str, *, limit: int = 50, offset: int = 0) -> list[dict]:
    """Return a tenant's email send-ledger rows (newest first). RLS-scoped to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select id, channel, recipient, severity, case_count, status, attempts, error, "
            "created_at, sent_at from email_send_ledger "
            "where tenant_id = %s order by created_at desc limit %s offset %s",
            (tenant_id, limit, offset),
        )
        return cur.fetchall()


def count_email_ledger(tenant_id: str) -> int:
    """Total email send-ledger rows for a tenant (paginated total). RLS-scoped."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute("select count(*) as n from email_send_ledger")
        return int(cur.fetchone()["n"])


# =================================================================================================
# Data governance (0021): per-tenant retention enforcement, audited offboarding, access review,
# and AI-decision records. Every function is RLS-scoped through tenant_transaction, so a purge or
# export can only ever touch the ONE tenant's own rows — never another tenant's (CLAUDE.md §7).
# =================================================================================================

# Operational data purged by the retention window, keyed by its own age column. Config, behavioural
# baselines (entity_profiles), AI-validation feedback (feedback_signals) and the immutable audit log
# are deliberately NOT age-purged — they are minimized records kept as security/validation evidence.
RETENTION_TABLES: dict[str, str] = {
    "alerts": "received_at",
    "cases": "created_at",
    "reports": "created_at",
    "response_actions": "requested_at",
    "recommendations": "created_at",
    "asset_exposure_history": "observed_at",
}

# Every tenant-scoped table cleared on full offboarding. EXCLUDES audit_log (immutable — retained as
# the compliance record, incl. the deletion event) and tenants (tombstoned via deleted_at).
# Ordering is irrelevant: no tenant table has an intra-tenant FK — the only FK is to tenants(id).
TENANT_DATA_TABLES: tuple[str, ...] = (
    "alerts",
    "cases",
    "reports",
    "response_actions",
    "recommendations",
    "feedback_signals",
    "assets",
    "asset_exposure_history",
    "entity_profiles",
    "connector_health",
    "connector_credentials",
    "email_send_ledger",
    "operator_alerts",
    "critical_assets",
    "autonomy_grants",
    "response_grants",
    "tenant_provider_config",
    "tenant_email_config",
    "tenant_sso_config",
    "tenant_users",
    "tenant_data_retention",
)


def get_retention_policy(tenant_id: str) -> int | None:
    """The tenant's operational-data retention window in days, or None (retain indefinitely)."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            "select retention_days from tenant_data_retention where tenant_id = %s", (tenant_id,)
        )
        row = cur.fetchone()
    return int(row["retention_days"]) if row else None


def set_retention_policy(
    tenant_id: str, retention_days: int, *, updated_by: str | None = None
) -> None:
    """Operator/client-configured retention window (>= 1 day). Upsert, RLS-scoped to the tenant."""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            insert into tenant_data_retention (tenant_id, retention_days, updated_by)
            values (%s, %s, %s)
            on conflict (tenant_id) do update set
                retention_days = excluded.retention_days,
                updated_by = excluded.updated_by,
                updated_at = now()
            """,
            (tenant_id, retention_days, updated_by),
        )


def list_retention_policies() -> list[dict]:
    """Operator: every tenant with a configured retention window (drives the scheduled enforcer)."""
    with operator_transaction() as cur:
        cur.execute("select tenant_id, retention_days from tenant_data_retention")
        return cur.fetchall()


def enforce_retention(tenant_id: str, *, now: datetime | None = None) -> dict:
    """Purge operational data older than the tenant's retention window; no-op if no policy is set.

    The audit log is NEVER touched (immutable / compliance retention). The purge itself is recorded
    as an audit event (counts per table). Runs entirely inside the tenant's RLS context, so it can
    only ever delete this tenant's own rows. Returns the per-table deleted counts.
    """
    days = get_retention_policy(tenant_id)
    if days is None:
        return {"tenant_id": tenant_id, "skipped": "no_retention_policy", "deleted": {}, "total": 0}
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    deleted: dict[str, int] = {}
    with tenant_transaction(tenant_id) as cur:
        for table, age_col in RETENTION_TABLES.items():
            # Scope by tenant_id explicitly (not RLS alone): a retention purge must NEVER reach
            # another tenant's rows even on a table that lacks the RLS backstop.
            cur.execute(
                sql.SQL("delete from {} where tenant_id = %s and {} < %s").format(
                    sql.Identifier(table), sql.Identifier(age_col)
                ),
                (tenant_id, cutoff),
            )
            deleted[table] = cur.rowcount
        total = sum(deleted.values())
        cur.execute(
            "insert into audit_log (tenant_id, actor, action, target, detail) "
            "values (%s, %s, %s, %s, %s)",
            (
                tenant_id,
                "system:retention",
                "retention_enforced",
                tenant_id,
                Json(
                    {
                        "retention_days": days,
                        "cutoff": cutoff.isoformat(),
                        "deleted": deleted,
                        "total": total,
                    }
                ),
            ),
        )
    return {
        "tenant_id": tenant_id,
        "retention_days": days,
        "cutoff": cutoff.isoformat(),
        "deleted": deleted,
        "total": total,
    }


def purge_tenant(tenant_id: str, *, actor: str, reason: str | None = None) -> dict:
    """Offboard a tenant: DELETE all its substantive data, RETAIN the immutable audit log, tombstone
    the tenant row (GDPR Art.17 erasure while preserving the audit trail auditors require).

    The offboarding is audited FIRST (that row is retained even if the purge is interrupted). Every
    delete runs under the tenant's RLS context, so it is structurally impossible to remove another
    tenant's rows. Returns the per-table deleted counts. The tenants row is NOT physically removed —
    it is marked ``deleted_at`` so the retained audit rows keep their FK integrity.
    """
    record_audit(
        tenant_id,
        actor=actor,
        action="tenant_offboarded",
        target=tenant_id,
        detail={"reason": reason, "audit_retained": True},
    )
    deleted: dict[str, int] = {}
    with tenant_transaction(tenant_id) as cur:
        for table in TENANT_DATA_TABLES:
            cur.execute(
                sql.SQL("delete from {} where tenant_id = %s").format(sql.Identifier(table)),
                (tenant_id,),
            )
            deleted[table] = cur.rowcount
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "update tenants set deleted_at = now() where id = %s and deleted_at is null",
            (tenant_id,),
        )
    return {
        "tenant_id": tenant_id,
        "deleted": deleted,
        "total": sum(deleted.values()),
        "audit_retained": True,
    }


def count_tenant_data_rows(tenant_id: str) -> dict[str, int]:
    """Rows remaining per tenant-data table (excludes the retained audit_log) — for offboarding
    verification and tests. RLS-scoped, so it counts only this tenant's visible rows."""
    counts: dict[str, int] = {}
    with tenant_transaction(tenant_id) as cur:
        for table in TENANT_DATA_TABLES:
            # Explicit tenant filter as well as the RLS context — the codebase convention is to
            # scope in the query, so a table without RLS (the membership registry) stays correct.
            cur.execute(
                sql.SQL("select count(*) as n from {} where tenant_id = %s").format(
                    sql.Identifier(table)
                ),
                (tenant_id,),
            )
            counts[table] = int(cur.fetchone()["n"])
    return counts


def list_access_review(tenant_id: str) -> list[dict]:
    """Access-review evidence (ISO 27001 A.5.18): who may act in this tenant, at what role, and when
    they were last active. Users/roles come from the operator-managed membership registry; last
    activity is derived from the immutable audit log (the newest action by that email). Cross-tenant
    OPERATOR accounts are not tenant members and are surfaced by a separate operator access review.
    """
    with tenant_transaction(tenant_id) as cur:
        cur.execute(
            """
            select u.email, u.role, u.created_at,
                   (select max(a.occurred_at) from audit_log a
                     where a.tenant_id = u.tenant_id and a.actor = u.email) as last_activity_at
              from tenant_users u
             where u.tenant_id = %s
             order by u.role, u.email
            """,
            (tenant_id,),
        )
        return cur.fetchall()


_AI_DECISION_SELECT = """
    select c.id as case_id, c.created_at, c.title, c.severity, c.priority, c.score,
           c.triage->>'verdict_source'   as verdict_source,
           c.triage->>'is_true_positive' as ai_is_true_positive,
           c.triage->>'confidence'       as ai_confidence,
           c.attack_techniques,
           (select coalesce(jsonb_agg(jsonb_build_object(
                'type', a.type, 'target', a.target_entity, 'status', a.status,
                'recommended_by', a.recommended_by, 'decided_by', a.decided_by,
                'decided_at', a.decided_at, 'executed_at', a.executed_at) order by a.requested_at),
                '[]'::jsonb)
              from response_actions a where a.tenant_id = c.tenant_id and a.case_id = c.id
           ) as human_actions,
           (select coalesce(jsonb_agg(jsonb_build_object(
                'is_true_positive', f.is_true_positive, 'submitted_by', f.submitted_by,
                'submitted_at', f.submitted_at, 'note', f.note) order by f.submitted_at),
                '[]'::jsonb)
              from feedback_signals f where f.tenant_id = c.tenant_id and f.dedup_key = c.dedup_key
           ) as human_feedback
      from cases c
"""


def count_ai_decision_records(tenant_id: str, *, start=None, end=None) -> int:
    """How many AI-decision records fall in the window — the honest total for an export."""
    clauses, params = [], []
    if start is not None:
        clauses.append("created_at >= %s")
        params.append(start)
    if end is not None:
        clauses.append("created_at < %s")
        params.append(end)
    where = (" where " + " and ".join(clauses)) if clauses else ""
    with tenant_transaction(tenant_id) as cur:
        cur.execute(f"select count(*) as n from cases{where}", tuple(params))
        return int(cur.fetchone()["n"])


def iter_ai_decision_records(tenant_id: str, *, start=None, end=None, batch: int = 500):
    """Stream per-case AI-decision records for ISO 42001 traceability/validation evidence: the AI
    verdict (source, is_true_positive, confidence), techniques, the human oversight actions
    (approve/reject, who + when — never the AI), and the analyst feedback (true/false-positive
    override). Keyset-paged on (created_at, id) so a large export is a stable, RLS-scoped snapshot.
    """
    clauses = ["(c.created_at, c.id) > (%s, %s)"]
    base: list = [datetime.min.replace(tzinfo=UTC), UUID(int=0)]
    if start is not None:
        clauses.append("c.created_at >= %s")
        base.append(start)
    if end is not None:
        clauses.append("c.created_at < %s")
        base.append(end)
    last_created = datetime.min.replace(tzinfo=UTC)
    last_id = UUID(int=0)
    while True:
        params = [last_created, last_id, *base[2:]]
        with tenant_transaction(tenant_id) as cur:
            cur.execute(
                f"{_AI_DECISION_SELECT} where {' and '.join(clauses)} "
                "order by c.created_at asc, c.id asc limit %s",
                (*params, batch),
            )
            rows = cur.fetchall()
        if not rows:
            return
        for row in rows:
            last_created = row["created_at"]
            last_id = row["case_id"]
            yield row
