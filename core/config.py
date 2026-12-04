"""Application configuration and secrets, loaded from environment variables.

Secrets are optional in Phase 0 so the engine and tests boot without real client
credentials (CLAUDE.md §4, §9). They become required as each capability lands. Secret values
are wrapped in ``SecretStr`` so they are redacted from logs and ``repr`` (CLAUDE.md §7).
"""

from __future__ import annotations

import os
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "dev"
    log_level: str = "INFO"
    # Replay mode runs the pipeline on canned fixtures with no real client credentials.
    replay_mode: bool = False

    # Secrets — optional until the capability that needs them lands; SecretStr keeps them out
    # of logs and tracebacks (CLAUDE.md §7).
    anthropic_api_key: SecretStr | None = None
    # The documented + eval-validated model (LLM_EVAL_REPORT). Override via ANTHROPIC_MODEL.
    anthropic_model: str = "claude-sonnet-4-6"
    database_url: SecretStr | None = None

    # Postgres: optionally drop to a least-privilege role per transaction (SET LOCAL ROLE) as
    # defence-in-depth on top of RLS. Leave unset if DATABASE_URL already logs in as that role.
    db_session_role: str | None = None

    # --- Database resilience (OPERATIONAL_HARDENING) -----------------------------------------
    # The DB gets the same care the LLM provider already has: a transient connection failure or
    # timeout is retried with bounded backoff, and a hard-down DB opens a circuit so calls fail
    # FAST (DatabaseUnavailable) instead of every request hanging through its retries. No silent
    # data loss — ingestion is idempotent (upsert on source_alert_id), so a recovered run re-applies
    # cleanly. Defaults surface a real outage in well under a second, then trip the circuit.
    db_connect_timeout: int = 10  # seconds libpq waits for a connection before erroring
    db_max_retries: int = 3  # extra attempts after the first, on a transient connection error
    db_backoff_base: float = 0.1
    db_max_backoff: float = 2.0
    db_failure_threshold: int = 5  # consecutive connect failures before the DB circuit opens
    db_recovery_seconds: float = 10.0

    # --- Background scheduler (OPERATIONAL_HARDENING §1) --------------------------------------
    # Runs the things that must happen on a cadence so data never goes stale: per-tenant ingestion,
    # entity-baseline refresh, and asset/exposure refresh. OFF by default — opt in for a real
    # deployment (`scheduler_enabled=true`, run `python -m scripts.run_scheduler`); CLIs and tests
    # invoke jobs directly. Each cadence is configurable. A failed run is logged, recorded to
    # scheduler_runs, retried on the next tick, and surfaced via health + an operator alert. The
    # scheduler runs ingestion/refresh only — it never triggers the paid LLM tier.
    scheduler_enabled: bool = False
    scheduler_poll_seconds: float = 5.0
    ingest_interval_seconds: float = 300.0  # pull new alerts every 5 minutes
    baseline_interval_seconds: float = 3600.0  # refresh entity baselines hourly
    asset_interval_seconds: float = 21600.0  # refresh asset inventory + exposure every 6 hours
    retention_interval_seconds: float = 86400.0  # enforce data-retention windows daily
    scheduler_ingest_enabled: bool = True
    scheduler_baseline_enabled: bool = True
    scheduler_assets_enabled: bool = False  # assets need a Defender licence — off unless enabled
    # Retention enforcement DELETES data, so it is opt-in: off unless deliberately enabled. It only
    # ever acts on tenants that have set a retention window (others are a no-op), and never touches
    # the immutable audit log.
    scheduler_retention_enabled: bool = False
    scheduler_alert_after_failures: int = 2  # consecutive failed runs before an operator alert

    # Per-tenant connector credential encryption (A4 / REMEDIATE). A urlsafe-base64 32-byte Fernet
    # key — generate with `python -m core.secrets.crypto`. Comma-separate several keys to rotate:
    # the first encrypts, all decrypt, so an old key can be retired after re-encryption. Required to
    # store/read per-tenant connector secrets; without it the credential store fails CLOSED and
    # NEVER writes plaintext (CLAUDE.md §7). Keep it in a secrets manager, never in code.
    connector_secret_key: SecretStr | None = None

    # Azure Sentinel connector (read-only). Live mode needs all four; replay mode needs none.
    azure_tenant_id: str | None = None
    azure_client_id: str | None = None
    azure_client_secret: SecretStr | None = None
    log_analytics_workspace_id: str | None = None

    # Multi-tenant API auth (Phase 6). JWTs are verified with this symmetric secret (HS256) — the
    # same shape Supabase issues, so a Supabase user token validates when this is set to the
    # Supabase project's JWT secret. Required for any /v1 access; unset means the API rejects all
    # authenticated calls. Real sign-in (email+password+MFA) is Supabase Auth (no custom auth).
    auth_jwt_secret: SecretStr | None = None
    auth_jwt_algorithm: str = "HS256"
    auth_jwt_audience: str | None = None  # optional `aud` claim to require
    auth_token_ttl_seconds: int = 3600  # default lifetime when the platform mints a token

    # Enterprise SSO (DEOWL_REVIEW §4). OwlSOC wraps Supabase Auth's SSO/OIDC/SAML — it does not
    # build custom SSO. This flag globally enables the per-tenant SSO sign-in routing + the pre-auth
    # discovery endpoint; per-tenant policy (provider, required?, MFA) lives in tenant_sso_config.
    auth_sso_enabled: bool = True

    # Demo-only sign-in (AUTH_UX.md). Enables POST /v1/auth/demo-login against a small seeded
    # account directory with SIMULATED MFA, ONLY so the offline click-tour has a real login form
    # when no Supabase project is reachable. MUST be False in production (production uses Supabase
    # Auth); the endpoint 404s when this is False.
    auth_demo_mode: bool = False

    # External error monitoring (LAUNCH_FINAL Phase A). When set, unhandled exceptions in the API
    # and scheduler are captured to Sentry (secret-redacted, no PII, no request bodies). Leave
    # unset to run without monitoring — the app behaves identically, nothing crashes.
    sentry_dsn: SecretStr | None = None

    # Per-principal request budget (fixed window, in-process). Defence-in-depth, not a WAF.
    rate_limit_per_minute: int = 240
    # Hard ceiling on a request body. Every API body is small control-plane JSON — connector
    # ingestion is a PULL, never pushed through the request body — so 2 MiB is generous. Sized
    # against the real edge/proxy limit before changing (GAP-HUNT BODY-CAP-01).
    max_request_body_bytes: int = 2 * 1024 * 1024
    # Per-account failed-authentication budget (brute-force / credential-stuffing defence). The
    # lockout is self-healing so a griefer cannot permanently deny a real user their account.
    # Byte ceiling on a single investigation tool result before it enters the model's context.
    # Derived from the real projection (<=50 rows x 6 short scalar fields); bounds a pathological
    # or hostile field value so it cannot inflate context cost or carry control sequences onward.
    investigation_max_tool_result_bytes: int = 64 * 1024
    auth_max_failed_attempts: int = 5
    auth_failed_attempt_window_seconds: float = 900.0  # 15 min to accumulate the failures
    auth_lockout_seconds: float = 900.0  # 15 min cooling-off, then it clears itself

    # Global response kill-switch (Phase 8). When true, NO containment action executes anywhere —
    # recommendations and approvals still flow, but execution is halted. Safety override.
    response_kill_switch: bool = False

    # --- Autonomous response (Phase 9) -------------------------------------------------------
    # MASTER SWITCH for autonomous action. MUST stay False until the LLM-tier eval's calibration
    # table proves high-confidence verdicts are reliably correct (LLM_EVAL.md / LLM_EVAL_REPORT.md).
    # With this False, decide_autonomy can NEVER return an autonomous decision — autonomy is off by
    # default and undeployable until calibration is verified (CLAUDE.md §1, PHASE-09).
    autonomy_enabled: bool = False
    # The high-confidence floor for autonomy. PROVISIONAL — set from the eval's MEASURED calibration
    # band where high-confidence verdicts are reliably correct, not guessed. 0.95 is a deliberately
    # conservative placeholder until that number exists.
    autonomy_confidence_floor: float = 0.95
    # Circuit breaker: max autonomous actions per tenant within the window before autonomy pauses
    # and forces human approval (mass action = real catastrophe OR weaponisation — a human looks).
    autonomy_max_actions_per_window: int = 3
    autonomy_window_seconds: int = 3600

    # --- Outbound email alerts (service desk + SOC staff) ------------------------------------
    # OwlSOC can email a completed investigation to the client's own intake addresses (an ITSM
    # service desk and/or their SOC staff) so it lands in their existing workflow. This is OFF by
    # default and multiply gated: a tenant gets an email only when an operator/client has configured
    # recipients, turned a channel on, the case meets the tenant's severity threshold, AND residency
    # permits the transport's destination. ``email_enabled`` is the global master off-switch — with
    # it False the dispatcher is a no-op everywhere (no sends, no transport needed). A send failure
    # never crashes the pipeline; the case still exists in the portal (CLAUDE.md §2, §7).
    email_enabled: bool = False
    # Real transport is an SMTP relay (stdlib, no new dependency). Live mode needs a host + From;
    # replay mode and tests CAPTURE messages instead of sending (no real egress). Missing config in
    # live mode fails CLOSED at send time (recorded as a ledger failure + operator alert, never a
    # silent skip). The provider is pluggable — additional transports register in core/email.
    email_smtp_host: str | None = None
    email_smtp_port: int = 587
    email_smtp_username: str | None = None
    email_smtp_password: SecretStr | None = None
    email_smtp_use_tls: bool = True
    email_from: str | None = None  # envelope From for outbound alerts
    # Public portal base URL for the "view the full case" deep-link in the email body. Server-side
    # only (the engine composes the email); never shipped to the browser. Unset -> no link rendered.
    portal_base_url: str | None = None

    # AWS Security Hub connector (read-only, cross-account AssumeRole). Live mode only; our own
    # principal comes from the default boto3 credential chain. Per-tenant config moves to a
    # config store in Phase 5.
    aws_client_role_arn: str | None = None
    aws_external_id: SecretStr | None = None
    aws_regions: str = "us-east-1"  # comma-separated list of regions to query

    # --- Asset inventory & exposure (DASHBOARD-S2) -------------------------------------------
    # Microsoft Defender for Endpoint device inventory + exposure / EASM (read-only). Live mode
    # reuses the azure_* app registration above plus the extra READ scopes documented in
    # connectors/microsoft_defender/README.md (Machine.Read.All etc.); replay needs none. EASM is
    # a separate licence — when a tenant lacks it, exposure degrades to "not available" honestly.
    microsoft_easm_enabled: bool = True  # whether to pull Defender EASM (externally-discovered)
    # Asset/exposure data is STATE and must stay current. Past this age it is flagged stale rather
    # than presented as current truth; "newly internet-facing" is bounded by the second window.
    asset_staleness_hours: int = 24
    asset_newly_exposed_window_hours: int = 168  # 7 days — "newly internet-facing since X"

    @property
    def aws_region_list(self) -> list[str]:
        """Parse ``aws_regions`` into a clean list."""
        return [region.strip() for region in self.aws_regions.split(",") if region.strip()]

    @property
    def is_production(self) -> bool:
        """Whether this deployment is production — tolerant of case/whitespace/'prod' so the
        fail-closed startup guards can't be skipped by a free-text variant (LAUNCH_REVIEW GAP-06).
        """
        return self.environment.strip().lower() in ("production", "prod")


@lru_cache
def get_settings() -> Settings:
    """Return process-wide settings (cached)."""
    return Settings()


def load_env_file(path: str = ".env") -> None:
    """Bridge a local ``.env`` into ``os.environ`` for tools that read the environment directly.

    :class:`Settings` already reads ``.env`` via pydantic, but standalone tools (the eval harness
    and the live smoke test) read ``os.environ``. Each variable is filled from ``.env`` only when it
    is MISSING OR EMPTY in the environment, so a non-empty value already exported (a shell export,
    ``uv run --env-file``, or CI secrets) always wins, and an empty stray export never shadows your
    ``.env``. Values are never logged or printed.
    """
    try:
        from dotenv import dotenv_values
    except ModuleNotFoundError:  # python-dotenv ships with pydantic-settings; degrade quietly
        return
    for key, value in dotenv_values(path).items():
        if value is None:
            continue
        current = os.environ.get(key)
        if current is None or current == "":
            os.environ[key] = value
