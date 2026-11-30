import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import PlannerPage from "@/app/planner/page";
import StaffPage from "@/app/staff/page";
import { ApiError, generatePlan, getPlan, removeStaff } from "@/lib/api";
import { mockApi, NETWORK_ERROR, renderPage, Respond } from "./helpers";

const csv = () => new File(["booking_id,guest_name,date,activity\nB1,Ana,2026-11-30,FUN\n"], "bookings.csv", { type: "text/csv" });

async function caught(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise;
  } catch (e) {
    return e as ApiError;
  }
  throw new Error("Expected the request to fail.");
}

describe("API client errors", () => {
  it("explains when the backend cannot be reached", async () => {
    mockApi({ "GET /api/plans/:id": () => NETWORK_ERROR });

    const error = await caught(getPlan("abc"));

    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(0);
    expect(error.message).toMatch(/Cannot reach the planner API at http:\/\/localhost:8000/);
  });

  it("uses the message and problems the API returns", async () => {
    mockApi({ "POST /api/plans/generate": new Respond(422, { detail: { message: "Missing columns.", problems: ["date", "activity"] } }) });

    const error = await caught(generatePlan({ date: "2026-11-30", source: "upload", file: csv() }));

    expect([error.status, error.message, error.problems]).toEqual([422, "Missing columns.", ["date", "activity"]]);
  });

  it("falls back to a generic message when the error body is not the expected shape", async () => {
    mockApi({ "GET /api/plans/:id": () => new Response("<html>Bad gateway</html>", { status: 502 }) });
    vi.stubGlobal("fetch", vi.fn(async () => new Response("<html>Bad gateway</html>", { status: 502 })));

    const error = await caught(getPlan("abc"));

    expect([error.status, error.message]).toEqual([502, "The server returned an error (502)."]);
  });

  it("handles an empty 204 response", async () => {
    mockApi({ "DELETE /api/staff/:id": new Respond(204) });

    await expect(removeStaff("abc")).resolves.toBeUndefined();
  });

  it("reports a success response that is not JSON", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("not json", { status: 200 })));

    const error = await caught(getPlan("abc"));

    expect(error.message).toBe("The server sent a response that could not be read.");
  });
});

describe("error states in the pages", () => {
  const u = () => userEvent.setup({ applyAccept: false });

  async function submitUpload() {
    const user = u();
    await user.upload(screen.getByLabelText("Booking CSV file"), csv());
    await user.click(screen.getByRole("button", { name: "Generate plan" }));
  }

  it("shows the API's message and problems when plan generation is rejected", async () => {
    mockApi({
      "POST /api/plans/generate": new Respond(422, {
        detail: { message: "There are no valid bookings for 2026-12-01 in this file.", problems: ["Line 3: bad date"] },
      }),
    });
    renderPage(<PlannerPage />);

    await submitUpload();

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("There are no valid bookings for 2026-12-01 in this file.");
    expect(alert).toHaveTextContent("Line 3: bad date");
    expect(screen.queryByTestId("plan-view")).not.toBeInTheDocument();
  });

  it("shows a clear message when the backend is down during generation", async () => {
    mockApi({ "POST /api/plans/generate": () => NETWORK_ERROR });
    renderPage(<PlannerPage />);

    await submitUpload();

    expect(await screen.findByRole("alert")).toHaveTextContent("Cannot reach the planner API");
    expect(screen.getByRole("button", { name: "Generate plan" })).toBeEnabled();
  });

  it("shows a safe message for a server failure", async () => {
    mockApi({ "POST /api/plans/generate": new Respond(500, { detail: { message: "Something went wrong on the server. Nothing was saved.", problems: [] } }) });
    renderPage(<PlannerPage />);

    await submitUpload();

    expect(await screen.findByRole("alert")).toHaveTextContent("Nothing was saved.");
  });

  it("offers a retry when the staff list cannot be loaded", async () => {
    mockApi({ "GET /api/staff": () => NETWORK_ERROR });
    renderPage(<StaffPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Cannot reach the planner API");
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("shows why adding a staff member was refused", async () => {
    mockApi({ "POST /api/staff": new Respond(409, { detail: { message: "A staff member named 'Mira' already exists.", problems: [] } }) });
    renderPage(<StaffPage />);
    const user = u();

    await user.type(await screen.findByLabelText("Name"), "Mira");
    await user.selectOptions(screen.getByLabelText("Role"), "INSTRUCTOR");
    await user.click(screen.getByRole("button", { name: "Add staff member" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("already exists");
  });

  it("does not generate when the user has not chosen a file", async () => {
    const { calls } = mockApi();
    renderPage(<PlannerPage />);

    await waitFor(() => expect(screen.getByRole("button", { name: "Generate plan" })).toBeDisabled());
    expect(calls.filter((c) => c.method === "POST")).toEqual([]);
  });
});
