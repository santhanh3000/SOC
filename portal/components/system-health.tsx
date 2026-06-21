// Operator self-health banner (OPERATIONAL_HARDENING §3): OwlSOC's own liveness, so a silent 2am
// failure is visible at a glance. Pure render over the /v1/system/health payload — operator-only.
// A degraded subsystem shows as degraded (colour + icon + label), never quietly green.

import type { SystemHealth } from "@/lib/types";

import { Card, cn, Eyebrow, Pill } from "@/components/ui";

type Tone = "ok" | "warn" | "danger" | "muted";

function toneFor(status: string): Tone {
  if (status === "down" || status === "failed") return "danger";
  if (status === "degraded" || status === "stale" || status === "partial" || status === "throttled")
    return "warn";
  if (status === "ok") return "ok";
  return "muted";
}

const GLYPH: Record<Tone, string> = { ok: "●", warn: "▲", danger: "◉", muted: "○" };

function StatusChip({ label, status }: { label: string; status: string }) {
  const tone = toneFor(status);
  return (
    <span className="inline-flex items-center gap-2 text-sm">
      <span className="text-ink-faint">{label}</span>
      <Pill tone={tone === "muted" ? "muted" : tone}>
        <span aria-hidden>{GLYPH[tone]}</span>
        {status}
      </Pill>
    </span>
  );
}

export function SystemHealthBanner({ health }: { health: SystemHealth }) {
  const overall = toneFor(health.status);
  const unhealthy = health.connectors.unhealthy ?? [];
  const alerts = health.open_alerts ?? [];
  const accent =
    overall === "danger"
      ? "border-danger/40"
      : overall === "warn"
        ? "border-warn/40"
        : "border-border";

  return (
    <Card className={cn("p-5", accent)}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Eyebrow>System health</Eyebrow>
        <span className="flex items-center gap-2">
          {health.replay_mode ? (
            // Unmissable: this instance serves canned fixture data, not live client telemetry.
            <Pill tone="warn">
              <span aria-hidden>◈</span>
              demo · replay data
            </Pill>
          ) : null}
          <Pill tone={overall === "muted" ? "muted" : overall}>
            <span aria-hidden>{GLYPH[overall]}</span>
            {health.status === "ok" ? "all systems operational" : health.status}
          </Pill>
        </span>
      </div>

      <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2">
        <StatusChip
          label="Database"
          status={
            health.database.reachable
              ? `ok · ${health.database.latency_ms ?? "?"}ms`
              : health.database.status
          }
        />
        <StatusChip
          label={health.scheduler.enabled ? "Scheduler" : "Scheduler (off)"}
          status={health.scheduler.status}
        />
        <StatusChip
          label="Connectors"
          status={unhealthy.length ? `${unhealthy.length} unhealthy` : "ok"}
        />
      </div>

      {alerts.length ? (
        <ul className="mt-4 space-y-1.5 border-t border-border pt-3">
          {alerts.map((a, i) => (
            <li key={`${a.kind}-${a.tenant_id ?? ""}-${a.source ?? ""}-${i}`} className="flex items-start gap-2 text-sm">
              <span aria-hidden className={a.severity === "critical" ? "text-danger" : "text-warn"}>
                {a.severity === "critical" ? "◉" : "▲"}
              </span>
              <span className="min-w-0">
                <span className="text-ink">{a.summary}</span>
                {a.occurrences > 1 ? (
                  <span className="ml-1 text-xs text-ink-faint">×{a.occurrences}</span>
                ) : null}
              </span>
            </li>
          ))}
        </ul>
      ) : null}
    </Card>
  );
}
