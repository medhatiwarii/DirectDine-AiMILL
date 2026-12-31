import { useEffect, useState } from "react";
import { Check, Minus } from "lucide-react";
import { getApiErrorMessage, rbacApi } from "../services/api";
import type { Permission, Role } from "../types/auth";
import { TableSkeleton } from "../components/LoadingSkeleton";

export function RolesPage() {
  const [roles, setRoles] = useState<Role[]>([]);
  const [permissions, setPermissions] = useState<Permission[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([rbacApi.listRoles(), rbacApi.listPermissions()])
      .then(([rolesData, permsData]) => {
        if (!cancelled) {
          setRoles(rolesData);
          setPermissions(permsData);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(getApiErrorMessage(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Roles &amp; Permissions</h1>
        <p className="mt-1 text-sm text-slate-500">
          Live RBAC matrix synced from the database. Every backend endpoint verifies these scopes on each request.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-xs">
        {loading ? (
          <TableSkeleton rows={8} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[780px] text-left text-xs">
              <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-5 py-3.5">Permission Scope</th>
                  {roles.map((role) => (
                    <th key={role.id} className="px-3 py-3.5 text-center">
                      {role.display_name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {permissions.map((perm) => (
                  <tr key={perm.id} className="hover:bg-slate-50/70">
                    <td className="sticky left-0 z-10 bg-white px-5 py-3">
                      <p className="font-mono text-xs font-medium text-slate-800">{perm.code}</p>
                      <p className="text-[11px] text-slate-500">{perm.description}</p>
                    </td>
                    {roles.map((role) => {
                      const granted = role.permissions.some((p) => p.code === perm.code);
                      return (
                        <td key={`${role.id}-${perm.id}`} className="px-3 py-3 text-center">
                          {granted ? (
                            <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-emerald-50 text-emerald-600">
                              <Check className="h-3.5 w-3.5" />
                            </span>
                          ) : (
                            <span className="inline-flex h-6 w-6 items-center justify-center text-slate-300">
                              <Minus className="h-3.5 w-3.5" />
                            </span>
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
