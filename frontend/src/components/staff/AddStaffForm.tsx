"use client";

import { UserPlus } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { addStaff, type ApiError, toApiError } from "@/lib/api";
import { roleLabel } from "@/lib/format";
import type { Role } from "@/lib/types";
import { Alert, Button, ProblemList } from "../ui";

export function AddStaffForm({ roles, onAdded }: { roles: Role[]; onAdded: () => void }) {
  const [name, setName] = useState("");
  const [role, setRole] = useState<Role | "">("");
  const [lowAir, setLowAir] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [added, setAdded] = useState<string | null>(null);
  const nameId = useId();
  const roleId = useId();

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!role) return;
    setLoading(true);
    setError(null);
    setAdded(null);
    try {
      const created = await addStaff({ name, role, low_air_consumption: lowAir });
      setAdded(`${created.name} was added as ${roleLabel(created.role)}. Select them on the Daily Planner to include them in a plan.`);
      setName("");
      setRole("");
      setLowAir(false);
      onAdded();
    } catch (e) {
      setError(toApiError(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4 p-5" aria-label="Add staff member">
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor={nameId} className="block text-sm font-medium text-navy-900">Name</label>
          <input
            id={nameId} value={name} onChange={(e) => setName(e.target.value)} required maxLength={60} disabled={loading}
            className="mt-1.5 w-full rounded-lg border border-line bg-white px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label htmlFor={roleId} className="block text-sm font-medium text-navy-900">Role</label>
          <select
            id={roleId} value={role} onChange={(e) => setRole(e.target.value as Role)} required disabled={loading}
            className="mt-1.5 w-full rounded-lg border border-line bg-white px-3 py-2 text-sm"
          >
            <option value="" disabled>Select a role</option>
            {roles.map((r) => <option key={r} value={r}>{roleLabel(r)}</option>)}
          </select>
        </div>
      </div>
      <label className="flex items-center gap-2 text-sm text-ink">
        <input type="checkbox" checked={lowAir} onChange={(e) => setLowAir(e.target.checked)} disabled={loading} />
        Proven low air consumption
      </label>
      {error && <Alert tone="error" title={error.message}><ProblemList problems={error.problems} /></Alert>}
      {added && <Alert tone="success">{added}</Alert>}
      <div>
        <Button type="submit" icon={UserPlus} loading={loading} disabled={!name.trim() || !role}>Add staff member</Button>
      </div>
    </form>
  );
}
