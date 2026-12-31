import { useEffect, useState } from "react";
import { Banknote, CheckCircle2, CreditCard, Lock, Receipt, RefreshCw, Scissors, Smartphone } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { api, getApiErrorMessage } from "../services/api";
import { orderApi } from "../services/orderApi";
import type { Order } from "../types/order";
import { formatDateTime, formatINR } from "../utils/format";

interface BillItem {
  id: string;
  name: string;
  quantity: number;
  unit_price: string;
  modifiers_total: string;
  line_subtotal: string;
  gst_rate: string;
  cgst_amount: string;
  sgst_amount: string;
  line_total: string;
}

interface BillPayment {
  id: string;
  method: string;
  amount: string;
  reference: string | null;
  status: string;
  is_simulated: boolean;
  paid_at: string;
}

interface Bill {
  id: string;
  bill_number: string;
  order_id: string;
  order_number: string;
  channel: string;
  table_label: string;
  status: "open" | "partially_paid" | "paid" | "void" | string;
  subtotal: string;
  discount_type: string;
  discount_value: string;
  discount_amount: string;
  discount_reason: string | null;
  taxable_amount: string;
  cgst_amount: string;
  sgst_amount: string;
  tax_amount: string;
  platform_fee: string;
  delivery_fee: string;
  total_amount: string;
  paid_amount: string;
  balance_due: string;
  finalized_at: string | null;
  created_at: string;
  items: BillItem[];
  payments: BillPayment[];
}

