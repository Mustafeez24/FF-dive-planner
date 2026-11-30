import type {
  BookingPreview, BookingSourceKind, Health, PlanList, PlanOut, Report, RulesView, StaffCreate, StaffList, StaffOut,
} from "./types";

export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number;
  readonly problems: string[];

  constructor(status: number, message: string, problems: string[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.problems = problems;
  }
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  return new ApiError(0, "Something unexpected went wrong. Try again.");
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new ApiError(0, `Cannot reach the planner API at ${API_BASE}. Check that the backend is running.`);
  }
  if (!response.ok) {
    let message = `The server returned an error (${response.status}).`;
    let problems: string[] = [];
    try {
      const body = await response.json();
      if (typeof body?.detail?.message === "string") {
        message = body.detail.message;
        problems = Array.isArray(body.detail.problems) ? body.detail.problems.map(String) : [];
      }
    } catch {
      // keep the generic message when the body is not JSON
    }
    throw new ApiError(response.status, message, problems);
  }
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(response.status, "The server sent a response that could not be read.");
  }
}

export interface BookingRequest {
  date: string;
  source: BookingSourceKind;
  file: File | null;
  staffIds?: string[];
}

function bookingForm({ date, source, file, staffIds = [] }: BookingRequest): FormData {
  const form = new FormData();
  form.append("dive_date", date);
  form.append("source", source);
  if (source === "upload" && file) form.append("file", file, file.name);
  staffIds.forEach((id) => form.append("staff_ids", id));
  return form;
}

export const getHealth = () => request<Health>("/api/health");
export const getSettings = () => request<RulesView>("/api/settings");
export const getStaff = () => request<StaffList>("/api/staff");
export const addStaff = (body: StaffCreate) =>
  request<StaffOut>("/api/staff", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
export const removeStaff = (id: string) => request<void>(`/api/staff/${encodeURIComponent(id)}`, { method: "DELETE" });
export const previewBookings = (req: BookingRequest) =>
  request<BookingPreview>("/api/bookings/preview", { method: "POST", body: bookingForm(req) });
export const generatePlan = (req: BookingRequest) =>
  request<PlanOut>("/api/plans/generate", { method: "POST", body: bookingForm(req) });
export const listPlans = (limit = 10) => request<PlanList>(`/api/plans?limit=${limit}`);
export const getPlan = (id: string) => request<PlanOut>(`/api/plans/${encodeURIComponent(id)}`);
export const getReport = (id: string) => request<Report>(`/api/plans/${encodeURIComponent(id)}/report`);
