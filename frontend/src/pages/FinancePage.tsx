import React, { useEffect, useState } from "react";
import { AlertOctagon, BarChart3, CheckCircle2, FileSpreadsheet, RefreshCw, Upload } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { api, getApiErrorMessage } from "../services/api";
import { formatDateTime, formatINR } from "../utils/format";

interface SettlementLine {
  id: string;
  order_reference: string;
  channel: string;
  line_type: string;
  expected_amount: string;
  received_amount: string;
  refund_amount: string;
  refund_reference: string | null;
  discrepancy_amount: string;
  status: string;
  notes: string | null;
}

interface Settlement {
  id: string;
  file_name: string;
  expected_total: string;
  received_total: string;
  discrepancy_total: string;
  total_lines: number;
  exception_count: number;
  duplicate_refund_count: number;
  status: string;
  created_at: string;
  lines: SettlementLine[];
}

interface RefundRow {
  id: string;
  order_reference: string;
  refund_reference: string;
  amount: string;
  reason: string | null;
  is_duplicate: boolean;
  status: string;
  created_at: string;
}

interface ReportsSummary {
  kpis: {
    total_orders: number;
    paid_bills: number;
    gross_sales: string;
    tax_collected: string;
    settlement_exceptions: number;
  };
  sales_by_channel: { channel: string; orders: number; revenue: string }[];
  popular_dishes: { name: string; quantity: number; revenue: string }[];
  payment_summary: { method: string; transactions: number; amount: string }[];
  inventory_summary: {
    total_ingredients: number;
    low_stock_count: number;
    negative_stock_count: number;
  };
}

