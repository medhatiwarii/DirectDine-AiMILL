import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ChefHat,
  Minus,
  Plus,
  RefreshCw,
  ShoppingBag,
  Trash2,
  UtensilsCrossed,
  X,
} from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { getApiErrorMessage } from "../services/api";
import { menuApi } from "../services/menuApi";
import { orderApi } from "../services/orderApi";
import { tableApi } from "../services/tableApi";
import type { MenuCategory, MenuItem } from "../types/menu";
import type { Order } from "../types/order";
import type { DiningTable } from "../types/table";
import { formatDateTime, formatINR } from "../utils/format";

interface DraftCartLine {
  key: string;
  menu_item: MenuItem;
  quantity: number;
  modifier_ids: string[];
  notes: string;
}

const STATUS_BADGE: Record<string, string> = {
  open: "bg-slate-100 text-slate-700",
  sent_to_kitchen: "bg-amber-100 text-amber-800",
  preparing: "bg-sky-100 text-sky-800",
  ready: "bg-emerald-100 text-emerald-800",
  served: "bg-indigo-100 text-indigo-800",
  billed: "bg-emerald-50 text-emerald-700",
  cancelled: "bg-red-50 text-red-700",
};

export function OrdersPage() {
  const { user, hasPermission } = useAuth();
  const [searchParams] = useSearchParams();
  const canWrite = hasPermission("orders:write");
  const isManagerOrOwner = user?.role_name === "owner" || user?.role_name === "manager";

  const [orders, setOrders] = useState<Order[]>([]);
  const [categories, setCategories] = useState<MenuCategory[]>([]);
  const [menuItems, setMenuItems] = useState<MenuItem[]>([]);
  const [tables, setTables] = useState<DiningTable[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Selected view: "new" order builder or active order id
  const [selectedOrderId, setSelectedOrderId] = useState<string | null>(null);
  const [channel, setChannel] = useState<"dine_in" | "takeaway">("dine_in");
  const [selectedTableId, setSelectedTableId] = useState<string>(searchParams.get("tableId") || "");
  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [selectedCat, setSelectedCat] = useState<string>("all");
  const [draftCart, setDraftCart] = useState<DraftCartLine[]>([]);
  const [submitting, setSubmitting] = useState(false);

  // Modifier picker modal when adding a dish with modifiers
  const [pickerItem, setPickerItem] = useState<MenuItem | null>(null);
  const [pickerModIds, setPickerModIds] = useState<string[]>([]);
  const [pickerNotes, setPickerNotes] = useState("");

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [ordersData, catsData, itemsData, tablesData] = await Promise.all([
        orderApi.list({ active_only: true }),
        menuApi.listCategories(),
        menuApi.listItems({ only_available: true }),
        tableApi.list(),
      ]);
      setOrders(ordersData);
      setCategories(catsData);
      setMenuItems(itemsData);
      setTables(tablesData);

      const paramTableId = searchParams.get("tableId");
      if (paramTableId) {
        const match = ordersData.find((o) => o.table_id === paramTableId);
        if (match) {
          setSelectedOrderId(match.id);
        } else {
          setSelectedTableId(paramTableId);
          setChannel("dine_in");
        }
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const selectedOrder = useMemo(
    () => orders.find((o) => o.id === selectedOrderId) || null,
    [orders, selectedOrderId]
  );

  const visibleMenuItems = useMemo(() => {
    if (selectedCat === "all") return menuItems;
    return menuItems.filter((item) => item.category_id === selectedCat);
  }, [menuItems, selectedCat]);

  const draftSummary = useMemo(() => {
    let subtotal = 0;
    let tax = 0;
    for (const line of draftCart) {
      const modSum = line.menu_item.modifiers
        .filter((m) => line.modifier_ids.includes(m.id))
        .reduce((acc, m) => acc + Number(m.price_delta), 0);
      const lineSub = (Number(line.menu_item.price) + modSum) * line.quantity;
      const lineTax = lineSub * (Number(line.menu_item.gst_rate) / 100);
      subtotal += lineSub;
      tax += lineTax;
    }
    return { subtotal, tax, total: subtotal + tax };
  }, [draftCart]);

  const commitAddDish = async (item: MenuItem, modIds: string[], notes: string) => {
    setError(null);
    setSuccess(null);

    if (selectedOrder) {
      try {
        const updated = await orderApi.addItem(selectedOrder.id, {
          menu_item_id: item.id,
          quantity: 1,
          modifier_ids: modIds,
          notes: notes.trim() || undefined,
        });
        setOrders((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
        setSuccess(`Added ${item.name} to ${updated.order_number}`);
      } catch (err) {
        setError(getApiErrorMessage(err));
      }
      return;
    }

    const key = `${item.id}|${[...modIds].sort().join(",")}|${notes.trim()}`;
    setDraftCart((prev) => {
      const existing = prev.find((l) => l.key === key);
      if (existing) {
        return prev.map((l) => (l.key === key ? { ...l, quantity: l.quantity + 1 } : l));
      }
      return [...prev, { key, menu_item: item, quantity: 1, modifier_ids: modIds, notes: notes.trim() }];
    });
  };

  const handleDishClick = (item: MenuItem) => {
    if (!canWrite) return;
    if (item.modifiers.length > 0) {
      setPickerItem(item);
      setPickerModIds([]);
      setPickerNotes("");
    } else {
      void commitAddDish(item, [], "");
    }
  };

  const handleCreateOrder = async () => {
    setError(null);
    setSuccess(null);
    if (channel === "dine_in" && !selectedTableId) {
      setError("Please select a table for a dine-in order.");
      return;
    }
    if (draftCart.length === 0) {
      setError("Add at least one dish before placing the order.");
      return;
    }
    setSubmitting(true);
    try {
      const created = await orderApi.create({
        channel,
        table_id: channel === "dine_in" ? selectedTableId : undefined,
        customer_name: customerName.trim() || undefined,
        customer_phone: customerPhone.trim() || undefined,
        items: draftCart.map((line) => ({
          menu_item_id: line.menu_item.id,
          quantity: line.quantity,
          modifier_ids: line.modifier_ids,
          notes: line.notes || undefined,
        })),
      });
      setDraftCart([]);
      setCustomerName("");
      setCustomerPhone("");
      setOrders((prev) => [created, ...prev]);
      setSelectedOrderId(created.id);
      const updatedTables = await tableApi.list();
      setTables(updatedTables);
      setSuccess(`Order ${created.order_number} created and saved to PostgreSQL.`);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSendToKitchen = async (order: Order) => {
    setError(null);
    setSuccess(null);
    try {
      const updated = await orderApi.sendToKitchen(order.id);
      setOrders((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
      setSuccess(`${updated.order_number} sent to the kitchen queue.`);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleRemoveOrderItem = async (order: Order, itemId: string) => {
    setError(null);
    try {
      const updated = await orderApi.removeItem(order.id, itemId);
      setOrders((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Orders &amp; Waiter POS</h1>
          <p className="mt-1 text-sm text-slate-500">
            Create dine-in and takeaway orders with authoritative server-side totals.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              setSelectedOrderId(null);
              setError(null);
              setSuccess(null);
            }}
            className={`rounded-lg px-3.5 py-2 text-sm font-medium transition ${
              !selectedOrderId
                ? "bg-brand-600 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            + New Order
          </button>
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {success && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          {success}
        </div>
      )}

      {/* Active Orders Strip */}
      {orders.length > 0 && (
        <div className="flex gap-2 overflow-x-auto pb-1">
          {orders.map((order) => {
            const active = selectedOrderId === order.id;
            return (
              <button
                key={order.id}
                type="button"
                onClick={() => {
                  setSelectedOrderId(order.id);
                  setError(null);
                  setSuccess(null);
                }}
                className={`shrink-0 rounded-xl border px-3.5 py-2 text-left text-xs transition ${
                  active
                    ? "border-brand-600 bg-brand-50 shadow-xs"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-center gap-2">
                  <span className="font-mono font-semibold text-slate-900">{order.order_number}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium capitalize ${STATUS_BADGE[order.status] || "bg-slate-100 text-slate-700"}`}>
                    {order.status.replace(/_/g, " ")}
                  </span>
                </div>
                <p className="mt-1 text-slate-500">
                  {order.table_display_name || "Takeaway"} · {formatINR(Number(order.total_amount))}
                </p>
              </button>
            );
          })}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Loading menu, tables, and active orders…
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Menu Catalog Picker */}
          <div className="space-y-4 lg:col-span-7">
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setSelectedCat("all")}
                className={`rounded-full px-3 py-1.5 text-xs font-medium ${
                  selectedCat === "all"
                    ? "bg-slate-900 text-white"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                All Dishes
              </button>
              {categories.map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setSelectedCat(cat.id)}
                  className={`rounded-full px-3 py-1.5 text-xs font-medium ${
                    selectedCat === cat.id
                      ? "bg-brand-600 text-white"
                      : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {cat.name}
                </button>
              ))}
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              {visibleMenuItems.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  disabled={!canWrite}
                  onClick={() => handleDishClick(item)}
                  className="flex flex-col justify-between rounded-xl border border-slate-200/80 bg-white p-4 text-left shadow-xs transition hover:border-brand-400 hover:shadow-sm disabled:opacity-60"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-medium text-slate-900">{item.name}</span>
                      <span
                        className={`mt-1 inline-flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-sm border ${
                          item.is_veg ? "border-emerald-600" : "border-red-600"
                        }`}
                      >
                        <span className={`h-1.5 w-1.5 rounded-full ${item.is_veg ? "bg-emerald-600" : "bg-red-600"}`} />
                      </span>
                    </div>
                    {item.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-slate-500">{item.description}</p>
                    )}
                  </div>
                  <div className="mt-3 flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-900">{formatINR(Number(item.price))}</span>
                    <span className="text-slate-400">
                      GST {Number(item.gst_rate)}%
                      {item.modifiers.length > 0 ? ` · ${item.modifiers.length} add-on(s)` : ""}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Right Order Ticket Panel */}
          <div className="lg:col-span-5">
            <div className="sticky top-20 rounded-xl border border-slate-200/80 bg-white shadow-sm">
              {selectedOrder ? (
                <>
                  <div className="border-b border-slate-100 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <p className="font-mono text-xs font-semibold text-brand-600">
                          {selectedOrder.order_number}
                        </p>
                        <h2 className="text-base font-semibold text-slate-900">
                          {selectedOrder.table_display_name || "Takeaway Order"}
                        </h2>
                      </div>
                      <span className={`rounded-full px-2.5 py-1 text-xs font-medium capitalize ${STATUS_BADGE[selectedOrder.status] || "bg-slate-100 text-slate-700"}`}>
                        {selectedOrder.status.replace(/_/g, " ")}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      Created {formatDateTime(selectedOrder.created_at)}
                      {selectedOrder.customer_name ? ` · ${selectedOrder.customer_name}` : ""}
                    </p>
                  </div>

                  <ul className="max-h-80 divide-y divide-slate-100 overflow-y-auto px-4">
                    {selectedOrder.items.length === 0 ? (
                      <li className="py-8 text-center text-xs text-slate-500">
                        Click a dish on the left to add items to this order.
                      </li>
                    ) : (
                      selectedOrder.items.map((it) => {
                        const canRemove =
                          canWrite && (selectedOrder.status === "open" || isManagerOrOwner);
                        return (
                          <li key={it.id} className="flex items-start justify-between gap-3 py-3 text-sm">
                            <div className="min-w-0">
                              <p className="font-medium text-slate-900">
                                {it.quantity}× {it.item_name_snapshot}
                              </p>
                              {it.modifiers.length > 0 && (
                                <p className="text-[11px] text-slate-500">
                                  {it.modifiers.map((m) => m.name).join(", ")}
                                </p>
                              )}
                              {it.notes && <p className="text-[11px] italic text-slate-400">“{it.notes}”</p>}
                            </div>
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-slate-900">
                                {formatINR(Number(it.line_subtotal))}
                              </span>
                              {canRemove && (
                                <button
                                  type="button"
                                  title="Remove item"
                                  onClick={() => handleRemoveOrderItem(selectedOrder, it.id)}
                                  className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              )}
                            </div>
                          </li>
                        );
                      })
                    )}
                  </ul>

                  <div className="space-y-2 border-t border-slate-100 bg-slate-50/70 p-4 text-sm">
                    <div className="flex justify-between text-slate-600">
                      <span>Subtotal</span>
                      <span>{formatINR(Number(selectedOrder.subtotal))}</span>
                    </div>
                    <div className="flex justify-between text-slate-600">
                      <span>GST (Server-calculated)</span>
                      <span>{formatINR(Number(selectedOrder.tax_amount))}</span>
                    </div>
                    <div className="flex justify-between border-t border-slate-200 pt-2 text-base font-semibold text-slate-900">
                      <span>Total</span>
                      <span>{formatINR(Number(selectedOrder.total_amount))}</span>
                    </div>

                    {canWrite && selectedOrder.status === "open" && (
                      <button
                        type="button"
                        onClick={() => handleSendToKitchen(selectedOrder)}
                        className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
                      >
                        <ChefHat className="h-4 w-4" />
                        Send to Kitchen Queue
                      </button>
                    )}
                  </div>
                </>
              ) : (
                <>
                  <div className="space-y-3 border-b border-slate-100 p-4">
                    <div className="flex gap-2 rounded-lg bg-slate-100 p-1">
                      <button
                        type="button"
                        onClick={() => setChannel("dine_in")}
                        className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-md py-1.5 text-xs font-medium transition ${
                          channel === "dine_in" ? "bg-white text-slate-900 shadow-xs" : "text-slate-600"
                        }`}
                      >
                        <UtensilsCrossed className="h-3.5 w-3.5" />
                        Dine-In
                      </button>
                      <button
                        type="button"
                        onClick={() => setChannel("takeaway")}
                        className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-md py-1.5 text-xs font-medium transition ${
                          channel === "takeaway" ? "bg-white text-slate-900 shadow-xs" : "text-slate-600"
                        }`}
                      >
                        <ShoppingBag className="h-3.5 w-3.5" />
                        Takeaway
                      </button>
                    </div>

                    {channel === "dine_in" ? (
                      <select
                        value={selectedTableId}
                        onChange={(e) => setSelectedTableId(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-600"
                      >
                        <option value="">Select dining table…</option>
                        {tables
                          .filter((t) => !t.active_order && t.status !== "cleaning")
                          .map((t) => (
                            <option key={t.id} value={t.id}>
                              {t.display_name} ({t.section}, {t.capacity} seats)
                            </option>
                          ))}
                      </select>
                    ) : (
                      <div className="grid grid-cols-2 gap-2">
                        <input
                          value={customerName}
                          onChange={(e) => setCustomerName(e.target.value)}
                          placeholder="Customer name"
                          className="rounded-lg border border-slate-300 px-3 py-2 text-xs outline-none focus:border-brand-600"
                        />
                        <input
                          value={customerPhone}
                          onChange={(e) => setCustomerPhone(e.target.value)}
                          placeholder="Phone"
                          className="rounded-lg border border-slate-300 px-3 py-2 text-xs outline-none focus:border-brand-600"
                        />
                      </div>
                    )}
                  </div>

                  <ul className="max-h-72 divide-y divide-slate-100 overflow-y-auto px-4">
                    {draftCart.length === 0 ? (
                      <li className="py-10 text-center text-xs text-slate-500">
                        Select dishes on the left to build this order.
                      </li>
                    ) : (
                      draftCart.map((line) => {
                        const modNames = line.menu_item.modifiers
                          .filter((m) => line.modifier_ids.includes(m.id))
                          .map((m) => m.name);
                        return (
                          <li key={line.key} className="flex items-center justify-between gap-2 py-3 text-sm">
                            <div className="min-w-0">
                              <p className="truncate font-medium text-slate-900">{line.menu_item.name}</p>
                              {modNames.length > 0 && (
                                <p className="truncate text-[11px] text-slate-500">{modNames.join(", ")}</p>
                              )}
                            </div>
                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() =>
                                  setDraftCart((prev) =>
                                    prev
                                      .map((l) => (l.key === line.key ? { ...l, quantity: l.quantity - 1 } : l))
                                      .filter((l) => l.quantity > 0)
                                  )
                                }
                                className="rounded border border-slate-200 p-1 text-slate-600 hover:bg-slate-50"
                              >
                                <Minus className="h-3 w-3" />
                              </button>
                              <span className="w-5 text-center text-xs font-semibold">{line.quantity}</span>
                              <button
                                type="button"
                                onClick={() =>
                                  setDraftCart((prev) =>
                                    prev.map((l) => (l.key === line.key ? { ...l, quantity: l.quantity + 1 } : l))
                                  )
                                }
                                className="rounded border border-slate-200 p-1 text-slate-600 hover:bg-slate-50"
                              >
                                <Plus className="h-3 w-3" />
                              </button>
                            </div>
                          </li>
                        );
                      })
                    )}
                  </ul>

                  <div className="space-y-2 border-t border-slate-100 bg-slate-50/70 p-4 text-sm">
                    <div className="flex justify-between text-slate-600">
                      <span>Est. Subtotal</span>
                      <span>{formatINR(draftSummary.subtotal)}</span>
                    </div>
                    <div className="flex justify-between text-slate-600">
                      <span>Est. GST</span>
                      <span>{formatINR(draftSummary.tax)}</span>
                    </div>
                    <div className="flex justify-between border-t border-slate-200 pt-2 text-base font-semibold text-slate-900">
                      <span>Est. Total</span>
                      <span>{formatINR(draftSummary.total)}</span>
                    </div>
                    <p className="text-[11px] text-slate-400">
                      Final amounts are always recalculated authoritatively on the backend.
                    </p>
                    <button
                      type="button"
                      disabled={!canWrite || submitting || draftCart.length === 0}
                      onClick={handleCreateOrder}
                      className="mt-2 w-full rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
                    >
                      {submitting ? "Saving Order…" : "Create Order"}
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Modifier Picker Modal */}
      {pickerItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900">{pickerItem.name}</h2>
              <button type="button" onClick={() => setPickerItem(null)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-500">Select optional modifiers and kitchen notes.</p>

            <div className="mt-4 space-y-2">
              {pickerItem.modifiers.map((mod) => {
                const checked = pickerModIds.includes(mod.id);
                return (
                  <label
                    key={mod.id}
                    className={`flex cursor-pointer items-center justify-between rounded-lg border px-3 py-2 text-sm ${
                      checked ? "border-brand-400 bg-brand-50/50" : "border-slate-200"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={(e) =>
                          setPickerModIds((prev) =>
                            e.target.checked ? [...prev, mod.id] : prev.filter((id) => id !== mod.id)
                          )
                        }
                      />
                      {mod.name}
                    </span>
                    <span className="text-xs font-medium text-slate-600">
                      +{formatINR(Number(mod.price_delta))}
                    </span>
                  </label>
                );
              })}
            </div>

            <input
              value={pickerNotes}
              onChange={(e) => setPickerNotes(e.target.value)}
              placeholder="Kitchen note (e.g., less spicy)"
              className="mt-4 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
            />

            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setPickerItem(null)} className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                Cancel
              </button>
              <button
                type="button"
                onClick={() => {
                  const target = pickerItem;
                  setPickerItem(null);
                  void commitAddDish(target, pickerModIds, pickerNotes);
                }}
                className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
              >
                Add to Order
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
