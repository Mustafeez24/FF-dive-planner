"use client";

import { useEffect, useState } from "react";
import { API_BASE, getHealth } from "@/lib/api";
import { cx } from "./ui";

type State = "checking" | "online" | "offline";

export function ApiStatus() {
  const [state, setState] = useState<State>("checking");

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then(() => !cancelled && setState("online"))
      .catch(() => !cancelled && setState("offline"));
    return () => {
      cancelled = true;
    };
  }, []);

  const text = { checking: "Checking API…", online: "API connected", offline: "API unreachable" }[state];
  return (
    <p className="flex items-center gap-2 text-xs text-white/80" title={API_BASE} data-testid="api-status">
      <span
        aria-hidden
        className={cx("size-2 rounded-full", state === "online" && "bg-emerald-400", state === "offline" && "bg-red-400", state === "checking" && "bg-white/40")}
      />
      {text}
    </p>
  );
}
