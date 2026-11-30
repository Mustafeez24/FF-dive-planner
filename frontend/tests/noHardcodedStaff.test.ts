import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return sourceFiles(path);
    return /\.(ts|tsx|css)$/.test(name) && !name.endsWith(".test.ts") && !name.endsWith(".test.tsx") ? [path] : [];
  });
}

describe("frontend source", () => {
  it("never hardcodes a staff name: staff always come from the API", () => {
    const offenders = sourceFiles(join(process.cwd(), "src"))
      .filter((file) => /\b(Parv|Jake|Abhinav)\b/.test(readFileSync(file, "utf8")));

    expect(offenders).toEqual([]);
  });

  it("does not reimplement scheduling or validation", () => {
    const text = sourceFiles(join(process.cwd(), "src")).filter((f) => !f.endsWith("api-types.ts"))
      .map((f) => readFileSync(f, "utf8")).join("\n");

    expect(text).not.toMatch(/max_divers_per_leader\s*[*/+-]|minutes_per_dive\s*\*|batches?\s*\.length\s*[<>]=?\s*4/);
    expect(text).not.toMatch(/\bfunction (schedule|validate|assignInstructor|allocate|computeLogistics)\b/i);
  });
});
