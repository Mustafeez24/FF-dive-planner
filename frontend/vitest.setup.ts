import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

afterEach(() => {
  cleanup();
  window.localStorage.clear();
});

vi.mock("next/navigation", async () => {
  const { nav } = await import("./tests/nav");
  return { usePathname: () => nav.pathname, useRouter: () => ({ push: nav.push }) };
});

afterEach(async () => {
  const { nav } = await import("./tests/nav");
  nav.pathname = "/";
  nav.push.mockReset();
  vi.unstubAllGlobals();
});
