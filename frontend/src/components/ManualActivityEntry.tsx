"use client";

import { Plus, Search, Trash2, ChevronDown, AlertTriangle } from "lucide-react";
import { type ChangeEvent, useId, useMemo, useRef, useState } from "react";
import { useAppState } from "@/context/AppState";
import { API_BASE } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { ActivityConfig, ActivityCatalogue, ManualEntryRow } from "@/lib/types";
import { Alert, Button, cx } from "./ui";

const SOURCE_LABELS: Record<string, string> = {
  upload: "Upload CSV",
  sample: "Use sample data",
  manual: "Manual entry",
};

function filterActivities(
  activities: ActivityConfig[],
  query: string,
  category: string
): ActivityConfig[] {
  const q = query.toLowerCase().trim();
  return activities.filter((a) => {
    const matchesQuery =
      !q ||
      a.name.toLowerCase().includes(q) ||
      a.code.toLowerCase().includes(q) ||
      a.category.toLowerCase().includes(q);
    const matchesCategory = category === "all" || a.category === category;
    return matchesQuery && matchesCategory && a.planner_participation;
  });
}

function ManualActivityRow({
  row,
  index,
  activities,
  categories,
  onUpdate,
  onRemove,
  onCourseDayChange,
  disabled = false,
}: {
  row: ManualEntryRow;
  index: number;
  activities: ActivityConfig[];
  categories: string[];
  onUpdate: (id: string, field: keyof ManualEntryRow, value: string | number) => void;
  onRemove: (id: string) => void;
  onCourseDayChange: (id: string, day: number) => void;
  disabled?: boolean;
}) {
  const activity = activities.find((a) => a.code === row.activityCode);
  const showCourseDay = activity?.course_days && activity.course_days > 0 && activity.course_stage;

  return (
    <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center p-3 rounded-lg border border-line bg-white">
      <div className="flex-1 min-w-0">
        <label className="block text-xs text-ink-soft mb-1">Activity</label>
        <select
          value={row.activityCode}
          onChange={(e) => onUpdate(row.id, "activityCode", e.target.value)}
          disabled={disabled}
          className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <option value="">Select activity</option>
          {categories.map((cat) => (
            <optgroup key={cat} label={cat}>
              {activities
                .filter((a) => a.planner_participation && a.category === cat)
                .map((a) => (
                  <option key={a.code} value={a.code}>
                    {a.name} ({a.code})
                    {a.configuration_status !== "configured" && " ⚠ Requires review"}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
      </div>

      <div className="w-full sm:w-24">
        <label className="block text-xs text-ink-soft mb-1">Guests</label>
        <input
          type="number"
          min="1"
          max="20"
          value={row.guestCount}
          onChange={(e) => onUpdate(row.id, "guestCount", parseInt(e.target.value) || 1)}
          className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={disabled}
        />
      </div>

      {showCourseDay && (
        <div className="w-full sm:w-32">
          <label className="block text-xs text-ink-soft mb-1">Course day</label>
          <select
            value={row.courseDay?.toString() || ""}
            onChange={(e) => onCourseDayChange(row.id, parseInt(e.target.value))}
            disabled={disabled}
            className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <option value="">Day</option>
            {Array.from({ length: activity!.course_days! }, (_, i) => i + 1).map((day) => (
              <option key={day} value={day.toString()}>
                Day {day}
              </option>
            ))}
          </select>
        </div>
      )}

      <button
        type="button"
        onClick={() => onRemove(row.id)}
        className="p-2 text-ink-soft hover:text-fail hover:bg-fail-bg rounded transition-colors flex-shrink-0"
        aria-label="Remove activity"
        disabled={disabled}
      >
        <Trash2 className="size-4" />
      </button>
    </div>
  );
}

export function ManualActivityEntry({ manualEntries = [], disabled = false }: { manualEntries?: ManualEntryRow[]; disabled?: boolean }) {
  const { setManualEntries } = useAppState();
  const catalogue = useApi<ActivityCatalogue>(() => fetch(`${API_BASE}/api/activities/catalogue`).then(async (r) => {
    if (!r.ok) throw new Error(`Activity catalogue request failed (${r.status})`);
    return r.json();
  }));
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [rows, setRows] = useState<ManualEntryRow[]>(() => manualEntries.length > 0 ? manualEntries : [{ id: "1", activityCode: "", guestCount: 1 }]);
  const [showUnconfiguredWarning, setShowUnconfiguredWarning] = useState(false);
  const [saved, setSaved] = useState(false);
  const nextId = useRef(manualEntries.length > 0 ? Math.max(...manualEntries.map(m => parseInt(m.id))) + 1 : 2);

  const activities = useMemo(
    () => (catalogue.data?.activities ?? []) as ActivityConfig[],
    [catalogue.data]
  );
  const categories = useMemo(
    () => (catalogue.data?.categories ?? []) as string[],
    [catalogue.data]
  );

  const filteredActivities = useMemo(
    () => filterActivities(activities, searchQuery, selectedCategory),
    [activities, searchQuery, selectedCategory]
  );

  const totalGuests = useMemo(() => rows.reduce((sum, r) => sum + r.guestCount, 0), [rows]);

  const hasUnconfigured = useMemo(
    () => rows.some((r) => {
      const a = activities.find((act) => act.code === r.activityCode);
      return a && a.configuration_status !== "configured";
    }),
    [rows, activities]
  );

  function addRow() {
    if (disabled) return;
    setSaved(false);
    setRows((current) => [...current, { id: String(nextId.current++), activityCode: "", guestCount: 1 }]);
  }

  function removeRow(id: string) {
    if (disabled) return;
    setSaved(false);
    if (rows.length <= 1) return;
    setRows((current) => current.filter((r) => r.id !== id));
  }

  function updateRow(id: string, field: keyof ManualEntryRow, value: string | number) {
    if (disabled) return;
    setSaved(false);
    setRows((current) => current.map((r) => (r.id === id ? { ...r, [field]: value } : r)));
  }

  function handleCourseDayChange(id: string, day: number) {
    if (disabled) return;
    setSaved(false);
    setRows((current) => current.map((r) => (r.id === id ? { ...r, courseDay: day } : r)));
  }

  function saveEntries() {
    if (disabled) return;
    const validRows = rows.filter((r) => r.activityCode && r.guestCount > 0);
    if (validRows.length === 0) return;
    setManualEntries(validRows);
    setShowUnconfiguredWarning(hasUnconfigured);
    setSaved(true);
  }

  function clearEntries() {
    if (disabled) return;
    setRows([{ id: "1", activityCode: "", guestCount: 1 }]);
    setManualEntries([]);
    setShowUnconfiguredWarning(false);
    setSaved(false);
  }

  if (catalogue.loading) {
    return <div className="p-5 text-center text-ink-soft">Loading activity catalogue…</div>;
  }

  if (catalogue.error) {
    return (
      <Alert tone="error" title="Failed to load activity catalogue">
        {catalogue.error.message}
      </Alert>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="flex-1">
          <label className="block text-sm font-medium text-navy-900 mb-1.5">Search activities</label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-ink-soft" />
            <input
              type="text"
              placeholder="Search by name, code, or category…"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 rounded-lg border border-line bg-white text-sm"
              disabled={disabled}
            />
          </div>
        </div>
        <div className="w-full sm:w-48">
          <label className="block text-sm font-medium text-navy-900 mb-1.5">Category</label>
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="w-full rounded-lg border border-line bg-white px-3 py-2 text-sm"
            disabled={disabled}
          >
            <option value="all">All categories</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="rounded-lg border border-line bg-foam p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-navy-900">Selected activities:</span>
            <span className="px-2 py-0.5 text-xs font-medium bg-navy-800 text-white rounded">{rows.length}</span>
            <span className="px-2 py-0.5 text-xs font-medium bg-ocean-600 text-white rounded">{totalGuests} guests</span>
          </div>
          <Button variant="secondary" onClick={addRow} icon={Plus} disabled={disabled} className="text-sm px-3 py-1.5">
            Add activity
          </Button>
        </div>

        <div className="mt-3 space-y-3 max-h-96 overflow-y-auto">
          {rows.map((row, index) => (
            <ManualActivityRow
              key={row.id}
              row={row}
              index={index}
              activities={filteredActivities}
              categories={categories}
              onUpdate={updateRow}
              onRemove={removeRow}
              onCourseDayChange={handleCourseDayChange}
              disabled={disabled}
            />
          ))}
        </div>

        {rows.length === 0 && (
          <p className="mt-3 text-center text-sm text-ink-soft">No activities added yet. Click "Add activity" to start.</p>
        )}

        {hasUnconfigured && (
          <div className="mt-3">
            <Alert tone="warning" title="Some activities require manual review">
              The following activities have configuration_status "requires_review" and may not work correctly in the planner:
              <ul className="mt-1.5 list-disc pl-4 text-sm">
                {rows
                  .filter((r) => {
                    const a = activities.find((act) => act.code === r.activityCode);
                    return a && a.configuration_status !== "configured";
                  })
                  .map((r) => (
                    <li key={r.id}>
                      {activities.find((a) => a.code === r.activityCode)?.name} ({r.activityCode})
                    </li>
                  ))}
              </ul>
              Please verify these activities with the operations team before generating the plan.
            </Alert>
          </div>
        )}

        {saved && <Alert tone="success" title="Entries saved">Your {rows.filter((r) => r.activityCode && r.guestCount > 0).length} activity entry/entries have been saved for plan generation.</Alert>}

        <div className="mt-4 flex flex-wrap gap-3">
          <Button onClick={saveEntries} disabled={disabled || rows.every((r) => !r.activityCode || r.guestCount === 0)}>
            Save entries
          </Button>
          {rows.length > 1 && <Button variant="ghost" onClick={clearEntries} disabled={disabled}>Clear all</Button>}
        </div>
      </div>

      <div className="text-xs text-ink-soft space-y-1">
        <p>Instructions:</p>
        <ul className="list-disc pl-4 space-y-0.5">
          <li>Search and select activities from the FlyingFish catalogue</li>
          <li>Set the number of guests for each activity</li>
          <li>For multi-day courses, select the course day (Day 1, Day 2, etc.)</li>
          <li>Activities marked "Requires review" need operational verification before planning</li>
          <li>Click "Save entries" to use these activities for plan generation</li>
        </ul>
      </div>
    </div>
  );
}

export function sourceReady(source: string, manualEntries: ManualEntryRow[], date: string): boolean {
  if (source === "manual") {
    return Boolean(date) && manualEntries.length > 0 && manualEntries.some((e) => e.activityCode && e.guestCount > 0);
  }
  return Boolean(date);
}