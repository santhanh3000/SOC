import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Pagination } from "@/components/pagination";

describe("Pagination", () => {
  it("renders nothing when everything fits on one page", () => {
    const { container } = render(
      <Pagination offset={0} count={10} total={10} pageSize={200} hrefFor={(o) => `/x?offset=${o}`} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("shows the range + a Next link when more pages exist", () => {
    render(
      <Pagination offset={0} count={200} total={650} pageSize={200} hrefFor={(o) => `/x?offset=${o}`} />,
    );
    expect(screen.getByText("1–200 of 650")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Next" })).toHaveAttribute("href", "/x?offset=200");
  });

  it("offers Previous on a middle page and clamps the offset", () => {
    render(
      <Pagination offset={400} count={200} total={650} pageSize={200} hrefFor={(o) => `/x?offset=${o}`} />,
    );
    expect(screen.getByText("401–600 of 650")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Previous" })).toHaveAttribute("href", "/x?offset=200");
    expect(screen.getByRole("link", { name: "Next" })).toHaveAttribute("href", "/x?offset=600");
  });
});
