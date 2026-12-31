import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { auditApi, getApiErrorMessage } from "../services/api";
import type { AuditLog } from "../types/auth";
import { TableSkeleton } from "../components/LoadingSkeleton";
import { formatActionLabel, formatDateTime } from "../utils/format";

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await auditApi.list(100);
      setLogs(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadLogs();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Audit Logs</h1>
          <p className="mt-1 text-sm text-slate-500">
            Immutable security and operational events recorded by the FastAPI backend.
          </p>
        </div>
        <button
          type="button"
          onClick={loadLogs}
          className="inline-flex items-center gap-2 self-start rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 sm:self-auto"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-xs">
        {loading ? (
          <TableSkeleton rows={8} />
        ) : logs.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">No audit events recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">Timestamp</th>
                  <th className="px-5 py-3">Action</th>
                  <th className="px-5 py-3">Actor</th>
                  <th className="px-5 py-3">Entity</th>
                  <th className="px-5 py-3">Metadata</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.map((entry) => (
                  <tr key={entry.id} className="hover:bg-slate-50/70">
                    <td className="whitespace-nowrap px-5 py-3 text-xs text-slate-500">
                      {formatDateTime(entry.created_at)}
                    </td>
                    <td className="px-5 py-3">
                      <span
                        className={`rounded-md px-2 py-1 text-xs font-medium ${
                          entry.action.includes("failed") || entry.action.includes("blocked")
                            ? "bg-red-50 text-red-700"
                            : entry.action.includes("created")
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {formatActionLabel(entry.action)}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-xs">
                      <p className="font-medium text-slate-800">{entry.actor_name || "System / Unknown"}</p>
                      <p className="text-slate-500">{entry.actor_email || "—"}</p>
                    </td>
                    <td className="px-5 py-3 font-mono text-xs text-slate-600">{entry.entity_type}</td>
                    <td className="max-w-xs truncate px-5 py-3 font-mono text-[11px] text-slate-500">
                      {entry.metadata_json ? JSON.stringify(entry.metadata_json) : "—"}
                    </td>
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
