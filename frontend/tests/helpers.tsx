import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { vi } from "vitest";
import { AppStateProvider } from "@/context/AppState";
import { passPlan, settings, staffList } from "./fixtures";

export const NETWORK_ERROR = Symbol("network-error");

export class Respond {
  constructor(readonly status: number, readonly body?: unknown) {}
}

export interface Call {
  method: string;
  path: string;
  init?: RequestInit;
}

type Handler = (call: Call & { params: Record<string, string> }) => unknown;

const DEFAULTS: Record<string, unknown> = {
  "GET /api/health": { status: "ok", service: "flyingfish-dive-planner" },
  "GET /api/plans": { items: [], total: 0 },
  "GET /api/staff": staffList,
  "GET /api/settings": settings,
};

function matcher(pattern: string) {
  const [method, route] = pattern.split(" ");
  const names: string[] = [];
  const regex = new RegExp(`^${route.replace(/:(\w+)/g, (_, n) => (names.push(n), "([^/]+)"))}$`);
  return (m: string, path: string) => {
    if (m !== method) return null;
    const hit = regex.exec(path);
    return hit ? Object.fromEntries(names.map((n, i) => [n, hit[i + 1]])) : null;
  };
}

/** Replaces fetch. Route values are a JSON body or a function returning a body, Respond or NETWORK_ERROR. */
export function mockApi(routes: Record<string, unknown> = {}) {
  const table = Object.entries({ ...DEFAULTS, ...routes }).map(([pattern, value]) => ({ match: matcher(pattern), value }));
  const calls: Call[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input));
    const call: Call = { method: (init?.method ?? "GET").toUpperCase(), path: url.pathname, init };
    calls.push(call);
    for (const { match, value } of table) {
      const params = match(call.method, call.path);
      if (!params) continue;
      const result = typeof value === "function" ? (value as Handler)({ ...call, params }) : value;
      if (result === NETWORK_ERROR) throw new TypeError("Failed to fetch");
      if (result instanceof Respond) {
        return new Response(result.body === undefined ? null : JSON.stringify(result.body), { status: result.status });
      }
      return new Response(JSON.stringify(result), { status: 200 });
    }
    return new Response(JSON.stringify({ detail: { message: `No mock for ${call.method} ${call.path}`, problems: [] } }), { status: 404 });
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, fetchMock };
}

/** Routes that make the app load `plan` as the current plan. */
export function withPlan(plan = passPlan): Record<string, unknown> {
  return {
    "GET /api/plans": {
      items: [{
        id: plan.id, created_at: plan.created_at, dive_date: plan.dive_date, source: plan.source, source_name: plan.source_name,
        approved: plan.approved, total_guests: plan.summary.total_guests, batches_used: plan.summary.batches_used,
        freelancers_required: plan.summary.freelancers_required, guests_not_scheduled: plan.summary.guests_not_scheduled,
      }],
      total: 1,
    },
    "GET /api/plans/:id": plan,
  };
}

export function renderPage(ui: ReactElement) {
  return render(<AppStateProvider>{ui}</AppStateProvider>);
}
