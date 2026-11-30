"use client";

import { FileText, Printer } from "lucide-react";
import Link from "next/link";
import { MarkdownReport } from "@/components/MarkdownReport";
import { Alert, Badge, Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { useAppState } from "@/context/AppState";
import { getReport } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import { REPORT_FORMATS } from "@/lib/reportFormats";

export default function ReportsPage() {
  const { plan, planStatus, planError } = useAppState();
  const report = useApi(() => (plan ? getReport(plan.id) : Promise.resolve(null)), [plan?.id]);

  const data = report.data;
  const actions = data
    ? data.formats.flatMap((f) => (REPORT_FORMATS[f] ? [[f, REPORT_FORMATS[f]] as const] : []))
    : [];

  return (
    <>
      <PageHeader
        title="Reports"
        description="The full daily operations report for the current plan: daily plan, guest breakdown, batch allocation, staff, logistics, safety checklist and SOP validation."
        actions={
          data && (
            <>
              {actions.map(([key, format]) => (
                <Button key={key} variant="secondary" icon={format.icon} onClick={() => format.run(data)}>{format.label}</Button>
              ))}
              <Button icon={Printer} onClick={() => window.print()}>Print report</Button>
            </>
          )
        }
      />
      {planStatus === "loading" || report.loading ? (
        <Card><Spinner label="Loading the report" /></Card>
      ) : planStatus === "error" && planError ? (
        <Alert tone="error" title={planError.message} />
      ) : !plan ? (
        <Card>
          <EmptyState
            icon={FileText}
            title="No report yet"
            action={<Link href="/planner" className="rounded-lg bg-ocean-700 px-4 py-2 text-sm font-medium text-white hover:bg-navy-800">Go to the Daily Planner</Link>}
          >
            Generate a plan and its report appears here.
          </EmptyState>
        </Card>
      ) : report.error ? (
        <Alert tone="error" title={report.error.message} action={<Button variant="secondary" onClick={report.reload}>Retry</Button>} />
      ) : data ? (
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center gap-2 print:hidden">
            <span className="text-sm font-medium text-navy-900">Plan for {formatDate(plan.dive_date)}</span>
            <Badge tone={plan.validation.mandatory_passed ? "pass" : "fail"}>
              Mandatory SOP checks: {plan.validation.mandatory_passed ? "PASS" : "FAIL"}
            </Badge>
            {plan.source === "sample" && <Badge tone="warn">Sample data</Badge>}
          </div>
          <MarkdownReport markdown={data.markdown} />
        </div>
      ) : null}
    </>
  );
}
