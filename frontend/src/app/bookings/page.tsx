"use client";

import { ArrowRight, ClipboardList, Eye } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BookingSourceForm, sourceReady } from "@/components/BookingSourceForm";
import { Alert, Badge, Button, Card, CardHeader, EmptyState, PageHeader, ProblemList, StatCard, TableWrap, TD, TH, cx } from "@/components/ui";
import { useAppState } from "@/context/AppState";
import { ApiError, previewBookings, toApiError } from "@/lib/api";
import { formatDate, rupees } from "@/lib/format";
import type { BookingPreview, BookingRow } from "@/lib/types";

const AMOUNT_NOT_PROVIDED = "Amount not provided – confirm at arrival";

function RowStatus({ row }: { row: BookingRow }) {
  if (row.status === "invalid") return <Badge tone="fail">Invalid</Badge>;
  if (row.status === "other_date") return <Badge tone="neutral">Other date</Badge>;
  return <Badge tone="pass">Valid</Badge>;
}

function PreviewTable({ preview }: { preview: BookingPreview }) {
  const [onlyIssues, setOnlyIssues] = useState(false);
  const needsAttention = (r: BookingRow) => r.status === "invalid" || (r.status === "valid" && r.missing_amount);
  const rows = onlyIssues ? preview.rows.filter(needsAttention) : preview.rows;
  return (
    <Card>
      <CardHeader
        title="Booking rows"
        description={`${preview.rows.length} row(s) in ${preview.file_name}`}
        actions={
          <label className="flex items-center gap-2 text-sm text-ink">
            <input type="checkbox" checked={onlyIssues} onChange={(e) => setOnlyIssues(e.target.checked)} />
            Show rows needing attention only
          </label>
        }
      />
      <div className="flex flex-wrap gap-3 border-b border-line px-5 py-2.5 text-xs text-ink-soft">
        <span className="flex items-center gap-1.5"><span className="size-3 rounded-sm bg-fail-bg ring-1 ring-fail/40" />Invalid row</span>
        <span className="flex items-center gap-1.5"><span className="size-3 rounded-sm bg-warn-bg ring-1 ring-warn/40" />Incomplete: no amount</span>
        <span className="flex items-center gap-1.5"><span className="size-3 rounded-sm bg-slate-100 ring-1 ring-slate-300" />Not for the selected date</span>
      </div>
      {rows.length === 0 ? (
        <p className="px-5 py-8 text-center text-sm text-ink-soft">No rows to show.</p>
      ) : (
        <TableWrap>
          <table className="w-full min-w-[60rem] border-collapse" data-testid="preview-table">
            <thead className="border-b border-line bg-foam">
              <tr>
                {["Line", "Booking ID", "Guest", "Date", "Activity", "Dives", "Min / dive", "Amount (before GST)", "Notes", "Status"].map((h) => <th key={h} className={TH}>{h}</th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((r) => (
                <tr
                  key={r.line}
                  data-status={r.status}
                  data-incomplete={r.status === "valid" && r.missing_amount ? "true" : undefined}
                  className={cx(r.status === "invalid" && "bg-fail-bg", r.status === "valid" && r.missing_amount && "bg-warn-bg", r.status === "other_date" && "bg-slate-50 text-ink-soft")}
                >
                  <td className={TD}>{r.line}</td>
                  <td className={TD}>{r.booking_id || "-"}</td>
                  <td className={cx(TD, "font-medium")}>{r.guest_name || "-"}</td>
                  <td className={`${TD} whitespace-nowrap`}>{r.date || "-"}</td>
                  <td className={TD}>{r.activity || "-"}</td>
                  <td className={TD}>{r.dives || "default"}</td>
                  <td className={TD}>{r.minutes_per_dive || "default"}</td>
                  <td className={TD}>{r.amount ? rupees(r.amount) : r.status === "invalid" ? "-" : <span className="text-warn">{AMOUNT_NOT_PROVIDED}</span>}</td>
                  <td className={cx(TD, "max-w-56")}>{r.notes || "-"}</td>
                  <td className={TD}>
                    <RowStatus row={r} />
                    {r.problems.length > 0 && (
                      <ul className="mt-1.5 list-disc pl-4 text-xs text-fail">
                        {r.problems.map((p, i) => <li key={`${i}-${p}`}>{p.replace(/^Line \d+: /, "")}</li>)}
                      </ul>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableWrap>
      )}
    </Card>
  );
}

export default function BookingsPage() {
  const router = useRouter();
  const { booking } = useAppState();
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState<BookingPreview | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    setPreview(null);
    setError(null);
  }, [booking.date, booking.source, booking.file]);

  async function onPreview() {
    setLoading(true);
    setError(null);
    try {
      setPreview(await previewBookings(booking));
    } catch (e) {
      setPreview(null);
      setError(toApiError(e));
    } finally {
      setLoading(false);
    }
  }

  const ready = sourceReady(booking.source, booking.file, booking.date);
  const s = preview?.summary;

  return (
    <>
      <PageHeader
        title="Bookings"
        description="Upload a booking CSV and check every row before it is used to plan a day. Uploaded files are processed for the preview and then discarded."
      />
      <div className="flex flex-col gap-6">
        <Card>
          <CardHeader title="Booking file" description="Required columns: booking_id, guest_name, date, activity. Optional: dives, minutes_per_dive, course_day, amount, notes, experience, rental_gear, self_geared." />
          <div className="p-5">
            <BookingSourceForm disabled={loading}>
              <div>
                <Button icon={Eye} onClick={onPreview} loading={loading} disabled={!ready}>Preview bookings</Button>
              </div>
            </BookingSourceForm>
          </div>
        </Card>

        {error && (
          <Alert tone="error" title={error.message}>
            <ProblemList problems={error.problems} />
          </Alert>
        )}

        {!preview && !error && !loading && (
          <Card>
            <EmptyState icon={ClipboardList} title="No preview yet">
              Choose the dive date and a booking file, then select Preview bookings to check every row.
            </EmptyState>
          </Card>
        )}

        {preview && s && (
          <>
            {preview.missing_required_columns.length > 0 && (
              <Alert tone="error" title="The file is missing required columns">
                <p>Missing: <strong>{preview.missing_required_columns.join(", ")}</strong>. Found: {preview.columns.join(", ") || "none"}.</p>
                <p className="mt-1">Required columns are {preview.required_columns.join(", ")}.</p>
              </Alert>
            )}
            {preview.file_problems.length > 0 && (
              <Alert tone="error" title="Import problems"><ProblemList problems={preview.file_problems} /></Alert>
            )}
            {preview.missing_required_columns.length === 0 && s.valid_for_date === 0 && s.total_rows > 0 && (
              <Alert tone="warning" title={`No valid bookings for ${formatDate(preview.dive_date)}`}>
                {preview.dates_found.length > 0 ? `This file has bookings for: ${preview.dates_found.join(", ")}.` : "No row has a valid date and activity."}
              </Alert>
            )}

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="preview-summary">
              <StatCard label="Rows in file" value={s.total_rows} />
              <StatCard label="Valid for this date" value={s.valid_for_date} hint={`${s.guests_for_date} guests in ${s.bookings_for_date} bookings, ${s.underwater_minutes_for_date} guest underwater minutes`} tone="pass" />
              <StatCard label="Invalid rows" value={s.invalid} tone={s.invalid ? "fail" : "neutral"} />
              <StatCard label="Other dates" value={s.other_dates} hint="Skipped for this plan" />
            </div>

            <PreviewTable preview={preview} />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm text-ink-soft">
                {preview.can_generate ? "Invalid rows are skipped when the plan is generated." : "Fix the file before generating a plan."}
              </p>
              <Button icon={ArrowRight} disabled={!preview.can_generate} onClick={() => router.push("/planner")}>
                Use these bookings in the Daily Planner
              </Button>
            </div>
          </>
        )}
      </div>
    </>
  );
}
