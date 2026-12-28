import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ClipboardList, Plus, RefreshCw, Users, X } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { getApiErrorMessage } from "../services/api";
import { tableApi } from "../services/tableApi";
import type { DiningTable, TableStatus } from "../types/table";
import { CardSkeleton } from "../components/LoadingSkeleton";
import { formatDateTime, formatINR } from "../utils/format";

const STATUS_META: Record<TableStatus, { label: string; card: string; badge: string; dot: string }> = {
  available: {
    label: "Available",
    card: "border-emerald-200 bg-white hover:border-emerald-400",
    badge: "bg-emerald-50 text-emerald-700",
    dot: "bg-emerald-500",
  },
  occupied: {
    label: "Occupied",
    card: "border-amber-300 bg-amber-50/40 hover:border-amber-400",
    badge: "bg-amber-100 text-amber-800",
    dot: "bg-amber-500",
  },
  reserved: {
    label: "Reserved",
    card: "border-sky-200 bg-sky-50/30 hover:border-sky-400",
    badge: "bg-sky-100 text-sky-800",
    dot: "bg-sky-500",
  },
  cleaning: {
    label: "Cleaning",
    card: "border-slate-300 bg-slate-50 hover:border-slate-400",
    badge: "bg-slate-200 text-slate-700",
    dot: "bg-slate-500",
  },
};

