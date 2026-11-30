import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import BookingsPage from "@/app/bookings/page";
import { MAX_UPLOAD_BYTES, validateCsvFile } from "@/lib/csv";
import { preview } from "./fixtures";
import { mockApi, renderPage } from "./helpers";

const csv = (content = "booking_id,guest_name,date,activity\nB1,Ana,2026-11-30,FUN\n", name = "bookings.csv") =>
  new File([content], name, { type: "text/csv" });

describe("validateCsvFile", () => {
  it.each([
    ["a non-csv extension", csv("x", "bookings.xlsx"), "Choose a .csv file."],
    ["an empty file", csv("", "bookings.csv"), "The selected file is empty."],
    ["a file over the limit", csv("x".repeat(MAX_UPLOAD_BYTES + 1)), "larger than the 2 MB limit"],
  ])("rejects %s", (_, file, message) => {
    expect(validateCsvFile(file)).toContain(message);
  });

  it("accepts a csv file in any letter case", () => {
    expect(validateCsvFile(csv("a,b", "BOOKINGS.CSV"))).toBeNull();
  });
});

describe("booking upload", () => {
  const user = () => userEvent.setup({ applyAccept: false });
  const fileInput = () => screen.getByLabelText("Booking CSV file") as HTMLInputElement;

  it("blocks an invalid file in the browser and never calls the API", async () => {
    const { calls } = mockApi();
    renderPage(<BookingsPage />);
    const u = user();

    await u.upload(fileInput(), csv("x", "notes.txt"));

    expect(await screen.findByText("Choose a .csv file.")).toBeInTheDocument();
    expect(screen.queryByTestId("selected-file")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Preview bookings" })).toBeDisabled();
    expect(calls.filter((c) => c.method === "POST")).toEqual([]);
  });

  it("blocks an empty file and an oversized file", async () => {
    mockApi();
    renderPage(<BookingsPage />);
    const u = user();

    await u.upload(fileInput(), csv(""));
    expect(await screen.findByText("The selected file is empty.")).toBeInTheDocument();

    await u.upload(fileInput(), csv("x".repeat(MAX_UPLOAD_BYTES + 1)));
    expect(await screen.findByText(/larger than the 2 MB limit/)).toBeInTheDocument();
  });

  it("clears the error once a valid file is chosen", async () => {
    mockApi();
    renderPage(<BookingsPage />);
    const u = user();

    await u.upload(fileInput(), csv("x", "notes.txt"));
    await u.upload(fileInput(), csv());

    expect(screen.queryByText("Choose a .csv file.")).not.toBeInTheDocument();
    expect(screen.getByTestId("selected-file")).toHaveTextContent("bookings.csv");
    expect(screen.getByRole("button", { name: "Preview bookings" })).toBeEnabled();
  });

  it("sends the date, source and file to the preview endpoint", async () => {
    const { calls } = mockApi({ "POST /api/bookings/preview": preview });
    renderPage(<BookingsPage />);
    const u = user();

    await u.upload(fileInput(), csv());
    await u.click(screen.getByRole("button", { name: "Preview bookings" }));

    const call = calls.find((c) => c.path === "/api/bookings/preview");
    const form = call?.init?.body as FormData;
    expect(form.get("source")).toBe("upload");
    expect(form.get("dive_date")).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect((form.get("file") as File).name).toBe("bookings.csv");
    expect(await screen.findByTestId("preview-table")).toBeInTheDocument();
  });

  it("previews the sample file without a file selected", async () => {
    const { calls } = mockApi({ "POST /api/bookings/preview": preview });
    renderPage(<BookingsPage />);
    const u = user();

    await u.click(screen.getByLabelText("Use sample data"));
    await u.click(screen.getByRole("button", { name: "Preview bookings" }));

    const form = calls.find((c) => c.path === "/api/bookings/preview")?.init?.body as FormData;
    expect(form.get("source")).toBe("sample");
    expect(form.has("file")).toBe(false);
  });
});

describe("booking preview", () => {
  async function shown(overrides: Partial<typeof preview> = {}) {
    mockApi({ "POST /api/bookings/preview": { ...preview, ...overrides } });
    renderPage(<BookingsPage />);
    const u = userEvent.setup({ applyAccept: false });
    await u.upload(screen.getByLabelText("Booking CSV file"), csv());
    await u.click(screen.getByRole("button", { name: "Preview bookings" }));
    await screen.findByTestId("preview-summary");
    return u;
  }

  it("highlights invalid, incomplete and other-date rows and explains the invalid one", async () => {
    await shown();

    const rows = screen.getByTestId("preview-table").querySelectorAll("tbody tr");
    const status = (s: string) => [...rows].filter((r) => r.getAttribute("data-status") === s).length;
    expect(status("invalid")).toBe(preview.summary.invalid);
    expect(status("other_date")).toBe(preview.summary.other_dates);
    expect(screen.getByTestId("preview-table").querySelectorAll('tr[data-incomplete="true"]').length)
      .toBe(preview.rows.filter((r) => r.status === "valid" && r.missing_amount).length);
    expect(screen.getAllByText("Amount not provided – confirm at arrival").length).toBeGreaterThan(0);
    expect(screen.getByText(/'SNORKEL'.*is not a known activity/)).toBeInTheDocument();
  });

  it("colours invalid rows red and incomplete rows amber", async () => {
    await shown();
    const rows = [...screen.getByTestId("preview-table").querySelectorAll("tbody tr")];

    const invalid = rows.filter((r) => r.getAttribute("data-status") === "invalid");
    const incomplete = rows.filter((r) => r.getAttribute("data-incomplete") === "true");
    const plain = rows.filter((r) => r.getAttribute("data-status") === "valid" && r.getAttribute("data-incomplete") !== "true");
    expect(invalid.length).toBeGreaterThan(0);
    invalid.forEach((r) => expect(r).toHaveClass("bg-fail-bg"));
    incomplete.forEach((r) => expect(r).toHaveClass("bg-warn-bg"));
    plain.forEach((r) => expect(r.className).not.toMatch(/bg-(fail|warn)-bg/));
  });

  it("filters to the rows that need attention", async () => {
    const u = await shown();

    await u.click(screen.getByLabelText("Show rows needing attention only"));

    const rows = [...screen.getByTestId("preview-table").querySelectorAll("tbody tr")];
    expect(rows.length).toBeGreaterThan(0);
    expect(rows.every((r) => r.getAttribute("data-status") === "invalid" || r.getAttribute("data-incomplete") === "true")).toBe(true);
  });

  it("shows missing required columns and stops the user from continuing", async () => {
    await shown({ missing_required_columns: ["date"], can_generate: false, columns: ["booking_id", "guest_name", "activity"] });

    expect(screen.getByText("The file is missing required columns")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Use these bookings in the Daily Planner" })).toBeDisabled();
  });

  it("shows import problems", async () => {
    await shown({ file_problems: ["The booking file has no booking rows."], can_generate: false });

    expect(screen.getByText("The booking file has no booking rows.")).toBeInTheDocument();
  });
});
