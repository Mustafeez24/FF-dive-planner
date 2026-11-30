import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AppShell } from "@/components/AppShell";
import { AppStateProvider } from "@/context/AppState";
import "./globals.css";

export const metadata: Metadata = {
  title: "FlyingFish Daily Dive Planner",
  description: "Daily dive operations planning for FlyingFish Scuba School.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <AppStateProvider>
          <AppShell>{children}</AppShell>
        </AppStateProvider>
      </body>
    </html>
  );
}
