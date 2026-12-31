import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, ChefHat, Clock, Flame, RefreshCw, Wifi, WifiOff } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { TOKEN_STORAGE_KEY, api, getApiErrorMessage } from "../services/api";

interface KOTItem {
  order_item_id: string;
  name: string;
  quantity: number;
  modifiers: string[];
  notes: string | null;
  station: string;
  status: string;
}

interface KOT {
  id: string;
  kot_number: string;
  order_id: string;
  order_number: string;
  channel: string;
  table_label: string;
  status: "queued" | "accepted" | "preparing" | "ready" | "completed" | string;
  items: KOTItem[];
  notes: string | null;
  created_at: string;
  accepted_at: string | null;
  preparing_at: string | null;
  ready_at: string | null;
}

const CHANNEL_BADGE: Record<string, { label: string; cls: string }> = {
  dine_in: { label: "Dine-In", cls: "bg-slate-800 text-slate-100" },
  takeaway: { label: "Takeaway", cls: "bg-amber-100 text-amber-800" },
  direct_online: { label: "Direct Online", cls: "bg-brand-100 text-brand-800" },
};

function elapsedLabel(iso: string): string {
  const diffMin = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 60000));
  return diffMin < 1 ? "Just now" : `${diffMin}m ago`;
}

export function KitchenDisplayPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("kitchen:write");

  const [kots, setKots] = useState<KOT[]>([]);
  const [station, setStation] = useState("all");
  const [loading, setLoading] = useState(true);
  const [wsConnected, setWsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadKots = useCallback(async () => {
    setError(null);
    try {
      const params = station !== "all" ? { station } : undefined;
      const { data } = await api.get<KOT[]>("/kitchen/kots", { params });
      setKots(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [station]);

  useEffect(() => {
    void loadKots();
  }, [loadKots]);

  // Real-time WebSocket subscription (automatically uses wss:// on HTTPS deployments & reconnects)
  useEffect(() => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) return;

    const apiBase = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");
    const wsUrl = apiBase.replace(/^http/, "ws") + `/ws/kitchen?token=${encodeURIComponent(token)}`;
    let socket: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let cancelled = false;

    const connect = () => {
      if (cancelled) return;
      try {
        socket = new WebSocket(wsUrl);
        socket.onopen = () => {
          if (!cancelled) setWsConnected(true);
        };
        socket.onmessage = () => {
          if (!cancelled) void loadKots();
        };
        socket.onclose = () => {
          if (!cancelled) {
            setWsConnected(false);
            reconnectTimer = window.setTimeout(connect, 5000);
          }
        };
        socket.onerror = () => {
          if (!cancelled) setWsConnected(false);
        };
      } catch {
        setWsConnected(false);
      }
    };

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, [loadKots]);

  const handleAction = async (kotId: string, nextStatus: "accepted" | "preparing" | "ready" | "completed") => {
    setError(null);
    try {
      if (nextStatus === "accepted") {
        await api.post(`/kitchen/kots/${kotId}/accept`);
      } else {
        await api.patch(`/kitchen/kots/${kotId}/status`, { status: nextStatus });
      }
      await loadKots();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const columns: { key: KOT["status"]; title: string; accent: string; icon: typeof Clock }[] = [
    { key: "queued", title: "Queued", accent: "border-t-amber-500", icon: Clock },
    { key: "accepted", title: "Accepted", accent: "border-t-sky-500", icon: ChefHat },
    { key: "preparing", title: "Preparing", accent: "border-t-brand-500", icon: Flame },
    { key: "ready", title: "Ready for Pickup", accent: "border-t-emerald-500", icon: CheckCircle2 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-2xl bg-slate-950 p-5 text-white sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <ChefHat className="h-5 w-5 text-brand-400" />
            <h1 className="text-xl font-semibold tracking-tight sm:text-2xl">Kitchen Display System (KDS)</h1>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Unified queue for Dine-In, Takeaway, and Direct Online orders. Billing and guest contact info are hidden.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${
              wsConnected ? "bg-emerald-500/20 text-emerald-300" : "bg-slate-800 text-slate-300"
            }`}
          >
            {wsConnected ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
            {wsConnected ? "Live WebSocket" : "Manual Sync"}
          </span>

          <select
            value={station}
            onChange={(e) => setStation(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white outline-none"
          >
            <option value="all">All Stations</option>
            <option value="main_kitchen">Main Kitchen</option>
            <option value="tandoor">Tandoor</option>
            <option value="bar">Beverages / Bar</option>
            <option value="dessert">Dessert Counter</option>
          </select>

          <button
            type="button"
            onClick={loadKots}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Loading kitchen queue…
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {columns.map((col) => {
            const items = kots.filter((k) => k.status === col.key);
            return (
              <div key={col.key} className={`flex flex-col rounded-xl border border-slate-200 border-t-4 bg-slate-50/70 p-3 ${col.accent}`}>
                <div className="mb-3 flex items-center justify-between px-1">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-700">
                    <col.icon className="h-3.5 w-3.5" />
                    {col.title}
                  </span>
                  <span className="rounded-full bg-white px-2 py-0.5 text-xs font-semibold text-slate-700 shadow-2xs">
                    {items.length}
                  </span>
                </div>

                <div className="space-y-3">
                  {items.length === 0 ? (
                    <div className="rounded-lg border border-dashed border-slate-200 bg-white/60 p-6 text-center text-xs text-slate-400">
                      No tickets
                    </div>
                  ) : (
                    items.map((kot) => {
                      const ch = CHANNEL_BADGE[kot.channel] || { label: kot.channel, cls: "bg-slate-200 text-slate-700" };
                      return (
                        <div key={kot.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <p className="font-mono text-sm font-bold text-slate-900">{kot.kot_number}</p>
                              <p className="text-xs font-medium text-slate-600">
                                {kot.table_label} · <span className="font-mono text-slate-400">{kot.order_number}</span>
                              </p>
                            </div>
                            <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${ch.cls}`}>
                              {ch.label}
                            </span>
                          </div>

                          <ul className="mt-3 space-y-2 border-t border-slate-100 pt-3">
                            {kot.items.map((it) => (
                              <li key={it.order_item_id} className="text-sm">
                                <p className="font-medium text-slate-900">
                                  <span className="mr-1.5 inline-flex h-5 w-5 items-center justify-center rounded bg-slate-900 text-xs font-bold text-white">
                                    {it.quantity}
                                  </span>
                                  {it.name}
                                </p>
                                {it.modifiers.length > 0 && (
                                  <p className="pl-6 text-[11px] font-medium text-brand-700">
                                    + {it.modifiers.join(", ")}
                                  </p>
                                )}
                                {it.notes && (
                                  <p className="pl-6 text-[11px] italic text-slate-500">Note: {it.notes}</p>
                                )}
                              </li>
                            ))}
                          </ul>

                          <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                            <span className="text-[11px] font-medium text-slate-400">
                              {elapsedLabel(kot.created_at)}
                            </span>

                            {canWrite && kot.status === "queued" && (
                              <button
                                type="button"
                                onClick={() => handleAction(kot.id, "accepted")}
                                className="rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-700"
                              >
                                Accept KOT
                              </button>
                            )}
                            {canWrite && kot.status === "accepted" && (
                              <button
                                type="button"
                                onClick={() => handleAction(kot.id, "preparing")}
                                className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                              >
                                Start Preparing
                              </button>
                            )}
                            {canWrite && kot.status === "preparing" && (
                              <button
                                type="button"
                                onClick={() => handleAction(kot.id, "ready")}
                                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                              >
                                Mark Ready
                              </button>
                            )}
                            {canWrite && kot.status === "ready" && (
                              <button
                                type="button"
                                onClick={() => handleAction(kot.id, "completed")}
                                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                              >
                                Handed Off
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
