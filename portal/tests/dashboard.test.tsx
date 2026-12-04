import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ActionsPanel } from "@/components/actions-panel";
import { AutonomyPosture } from "@/components/autonomy-posture";
import { AutonomyPreview } from "@/components/autonomy-preview";
import { CaseExplainer } from "@/components/case-explainer";
import { MiniBars, StatTile, StatusDot } from "@/components/dashboard";
import { Recommendations } from "@/components/recommendations";
import type { CaseDetail, ConnectorHealth } from "@/lib/types";

import { sampleAutonomyStatus, sampleCase, sampleDoneAction } from "./helpers";

function connector(over: Partial<ConnectorHealth>): ConnectorHealth {
  return { source: "azure_sentinel", configured: true, mode: "replay", status: "ok", last_ingest_at: null, ...over };
}

describe("dashboard primitives", () => {
  it("StatTile renders a value + hint and links when href is given", () => {
    render(<StatTile label="P1 cases" value={3} hint="urgent" href="/cases?priority=P1" tone="P1" />);
    const link = screen.getByRole("link", { name: /P1 cases/ });
    expect(link).toHaveAttribute("href", "/cases?priority=P1");
    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText("urgent")).toBeInTheDocument();
  });

  it("StatusDot always carries a text label (colour is never the only signal)", () => {
    render(<StatusDot status="degraded" />);
    expect(screen.getByText("degraded")).toBeInTheDocument();
  });

  it("MiniBars shows the empty label when every value is zero", () => {
    render(<MiniBars data={[{ label: "05-01", value: 0 }]} emptyLabel="No cases here." />);
    expect(screen.getByText("No cases here.")).toBeInTheDocument();
  });

  it("MiniBars renders a bar row with its count when there is data", () => {
    render(<MiniBars data={[{ label: "05-02", value: 4 }]} />);
    expect(screen.getByText("05-02")).toBeInTheDocument();
    expect(screen.getByText("4")).toBeInTheDocument();
  });
});

describe("Recommendations (honest, health-derived only)", () => {
  it("flags an unhealthy source", () => {
    render(<Recommendations connectors={[connector({ status: "disconnected" })]} />);
    expect(screen.getByText(/is disconnected/)).toBeInTheDocument();
  });

  it("flags a configured source that has never ingested", () => {
    render(<Recommendations connectors={[connector({ status: "ok", last_ingest_at: null })]} />);
    expect(screen.getByText(/no recorded ingest yet/)).toBeInTheDocument();
  });

  it("shows a clean empty state when a healthy source ingested recently", () => {
    const recent = new Date(Date.now() - 60_000).toISOString();
    render(<Recommendations connectors={[connector({ status: "ok", last_ingest_at: recent })]} />);
    expect(screen.getByText(/Nothing needs attention/)).toBeInTheDocument();
  });

  it("does NOT fabricate asset/posture advice — output is only about connectors", () => {
    render(<Recommendations connectors={[connector({ status: "degraded" })]} />);
    // No invented inventory/internet-exposure language (that is Stage 2).
    expect(screen.queryByText(/internet-facing|exposed asset|open port/i)).toBeNull();
  });
});

describe("CaseExplainer (plain language, honest about uncertainty)", () => {
  it("renders what/why/how and a degraded badge for a deterministic case", () => {
    render(<CaseExplainer caseDetail={sampleCase} />);
    expect(screen.getByText(/Plain-language summary/i)).toBeInTheDocument();
    expect(screen.getByText("exec")).toBeInTheDocument(); // what happened (report summary)
    expect(screen.getByText(/Rated high severity \/ P2 priority/)).toBeInTheDocument();
    // Deterministic tier must NOT claim a calibrated verdict.
    expect(screen.getByText(/awaits analyst confirmation/)).toBeInTheDocument();
    expect(screen.getByText(/degraded/i)).toBeInTheDocument();
  });

  it("states a calibrated confidence only when the AI tier produced one", () => {
    const enriched: CaseDetail = {
      ...sampleCase,
      degraded: false,
      triage: {
        ...sampleCase.triage!,
        verdict_source: "llm_enriched",
        is_true_positive: true,
        confidence: 0.82,
        confidence_rationale: "Two corroborating signals.",
      },
    };
    render(<CaseExplainer caseDetail={enriched} />);
    expect(screen.getByText(/likely true positive at 82% confidence/)).toBeInTheDocument();
    expect(screen.queryByText(/degraded/i)).toBeNull();
  });
});

