import React, { useEffect, useState } from "react";
import { AlertTriangle, ArrowDownUp, Plus, RefreshCw, X } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { api, getApiErrorMessage } from "../services/api";
import { menuApi } from "../services/menuApi";
import type { MenuItem } from "../types/menu";
import { formatDateTime } from "../utils/format";

interface Ingredient {
  id: string;
  name: string;
  sku: string;
  unit: string;
  current_stock: string;
  reorder_level: string;
  unit_cost: string;
  is_low_stock: boolean;
  is_negative_stock: boolean;
}

interface RecipeRow {
  id: string;
  menu_item_id: string;
  menu_item_name: string;
  ingredient_id: string;
  ingredient_name: string;
  ingredient_unit: string;
  quantity_required: string;
}

interface StockMovement {
  id: string;
  ingredient_name: string;
  ingredient_unit: string;
  movement_type: string;
  quantity_delta: string;
  balance_after: string;
  notes: string | null;
  created_at: string;
}

export function InventoryPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("inventory:write");

  const [tab, setTab] = useState<"stock" | "recipes" | "ledger">("stock");
  const [ingredients, setIngredients] = useState<Ingredient[]>([]);
  const [recipes, setRecipes] = useState<RecipeRow[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [menuItems, setMenuItems] = useState<MenuItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Add ingredient modal
  const [showAdd, setShowAdd] = useState(false);
  const [name, setName] = useState("");
  const [sku, setSku] = useState("");
  const [unit, setUnit] = useState("g");
  const [stock, setStock] = useState("1000");
  const [reorder, setReorder] = useState("250");

  // Adjust stock modal
  const [adjustTarget, setAdjustTarget] = useState<Ingredient | null>(null);
  const [adjType, setAdjType] = useState<"purchase" | "wastage" | "adjustment">("purchase");
  const [adjDelta, setAdjDelta] = useState("");
  const [adjNotes, setAdjNotes] = useState("");

  // Recipe form
  const [recDishId, setRecDishId] = useState("");
  const [recIngId, setRecIngId] = useState("");
  const [recQty, setRecQty] = useState("");

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [ingRes, recRes, movRes, dishRes] = await Promise.all([
        api.get<Ingredient[]>("/inventory/ingredients"),
        api.get<RecipeRow[]>("/inventory/recipes"),
        api.get<StockMovement[]>("/inventory/movements"),
        menuApi.listItems().catch(() => [] as MenuItem[]),
      ]);
      setIngredients(ingRes.data);
      setRecipes(recRes.data);
      setMovements(movRes.data);
      setMenuItems(dishRes);
      if (!recDishId && dishRes.length > 0) setRecDishId(dishRes[0].id);
      if (!recIngId && ingRes.data.length > 0) setRecIngId(ingRes.data[0].id);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const alerts = ingredients.filter((i) => i.is_low_stock || i.is_negative_stock);

  const handleAddIngredient = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/inventory/ingredients", {
        name: name.trim(),
        sku: sku.trim().toUpperCase(),
        unit,
        current_stock: Number(stock),
        reorder_level: Number(reorder),
      });
      setShowAdd(false);
      setName("");
      setSku("");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleAdjustStock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!adjustTarget) return;
    setError(null);
    try {
      await api.post(`/inventory/ingredients/${adjustTarget.id}/adjust`, {
        movement_type: adjType,
        quantity_delta: Number(adjDelta),
        notes: adjNotes.trim() || undefined,
      });
      setAdjustTarget(null);
      setAdjDelta("");
      setAdjNotes("");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleAddRecipe = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/inventory/recipes", {
        menu_item_id: recDishId,
        ingredient_id: recIngId,
        quantity_required: Number(recQty),
      });
      setRecQty("");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Inventory &amp; Recipes</h1>
          <p className="mt-1 text-sm text-slate-500">
            Recipe-based automatic stock deduction for dine-in, takeaway, and direct online orders.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
          {canWrite && (
            <button
              type="button"
              onClick={() => setShowAdd(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
            >
              <Plus className="h-4 w-4" />
              Add Ingredient
            </button>
          )}
        </div>
      </div>

      {alerts.length > 0 && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div>
            <p className="font-semibold">
              {alerts.length} ingredient alert{alerts.length === 1 ? "" : "s"} require attention
            </p>
            <p className="mt-0.5 text-xs">
              {alerts.map((a) => `${a.name} (${Number(a.current_stock)} ${a.unit}${a.is_negative_stock ? " NEGATIVE" : ""})`).join(" · ")}
            </p>
          </div>
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="flex gap-2 border-b border-slate-200">
        {([
          { id: "stock", label: `Ingredients (${ingredients.length})` },
          { id: "recipes", label: `Recipes (${recipes.length})` },
          { id: "ledger", label: `Stock Movements (${movements.length})` },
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
          Loading inventory data…
        </div>
      ) : tab === "stock" ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white">
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-5 py-3">Ingredient</th>
                <th className="px-5 py-3">SKU</th>
                <th className="px-5 py-3">Current Stock</th>
                <th className="px-5 py-3">Reorder Level</th>
                <th className="px-5 py-3">Health</th>
                {canWrite && <th className="px-5 py-3 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ingredients.map((ing) => (
                <tr key={ing.id} className="hover:bg-slate-50/70">
                  <td className="px-5 py-3 font-medium text-slate-900">{ing.name}</td>
                  <td className="px-5 py-3 font-mono text-xs text-slate-500">{ing.sku}</td>
                  <td className={`px-5 py-3 font-semibold ${ing.is_negative_stock ? "text-red-700" : "text-slate-900"}`}>
                    {Number(ing.current_stock).toFixed(1)} {ing.unit}
                  </td>
                  <td className="px-5 py-3 text-xs text-slate-500">
                    {Number(ing.reorder_level).toFixed(1)} {ing.unit}
                  </td>
                  <td className="px-5 py-3">
                    {ing.is_negative_stock ? (
                      <span className="rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-semibold text-red-700">
                        Negative Stock
                      </span>
                    ) : ing.is_low_stock ? (
                      <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                        Low Stock
                      </span>
                    ) : (
                      <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                        Healthy
                      </span>
                    )}
                  </td>
                  {canWrite && (
                    <td className="px-5 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => {
                          setAdjustTarget(ing);
                          setAdjType("purchase");
                          setAdjDelta("");
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <ArrowDownUp className="h-3.5 w-3.5" />
                        Adjust
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : tab === "recipes" ? (
        <div className="space-y-4">
          {canWrite && menuItems.length > 0 && ingredients.length > 0 && (
            <form onSubmit={handleAddRecipe} className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-4">
              <div>
                <label className="block text-xs font-medium text-slate-600">Menu Dish</label>
                <select value={recDishId} onChange={(e) => setRecDishId(e.target.value)} className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs">
                  {menuItems.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Ingredient</label>
                <select value={recIngId} onChange={(e) => setRecIngId(e.target.value)} className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs">
                  {ingredients.map((i) => <option key={i.id} value={i.id}>{i.name} ({i.unit})</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Qty per dish</label>
                <input required type="number" step="0.01" min="0.01" value={recQty} onChange={(e) => setRecQty(e.target.value)} className="mt-1 w-28 rounded-lg border border-slate-300 px-3 py-2 text-xs" />
              </div>
              <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700">
                Save Recipe Link
              </button>
            </form>
          )}
          <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">Dish</th>
                  <th className="px-5 py-3">Ingredient</th>
                  <th className="px-5 py-3">Qty Required</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recipes.map((r) => (
                  <tr key={r.id}>
                    <td className="px-5 py-3 font-medium text-slate-900">{r.menu_item_name}</td>
                    <td className="px-5 py-3 text-slate-600">{r.ingredient_name}</td>
                    <td className="px-5 py-3 font-mono text-xs font-semibold text-slate-800">
                      {Number(r.quantity_required)} {r.ingredient_unit}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-5 py-3">Timestamp</th>
                <th className="px-5 py-3">Ingredient</th>
                <th className="px-5 py-3">Type</th>
                <th className="px-5 py-3">Delta</th>
                <th className="px-5 py-3">Balance After</th>
                <th className="px-5 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {movements.length === 0 ? (
                <tr><td colSpan={6} className="p-8 text-center text-xs text-slate-500">No stock movements recorded yet.</td></tr>
              ) : (
                movements.map((m) => (
                  <tr key={m.id}>
                    <td className="whitespace-nowrap px-5 py-3 text-xs text-slate-500">{formatDateTime(m.created_at)}</td>
                    <td className="px-5 py-3 font-medium text-slate-900">{m.ingredient_name}</td>
                    <td className="px-5 py-3 text-xs capitalize text-slate-600">{m.movement_type.replace("_", " ")}</td>
                    <td className={`px-5 py-3 font-mono text-xs font-semibold ${Number(m.quantity_delta) < 0 ? "text-red-700" : "text-emerald-700"}`}>
                      {Number(m.quantity_delta) > 0 ? "+" : ""}{Number(m.quantity_delta)} {m.ingredient_unit}
                    </td>
                    <td className="px-5 py-3 font-mono text-xs text-slate-700">{Number(m.balance_after)} {m.ingredient_unit}</td>
                    <td className="px-5 py-3 text-xs text-slate-500">{m.notes || "—"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">Add Ingredient</h2>
              <button type="button" onClick={() => setShowAdd(false)} className="rounded p-1 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
            </div>
            <form onSubmit={handleAddIngredient} className="mt-4 space-y-3">
              <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Ingredient name" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              <div className="grid grid-cols-2 gap-3">
                <input required value={sku} onChange={(e) => setSku(e.target.value)} placeholder="SKU (e.g. ING-GHEE)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <select value={unit} onChange={(e) => setUnit(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                  <option value="g">g</option><option value="kg">kg</option><option value="ml">ml</option><option value="l">l</option><option value="pcs">pcs</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input type="number" step="0.01" value={stock} onChange={(e) => setStock(e.target.value)} placeholder="Opening stock" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input type="number" step="0.01" value={reorder} onChange={(e) => setReorder(e.target.value)} placeholder="Reorder level" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAdd(false)} className="rounded-lg border border-slate-200 px-4 py-2 text-sm">Cancel</button>
                <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {adjustTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900">Adjust Stock — {adjustTarget.name}</h2>
              <button type="button" onClick={() => setAdjustTarget(null)} className="rounded p-1 text-slate-400 hover:bg-slate-100"><X className="h-5 w-5" /></button>
            </div>
            <form onSubmit={handleAdjustStock} className="mt-4 space-y-3">
              <select value={adjType} onChange={(e) => setAdjType(e.target.value as "purchase" | "wastage" | "adjustment")} className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                <option value="purchase">Purchase / Restock (+)</option>
                <option value="wastage">Wastage (−)</option>
                <option value="adjustment">Manual Correction (+/-)</option>
              </select>
              <input required type="number" step="0.01" value={adjDelta} onChange={(e) => setAdjDelta(e.target.value)} placeholder={`Quantity (${adjustTarget.unit})`} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              <input value={adjNotes} onChange={(e) => setAdjNotes(e.target.value)} placeholder="Notes (supplier, invoice, reason)" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setAdjustTarget(null)} className="rounded-lg border border-slate-200 px-4 py-2 text-sm">Cancel</button>
                <button type="submit" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white">Apply</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
