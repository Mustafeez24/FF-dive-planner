import type { ComponentPropsWithoutRef } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

const components: Components = {
  h1: (p: ComponentPropsWithoutRef<"h1">) => <h1 className="mb-4 text-2xl font-semibold text-navy-900" {...p} />,
  h2: (p: ComponentPropsWithoutRef<"h2">) => <h2 className="mb-3 mt-8 border-b border-line pb-2 text-lg font-semibold text-navy-900 break-after-avoid" {...p} />,
  h3: (p: ComponentPropsWithoutRef<"h3">) => <h3 className="mb-2 mt-5 text-base font-semibold text-ocean-700 break-after-avoid" {...p} />,
  p: (p: ComponentPropsWithoutRef<"p">) => <p className="my-2 text-sm leading-6 text-ink" {...p} />,
  ul: (p: ComponentPropsWithoutRef<"ul">) => <ul className="my-2 list-disc space-y-1 pl-6 text-sm text-ink" {...p} />,
  ol: (p: ComponentPropsWithoutRef<"ol">) => <ol className="my-2 list-decimal space-y-1 pl-6 text-sm text-ink" {...p} />,
  li: (p: ComponentPropsWithoutRef<"li">) => <li className="leading-6 [&:has(input)]:list-none [&:has(input)]:-ml-6" {...p} />,
  input: (p: ComponentPropsWithoutRef<"input">) => <input {...p} className="mr-2 align-middle" />,
  blockquote: (p: ComponentPropsWithoutRef<"blockquote">) => <blockquote className="my-3 rounded-r-lg border-l-4 border-warn bg-warn-bg px-4 py-2 text-sm text-warn" {...p} />,
  strong: (p: ComponentPropsWithoutRef<"strong">) => <strong className="font-semibold text-navy-900" {...p} />,
  a: (p: ComponentPropsWithoutRef<"a">) => <a className="text-ocean-700 underline" rel="noreferrer" {...p} />,
  table: (p: ComponentPropsWithoutRef<"table">) => (
    <div className="my-3 overflow-x-auto print:overflow-visible">
      <table className="w-full min-w-max border-collapse text-sm print:min-w-0" {...p} />
    </div>
  ),
  thead: (p: ComponentPropsWithoutRef<"thead">) => <thead className="bg-foam" {...p} />,
  th: (p: ComponentPropsWithoutRef<"th">) => <th className="border border-line px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-ink-soft" {...p} />,
  td: (p: ComponentPropsWithoutRef<"td">) => <td className="border border-line px-3 py-2 align-top" {...p} />,
  tr: (p: ComponentPropsWithoutRef<"tr">) => <tr className="break-inside-avoid" {...p} />,
};

export function MarkdownReport({ markdown }: { markdown: string }) {
  return (
    <article
      aria-label="Daily operations report"
      className="rounded-xl border border-line bg-white p-6 shadow-sm sm:p-8 print:border-0 print:p-0 print:shadow-none"
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>{markdown}</ReactMarkdown>
    </article>
  );
}
