"use client";

import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { ApiError, getPlan, listPlans, toApiError } from "@/lib/api";
import { tomorrowIso } from "@/lib/format";
import type { BookingSourceKind, ManualEntryRow, PlanOut } from "@/lib/types";

const PLAN_KEY = "ff.currentPlanId";

type PlanStatus = "loading" | "ready" | "empty" | "error";

export interface BookingSourceState {
  date: string;
  source: BookingSourceKind;
  file: File | null;
  manualEntries: ManualEntryRow[];
}

interface AppState {
  booking: BookingSourceState;
  setDate: (date: string) => void;
  setSource: (source: BookingSourceKind) => void;
  setFile: (file: File | null) => void;
  setManualEntries: (entries: ManualEntryRow[]) => void;
  plan: PlanOut | null;
  planStatus: PlanStatus;
  planError: ApiError | null;
  setPlan: (plan: PlanOut) => void;
  selectPlan: (id: string) => Promise<void>;
  refreshPlan: () => void;
}

const AppStateContext = createContext<AppState | null>(null);

function readStoredId(): string | null {
  try {
    return window.localStorage.getItem(PLAN_KEY);
  } catch {
    return null;
  }
}

function storeId(id: string | null): void {
  try {
    if (id) window.localStorage.setItem(PLAN_KEY, id);
    else window.localStorage.removeItem(PLAN_KEY);
  } catch {
    // storage can be unavailable in private windows; the plan is still saved by the API
  }
}

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [booking, setBooking] = useState<BookingSourceState>({ date: "", source: "upload", file: null, manualEntries: [] });
  const [plan, setPlanState] = useState<PlanOut | null>(null);
  const [planStatus, setPlanStatus] = useState<PlanStatus>("loading");
  const [planError, setPlanError] = useState<ApiError | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    setBooking((b) => (b.date ? b : { ...b, date: tomorrowIso() }));
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        let found: PlanOut | null = null;
        const stored = readStoredId();
        if (stored) {
          try {
            found = await getPlan(stored);
          } catch (e) {
            if (!(e instanceof ApiError && e.status === 404)) throw e;
            storeId(null);
          }
        }
        if (!found) {
          const latest = (await listPlans(1)).items[0];
          if (latest) found = await getPlan(latest.id);
        }
        if (cancelled) return;
        setPlanState(found);
        setPlanError(null);
        setPlanStatus(found ? "ready" : "empty");
      } catch (e) {
        if (cancelled) return;
        setPlanError(toApiError(e));
        setPlanStatus("error");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [tick]);

  const setPlan = useCallback((next: PlanOut) => {
    storeId(next.id);
    setPlanState(next);
    setPlanError(null);
    setPlanStatus("ready");
  }, []);

  const selectPlan = useCallback(async (id: string) => {
    setPlan(await getPlan(id));
  }, [setPlan]);

  const setManualEntries = useCallback((entries: ManualEntryRow[]) => {
    setBooking((b) => ({ ...b, manualEntries: entries }));
  }, []);

  const value = useMemo<AppState>(() => ({
    booking,
    setDate: (date) => setBooking((b) => ({ ...b, date })),
    setSource: (source) => setBooking((b) => ({ ...b, source })),
    setFile: (file) => setBooking((b) => ({ ...b, file })),
    setManualEntries,
    plan, planStatus, planError, setPlan, selectPlan,
    refreshPlan: () => setTick((t) => t + 1),
  }), [booking, plan, planStatus, planError, setPlan, selectPlan, setManualEntries]);

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
}

export function useAppState(): AppState {
  const ctx = useContext(AppStateContext);
  if (!ctx) throw new Error("useAppState must be used inside AppStateProvider.");
  return ctx;
}