export function TablesPage() {
  const { user, hasPermission } = useAuth();
  const navigate = useNavigate();
  const canWrite = hasPermission("tables:write");
  const canManage = user?.role_name === "owner" || user?.role_name === "manager";

  const [tables, setTables] = useState<DiningTable[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState<"all" | TableStatus>("all");

  const [showAdd, setShowAdd] = useState(false);
  const [tableNumber, setTableNumber] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [section, setSection] = useState("Main Hall");
  const [capacity, setCapacity] = useState("4");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const loadTables = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await tableApi.list();
      setTables(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadTables();
  }, []);

  const counts = useMemo(() => {
    return {
      all: tables.length,
      available: tables.filter((t) => t.status === "available").length,
      occupied: tables.filter((t) => t.status === "occupied").length,
      reserved: tables.filter((t) => t.status === "reserved").length,
      cleaning: tables.filter((t) => t.status === "cleaning").length,
    };
  }, [tables]);

  const sections = useMemo(() => {
    const filtered = statusFilter === "all" ? tables : tables.filter((t) => t.status === statusFilter);
    const grouped = new Map<string, DiningTable[]>();
    for (const t of filtered) {
      const existing = grouped.get(t.section) ?? [];
      existing.push(t);
      grouped.set(t.section, existing);
    }
    return Array.from(grouped.entries());
  }, [tables, statusFilter]);

  const handleOpenTable = async (table: DiningTable) => {
    setError(null);
    try {
      const updated = await tableApi.open(table.id);
      setTables((prev) => prev.map((t) => (t.id === updated.id ? updated : t)));
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleStatusChange = async (table: DiningTable, nextStatus: TableStatus) => {
    setError(null);
    try {
      const updated = await tableApi.updateStatus(table.id, nextStatus);
      setTables((prev) => prev.map((t) => (t.id === updated.id ? updated : t)));
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await tableApi.create({
        table_number: tableNumber.trim().toUpperCase(),
        display_name: displayName.trim(),
        section: section.trim(),
        capacity: Number(capacity) || 4,
      });
      setShowAdd(false);
      setTableNumber("");
      setDisplayName("");
      setCapacity("4");
      await loadTables();
    } catch (err) {
      setFormError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Floor Plan &amp; Tables</h1>
          <p className="mt-1 text-sm text-slate-500">
            Live table occupancy, waiter assignments, and active dine-in orders.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={loadTables}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
          {canManage && (
            <button
              type="button"
              onClick={() => {
                setFormError(null);
                setShowAdd(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-brand-700"
            >
              <Plus className="h-4 w-4" />
              Add Table
            </button>
          )}
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Status Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {(["all", "available", "occupied", "reserved", "cleaning"] as const).map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => setStatusFilter(key)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
              statusFilter === key
                ? "bg-slate-900 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {key === "all" ? "All Tables" : STATUS_META[key].label} ({counts[key]})
          </button>
        ))}
      </div>

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
        </div>
      ) : sections.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          No tables match the selected status filter.
        </div>
      ) : (
        sections.map(([sectionName, sectionTables]) => (
          <section key={sectionName} className="space-y-3">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              {sectionName} ({sectionTables.length})
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {sectionTables.map((table) => {
                const meta = STATUS_META[table.status];
                return (
                  <div
                    key={table.id}
                    className={`flex flex-col justify-between rounded-xl border p-4 shadow-xs transition ${meta.card}`}
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="font-mono text-xs font-semibold text-slate-500">
                            {table.table_number}
                          </p>
                          <h3 className="text-base font-semibold text-slate-900">{table.display_name}</h3>
                        </div>
                        <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${meta.badge}`}>
                          <span className={`h-1.5 w-1.5 rounded-full ${meta.dot}`} />
                          {meta.label}
                        </span>
                      </div>

                      <div className="mt-3 flex items-center gap-3 text-xs text-slate-600">
                        <span className="inline-flex items-center gap-1">
                          <Users className="h-3.5 w-3.5 text-slate-400" />
                          {table.capacity} seats
                        </span>
                        {table.current_waiter_name && (
                          <span className="truncate">· {table.current_waiter_name}</span>
                        )}
                      </div>

                      {table.active_order && (
                        <div className="mt-3 rounded-lg border border-amber-200 bg-white/80 px-3 py-2 text-xs">
                          <div className="flex items-center justify-between font-medium text-slate-800">
                            <span>{table.active_order.order_number}</span>
                            <span>{formatINR(Number(table.active_order.total_amount))}</span>
                          </div>
                          <p className="mt-0.5 text-[11px] capitalize text-slate-500">
                            {table.active_order.item_count} item(s) · {table.active_order.status}
                          </p>
                        </div>
                      )}

                      {table.opened_at && (
                        <p className="mt-2 text-[11px] text-slate-500">
                          Opened {formatDateTime(table.opened_at)}
                        </p>
                      )}
                    </div>

                    <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                      {canWrite && table.status === "available" && (
                        <button
                          type="button"
                          onClick={() => handleOpenTable(table)}
                          className="flex-1 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-brand-700"
                        >
                          Open Table
                        </button>
                      )}
                      {hasPermission("orders:write") && table.status === "occupied" && (
                        <button
                          type="button"
                          onClick={() => navigate(`/orders?tableId=${table.id}`)}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
                        >
                          <ClipboardList className="h-3.5 w-3.5" />
                          {table.active_order ? "View Order" : "Take Order"}
                        </button>
                      )}
                      {canWrite && (
                        <select
                          aria-label={`Change status for ${table.display_name}`}
                          value={table.status}
                          onChange={(e) => handleStatusChange(table, e.target.value as TableStatus)}
                          className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-700 outline-none focus:border-brand-600"
                        >
                          <option value="available">Available</option>
                          <option value="occupied">Occupied</option>
                          <option value="reserved">Reserved</option>
                          <option value="cleaning">Cleaning</option>
                        </select>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        ))
      )}

      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">Add Dining Table</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            {formError && (
              <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                {formError}
              </div>
            )}
            <form onSubmit={handleCreate} className="mt-4 space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700">Table Code</label>
                  <input
                    required
                    value={tableNumber}
                    onChange={(e) => setTableNumber(e.target.value)}
                    placeholder="T11"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">Capacity</label>
                  <input
                    type="number"
                    min={1}
                    max={24}
                    required
                    value={capacity}
                    onChange={(e) => setCapacity(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">Display Name</label>
                <input
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Table 11"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">Section</label>
                <input
                  required
                  value={section}
                  onChange={(e) => setSection(e.target.value)}
                  placeholder="Main Hall"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAdd(false)} className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                  Cancel
                </button>
                <button type="submit" disabled={saving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50">
                  {saving ? "Saving…" : "Create Table"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
