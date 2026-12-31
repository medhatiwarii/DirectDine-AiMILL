import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock,
  KeyRound,
  ShieldCheck,
  Store,
  Users,
} from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { dashboardApi, getApiErrorMessage } from "../services/api";
import type { DashboardSummary } from "../types/auth";
import { CardSkeleton } from "../components/LoadingSkeleton";
import { formatActionLabel, formatDateTime } from "../utils/format";

export function DashboardPage() {
  const { user, hasPermission } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    dashboardApi
      .getSummary()
      .then((data) => {
        if (!cancelled) setSummary(data);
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

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-64 animate-pulse rounded bg-slate-200" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton />
        </div>
      </div>
    );
  }

  if (error || !summary) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        {error || "Unable to load dashboard summary."}
      </div>
    );
  }

  const statCards = [
    {
      label: "Active Staff",
      value: `${summary.metrics.active_staff}/${summary.metrics.total_staff}`,
      hint: "Accounts enabled for this outlet",
      icon: Users,
    },
    {
      label: "Configured Roles",
      value: summary.metrics.roles_count,
      hint: "Owner to Accountant hierarchy",
      icon: ShieldCheck,
    },
    {
      label: "Permission Scopes",
      value: summary.metrics.permissions_count,
      hint: "Enforced server-side on FastAPI",
      icon: KeyRound,
    },
    {
      label: "Audit Events",
      value: summary.metrics.audit_events_count,
      hint: "Logged for this restaurant",
      icon: Activity,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
            Day 1 Foundation · Live
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
            Welcome back, {user?.full_name.split(" ")[0]}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Signed in as <span className="font-medium text-slate-700">{user?.role_display_name}</span> at{" "}
            {summary.outlet.name} ({summary.outlet.city}).
          </p>
        </div>
        {hasPermission("staff:read") && (
          <Link
            to="/staff"
            className="inline-flex items-center gap-2 self-start rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700 sm:self-auto"
          >
            Manage Staff
            <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map((card) => (
          <div
            key={card.label}
            className="rounded-xl border border-slate-200/80 bg-white p-5 shadow-xs transition hover:border-slate-300"
          >
            <div className="flex items-center justify-between">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{card.label}</p>
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                <card.icon className="h-4 w-4" />
              </div>
            </div>
            <p className="mt-3 text-3xl font-semibold tracking-tight text-slate-900">{card.value}</p>
            <p className="mt-1 text-xs text-slate-500">{card.hint}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Outlet Card */}
        <div className="rounded-xl border border-slate-200/80 bg-white p-5 lg:col-span-1">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
              <Store className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900">{summary.restaurant.name}</h2>
              <p className="text-xs text-slate-500">{summary.outlet.name}</p>
            </div>
          </div>

          <dl className="mt-5 space-y-3 border-t border-slate-100 pt-4 text-sm">
            <div className="flex justify-between gap-3">
              <dt className="text-slate-500">Outlet Code</dt>
              <dd className="font-mono text-xs font-medium text-slate-800">{summary.outlet.code}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-slate-500">GSTIN</dt>
              <dd className="font-mono text-xs text-slate-800">{summary.restaurant.gstin || "—"}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-slate-500">Currency</dt>
              <dd className="font-medium text-slate-800">{summary.restaurant.currency}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-slate-500">Location</dt>
              <dd className="text-right text-slate-800">
                {summary.outlet.city}, {summary.outlet.state}
              </dd>
            </div>
            <div className="pt-1">
              <dt className="text-xs text-slate-500">Address</dt>
              <dd className="mt-0.5 text-xs leading-relaxed text-slate-700">
                {summary.outlet.address}, {summary.outlet.pincode}
              </dd>
            </div>
          </dl>
        </div>

        {/* Recent Audit Events */}
        <div className="rounded-xl border border-slate-200/80 bg-white p-5 lg:col-span-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Recent Security &amp; Audit Activity</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                {hasPermission("audit:read")
                  ? "Live events recorded in the database."
                  : "Audit feed requires audit:read permission (Owner / Accountant)."}
              </p>
            </div>
            {hasPermission("audit:read") && (
              <Link to="/audit-logs" className="text-xs font-medium text-brand-600 hover:text-brand-700">
                View all →
              </Link>
            )}
          </div>

          {hasPermission("audit:read") ? (
            summary.recent_events.length === 0 ? (
              <p className="mt-6 text-center text-sm text-slate-500">No audit events recorded yet.</p>
            ) : (
              <ul className="mt-4 divide-y divide-slate-100">
                {summary.recent_events.map((event) => (
                  <li key={event.id} className="flex items-center justify-between gap-4 py-3 text-sm">
                    <div className="min-w-0">
                      <p className="font-medium text-slate-800">{formatActionLabel(event.action)}</p>
                      <p className="truncate text-xs text-slate-500">
                        {event.actor_name || "Unknown actor"}{" "}
                        {event.actor_email ? `(${event.actor_email})` : ""} · {event.entity_type}
                      </p>
                    </div>
                    <span className="shrink-0 text-xs text-slate-400">
                      {formatDateTime(event.created_at)}
                    </span>
                  </li>
                ))}
              </ul>
            )
          ) : (
            <div className="mt-6 rounded-lg border border-dashed border-slate-200 bg-slate-50 p-6 text-center text-sm text-slate-500">
              Your active permissions grant access to{" "}
              <span className="font-medium text-slate-700">{user?.permissions.length ?? 0}</span> API scopes.
            </div>
          )}
        </div>
      </div>

      {/* 6-Day Rollout Status */}
      <div className="rounded-xl border border-slate-200/80 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">MVP Rollout Status</h2>
        <p className="mt-0.5 text-xs text-slate-500">
          Honest build status — only Day 1 authentication, RBAC, and audit features are live today.
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {summary.modules.map((mod) => {
            const isLive = mod.status === "live";
            return (
              <div
                key={mod.key}
                className={`rounded-lg border p-4 ${
                  isLive
                    ? "border-emerald-200 bg-emerald-50/40"
                    : "border-slate-200/80 bg-slate-50/40"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-500">{mod.phase}</span>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                      isLive
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-slate-200/70 text-slate-600"
                    }`}
                  >
                    {isLive ? <CheckCircle2 className="h-3 w-3" /> : <Clock className="h-3 w-3" />}
                    {isLive ? "Live" : "Planned"}
                  </span>
                </div>
                <p className="mt-2 text-sm font-semibold text-slate-900">{mod.title}</p>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{mod.description}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