describe("AutonomyPreview (DISABLED — no live wiring)", () => {
  it("is clearly a coming-soon preview with no executable control", () => {
    render(<AutonomyPreview />);
    expect(screen.getByText(/Autonomous response \(preview\)/)).toBeInTheDocument();
    expect(screen.getAllByText(/Coming soon/i).length).toBeGreaterThan(0);
    // No button can trigger anything; every mode radio is disabled.
    expect(screen.queryByRole("button")).toBeNull();
    for (const radio of screen.getAllByRole("radio")) {
      expect(radio).toBeDisabled();
    }
  });

  it("names the safety rails that gate any future autonomy", () => {
    render(<AutonomyPreview />);
    expect(screen.getByText(/Master switch/)).toBeInTheDocument();
    expect(screen.getByText(/kill-switch/)).toBeInTheDocument();
    expect(screen.getByText(/reversible \(Undo\) and fully audited/)).toBeInTheDocument();
  });
});

describe("AutonomyPosture (operator read-only, real API data)", () => {
  it("shows the master switch OFF and the per-action grants without any edit control", () => {
    render(<AutonomyPosture status={sampleAutonomyStatus} />);
    expect(screen.getByText("OFF (default)")).toBeInTheDocument();
    expect(screen.getByText("85%")).toBeInTheDocument(); // confidence floor
    expect(screen.getByText("5 / 3600s")).toBeInTheDocument(); // rate limit
    expect(screen.getByText("dc01.corp.local")).toBeInTheDocument(); // critical asset
    expect(screen.getByText("isolate_host")).toBeInTheDocument();
    expect(screen.getByText(/reversible · eligible/)).toBeInTheDocument();
    expect(screen.getByText(/not eligible/)).toBeInTheDocument(); // block_domain
    // Strictly read-only.
    expect(screen.queryByRole("button")).toBeNull();
  });
});

describe("ActionsPanel — trail + undo", () => {
  beforeEach(() => {
    Object.defineProperty(window, "location", { configurable: true, value: { reload: vi.fn() } });
  });
  afterEach(() => vi.restoreAllMocks());

  it("renders the action trail (who decided, executed, simulated)", () => {
    render(<ActionsPanel actions={[sampleDoneAction]} canApprove tenantId="tenant-a" />);
    const item = within(screen.getByTestId("actions-panel"));
    expect(item.getByText(/decided by operator:ops/)).toBeInTheDocument();
    expect(item.getByText(/executed/)).toBeInTheDocument();
    expect(item.getByText(/simulated/)).toBeInTheDocument();
  });

  it("offers Undo only to authorised users on a completed reversible action", () => {
    const { rerender } = render(
      <ActionsPanel actions={[sampleDoneAction]} canApprove tenantId="tenant-a" />,
    );
    expect(screen.getByRole("button", { name: "Undo" })).toBeInTheDocument();

    rerender(<ActionsPanel actions={[sampleDoneAction]} canApprove={false} tenantId="tenant-a" />);
    expect(screen.queryByRole("button", { name: "Undo" })).toBeNull();
  });

  it("calls the undo BFF endpoint when Undo is clicked", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ status: "undone" }), { status: 200 }));
    render(<ActionsPanel actions={[sampleDoneAction]} canApprove tenantId="tenant-a" />);

    fireEvent.click(screen.getByRole("button", { name: "Undo" }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(fetchMock.mock.calls[0][0]).toBe("/api/actions/act-3/undo");
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect(JSON.parse(init.body as string)).toMatchObject({ tenant_id: "tenant-a" });
  });
});
