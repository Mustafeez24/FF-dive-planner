import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AppShell } from "@/components/AppShell";
import { mockApi, NETWORK_ERROR } from "./helpers";
import { nav } from "./nav";

const EXPECTED: Array<[string, string]> = [
  ["Dashboard", "/"],
  ["Bookings", "/bookings"],
  ["Daily Planner", "/planner"],
  ["Staff Management", "/staff"],
  ["Logistics", "/logistics"],
  ["Reports", "/reports"],
  ["Settings", "/settings"],
];

function sidebarLinks() {
  return within(screen.getByRole("navigation", { name: "Main navigation" })).getAllByRole("link");
}

describe("navigation", () => {
  beforeEach(() => {
    mockApi();
  });

  it("lists the seven sections in order with the right destinations", () => {
    render(<AppShell>content</AppShell>);

    expect(sidebarLinks().map((a) => [a.textContent, a.getAttribute("href")])).toEqual(EXPECTED);
  });

  it.each(EXPECTED)("marks %s as the current page when on %s", (label, href) => {
    nav.pathname = href;
    render(<AppShell>content</AppShell>);

    const current = sidebarLinks().filter((a) => a.getAttribute("aria-current") === "page");
    expect(current.map((a) => a.textContent)).toEqual([label]);
  });

  it("keeps Dashboard from matching every route", () => {
    nav.pathname = "/bookings";
    render(<AppShell>content</AppShell>);

    expect(screen.getByRole("link", { name: "Dashboard" })).not.toHaveAttribute("aria-current");
  });

  it("opens and closes the mobile menu", async () => {
    render(<AppShell>content</AppShell>);
    const user = userEvent.setup();
    expect(screen.getAllByRole("navigation", { name: "Main navigation" })).toHaveLength(1);

    await user.click(screen.getByRole("button", { name: "Open menu" }));
    expect(screen.getAllByRole("navigation", { name: "Main navigation" })).toHaveLength(2);

    await user.click(screen.getByRole("button", { name: "Close menu" }));
    expect(screen.getAllByRole("navigation", { name: "Main navigation" })).toHaveLength(1);
  });

  it("shows the page content", () => {
    render(<AppShell><p>page body</p></AppShell>);

    expect(screen.getByRole("main")).toHaveTextContent("page body");
  });

  it("shows whether the API is reachable", async () => {
    render(<AppShell>content</AppShell>);

    expect(await screen.findByText("API connected")).toBeInTheDocument();
  });

  it("warns when the API is unreachable", async () => {
    mockApi({ "GET /api/health": () => NETWORK_ERROR });
    render(<AppShell>content</AppShell>);

    expect(await screen.findByText("API unreachable")).toBeInTheDocument();
  });
});