export function FinancePage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("finance:write");
  const canReports = hasPermission("reports:read");

  const [tab, setTab] = useState<"reconcile" | "reports" | "refunds">("reconcile");
  const [settlements, setSettlements] = useState<Settlement[]>([]);
  const [exceptions, setExceptions] = useState<SettlementLine[]>([]);
  const [refunds, setRefunds] = useState<RefundRow[]>([]);
  const [reports, setReports] = useState<ReportsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sRes, eRes, rRes, repRes] = await Promise.all([
        api.get<Settlement[]>("/finance/settlements"),
        api.get<SettlementLine[]>("/finance/exceptions"),
        api.get<RefundRow[]>("/finance/refunds"),
        canReports ? api.get<ReportsSummary>("/finance/reports/summary") : Promise.resolve({ data: null }),
      ]);
      setSettlements(sRes.data);
      setExceptions(eRes.data);
      setRefunds(rRes.data);
      setReports(repRes.data);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const uploadCsvFile = async (file: File) => {
    setUploading(true);
    setError(null);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post<Settlement>("/finance/settlements/import", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setMessage(
        data.exception_count > 0
          ? `Imported ${data.file_name}: ${data.exception_count} exception(s) found (discrepancy ${formatINR(Number(data.discrepancy_total))}, ${data.duplicate_refund_count} duplicate refund).`
          : `Imported ${data.file_name}: All lines reconciled cleanly.`
      );
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      void uploadCsvFile(file);
      e.target.value = "";
    }
  };

  const handleLoadPrdSample = () => {
    const csv = [
      "order_reference,channel,line_type,expected_amount,received_amount,fee_deducted,refund_amount,refund_reference,notes",
      "ORD-1001,dine_in,payout,1743.00,1743.00,0.00,0.00,,Table 7 matched settlement",
      "DIR-1002,direct_online,payout,761.00,698.00,63.00,0.00,,Unexplained payout shortfall",
      "ORD-1003,direct_online,refund,0.00,0.00,0.00,180.00,REF-9001,Missing dessert refund",
      "ORD-1003,direct_online,refund,0.00,0.00,0.00,180.00,REF-9001,Duplicate refund entry",
    ].join("\n");
    const file = new File([csv], "sample_settlement_prd.csv", { type: "text/csv" });
    void uploadCsvFile(file);
  };

  const maxChannelRev = Math.max(
    1,
    ...(reports?.sales_by_channel.map((c) => Number(c.revenue)) || [1])
  );
  const maxDishQty = Math.max(
    1,
    ...(reports?.popular_dishes.map((d) => d.quantity) || [1])
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Finance, Reconciliation &amp; Reports</h1>
          <p className="mt-1 text-sm text-slate-500">
            Import settlement CSVs, catch payout discrepancies and duplicate refunds, and track daily sales.
          </p>
        </div>
        <button
          type="button"
          onClick={loadAll}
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
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          {message}
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-200">
        {([
          { id: "reconcile", label: `Reconciliation (${exceptions.length} exceptions)` },
          { id: "reports", label: "Daily Reports" },
          { id: "refunds", label: `Refunds (${refunds.length})` },
        ] as const).map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`border-b-2 px-4 py-2.5 text-sm font-medium transition ${
              tab === t.id
                ? "border-brand-600 text-brand-700"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Loading financial records…
        </div>
      ) : tab === "reconcile" ? (
        <div className="space-y-6">
          {canWrite && (
            <div className="flex flex-col gap-3 rounded-xl border border-dashed border-slate-300 bg-white p-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                  <FileSpreadsheet className="h-5 w-5" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900">Import Settlement CSV</p>
                  <p className="text-xs text-slate-500">
                    Columns: order_reference, channel, line_type, expected_amount, received_amount, refund_amount, refund_reference
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={uploading}
                  onClick={handleLoadPrdSample}
                  className="rounded-lg border border-brand-200 bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-700 hover:bg-brand-100 disabled:opacity-50"
                >
                  Run PRD Sample (₹63 + Dup Refund)
                </button>
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700">
                  <Upload className="h-3.5 w-3.5" />
                  {uploading ? "Importing…" : "Upload CSV"}
                  <input type="file" accept=".csv,text/csv" onChange={handleFileChange} className="hidden" />
                </label>
              </div>
            </div>
          )}

          {/* Exception Dashboard */}
          <div className="overflow-hidden rounded-xl border border-slate-200/80 bg-white">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
              <h2 className="inline-flex items-center gap-2 text-sm font-semibold text-slate-900">
                <AlertOctagon className="h-4 w-4 text-red-600" />
                Exception Dashboard ({exceptions.length})
              </h2>
            </div>
            {exceptions.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                <CheckCircle2 className="mx-auto mb-2 h-6 w-6 text-emerald-500" />
                No settlement discrepancies or duplicate refunds flagged.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[680px] text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Order Ref</th>
                      <th className="px-5 py-3">Issue</th>
                      <th className="px-5 py-3">Expected</th>
                      <th className="px-5 py-3">Received / Refund</th>
                      <th className="px-5 py-3">Discrepancy</th>
                      <th className="px-5 py-3">Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {exceptions.map((ex) => (
                      <tr key={ex.id} className="hover:bg-red-50/30">
                        <td className="px-5 py-3 font-mono text-xs font-semibold text-slate-900">
                          {ex.order_reference}
                        </td>
                        <td className="px-5 py-3">
                          <span className="rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-semibold capitalize text-red-700">
                            {ex.status.replace("_", " ")}
                          </span>
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-700">
                          {formatINR(Number(ex.expected_amount))}
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-700">
                          {ex.line_type === "refund"
                            ? formatINR(Number(ex.refund_amount))
                            : formatINR(Number(ex.received_amount))}
                        </td>
                        <td className="px-5 py-3 font-semibold text-red-700">
                          {formatINR(Number(ex.discrepancy_amount))}
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-500">{ex.notes || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Settlement Imports History */}
          <div className="overflow-hidden rounded-xl border border-slate-200/80 bg-white">
            <div className="border-b border-slate-100 px-5 py-3.5">
              <h2 className="text-sm font-semibold text-slate-900">Imported Settlement Batches</h2>
            </div>
            {settlements.length === 0 ? (
              <p className="p-8 text-center text-xs text-slate-500">No CSV settlements uploaded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-5 py-3">File</th>
                      <th className="px-5 py-3">Expected</th>
                      <th className="px-5 py-3">Received</th>
                      <th className="px-5 py-3">Discrepancy</th>
                      <th className="px-5 py-3">Status</th>
                      <th className="px-5 py-3">Uploaded</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {settlements.map((s) => (
                      <tr key={s.id}>
                        <td className="px-5 py-3 font-medium text-slate-900">{s.file_name}</td>
                        <td className="px-5 py-3 text-xs">{formatINR(Number(s.expected_total))}</td>
                        <td className="px-5 py-3 text-xs">{formatINR(Number(s.received_total))}</td>
                        <td className="px-5 py-3 font-semibold text-red-700">{formatINR(Number(s.discrepancy_total))}</td>
                        <td className="px-5 py-3">
                          <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${s.status === "reconciled" ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}`}>
                            {s.status.replace("_", " ")}
                          </span>
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(s.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : tab === "reports" ? (
        !reports ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            Reports require <code>reports:read</code> permission.
          </div>
        ) : (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: "Gross Sales", value: formatINR(Number(reports.kpis.gross_sales)) },
                { label: "GST Collected", value: formatINR(Number(reports.kpis.tax_collected)) },
                { label: "Total Orders", value: String(reports.kpis.total_orders) },
                { label: "Paid Bills", value: String(reports.kpis.paid_bills) },
              ].map((kpi) => (
                <div key={kpi.label} className="rounded-xl border border-slate-200/80 bg-white p-5">
                  <p className="text-xs font-medium uppercase text-slate-500">{kpi.label}</p>
                  <p className="mt-2 text-2xl font-bold text-slate-900">{kpi.value}</p>
                </div>
              ))}
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-200/80 bg-white p-5">
                <h2 className="inline-flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <BarChart3 className="h-4 w-4 text-brand-600" />
                  Sales by Channel
                </h2>
                <div className="mt-4 space-y-3">
                  {reports.sales_by_channel.length === 0 ? (
                    <p className="text-xs text-slate-500">No orders recorded yet.</p>
                  ) : (
                    reports.sales_by_channel.map((ch) => (
                      <div key={ch.channel}>
                        <div className="flex justify-between text-xs font-medium text-slate-700">
                          <span className="capitalize">{ch.channel.replace("_", " ")} ({ch.orders} orders)</span>
                          <span>{formatINR(Number(ch.revenue))}</span>
                        </div>
                        <div className="mt-1 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                          <div
                            className="h-full rounded-full bg-brand-600"
                            style={{ width: `${Math.max(4, (Number(ch.revenue) / maxChannelRev) * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div className="rounded-xl border border-slate-200/80 bg-white p-5">
                <h2 className="text-sm font-semibold text-slate-900">Popular Dishes</h2>
                <div className="mt-4 space-y-3">
                  {reports.popular_dishes.length === 0 ? (
                    <p className="text-xs text-slate-500">No dish sales yet.</p>
                  ) : (
                    reports.popular_dishes.map((d) => (
                      <div key={d.name}>
                        <div className="flex justify-between text-xs font-medium text-slate-700">
                          <span>{d.name} ({d.quantity} sold)</span>
                          <span>{formatINR(Number(d.revenue))}</span>
                        </div>
                        <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                          <div
                            className="h-full rounded-full bg-slate-900"
                            style={{ width: `${Math.max(6, (d.quantity / maxDishQty) * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-200/80 bg-white p-5">
                <h2 className="text-sm font-semibold text-slate-900">Payment Summary (Simulated)</h2>
                <ul className="mt-3 divide-y divide-slate-100 text-sm">
                  {reports.payment_summary.length === 0 ? (
                    <li className="py-4 text-xs text-slate-500">No confirmed payments yet.</li>
                  ) : (
                    reports.payment_summary.map((p) => (
                      <li key={p.method} className="flex justify-between py-2.5">
                        <span className="capitalize text-slate-700">{p.method.replace("_", " ")} ({p.transactions} txns)</span>
                        <span className="font-semibold text-slate-900">{formatINR(Number(p.amount))}</span>
                      </li>
                    ))
                  )}
                </ul>
              </div>
              <div className="rounded-xl border border-slate-200/80 bg-white p-5">
                <h2 className="text-sm font-semibold text-slate-900">Inventory Health</h2>
                <dl className="mt-3 space-y-2.5 text-sm">
                  <div className="flex justify-between"><dt className="text-slate-600">Total Ingredients</dt><dd className="font-semibold">{reports.inventory_summary.total_ingredients}</dd></div>
                  <div className="flex justify-between"><dt className="text-amber-700">Low-Stock Alerts</dt><dd className="font-semibold text-amber-700">{reports.inventory_summary.low_stock_count}</dd></div>
                  <div className="flex justify-between"><dt className="text-red-700">Negative Stock</dt><dd className="font-semibold text-red-700">{reports.inventory_summary.negative_stock_count}</dd></div>
                </dl>
              </div>
            </div>
          </div>
        )
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-5 py-3">Order Ref</th>
                <th className="px-5 py-3">Refund Ref</th>
                <th className="px-5 py-3">Amount</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3">Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {refunds.length === 0 ? (
                <tr><td colSpan={5} className="p-8 text-center text-xs text-slate-500">No refunds recorded yet.</td></tr>
              ) : (
                refunds.map((r) => (
                  <tr key={r.id}>
                    <td className="px-5 py-3 font-mono text-xs font-semibold">{r.order_reference}</td>
                    <td className="px-5 py-3 font-mono text-xs">{r.refund_reference}</td>
                    <td className="px-5 py-3 font-semibold">{formatINR(Number(r.amount))}</td>
                    <td className="px-5 py-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${r.is_duplicate ? "bg-red-100 text-red-700" : "bg-emerald-50 text-emerald-700"}`}>
                        {r.is_duplicate ? "Duplicate Flagged" : "Recorded"}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-xs text-slate-500">{r.reason || "—"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
