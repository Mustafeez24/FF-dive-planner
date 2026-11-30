import type { BookingPreview, PlanOut, Report, RulesView, StaffList } from "@/lib/types";
import failPlanJson from "./plan-fail.json";
import passPlanJson from "./plan-pass.json";
import previewJson from "./preview.json";
import reportJson from "./report.json";
import settingsJson from "./settings.json";
import staffJson from "./staff.json";

export const passPlan = passPlanJson as unknown as PlanOut;
export const failPlan = failPlanJson as unknown as PlanOut;
export const report = reportJson as unknown as Report;
export const staffList = staffJson as unknown as StaffList;
export const settings = settingsJson as unknown as RulesView;
export const preview = previewJson as unknown as BookingPreview;

export const clone = <T,>(value: T): T => structuredClone(value);
