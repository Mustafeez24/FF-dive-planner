import { render, screen, within } from "@testing-library/react";
import { PlanView } from "@/components/plan/PlanView";
import { clone, failPlan, passPlan } from "./fixtures";

const batch = (n: number) => screen.getByRole("article", { name: `Batch ${n}` });

describe("plan display", () => {
  it("shows four batch cards with the right site for each", () => {
    render(<PlanView plan={passPlan} />);

    passPlan.batches.forEach((b) => {
      expect(within(batch(b.number)).getByText(b.site)).toBeInTheDocument();
    });
    expect(passPlan.batches.map((b) => b.site)).toEqual(["Site A", "Site A", "Site B", "Site B"]);
  });

  it("styles Site A and Site B differently so they cannot be confused", () => {
    render(<PlanView plan={passPlan} />);

    passPlan.batches.forEach((b) => {
      const siteA = b.site === "Site A";
      expect(batch(b.number)).toHaveClass(siteA ? "border-t-ocean-600" : "border-t-reef-700");
      expect(batch(b.number)).not.toHaveClass(siteA ? "border-t-reef-700" : "border-t-ocean-600");
    });
  });

  it("shows activity, guest names, leader and duration for every group", () => {
    render(<PlanView plan={passPlan} />);

    passPlan.batches.forEach((b) => {
      const card = within(batch(b.number));
      b.groups.forEach((g) => {
        expect(card.getAllByText(g.activity_label).length).toBeGreaterThan(0);
        expect(card.getAllByText(new RegExp(g.guests.join(", ").replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))).length).toBeGreaterThan(0);
        expect(card.getAllByText(g.leader).length).toBeGreaterThan(0);
        expect(card.getAllByText(`${g.minutes} min underwater`).length).toBeGreaterThan(0);
        expect(card.getAllByText(g.total_dives === 1 ? "Single dive" : `Dive ${g.dive_number} of ${g.total_dives}`).length).toBeGreaterThan(0);
      });
    });
  });

  it("distinguishes the first dive from the second dive", () => {
    render(<PlanView plan={passPlan} />);

    expect(within(batch(1)).queryByText(/Dive 2 of 2/)).not.toBeInTheDocument();
    expect(within(batch(1)).getAllByText(/Dive 1 of 2/).length).toBeGreaterThan(0);
    expect(within(batch(4)).getAllByText(/Dive 2 of 2/).length).toBeGreaterThan(0);
    expect(within(batch(4)).queryByText(/Dive 1 of 2/)).not.toBeInTheDocument();
  });

  it("shows the tail with its role when a group has one", () => {
    render(<PlanView plan={passPlan} />);
    const withTail = passPlan.batches.flatMap((b) => b.groups).filter((g) => g.tail);

    expect(withTail.length).toBeGreaterThan(0);
    withTail.forEach((g) => expect(screen.getAllByText(g.tail as string).length).toBeGreaterThan(0));
    expect(screen.getAllByText(/Divemaster tail:/).length).toBeGreaterThan(0);
  });

  it("shows batch guest counts and in-water staff", () => {
    render(<PlanView plan={passPlan} />);

    passPlan.batches.forEach((b) => {
      expect(within(batch(b.number)).getByText(new RegExp(`${b.guest_count} guests? · ${b.staff_in_water} in-water staff`))).toBeInTheDocument();
    });
  });

  it("marks an empty batch", () => {
    const plan = clone(passPlan);
    plan.batches[3].groups = [];

    render(<PlanView plan={plan} />);

    expect(within(batch(4)).getByText("No dives in this batch.")).toBeInTheDocument();
  });

  describe("when every mandatory check passes", () => {
    it("shows PASS and never the failure wording", () => {
      render(<PlanView plan={passPlan} />);

      expect(screen.getByRole("status", { name: "SOP validation result" })).toHaveTextContent("Mandatory SOP checks: PASS");
      expect(screen.queryByText(/not approved/i)).not.toBeInTheDocument();
      expect(screen.queryByTestId("failed-checks")).not.toBeInTheDocument();
      expect(screen.queryByTestId("unscheduled")).not.toBeInTheDocument();
    });

    it("lists all 15 validation checks", () => {
      render(<PlanView plan={passPlan} />);

      expect(screen.getAllByTestId("validation-check")).toHaveLength(passPlan.validation.checks.length);
    });
  });

  describe("when a mandatory check fails", () => {
    it("shows FAIL, says the plan is not approved and never shows PASS", () => {
      render(<PlanView plan={failPlan} />);

      const banner = screen.getByRole("alert", { name: "SOP validation result" });
      expect(banner).toHaveTextContent("Mandatory SOP checks: FAIL. This plan is not approved.");
      expect(screen.queryByText("Mandatory SOP checks: PASS")).not.toBeInTheDocument();
      expect(screen.queryByText("Mandatory: PASS")).not.toBeInTheDocument();
    });

    it("shows the exact problems the validator reported", () => {
      render(<PlanView plan={failPlan} />);
      const failed = failPlan.validation.checks.filter((c) => c.level === "mandatory" && !c.passed);
      const list = within(screen.getByTestId("failed-checks"));

      expect(failed.length).toBeGreaterThan(0);
      failed.forEach((c) => {
        expect(list.getByText(c.rule, { exact: false })).toBeInTheDocument();
        c.problems.forEach((p) => expect(list.getByText(p)).toBeInTheDocument());
      });
    });

    it("lists the guests who were not scheduled, with the reason", () => {
      render(<PlanView plan={failPlan} />);
      const rows = within(screen.getByTestId("unscheduled")).getAllByRole("listitem");

      expect(rows).toHaveLength(failPlan.unscheduled.length);
      failPlan.unscheduled.forEach((u, i) => {
        expect(rows[i]).toHaveTextContent(u.guests.join(", "));
        expect(rows[i]).toHaveTextContent(u.activity_label);
        expect(rows[i]).toHaveTextContent(u.reason);
      });
    });

    it("counts the failure in the validation panel", () => {
      render(<PlanView plan={failPlan} />);

      expect(screen.getByText(`Mandatory: FAIL (${failPlan.validation.mandatory_failed})`)).toBeInTheDocument();
    });
  });

  it("labels plans made from sample data", () => {
    const plan = clone(passPlan);
    plan.source = "sample";

    render(<PlanView plan={plan} />);

    expect(screen.getByText("Sample data, not real bookings")).toBeInTheDocument();
  });

  it("shows skipped booking rows", () => {
    const plan = clone(passPlan);
    plan.booking_problems = ["Line 9: 'SNORKEL' for Bad Row is not a known activity."];

    render(<PlanView plan={plan} />);

    expect(screen.getByText("Some booking rows were skipped")).toBeInTheDocument();
    expect(screen.getByText(/SNORKEL/)).toBeInTheDocument();
  });
});
