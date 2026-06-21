import { describe, expect, it } from "vitest";

import { safeNext } from "@/lib/safe-next";

// GAP-HUNT OPEN-REDIRECT-01: the post-login redirect target must never leave the app's own origin.
describe("safeNext (open-redirect guard)", () => {
  it("keeps clean in-app relative paths", () => {
    expect(safeNext("/cases")).toBe("/cases");
    expect(safeNext("/recommendations?status=open")).toBe("/recommendations?status=open");
    expect(safeNext("/cases/123#evidence")).toBe("/cases/123#evidence");
  });

  it("falls back to /cases for null/empty or non-relative input", () => {
    expect(safeNext(null)).toBe("/cases");
    expect(safeNext("")).toBe("/cases");
    expect(safeNext("cases")).toBe("/cases"); // no leading slash
  });

  it("rejects every off-origin redirect vector", () => {
    for (const hostile of [
      "https://evil.com",
      "http://evil.com/phish",
      "//evil.com", // protocol-relative
      "/\\evil.com", // backslash folds to // in browsers
      "/\t/evil.com", // control char
      "https:evil.com",
      "javascript:alert(1)",
      "  //evil.com",
    ]) {
      expect(safeNext(hostile)).toBe("/cases");
    }
  });
});
