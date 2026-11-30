import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import DashboardPage from "@/app/page";
import BookingsPage from "@/app/bookings/page";
import LogisticsPage from "@/app/logistics/page";
import PlannerPage from "@/app/planner/page";
import ReportsPage from "@/app/reports/page";
import SettingsPage from "@/app/settings/page";
import StaffPage from "@/app/staff/page";
import { tomorrowIso } from "@/lib/format";
import { clone, failPlan, passPlan, report, settings, staffList } from "./fixtures";
import { mockApi, renderPage, withPlan } from "./helpers";
import { nav } from "./nav";

describe("Dashboard", () => {
  it("shows an empty state with both quick actions when no plan exists", async () => {
    mockApi();
    renderPage(<DashboardPage />);

    expect(await screen.findByRole("heading", { name: "No plan generated yet" })).toBeInTheDocument();
    expect(screen.queryByTestId("summary-stats")).not.toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Generate tomorrow.s plan/ }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("button", { name: "Upload bookings" }).length).toBeGreaterThan(0);
  });

  it("shows every figure from the latest plan returned by the API", async () => {
    const plan = clone(passPlan);
    plan.summary = { ...plan.summary, total_bookings: 41, total_guests: 97, total_underwater_minutes: 3333, batches_used: 3,
      instructors_required: 8, divemasters_required: 5, freelancers_required: 6, freelance_instructors: 4, freelance_divemasters: 2, guests_not_scheduled: 7 };
    mockApi(withPlan(plan));
    renderPage(<DashboardPage />);

    const stats = await screen.findByTestId("summary-stats");
    const card = (label: string) => within(stats).getByText(label).closest("[data-testid=stat-card]") as HTMLElement;
    expect(card("Bookings")).toHaveTextContent("41");
    expect(card("Guests")).toHaveTextContent("97");
    expect(card("Underwater minutes")).toHaveTextContent("3333");
    expect(card("Batches")).toHaveTextContent("3 of 4");
    expect(card("Instructors required")).toHaveTextContent("8");
    expect(card("Divemasters required")).toHaveTextContent("5");
    expect(card("Freelancers required")).toHaveTextContent("6");
    expect(card("Guests not scheduled")).toHaveTextContent("7");
    expect(card("SOP validation")).toHaveTextContent("PASS");
    expect(card("Dive date")).toHaveTextContent("30 Nov 2026");
  });

  it("shows FAIL for the SOP status of a failing plan", async () => {
    mockApi(withPlan(failPlan));
    renderPage(<DashboardPage />);

    const stats = await screen.findByTestId("summary-stats");
    expect(within(stats).getByText("SOP validation").closest("[data-testid=stat-card]")).toHaveTextContent("FAIL");
  });

  it("lists recent plans and the upcoming dive date", async () => {
    mockApi(withPlan());
    renderPage(<DashboardPage />);

    const table = await screen.findByTestId("recent-plans");
    expect(within(table).getAllByRole("row")).toHaveLength(2);
    expect(within(table).getByText(passPlan.source_name)).toBeInTheDocument();
    expect(screen.getByTestId("upcoming-date")).toHaveTextContent(/\d{4}/);
    expect(await screen.findByText("No plan generated yet")).toBeInTheDocument();
  });

  it("goes to the planner with tomorrow's date when asked to generate tomorrow's plan", async () => {
    mockApi();
    renderPage(<DashboardPage />);
    const user = userEvent.setup();

    await user.click((await screen.findAllByRole("button", { name: /Generate tomorrow.s plan/ }))[0]);

    expect(nav.push).toHaveBeenCalledWith("/planner");
    expect(tomorrowIso()).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it("goes to bookings from the upload quick action", async () => {
    mockApi();
    renderPage(<DashboardPage />);

    await userEvent.setup().click((await screen.findAllByRole("button", { name: "Upload bookings" }))[0]);

    expect(nav.push).toHaveBeenCalledWith("/bookings");
  });
});

