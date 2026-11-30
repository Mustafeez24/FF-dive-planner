import type { components } from "./api-types";

type Schemas = components["schemas"];

export type PlanOut = Schemas["PlanOut"];
export type PlanList = Schemas["PlanList"];
export type PlanListItem = Schemas["PlanListItem"];
export type PlanSummary = Schemas["PlanSummary"];
export type Batch = Schemas["Batch"];
export type GroupInBatch = Schemas["GroupInBatch"];
export type StaffAssignment = Schemas["StaffAssignment"];
export type ValidationCheck = Schemas["ValidationCheck"];
export type Logistics = Schemas["Logistics"];
export type BookingPreview = Schemas["BookingPreview"];
export type BookingRow = Schemas["BookingRow"];
export type StaffList = Schemas["StaffList"];
export type StaffOut = Schemas["StaffOut"];
export type StaffCreate = Schemas["StaffCreate"];
export type Report = Schemas["Report"];
export type RulesView = Schemas["RulesView"];
export type Health = Schemas["Health"];
export type ActivityConfig = Schemas["ActivityConfig"];
export type ActivityCatalogue = Schemas["ActivityCatalogue"];

export type Role = StaffCreate["role"];
export type BookingSourceKind = "upload" | "sample" | "manual";

export type ManualEntryRow = {
  id: string;
  activityCode: string;
  guestCount: number;
  courseDay?: number;
};