export function BillingPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("billing:write");
  const canDiscount = hasPermission("billing:discount");

  const [orders, setOrders] = useState<Order[]>([]);
  const [bills, setBills] = useState<Bill[]>([]);
  const [selectedBillId, setSelectedBillId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  // Discount controls
  const [discountType, setDiscountType] = useState<"none" | "percent" | "flat">("percent");
  const [discountValue, setDiscountValue] = useState("0");
  const [discountReason, setDiscountReason] = useState("");

  // Split preview
  const [splitWays, setSplitWays] = useState(2);
  const [splitShares, setSplitShares] = useState<string[]>([]);

  // Payment input
  const [payMethod, setPayMethod] = useState<"cash" | "upi" | "card_simulated">("upi");
  const [payAmount, setPayAmount] = useState("");
  const [payRef, setPayRef] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const selectedBill = bills.find((b) => b.id === selectedBillId) || null;

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [billsRes, ordersRes] = await Promise.all([
        api.get<Bill[]>("/billing/bills"),
        orderApi.list({ active_only: true }),
      ]);
      setBills(billsRes.data);
      setOrders(ordersRes);
      if (selectedBillId) {
        const refreshed = billsRes.data.find((b) => b.id === selectedBillId);
        if (refreshed) setPayAmount(refreshed.balance_due);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  useEffect(() => {
    if (selectedBill) {
      setPayAmount(selectedBill.balance_due);
      setSplitShares([]);
    }
  }, [selectedBill?.id, selectedBill?.balance_due]);

  const unbilledOrders = orders.filter((o) => !bills.some((b) => b.order_id === o.id));

  const handleGenerateBill = async (orderId: string) => {
    setError(null);
    setMessage(null);
    try {
      const { data } = await api.post<Bill>(`/billing/bills/from-order/${orderId}`);
      await loadData();
      setSelectedBillId(data.id);
      setPayAmount(data.balance_due);
      setMessage(`Invoice ${data.bill_number} generated.`);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleApplyDiscount = async () => {
    if (!selectedBill) return;
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const { data } = await api.patch<Bill>(`/billing/bills/${selectedBill.id}/discount`, {
        discount_type: discountType,
        discount_value: Number(discountValue) || 0,
        reason: discountReason.trim() || undefined,
      });
      setBills((prev) => prev.map((b) => (b.id === data.id ? data : b)));
      setMessage(`Discount updated. New total: ${formatINR(Number(data.total_amount))}`);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handlePreviewSplit = async (ways: number) => {
    setSplitWays(ways);
    if (!selectedBill) return;
    try {
      const { data } = await api.get<{ shares: string[] }>(`/billing/bills/${selectedBill.id}/split-preview`, {
        params: { ways },
      });
      setSplitShares(data.shares);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleRecordPayment = async (amountOverride?: string) => {
    if (!selectedBill) return;
    const amt = Number(amountOverride ?? payAmount);
    if (!amt || amt <= 0) {
      setError("Enter a valid positive payment amount.");
      return;
    }
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const { data } = await api.post<Bill>(`/billing/bills/${selectedBill.id}/payments`, {
        method: payMethod,
        amount: amt,
        reference: payRef.trim() || undefined,
      });
      setBills((prev) => prev.map((b) => (b.id === data.id ? data : b)));
      setPayRef("");
      setMessage(
        data.status === "paid"
          ? `Bill ${data.bill_number} fully paid (simulated) and locked.`
          : `Simulated ${payMethod.toUpperCase()} payment of ${formatINR(amt)} recorded.`
      );
      await loadData();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">POS &amp; GST Billing</h1>
          <p className="mt-1 text-sm text-slate-500">
            CGST/SGST tax invoices, authorized discounts, exact paisa split bills, and simulated Cash/UPI payments.
          </p>
        </div>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-1.5 self-start rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 sm:self-auto"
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
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          {message}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Loading bills and active orders…
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left Queue */}
          <div className="space-y-5 lg:col-span-5">
            {unbilledOrders.length > 0 && (
              <div className="rounded-xl border border-slate-200/80 bg-white p-4">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Ready to Bill ({unbilledOrders.length})
                </h2>
                <ul className="mt-3 space-y-2">
                  {unbilledOrders.map((order) => (
                    <li
                      key={order.id}
                      className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 px-3 py-2.5 text-sm"
                    >
                      <div>
                        <p className="font-mono text-xs font-semibold text-slate-900">
                          {order.order_number} · {order.table_display_name || order.channel}
                        </p>
                        <p className="text-xs text-slate-500">
                          {order.items.length} line(s) · {formatINR(Number(order.total_amount))}
                        </p>
                      </div>
                      {canWrite && (
                        <button
                          type="button"
                          onClick={() => handleGenerateBill(order.id)}
                          className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                        >
                          Generate Bill
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="rounded-xl border border-slate-200/80 bg-white p-4">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Invoices ({bills.length})
              </h2>
              {bills.length === 0 ? (
                <p className="mt-4 text-center text-xs text-slate-500">No invoices generated yet.</p>
              ) : (
                <ul className="mt-3 space-y-2">
                  {bills.map((bill) => {
                    const active = bill.id === selectedBillId;
                    return (
                      <li key={bill.id}>
                        <button
                          type="button"
                          onClick={() => setSelectedBillId(bill.id)}
                          className={`w-full rounded-lg border p-3 text-left text-sm transition ${
                            active
                              ? "border-brand-600 bg-brand-50/60"
                              : "border-slate-200 hover:border-slate-300"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono text-xs font-bold text-slate-900">
                              {bill.bill_number}
                            </span>
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                                bill.status === "paid"
                                  ? "bg-emerald-100 text-emerald-700"
                                  : bill.status === "partially_paid"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-slate-100 text-slate-700"
                              }`}
                            >
                              {bill.status.replace("_", " ")}
                            </span>
                          </div>
                          <div className="mt-1 flex items-center justify-between text-xs text-slate-500">
                            <span>{bill.table_label}</span>
                            <span className="font-semibold text-slate-900">
                              {formatINR(Number(bill.total_amount))}
                            </span>
                          </div>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          </div>

          {/* Right Invoice + Payment Panel */}
          <div className="lg:col-span-7">
            {!selectedBill ? (
              <div className="flex min-h-[280px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
                <Receipt className="h-10 w-10 text-slate-300" />
                <p className="mt-3 text-sm font-medium text-slate-700">Select an invoice or generate one from an active order</p>
              </div>
            ) : (
              <div className="rounded-xl border border-slate-200/80 bg-white shadow-xs">
                <div className="flex items-start justify-between border-b border-slate-100 p-5">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-lg font-bold text-slate-900">{selectedBill.bill_number}</span>
                      {selectedBill.status === "paid" && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                          <Lock className="h-3 w-3" /> Paid &amp; Locked
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {selectedBill.table_label} · Order {selectedBill.order_number} · {formatDateTime(selectedBill.created_at)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-[11px] uppercase text-slate-400">Balance Due</p>
                    <p className="text-2xl font-bold text-slate-900">
                      {formatINR(Number(selectedBill.balance_due))}
                    </p>
                  </div>
                </div>

                {/* Line Items */}
                <div className="overflow-x-auto px-5 pt-4">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-100 text-[11px] uppercase text-slate-400">
                      <tr>
                        <th className="py-2">Item</th>
                        <th className="py-2 text-center">Qty</th>
                        <th className="py-2 text-right">Subtotal</th>
                        <th className="py-2 text-right">GST</th>
                        <th className="py-2 text-right">Line Total</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {selectedBill.items.map((it) => (
                        <tr key={it.id}>
                          <td className="py-2.5 font-medium text-slate-800">{it.name}</td>
                          <td className="py-2.5 text-center text-slate-600">{it.quantity}</td>
                          <td className="py-2.5 text-right text-slate-600">{formatINR(Number(it.line_subtotal))}</td>
                          <td className="py-2.5 text-right text-slate-500">
                            {Number(it.gst_rate)}%
                          </td>
                          <td className="py-2.5 text-right font-semibold text-slate-900">
                            {formatINR(Number(it.line_total))}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Totals Breakdown */}
                <div className="mx-5 mt-4 space-y-1.5 rounded-xl bg-slate-50 p-4 text-sm">
                  <div className="flex justify-between text-slate-600">
                    <span>Subtotal</span>
                    <span>{formatINR(Number(selectedBill.subtotal))}</span>
                  </div>
                  {Number(selectedBill.discount_amount) > 0 && (
                    <div className="flex justify-between text-emerald-700">
                      <span>Discount ({selectedBill.discount_type})</span>
                      <span>−{formatINR(Number(selectedBill.discount_amount))}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-slate-600">
                    <span>CGST</span>
                    <span>{formatINR(Number(selectedBill.cgst_amount))}</span>
                  </div>
                  <div className="flex justify-between text-slate-600">
                    <span>SGST</span>
                    <span>{formatINR(Number(selectedBill.sgst_amount))}</span>
                  </div>
                  {Number(selectedBill.platform_fee) > 0 && (
                    <div className="flex justify-between text-slate-600">
                      <span>DirectDine Fixed Fee</span>
                      <span>{formatINR(Number(selectedBill.platform_fee))}</span>
                    </div>
                  )}
                  {Number(selectedBill.delivery_fee) > 0 && (
                    <div className="flex justify-between text-slate-600">
                      <span>Delivery Fee</span>
                      <span>{formatINR(Number(selectedBill.delivery_fee))}</span>
                    </div>
                  )}
                  <div className="flex justify-between border-t border-slate-200 pt-2 text-base font-bold text-slate-900">
                    <span>Grand Total</span>
                    <span>{formatINR(Number(selectedBill.total_amount))}</span>
                  </div>
                  <div className="flex justify-between text-xs text-slate-500">
                    <span>Paid so far</span>
                    <span>{formatINR(Number(selectedBill.paid_amount))}</span>
                  </div>
                </div>

                {/* Discount & Split & Payment Controls (only while unlocked) */}
                {selectedBill.status !== "paid" && canWrite && (
                  <div className="space-y-5 p-5">
                    {canDiscount && (
                      <div className="rounded-lg border border-slate-200 p-4">
                        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                          Apply Authorized Discount
                        </p>
                        <div className="mt-2.5 flex flex-wrap gap-2">
                          <select
                            value={discountType}
                            onChange={(e) => setDiscountType(e.target.value as "none" | "percent" | "flat")}
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                          >
                            <option value="percent">% Off</option>
                            <option value="flat">Flat INR</option>
                            <option value="none">Remove</option>
                          </select>
                          <input
                            type="number"
                            min="0"
                            step="0.01"
                            value={discountValue}
                            onChange={(e) => setDiscountValue(e.target.value)}
                            className="w-24 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                          />
                          <input
                            value={discountReason}
                            onChange={(e) => setDiscountReason(e.target.value)}
                            placeholder="Reason"
                            className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                          />
                          <button
                            type="button"
                            disabled={submitting}
                            onClick={handleApplyDiscount}
                            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-50"
                          >
                            Apply
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Split Bill Preview */}
                    <div className="rounded-lg border border-slate-200 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                          <Scissors className="h-3.5 w-3.5" />
                          Split Bill Calculator
                        </span>
                        <div className="flex items-center gap-1.5">
                          {[2, 3, 4, 5].map((n) => (
                            <button
                              key={n}
                              type="button"
                              onClick={() => handlePreviewSplit(n)}
                              className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                                splitWays === n && splitShares.length > 0
                                  ? "bg-slate-900 text-white"
                                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                              }`}
                            >
                              {n} ways
                            </button>
                          ))}
                        </div>
                      </div>
                      {splitShares.length > 0 && (
                        <div className="mt-3 flex flex-wrap gap-2">
                          {splitShares.map((s, idx) => (
                            <button
                              key={idx}
                              type="button"
                              onClick={() => setPayAmount(s)}
                              className="rounded-lg border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-800 hover:bg-brand-100"
                            >
                              Guest {idx + 1}: {formatINR(Number(s))}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Simulated Payment Recording */}
                    <div className="rounded-lg border border-slate-200 p-4">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Record Simulated Payment
                      </p>
                      <div className="mt-2.5 grid gap-2 sm:grid-cols-3">
                        {[
                          { key: "upi", label: "UPI (Sim)", icon: Smartphone },
                          { key: "cash", label: "Cash", icon: Banknote },
                          { key: "card_simulated", label: "Card (Sim)", icon: CreditCard },
                        ].map((m) => (
                          <button
                            key={m.key}
                            type="button"
                            onClick={() => setPayMethod(m.key as "cash" | "upi" | "card_simulated")}
                            className={`inline-flex items-center justify-center gap-1.5 rounded-lg border py-2 text-xs font-medium ${
                              payMethod === m.key
                                ? "border-brand-600 bg-brand-50 text-brand-800"
                                : "border-slate-200 text-slate-600"
                            }`}
                          >
                            <m.icon className="h-3.5 w-3.5" />
                            {m.label}
                          </button>
                        ))}
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2">
                        <input
                          type="number"
                          step="0.01"
                          value={payAmount}
                          onChange={(e) => setPayAmount(e.target.value)}
                          placeholder="Amount INR"
                          className="w-36 rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold"
                        />
                        <input
                          value={payRef}
                          onChange={(e) => setPayRef(e.target.value)}
                          placeholder="Reference (optional)"
                          className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs"
                        />
                        <button
                          type="button"
                          disabled={submitting}
                          onClick={() => handleRecordPayment()}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                        >
                          <CheckCircle2 className="h-4 w-4" />
                          Record Payment
                        </button>
                      </div>
                      <p className="mt-2 text-[11px] text-slate-400">
                        Payments are simulated locally for student demonstration — no live payment gateway is charged.
                      </p>
                    </div>
                  </div>
                )}

                {/* Payment History */}
                {selectedBill.payments.length > 0 && (
                  <div className="border-t border-slate-100 p-5">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Recorded Payments
                    </p>
                    <ul className="mt-2 divide-y divide-slate-100 text-xs">
                      {selectedBill.payments.map((p) => (
                        <li key={p.id} className="flex items-center justify-between py-2">
                          <span className="font-medium uppercase text-slate-700">
                            {p.method.replace("_", " ")}{" "}
                            <span className="ml-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500">
                              Simulated
                            </span>
                            {p.reference ? ` · ${p.reference}` : ""}
                          </span>
                          <span className="font-semibold text-emerald-700">{formatINR(Number(p.amount))}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
