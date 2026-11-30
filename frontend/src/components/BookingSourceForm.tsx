"use client";

import { FileSpreadsheet, Upload, X, ListChecks } from "lucide-react";
import { type ChangeEvent, type ReactNode, useId, useRef, useState } from "react";
import { useAppState } from "@/context/AppState";
import { formatBytes, MAX_UPLOAD_BYTES, validateCsvFile } from "@/lib/csv";
import type { BookingSourceKind, ManualEntryRow } from "@/lib/types";
import { Alert, Button, cx } from "./ui";
import { ManualActivityEntry } from "./ManualActivityEntry";

const SOURCES: Array<{ value: BookingSourceKind; label: string }> = [
  { value: "upload", label: "Upload CSV" },
  { value: "sample", label: "Use sample data" },
  { value: "manual", label: "Manual entry" },
];

export function BookingSourceForm({ disabled = false, children }: { disabled?: boolean; children?: ReactNode }) {
  const { booking, setDate, setSource, setFile } = useAppState();
  const [fileError, setFileError] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const dateId = useId();
  const fileId = useId();

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    event.target.value = "";
    if (!file) return;
    const problem = validateCsvFile(file);
    setFileError(problem);
    if (!problem) setFile(file);
  }

  function clearFile() {
    setFile(null);
    setFileError(null);
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="grid gap-5 sm:grid-cols-[minmax(0,14rem)_1fr]">
        <div>
          <label htmlFor={dateId} className="block text-sm font-medium text-navy-900">Dive date</label>
          <input
            id={dateId}
            type="date"
            required
            value={booking.date}
            disabled={disabled}
            onChange={(e) => setDate(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-line bg-white px-3 py-2 text-sm"
          />
        </div>
        <fieldset disabled={disabled}>
          <legend className="text-sm font-medium text-navy-900">Booking data</legend>
          <div className="mt-1.5 inline-flex rounded-lg border border-line bg-white p-0.5" role="radiogroup" aria-label="Booking data source">
            {SOURCES.map((s) => (
              <label
                key={s.value}
                className={cx(
                  "cursor-pointer rounded-md px-3 py-1.5 text-sm font-medium",
                  booking.source === s.value ? "bg-navy-800 text-white" : "text-ink-soft hover:bg-ocean-50",
                )}
              >
                <input
                  type="radio"
                  name="booking-source"
                  value={s.value}
                  checked={booking.source === s.value}
                  onChange={() => setSource(s.value)}
                  className="sr-only"
                />
                <span className="flex items-center gap-1.5">
                  {s.value === "upload" && <FileSpreadsheet className="size-4" />}
                  {s.value === "sample" && <FileSpreadsheet className="size-4" />}
                  {s.value === "manual" && <ListChecks className="size-4" />}
                  {s.label}
                </span>
              </label>
            ))}
          </div>
        </fieldset>
      </div>

      {booking.source === "upload" ? (
        <div>
          <label htmlFor={fileId} className="block text-sm font-medium text-navy-900">Booking CSV file</label>
          <input id={fileId} ref={input} type="file" accept=".csv,text/csv" onChange={onFile} disabled={disabled} className="sr-only" />
          {booking.file ? (
            <div className="mt-1.5 flex items-center gap-3 rounded-lg border border-line bg-foam px-4 py-3" data-testid="selected-file">
              <FileSpreadsheet className="size-5 shrink-0 text-ocean-700" aria-hidden />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-navy-900">{booking.file.name}</p>
                <p className="text-xs text-ink-soft">{formatBytes(booking.file.size)}</p>
              </div>
              <Button variant="ghost" icon={X} onClick={clearFile} disabled={disabled} aria-label="Remove selected file">Remove</Button>
            </div>
          ) : (
            <button
              type="button"
              disabled={disabled}
              onClick={() => input.current?.click()}
              className="mt-1.5 flex w-full flex-col items-center gap-1 rounded-lg border-2 border-dashed border-ocean-300 bg-ocean-50 px-4 py-8 text-center hover:border-ocean-600 disabled:opacity-50"
            >
              <Upload className="size-6 text-ocean-700" aria-hidden />
              <span className="text-sm font-medium text-navy-900">Choose a booking CSV</span>
              <span className="text-xs text-ink-soft">.csv, up to {MAX_UPLOAD_BYTES / (1024 * 1024)} MB. Nothing is uploaded until you preview or generate.</span>
            </button>
          )}
          {fileError && <div className="mt-2"><Alert tone="error">{fileError}</Alert></div>}
        </div>
      ) : booking.source === "manual" ? (
        <ManualActivityEntry manualEntries={booking.manualEntries} disabled={disabled} />
      ) : (
        <Alert tone="info" title="Sample data">
          Uses the sample booking file included with the planner. Plans made from it are labelled as sample data everywhere.
        </Alert>
      )}
      {children}
    </div>
  );
}

export function sourceReady(source: BookingSourceKind, file: File | null, date: string, manualEntries?: ManualEntryRow[]): boolean {
  if (source === "manual") {
    return Boolean(date) && (manualEntries ?? []).length > 0 && (manualEntries ?? []).some((e) => e.activityCode && e.guestCount > 0);
  }
  return Boolean(date) && (source === "sample" || file !== null);
}