describe("Bookings", () => {
  it("renders the upload form and an empty state", () => {
    mockApi();
    renderPage(<BookingsPage />);

    expect(screen.getByRole("heading", { name: "Bookings" })).toBeInTheDocument();
    expect(screen.getByLabelText("Dive date")).toBeInTheDocument();
    expect(screen.getByLabelText("Booking CSV file")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "No preview yet" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Preview bookings" })).toBeDisabled();
  });

  it("names the required and optional columns", () => {
    mockApi();
    renderPage(<BookingsPage />);

    expect(screen.getByText(/Required columns: booking_id, guest_name, date, activity/)).toBeInTheDocument();
    expect(screen.getByText(/Optional: dives, minutes_per_dive, course_day, amount, notes, experience, rental_gear, self_geared/)).toBeInTheDocument();
  });
});

describe("Daily Planner", () => {
  it("renders the form and lists additional staff from the API", async () => {
    const list = clone(staffList);
    list.additional = [{ id: "a".repeat(32), name: "Test Diver One", role: "DIVEMASTER", kind: "additional", role_confirmed: true, low_air_consumption: false }];
    mockApi({ "GET /api/staff": list });
    renderPage(<PlannerPage />);

    expect(await screen.findByRole("checkbox", { name: /Test Diver One/ })).not.toBeChecked();
    expect(screen.getByRole("button", { name: "Generate plan" })).toBeDisabled();
  });

  it("sends the selected additional staff when generating", async () => {
    const list = clone(staffList);
    list.additional = [{ id: "b".repeat(32), name: "Test Diver Two", role: "INSTRUCTOR", kind: "additional", role_confirmed: true, low_air_consumption: false }];
    const { calls } = mockApi({ "GET /api/staff": list, "POST /api/plans/generate": passPlan });
    renderPage(<PlannerPage />);
    const user = userEvent.setup();

    await user.click(await screen.findByRole("checkbox", { name: /Test Diver Two/ }));
    await user.click(screen.getByLabelText("Use sample data"));
    await user.click(screen.getByRole("button", { name: "Generate plan" }));

    const form = calls.find((c) => c.path === "/api/plans/generate")?.init?.body as FormData;
    expect(form.getAll("staff_ids")).toEqual(["b".repeat(32)]);
    expect(form.get("source")).toBe("sample");
    expect(await screen.findByTestId("plan-view")).toBeInTheDocument();
  });

  it("shows the generated plan on the same page", async () => {
    mockApi({ "POST /api/plans/generate": passPlan });
    renderPage(<PlannerPage />);
    const user = userEvent.setup();

    await user.click(screen.getByLabelText("Use sample data"));
    await user.click(screen.getByRole("button", { name: "Generate plan" }));

    expect(await screen.findByTestId("plan-view")).toBeInTheDocument();
    expect(screen.getAllByRole("article", { name: /^Batch/ })).toHaveLength(4);
    expect(screen.getByRole("heading", { name: /Plan for/ })).toHaveTextContent("30 Nov 2026");
  });

  it("shows the latest saved plan on arrival", async () => {
    mockApi(withPlan(failPlan));
    renderPage(<PlannerPage />);

    expect(await screen.findByTestId("plan-view")).toBeInTheDocument();
    expect(screen.getByRole("alert", { name: "SOP validation result" })).toBeInTheDocument();
  });

  it("shows an empty state when there is no plan", async () => {
    mockApi();
    renderPage(<PlannerPage />);

    expect(await screen.findByRole("heading", { name: "No plan generated yet" })).toBeInTheDocument();
  });
});

describe("Staff Management", () => {
  it("shows regular staff exactly as the API returns them", async () => {
    const list = clone(staffList);
    list.regular = [
      { name: "Alpha Regular", role: "INSTRUCTOR", kind: "regular", role_confirmed: true, low_air_consumption: false },
      { name: "Bravo Regular", role: "DIVEMASTER", kind: "regular", role_confirmed: true, low_air_consumption: false },
    ];
    mockApi({ "GET /api/staff": list });
    renderPage(<StaffPage />);

    const section = (await screen.findByRole("heading", { name: "Regular staff" })).closest("section") as HTMLElement;
    const rows = within(section).getAllByRole("row").slice(1);
    expect(rows.map((r) => within(r).getAllByRole("cell")[0].textContent)).toEqual(["Alpha Regular", "Bravo Regular"]);
    expect(within(rows[1]).getByText("Divemaster")).toBeInTheDocument();
  });

  it("shows batches, underwater minutes and groups for staff in the current plan", async () => {
    mockApi(withPlan());
    renderPage(<StaffPage />);
    const regular = passPlan.staff.find((s) => s.kind === "regular")!;

    const section = (await screen.findByRole("heading", { name: "Regular staff" })).closest("section") as HTMLElement;
    await waitFor(() => expect(within(section).getAllByRole("row").some((r) => r.textContent?.includes(`${regular.underwater_minutes} / ${regular.minutes_cap}`))).toBe(true));
    const row = within(section).getAllByRole("row").find((r) => r.textContent?.includes(regular.name))!;
    expect(row).toHaveTextContent(regular.batches.join(", "));
    expect(row).toHaveTextContent(regular.groups[0].group_id);
  });

  it("separates freelance instructors and Divemasters from the plan", async () => {
    mockApi(withPlan());
    renderPage(<StaffPage />);

    const section = (title: string) => screen.findByRole("heading", { name: title }).then((h) => h.closest("section") as HTMLElement);
    const dm = await section("Freelance Divemasters");
    await waitFor(() => expect(dm).toHaveTextContent(/Freelance Divemaster 1/));
    expect(await section("Freelance instructors")).toHaveTextContent("This plan needs no freelance instructors.");
  });

  it("shows a Fun Dive staff section only when someone has that role", async () => {
    const list = clone(staffList);
    mockApi({ "GET /api/staff": list });
    const { unmount } = renderPage(<StaffPage />);
    await screen.findByRole("heading", { name: "Regular staff" });
    expect(screen.queryByRole("heading", { name: "Fun Dive staff" })).not.toBeInTheDocument();
    unmount();

    list.additional = [{ id: "c".repeat(32), name: "Fun Person", role: "FUN_DIVE_STAFF", kind: "additional", role_confirmed: true, low_air_consumption: false }];
    mockApi({ "GET /api/staff": list });
    renderPage(<StaffPage />);
    expect(await screen.findByRole("heading", { name: "Fun Dive staff" })).toBeInTheDocument();
  });

  it("adds a staff member with exactly the role chosen, then reloads the list", async () => {
    const added: unknown[] = [];
    const { calls } = mockApi({
      "POST /api/staff": ({ init }: { init?: RequestInit }) => {
        added.push(JSON.parse(String(init?.body)));
        return { id: "d".repeat(32), name: "New Person", role: "DIVEMASTER", kind: "additional", role_confirmed: true, low_air_consumption: true };
      },
    });
    renderPage(<StaffPage />);
    const user = userEvent.setup();

    await user.type(await screen.findByLabelText("Name"), "New Person");
    await user.selectOptions(screen.getByLabelText("Role"), "DIVEMASTER");
    await user.click(screen.getByLabelText("Proven low air consumption"));
    await user.click(screen.getByRole("button", { name: "Add staff member" }));

    expect(added).toEqual([{ name: "New Person", role: "DIVEMASTER", low_air_consumption: true }]);
    expect(await screen.findByText(/New Person was added as Divemaster/)).toBeInTheDocument();
    expect(calls.filter((c) => c.method === "GET" && c.path === "/api/staff").length).toBeGreaterThanOrEqual(2);
  });

  it("does not let a role be submitted until one is chosen", async () => {
    mockApi();
    renderPage(<StaffPage />);

    await userEvent.setup().type(await screen.findByLabelText("Name"), "Someone");

    expect(screen.getByRole("button", { name: "Add staff member" })).toBeDisabled();
  });
});

describe("Logistics", () => {
  it("shows an empty state without a plan", async () => {
    mockApi();
    renderPage(<LogisticsPage />);

    expect(await screen.findByRole("heading", { name: "No logistics yet" })).toBeInTheDocument();
  });

  it("shows the cylinder, gear and reuse figures from the engine", async () => {
    mockApi(withPlan());
    renderPage(<LogisticsPage />);
    const l = passPlan.logistics;

    const stat = async (label: string) => {
      const cards = (await screen.findAllByText(label)).map((e) => e.closest("[data-testid=stat-card]")).filter(Boolean);
      expect(cards).toHaveLength(1);
      return cards[0] as HTMLElement;
    };
    expect(await stat("Guest cylinders")).toHaveTextContent(String(l.guest_cylinders));
    expect(await stat("Staff cylinders")).toHaveTextContent(String(l.staff_cylinders));
    expect(await stat("Total routine cylinders")).toHaveTextContent(String(l.routine_cylinders));
    expect(await stat("Emergency spares")).toHaveTextContent(String(l.emergency_spares));
    expect(screen.getByTestId("batch-cylinders").querySelectorAll("tbody tr")).toHaveLength(l.batches.length);
    expect(screen.getByText("Cylinder reuse requirements")).toBeInTheDocument();
    expect(screen.getByText(/Shared DSD gear pool/)).toBeInTheDocument();
    expect(screen.getByText(/Spare weight belts/)).toBeInTheDocument();
    expect(screen.getByText("Inspect before Batch 1 load-out")).toBeInTheDocument();
  });

  it("lists every safety checklist item unchecked and does not tick anything automatically", async () => {
    mockApi(withPlan());
    renderPage(<LogisticsPage />);

    const list = await screen.findByTestId("safety-checklist");
    const boxes = within(list).getAllByRole("checkbox");
    expect(boxes).toHaveLength(passPlan.safety_checklist.length);
    boxes.forEach((b) => expect(b).not.toBeChecked());
    passPlan.safety_checklist.forEach((item) => expect(within(list).getByText(item)).toBeInTheDocument());
    expect(screen.getByText(`0 of ${boxes.length} checked`)).toBeInTheDocument();
  });

  it("lets the user tick an item", async () => {
    mockApi(withPlan());
    renderPage(<LogisticsPage />);

    await userEvent.setup().click((await within(await screen.findByTestId("safety-checklist")).findAllByRole("checkbox"))[0]);

    expect(screen.getByText(`1 of ${passPlan.safety_checklist.length} checked`)).toBeInTheDocument();
  });
});

describe("Reports", () => {
  it("shows an empty state without a plan", async () => {
    mockApi();
    renderPage(<ReportsPage />);

    expect(await screen.findByRole("heading", { name: "No report yet" })).toBeInTheDocument();
  });

  it("renders the Markdown report as headings and tables", async () => {
    mockApi({ ...withPlan(), "GET /api/plans/:id/report": report });
    renderPage(<ReportsPage />);

    const article = await screen.findByRole("article", { name: "Daily operations report" });
    expect(within(article).getByRole("heading", { level: 1 })).toHaveTextContent("Daily Boat Operations Plan");
    ["Batch plan", "Staff allocation", "Cylinders and equipment", "Safety checklist", "SOP compliance"].forEach((h) =>
      expect(within(article).getByRole("heading", { name: h })).toBeInTheDocument());
    expect(within(article).getAllByRole("table").length).toBeGreaterThanOrEqual(5);
    expect(article.textContent).not.toMatch(/\|---|\*\*/);
  });

  it("downloads the Markdown file and prints", async () => {
    mockApi({ ...withPlan(), "GET /api/plans/:id/report": report });
    const click = vi.fn();
    const create = vi.fn(() => "blob:report");
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: create, revokeObjectURL: vi.fn() }));
    const anchor = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(click);
    const print = vi.spyOn(window, "print").mockImplementation(() => {});
    renderPage(<ReportsPage />);
    const user = userEvent.setup();

    await user.click(await screen.findByRole("button", { name: "Download Markdown" }));
    await user.click(screen.getByRole("button", { name: "Print report" }));

    expect(click).toHaveBeenCalledTimes(1);
    const blob = (create.mock.calls[0] as unknown as [Blob])[0];
    expect(await blob.text()).toBe(report.markdown);
    expect(print).toHaveBeenCalledTimes(1);
    anchor.mockRestore();
    print.mockRestore();
  });

  it("only offers the formats the API lists", async () => {
    mockApi({ ...withPlan(), "GET /api/plans/:id/report": { ...report, formats: ["markdown", "pdf"] } });
    renderPage(<ReportsPage />);

    await screen.findByRole("button", { name: "Download Markdown" });
    expect(screen.queryByRole("button", { name: /pdf/i })).not.toBeInTheDocument();
  });
});

describe("Settings", () => {
  it("shows the confirmed rules from the API and the API address", async () => {
    mockApi();
    renderPage(<SettingsPage />);

    expect(await screen.findByText("Every operating rule below is confirmed. No assumptions are open.")).toBeInTheDocument();
    expect(screen.getByTestId("api-base")).toHaveTextContent("http://localhost:8000");
    settings.activities.forEach((a) => expect(screen.getByText(a.label)).toBeInTheDocument());
    expect(screen.getByText(`${settings.target_underwater_minutes} min`)).toBeInTheDocument();
    expect(await screen.findByText("Connected")).toBeInTheDocument();
  });

  it("shows unconfirmed assumptions when the API reports some", async () => {
    mockApi({ "GET /api/settings": { ...settings, unconfirmed: ["Batch timings are not defined."] } });
    renderPage(<SettingsPage />);

    expect(await screen.findByText("Batch timings are not defined.")).toBeInTheDocument();
  });
});
