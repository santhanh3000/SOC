import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DegradedBadge, SeverityBadge, VerdictBadge } from "@/components/badges";
import { CaseView } from "@/components/case-view";
import { CasesTable } from "@/components/cases-table";
import { ReportView } from "@/components/report-view";
import { Shell } from "@/components/shell";

import { sampleCase, sampleReport, sampleSummary } from "./helpers";

describe("badges", () => {
  it("shows a labelled severity (colour is never the only signal)", () => {
    render(<SeverityBadge severity="critical" />);
    expect(screen.getByText("critical")).toBeInTheDocument();
  });

  it("renders the degraded badge text", () => {
    render(<DegradedBadge />);
    expect(screen.getByText(/degraded/i)).toBeInTheDocument();
  });

  it("renders an honest 'uncertain' verdict when TP/FP is unknown", () => {
    render(<VerdictBadge isTruePositive={null} />);
    expect(screen.getByText(/uncertain/i)).toBeInTheDocument();
  });
});

describe("CasesTable", () => {
  it("renders a row that links to the case and flags degraded", () => {
    render(<CasesTable items={[sampleSummary]} hrefFor={(id) => `/cases/${id}`} />);
    const link = screen.getByRole("link", { name: /Suspicious sign-in for jdoe/ });
    expect(link).toHaveAttribute("href", `/cases/${sampleSummary.id}`);
    expect(screen.getByText("2")).toBeInTheDocument(); // alert count
    expect(screen.getByText(/degraded/i)).toBeInTheDocument();
  });

  it("shows an empty state when there are no cases", () => {
    render(<CasesTable items={[]} hrefFor={(id) => `/cases/${id}`} />);
    expect(screen.getByText(/No cases match/i)).toBeInTheDocument();
  });
});

describe("CaseView", () => {
  it("renders triage, investigation timeline, ATT&CK, evidence pivot IDs and a degraded badge", () => {
    render(<CaseView caseDetail={sampleCase} reportHref="/cases/x/report" />);

    // triage signal incl. baseline deviation
    expect(screen.getByText(/country BR never seen/)).toBeInTheDocument();
    // investigation timeline
    expect(screen.getByText(/Reviewed entity baseline/)).toBeInTheDocument();
    // ATT&CK technique id (from the investigation) linked to MITRE
    const attack = screen.getByRole("link", { name: "T1110" });
    expect(attack).toHaveAttribute("href", expect.stringContaining("attack.mitre.org"));
    // evidence pivot id surfaced
    expect(screen.getByText("baseline:jdoe@contoso.com")).toBeInTheDocument();
    // degraded badge
    expect(screen.getByText(/degraded/i)).toBeInTheDocument();
  });

  it("shows recommended actions as display-only (no execution control)", () => {
    render(<CaseView caseDetail={sampleCase} reportHref="/cases/x/report" />);
    expect(screen.getByText("Disable jdoe session")).toBeInTheDocument();
    expect(screen.getByText(/requires human approval/i)).toBeInTheDocument();
    expect(screen.getByText(/no action is executed from the portal/i)).toBeInTheDocument();
    // there must be no button that could mutate/execute anything
    expect(screen.queryByRole("button")).toBeNull();
  });
});

describe("ReportView", () => {
  it("renders the report, honest provenance, and a working PDF download link", () => {
    render(<ReportView report={sampleReport} pdfHref="/api/cases/x/report-pdf" />);
    expect(screen.getByText("An account showed an anomalous sign-in.")).toBeInTheDocument();
    // Provenance is surfaced WITHOUT a vendor name (DASHBOARD §3): "AI investigation", not a model.
    expect(screen.getByText(/AI investigation/i)).toBeInTheDocument();
    const pdf = screen.getByRole("link", { name: /Download PDF/i });
    expect(pdf).toHaveAttribute("href", "/api/cases/x/report-pdf");
    expect(screen.getByText("azure_sentinel:ALERT-123")).toBeInTheDocument();
  });
});

describe("Shell role gating", () => {
  it("shows operator-only navigation for operators", () => {
    render(
      <Shell principal={{ subject: "ops", role: "operator", tenantId: null }} tenant={null}>
        <div />
      </Shell>,
    );
    // The operator control plane exposes cross-tenant service nav: tenant onboarding + the audit log
    // (the rail and the mobile bar both carry it, hence getAllByRole).
    expect(screen.getAllByRole("link", { name: /Tenants/ }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /Audit/ }).length).toBeGreaterThan(0);
  });

  it("hides operator navigation from clients and shows their tenant", () => {
    render(
      <Shell
        principal={{ subject: "alice", role: "client", tenantId: "tenant-a" }}
        tenant="tenant-a"
      >
        <div />
      </Shell>,
    );
    // A client's window carries no cross-tenant/service nav...
    expect(screen.queryByRole("link", { name: /Tenants/ })).toBeNull();
    expect(screen.queryByRole("link", { name: /Audit/ })).toBeNull();
    // ...and shows their own tenant in the chrome.
    expect(screen.getAllByText("tenant-a").length).toBeGreaterThan(0);
  });
});
