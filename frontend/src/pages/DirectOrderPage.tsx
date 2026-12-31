import React, { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { CheckCircle2, Minus, Plus, ShoppingBag, Sparkles, Truck, UtensilsCrossed } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import { formatINR } from "../utils/format";

interface PublicItem {
  id: string;
  category_id: string;
  category_name: string;
  name: string;
  description: string | null;
  price: string;
  gst_rate: string;
  is_veg: boolean;
  is_sold_out: boolean;
  modifiers: { id: string; name: string; group_name: string; price_delta: string }[];
}

interface PublicStorefront {
  restaurant: { name: string; slug: string; currency: string; phone: string | null };
  outlet: { name: string; address: string | null; city: string | null; pincode: string | null };
  pricing_policy: { platform_fee: string; delivery_fee: string; comparison_note: string };
  categories: { id: string; name: string; description: string | null }[];
  items: PublicItem[];
}

interface ReceiptData {
  order_number: string;
  bill_number: string;
  kot_number: string;
  subtotal: string;
  cgst_amount: string;
  sgst_amount: string;
  platform_fee: string;
  delivery_fee: string;
  total_amount: string;
  payment_status: string;
}

interface TrackData {
  order_number: string;
  status: string;
  kitchen_status: string;
  kot_number: string | null;
  total_amount: string;
}

interface AIParseResult {
  status: "ready_for_confirmation" | "needs_clarification" | "no_match";
  requires_customer_confirmation: boolean;
  items: { menu_item_id: string; name: string; quantity: number; unit_price: string }[];
  rejected: { requested_text: string; reason: string; detail: string }[];
  clarification_questions: string[];
  estimated_subtotal: string;
}

export function DirectOrderPage() {
  const { slug = "spice-route-kitchen" } = useParams();
  const [store, setStore] = useState<PublicStorefront | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCat, setSelectedCat] = useState("all");
  const [vegOnly, setVegOnly] = useState(false);

  const [cart, setCart] = useState<Record<string, number>>({});
  const [fulfillment, setFulfillment] = useState<"delivery" | "pickup">("delivery");
  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [deliveryAddress, setDeliveryAddress] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [receipt, setReceipt] = useState<ReceiptData | null>(null);
  const [tracking, setTracking] = useState<TrackData | null>(null);

  const [aiPrompt, setAiPrompt] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<AIParseResult | null>(null);

  const handleAiParse = async () => {
    if (!store || !aiPrompt.trim()) return;
    setError(null);
    setAiLoading(true);
    try {
      const { data } = await api.post<AIParseResult>(
        `/public/restaurant/${store.restaurant.slug}/ai-parse`,
        { prompt: aiPrompt.trim() }
      );
      setAiResult(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setAiLoading(false);
    }
  };

  const confirmAiItems = () => {
    if (!aiResult) return;
    setCart((prev) => {
      const next = { ...prev };
      for (const it of aiResult.items) {
        next[it.menu_item_id] = (next[it.menu_item_id] || 0) + it.quantity;
      }
      return next;
    });
    setAiResult(null);
    setAiPrompt("");
  };

  useEffect(() => {
    setLoading(true);
    api
      .get<PublicStorefront>(`/public/restaurant/${slug}`)
      .then((res) => setStore(res.data))
      .catch((err) => setError(getApiErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [slug]);

  const filteredItems = useMemo(() => {
    if (!store) return [];
    return store.items.filter((it) => {
      if (it.is_sold_out) return false;
      if (vegOnly && !it.is_veg) return false;
      if (selectedCat !== "all" && it.category_id !== selectedCat) return false;
      return true;
    });
  }, [store, selectedCat, vegOnly]);

  const cartLines = useMemo(() => {
    if (!store) return [];
    return Object.entries(cart)
      .filter(([, qty]) => qty > 0)
      .map(([id, qty]) => {
        const item = store.items.find((i) => i.id === id);
        return item ? { item, qty } : null;
      })
      .filter((x): x is { item: PublicItem; qty: number } => Boolean(x));
  }, [cart, store]);

  const estimates = useMemo(() => {
    if (!store) return { subtotal: 0, gst: 0, platform: 0, delivery: 0, total: 0 };
    const subtotal = cartLines.reduce((acc, l) => acc + Number(l.item.price) * l.qty, 0);
    const gst = cartLines.reduce(
      (acc, l) => acc + Number(l.item.price) * l.qty * (Number(l.item.gst_rate) / 100),
      0
    );
    const platform = subtotal > 0 ? Number(store.pricing_policy.platform_fee) : 0;
    const delivery = subtotal > 0 && fulfillment === "delivery" ? Number(store.pricing_policy.delivery_fee) : 0;
    return { subtotal, gst, platform, delivery, total: subtotal + gst + platform + delivery };
  }, [cartLines, store, fulfillment]);

  const handleCheckout = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!store || cartLines.length === 0) return;
    setError(null);
    setSubmitting(true);
    try {
      const { data } = await api.post<ReceiptData>(`/public/restaurant/${store.restaurant.slug}/orders`, {
        customer_name: customerName.trim(),
        customer_phone: customerPhone.trim(),
        delivery_address: fulfillment === "delivery" ? deliveryAddress.trim() : undefined,
        fulfillment,
        payment_method: "upi",
        items: cartLines.map((l) => ({ menu_item_id: l.item.id, quantity: l.qty, modifier_ids: [] })),
      });
      setReceipt(data);
      setCart({});
      const tr = await api.get<TrackData>(`/public/orders/${data.order_number}`);
      setTracking(tr.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const refreshTracking = async () => {
    if (!receipt) return;
    const { data } = await api.get<TrackData>(`/public/orders/${receipt.order_number}`);
    setTracking(data);
  };

  if (loading) {
    return <div className="flex min-h-screen items-center justify-center bg-[#F8F7F4] text-sm text-slate-500">Loading menu…</div>;
  }
  if (!store) {
    return <div className="flex min-h-screen items-center justify-center bg-[#F8F7F4] text-sm text-red-600">{error || "Restaurant not found."}</div>;
  }

  return (
    <div className="min-h-screen bg-[#F8F7F4]">
      {/* Hero */}
      <header className="bg-slate-950 text-white">
        <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-brand-500/40 bg-brand-600/20 px-3 py-1 text-xs font-medium text-brand-200">
                <Sparkles className="h-3.5 w-3.5" />
                {store.pricing_policy.comparison_note}
              </div>
              <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">{store.restaurant.name}</h1>
              <p className="mt-1 text-sm text-slate-400">
                {store.outlet.name} · {store.outlet.address}, {store.outlet.city}
              </p>
            </div>
            <a
              href="/login"
              className="inline-flex items-center gap-1.5 self-start rounded-lg border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-900 sm:self-auto"
            >
              <UtensilsCrossed className="h-3.5 w-3.5" />
              Staff Login
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {error && (
          <div role="alert" className="mb-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {receipt ? (
          <div className="mx-auto max-w-lg rounded-2xl border border-emerald-200 bg-white p-8 shadow-sm">
            <div className="flex items-center gap-3 text-emerald-700">
              <CheckCircle2 className="h-8 w-8" />
              <div>
                <h2 className="text-xl font-bold text-slate-900">Order Confirmed!</h2>
                <p className="text-xs text-slate-500">Sent straight to the same kitchen queue as dine-in.</p>
              </div>
            </div>

            <div className="mt-6 grid grid-cols-3 gap-3 rounded-xl bg-slate-50 p-4 text-center text-xs">
              <div>
                <p className="text-slate-400">Order #</p>
                <p className="mt-1 font-mono font-bold text-slate-900">{receipt.order_number}</p>
              </div>
              <div>
                <p className="text-slate-400">KOT #</p>
                <p className="mt-1 font-mono font-bold text-slate-900">{receipt.kot_number}</p>
              </div>
              <div>
                <p className="text-slate-400">Kitchen Status</p>
                <p className="mt-1 font-semibold capitalize text-brand-700">
                  {tracking?.kitchen_status || "queued"}
                </p>
              </div>
            </div>

            <div className="mt-5 space-y-1.5 text-sm">
              <div className="flex justify-between text-slate-600"><span>Subtotal</span><span>{formatINR(Number(receipt.subtotal))}</span></div>
              <div className="flex justify-between text-slate-600"><span>CGST + SGST</span><span>{formatINR(Number(receipt.cgst_amount) + Number(receipt.sgst_amount))}</span></div>
              <div className="flex justify-between text-slate-600"><span>DirectDine Fixed Fee</span><span>{formatINR(Number(receipt.platform_fee))}</span></div>
              <div className="flex justify-between text-slate-600"><span>Delivery Fee</span><span>{formatINR(Number(receipt.delivery_fee))}</span></div>
              <div className="flex justify-between border-t border-slate-200 pt-2 text-base font-bold text-slate-900">
                <span>Total Paid (Simulated)</span>
                <span>{formatINR(Number(receipt.total_amount))}</span>
              </div>
            </div>

            <div className="mt-6 flex gap-2">
              <button type="button" onClick={refreshTracking} className="flex-1 rounded-lg bg-slate-900 py-2.5 text-sm font-medium text-white hover:bg-slate-800">
                Refresh Live Status
              </button>
              <button type="button" onClick={() => setReceipt(null)} className="rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50">
                Order Again
              </button>
            </div>
          </div>
        ) : (
          <div className="grid gap-8 lg:grid-cols-12">
            {/* Menu */}
            <div className="space-y-5 lg:col-span-8">
              {/* Controlled AI Ordering Assistant */}
              <div className="rounded-2xl border border-brand-200 bg-brand-50/40 p-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-brand-700">
                  <Sparkles className="h-3.5 w-3.5" />
                  AI Quick-Order Assistant (Menu-Grounded · Confirmation Required)
                </div>
                <div className="mt-2.5 flex flex-col gap-2 sm:flex-row">
                  <input
                    value={aiPrompt}
                    onChange={(e) => setAiPrompt(e.target.value)}
                    placeholder='Try: "2 Paneer Butter Masala and 1 Butter Naan"'
                    className="flex-1 rounded-lg border border-brand-200 bg-white px-3 py-2 text-xs outline-none focus:border-brand-600"
                  />
                  <button
                    type="button"
                    disabled={aiLoading || !aiPrompt.trim()}
                    onClick={handleAiParse}
                    className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                  >
                    {aiLoading ? "Parsing…" : "Parse Order"}
                  </button>
                </div>

                {aiResult && (
                  <div className="mt-3 space-y-2 rounded-xl border border-slate-200 bg-white p-3 text-xs">
                    {aiResult.items.length > 0 && (
                      <div>
                        <p className="font-semibold text-emerald-700">
                          Matched on Menu (Est. Subtotal: {formatINR(Number(aiResult.estimated_subtotal))})
                        </p>
                        <ul className="mt-1 space-y-0.5 text-slate-700">
                          {aiResult.items.map((it) => (
                            <li key={it.menu_item_id}>
                              • {it.quantity}× {it.name} ({formatINR(Number(it.unit_price))})
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {aiResult.rejected.length > 0 && (
                      <div className="rounded-lg bg-red-50 p-2 text-red-700">
                        {aiResult.rejected.map((r, i) => (
                          <p key={i}>• {r.detail}</p>
                        ))}
                      </div>
                    )}
                    {aiResult.clarification_questions.map((q, i) => (
                      <p key={i} className="text-amber-700">? {q}</p>
                    ))}
                    <div className="flex gap-2 pt-1">
                      {aiResult.items.length > 0 && (
                        <button
                          type="button"
                          onClick={confirmAiItems}
                          className="rounded-lg bg-brand-600 px-3 py-1.5 font-semibold text-white hover:bg-brand-700"
                        >
                          Confirm &amp; Add to Cart
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => setAiResult(null)}
                        className="rounded-lg border border-slate-200 px-3 py-1.5 text-slate-600"
                      >
                        Dismiss
                      </button>
                    </div>
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setSelectedCat("all")}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-medium ${selectedCat === "all" ? "bg-slate-900 text-white" : "border border-slate-200 bg-white text-slate-700"}`}
                  >
                    All
                  </button>
                  {store.categories.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => setSelectedCat(c.id)}
                      className={`rounded-full px-3.5 py-1.5 text-xs font-medium ${selectedCat === c.id ? "bg-brand-600 text-white" : "border border-slate-200 bg-white text-slate-700"}`}
                    >
                      {c.name}
                    </button>
                  ))}
                </div>
                <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
                  <input type="checkbox" checked={vegOnly} onChange={(e) => setVegOnly(e.target.checked)} />
                  Veg only
                </label>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                {filteredItems.map((it) => {
                  const qty = cart[it.id] || 0;
                  return (
                    <div key={it.id} className="flex flex-col justify-between rounded-xl border border-slate-200/80 bg-white p-4 shadow-xs">
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="font-semibold text-slate-900">{it.name}</h3>
                          <span className={`mt-1 inline-flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-sm border ${it.is_veg ? "border-emerald-600" : "border-red-600"}`}>
                            <span className={`h-1.5 w-1.5 rounded-full ${it.is_veg ? "bg-emerald-600" : "bg-red-600"}`} />
                          </span>
                        </div>
                        {it.description && <p className="mt-1 text-xs text-slate-500">{it.description}</p>}
                      </div>
                      <div className="mt-4 flex items-center justify-between">
                        <span className="font-bold text-slate-900">{formatINR(Number(it.price))}</span>
                        {qty === 0 ? (
                          <button
                            type="button"
                            onClick={() => setCart((p) => ({ ...p, [it.id]: 1 }))}
                            className="rounded-lg border border-brand-600 px-3.5 py-1 text-xs font-semibold text-brand-700 hover:bg-brand-50"
                          >
                            + Add
                          </button>
                        ) : (
                          <div className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-2 py-1 text-white">
                            <button type="button" onClick={() => setCart((p) => ({ ...p, [it.id]: Math.max(0, qty - 1) }))}>
                              <Minus className="h-3.5 w-3.5" />
                            </button>
                            <span className="text-xs font-bold">{qty}</span>
                            <button type="button" onClick={() => setCart((p) => ({ ...p, [it.id]: qty + 1 }))}>
                              <Plus className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Checkout Card */}
            <div className="lg:col-span-4">
              <form onSubmit={handleCheckout} className="sticky top-6 space-y-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
                <div className="flex items-center gap-2">
                  <ShoppingBag className="h-5 w-5 text-brand-600" />
                  <h2 className="text-base font-semibold text-slate-900">Your Direct Order</h2>
                </div>

                <div className="flex gap-2 rounded-lg bg-slate-100 p-1 text-xs font-medium">
                  <button
                    type="button"
                    onClick={() => setFulfillment("delivery")}
                    className={`inline-flex flex-1 items-center justify-center gap-1 rounded-md py-1.5 ${fulfillment === "delivery" ? "bg-white text-slate-900 shadow-xs" : "text-slate-600"}`}
                  >
                    <Truck className="h-3.5 w-3.5" /> Delivery
                  </button>
                  <button
                    type="button"
                    onClick={() => setFulfillment("pickup")}
                    className={`inline-flex flex-1 items-center justify-center gap-1 rounded-md py-1.5 ${fulfillment === "pickup" ? "bg-white text-slate-900 shadow-xs" : "text-slate-600"}`}
                  >
                    Pickup
                  </button>
                </div>

                {cartLines.length === 0 ? (
                  <p className="py-6 text-center text-xs text-slate-500">Add dishes from the menu to begin.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 text-xs">
                    {cartLines.map(({ item, qty }) => (
                      <li key={item.id} className="flex items-center justify-between py-2">
                        <span className="font-medium text-slate-800">{qty}× {item.name}</span>
                        <span className="text-slate-600">{formatINR(Number(item.price) * qty)}</span>
                      </li>
                    ))}
                  </ul>
                )}

                <div className="space-y-1.5 border-t border-slate-100 pt-3 text-xs">
                  <div className="flex justify-between text-slate-600"><span>Food Subtotal</span><span>{formatINR(estimates.subtotal)}</span></div>
                  <div className="flex justify-between text-slate-600"><span>GST (5%)</span><span>{formatINR(estimates.gst)}</span></div>
                  <div className="flex justify-between text-emerald-700 font-medium"><span>Fixed DirectDine Fee</span><span>{formatINR(estimates.platform)}</span></div>
                  {fulfillment === "delivery" && (
                    <div className="flex justify-between text-slate-600"><span>Delivery Fee</span><span>{formatINR(estimates.delivery)}</span></div>
                  )}
                  <div className="flex justify-between border-t border-slate-200 pt-2 text-sm font-bold text-slate-900">
                    <span>Est. Total</span>
                    <span>{formatINR(estimates.total)}</span>
                  </div>
                </div>

                <div className="space-y-2.5 border-t border-slate-100 pt-3">
                  <input required value={customerName} onChange={(e) => setCustomerName(e.target.value)} placeholder="Your name" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
                  <input required value={customerPhone} onChange={(e) => setCustomerPhone(e.target.value)} placeholder="Mobile number" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
                  {fulfillment === "delivery" && (
                    <textarea required rows={2} value={deliveryAddress} onChange={(e) => setDeliveryAddress(e.target.value)} placeholder="Delivery address" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
                  )}
                </div>

                <button
                  type="submit"
                  disabled={submitting || cartLines.length === 0}
                  className="w-full rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
                >
                  {submitting ? "Placing Order…" : `Pay ${formatINR(estimates.total)} (Simulated)`}
                </button>
                <p className="text-center text-[10px] text-slate-400">
                  Final totals are always calculated authoritatively on the server. Payment is simulated.
                </p>
              </form>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
