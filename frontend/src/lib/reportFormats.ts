import type { ComponentType } from "react";
import { Download } from "lucide-react";
import { downloadText } from "./download";
import type { Report } from "./types";

export interface ReportFormat {
  label: string;
  icon: ComponentType<{ className?: string }>;
  run: (report: Report) => void;
}

/** One entry per format the API lists in report.formats. Add a "pdf" entry here when the API can produce one. */
export const REPORT_FORMATS: Record<string, ReportFormat> = {
  markdown: {
    label: "Download Markdown",
    icon: Download,
    run: (report) => downloadText(report.file_name, report.markdown),
  },
};
