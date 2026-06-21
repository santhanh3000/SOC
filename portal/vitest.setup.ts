import "@testing-library/jest-dom/vitest";

import React from "react";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// Render next/link as a plain anchor in tests (no App Router context needed for href assertions).
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: unknown; children: React.ReactNode }) =>
    React.createElement(
      "a",
      { href: typeof href === "string" ? href : String(href), ...rest },
      children,
    ),
}));

afterEach(() => {
  cleanup();
});
