"use client";

import { Menu, Waves, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";
import { ApiStatus } from "./ApiStatus";
import { isActive, NAV_ITEMS } from "./nav";
import { cx } from "./ui";

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <span className="flex size-9 items-center justify-center rounded-lg bg-ocean-600 text-white">
        <Waves className="size-5" aria-hidden />
      </span>
      <div className="leading-tight">
        <p className="text-sm font-semibold text-white">FlyingFish</p>
        <p className="text-xs text-ocean-300">Daily Dive Planner</p>
      </div>
    </div>
  );
}

function NavLinks({ pathname, onNavigate }: { pathname: string; onNavigate?: () => void }) {
  return (
    <nav aria-label="Main navigation" className="flex flex-col gap-1">
      {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
        const active = isActive(pathname, href);
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cx(
              "flex items-center gap-3 rounded-lg border-l-2 px-3 py-2 text-sm font-medium transition-colors",
              active ? "border-ocean-300 bg-navy-700 text-white" : "border-transparent text-white/75 hover:bg-navy-800 hover:text-white",
            )}
          >
            <Icon className="size-4" aria-hidden />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? "/";
  const [open, setOpen] = useState(false);

  useEffect(() => setOpen(false), [pathname]);

  return (
    <div className="min-h-screen lg:flex">
      <aside className="hidden w-64 shrink-0 flex-col gap-8 bg-navy-900 p-5 lg:sticky lg:top-0 lg:flex lg:h-screen print:hidden">
        <Brand />
        <NavLinks pathname={pathname} />
        <div className="mt-auto border-t border-white/10 pt-4">
          <ApiStatus />
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between bg-navy-900 px-4 py-3 lg:hidden print:hidden">
          <Brand />
          <button
            type="button"
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            onClick={() => setOpen((v) => !v)}
            className="rounded-lg p-2 text-white hover:bg-navy-800"
          >
            {open ? <X className="size-5" aria-hidden /> : <Menu className="size-5" aria-hidden />}
          </button>
        </header>

        {open && (
          <div className="z-20 border-b border-navy-800 bg-navy-900 p-4 lg:hidden print:hidden">
            <NavLinks pathname={pathname} onNavigate={() => setOpen(false)} />
            <div className="mt-4 border-t border-white/10 pt-3">
              <ApiStatus />
            </div>
          </div>
        )}

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8 print:max-w-none print:p-0">{children}</main>
      </div>
    </div>
  );
}
