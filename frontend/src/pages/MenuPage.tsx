import React, { useEffect, useMemo, useState } from "react";
import {
  History,
  Pencil,
  Plus,
  Search,
  SlidersHorizontal,
  Trash2,
  X,
} from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { getApiErrorMessage } from "../services/api";
import { menuApi } from "../services/menuApi";
import type { MenuCategory, MenuItem, MenuItemVersion } from "../types/menu";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { TableSkeleton } from "../components/LoadingSkeleton";
import { formatDateTime, formatINR } from "../utils/format";

const STATIONS = [
  { value: "main_kitchen", label: "Main Kitchen" },
  { value: "tandoor", label: "Tandoor" },
  { value: "bar", label: "Beverages / Bar" },
  { value: "dessert", label: "Dessert Counter" },
];

export function MenuPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("menu:write");

  const [categories, setCategories] = useState<MenuCategory[]>([]);
  const [items, setItems] = useState<MenuItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [search, setSearch] = useState("");
  const [vegFilter, setVegFilter] = useState<"all" | "veg" | "nonveg">("all");

  // Category modal
  const [catModalOpen, setCatModalOpen] = useState(false);
  const [editingCat, setEditingCat] = useState<MenuCategory | null>(null);
  const [catName, setCatName] = useState("");
  const [catDesc, setCatDesc] = useState("");
  const [catOrder, setCatOrder] = useState("1");
  const [catSaving, setCatSaving] = useState(false);
  const [catError, setCatError] = useState<string | null>(null);

  // Item modal
  const [itemModalOpen, setItemModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<MenuItem | null>(null);
  const [itemCategoryId, setItemCategoryId] = useState("");
  const [itemName, setItemName] = useState("");
  const [itemDesc, setItemDesc] = useState("");
  const [itemPrice, setItemPrice] = useState("");
  const [itemGst, setItemGst] = useState("5.00");
  const [itemIsVeg, setItemIsVeg] = useState(true);
  const [itemStation, setItemStation] = useState("main_kitchen");
  const [changeReason, setChangeReason] = useState("");
  const [itemSaving, setItemSaving] = useState(false);
  const [itemError, setItemError] = useState<string | null>(null);

  // Modifiers modal
  const [modItem, setModItem] = useState<MenuItem | null>(null);
  const [modName, setModName] = useState("");
  const [modGroup, setModGroup] = useState("Add-ons");
  const [modPrice, setModPrice] = useState("0");
  const [modSaving, setModSaving] = useState(false);

  // Versions modal
  const [versionItem, setVersionItem] = useState<MenuItem | null>(null);
  const [versions, setVersions] = useState<MenuItemVersion[]>([]);
  const [versionsLoading, setVersionsLoading] = useState(false);

  // Delete confirm
  const [deleteTarget, setDeleteTarget] = useState<
    { type: "category"; id: string; name: string } | { type: "item"; id: string; name: string } | null
  >(null);
  const [deleting, setDeleting] = useState(false);

  const loadMenu = async () => {
    setLoading(true);
    setError(null);
    try {
      const [cats, menuItems] = await Promise.all([menuApi.listCategories(), menuApi.listItems()]);
      setCategories(cats);
      setItems(menuItems);
      if (!itemCategoryId && cats.length > 0) {
        setItemCategoryId(cats[0].id);
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadMenu();
  }, []);

  const filteredItems = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((item) => {
      const matchesCat = selectedCategory === "all" || item.category_id === selectedCategory;
      const matchesVeg =
        vegFilter === "all" || (vegFilter === "veg" ? item.is_veg : !item.is_veg);
      const matchesSearch =
        !q ||
        item.name.toLowerCase().includes(q) ||
        (item.description || "").toLowerCase().includes(q) ||
        item.category_name.toLowerCase().includes(q);
      return matchesCat && matchesVeg && matchesSearch;
    });
  }, [items, selectedCategory, vegFilter, search]);

  const openCreateCategory = () => {
    setEditingCat(null);
    setCatName("");
    setCatDesc("");
    setCatOrder(String(categories.length + 1));
    setCatError(null);
    setCatModalOpen(true);
  };

  const openEditCategory = (cat: MenuCategory) => {
    setEditingCat(cat);
    setCatName(cat.name);
    setCatDesc(cat.description || "");
    setCatOrder(String(cat.display_order));
    setCatError(null);
    setCatModalOpen(true);
  };

  const handleSaveCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setCatSaving(true);
    setCatError(null);
    try {
      if (editingCat) {
        await menuApi.updateCategory(editingCat.id, {
          name: catName.trim(),
          description: catDesc.trim() || undefined,
          display_order: Number(catOrder) || 0,
        });
      } else {
        await menuApi.createCategory({
          name: catName.trim(),
          description: catDesc.trim() || undefined,
          display_order: Number(catOrder) || 0,
        });
      }
      setCatModalOpen(false);
      await loadMenu();
    } catch (err) {
      setCatError(getApiErrorMessage(err));
    } finally {
      setCatSaving(false);
    }
  };

  const openCreateItem = () => {
    setEditingItem(null);
    setItemCategoryId(selectedCategory !== "all" ? selectedCategory : categories[0]?.id || "");
    setItemName("");
    setItemDesc("");
    setItemPrice("");
    setItemGst("5.00");
    setItemIsVeg(true);
    setItemStation("main_kitchen");
    setChangeReason("");
    setItemError(null);
    setItemModalOpen(true);
  };

  const openEditItem = (item: MenuItem) => {
    setEditingItem(item);
    setItemCategoryId(item.category_id);
    setItemName(item.name);
    setItemDesc(item.description || "");
    setItemPrice(String(item.price));
    setItemGst(String(item.gst_rate));
    setItemIsVeg(item.is_veg);
    setItemStation(item.station);
    setChangeReason("");
    setItemError(null);
    setItemModalOpen(true);
  };

  const handleSaveItem = async (e: React.FormEvent) => {
    e.preventDefault();
    setItemSaving(true);
    setItemError(null);
    try {
      if (editingItem) {
        await menuApi.updateItem(editingItem.id, {
          category_id: itemCategoryId,
          name: itemName.trim(),
          description: itemDesc.trim() || undefined,
          price: Number(itemPrice),
          gst_rate: Number(itemGst),
          is_veg: itemIsVeg,
          station: itemStation,
          change_reason: changeReason.trim() || undefined,
        });
      } else {
        await menuApi.createItem({
          category_id: itemCategoryId,
          name: itemName.trim(),
          description: itemDesc.trim() || undefined,
          price: Number(itemPrice),
          gst_rate: Number(itemGst),
          is_veg: itemIsVeg,
          station: itemStation,
        });
      }
      setItemModalOpen(false);
      await loadMenu();
    } catch (err) {
      setItemError(getApiErrorMessage(err));
    } finally {
      setItemSaving(false);
    }
  };

  const handleToggleSoldOut = async (item: MenuItem) => {
    setError(null);
    try {
      const updated = await menuApi.toggleSoldOut(item.id, !item.is_sold_out);
      setItems((prev) => prev.map((it) => (it.id === updated.id ? updated : it)));
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const openVersions = async (item: MenuItem) => {
    setVersionItem(item);
    setVersionsLoading(true);
    try {
      const data = await menuApi.listVersions(item.id);
      setVersions(data);
    } catch (err) {
      setError(getApiErrorMessage(err));
      setVersionItem(null);
    } finally {
      setVersionsLoading(false);
    }
  };

  const handleAddModifier = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!modItem) return;
    setModSaving(true);
    try {
      await menuApi.addModifier(modItem.id, {
        name: modName.trim(),
        group_name: modGroup.trim() || "Add-ons",
        price_delta: Number(modPrice) || 0,
      });
      setModName("");
      setModPrice("0");
      const refreshed = await menuApi.listItems();
      setItems(refreshed);
      setModItem(refreshed.find((i) => i.id === modItem.id) || null);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setModSaving(false);
    }
  };

  const handleDeleteModifier = async (modifierId: string) => {
    if (!modItem) return;
    try {
      await menuApi.deleteModifier(modifierId);
      const refreshed = await menuApi.listItems();
      setItems(refreshed);
      setModItem(refreshed.find((i) => i.id === modItem.id) || null);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError(null);
    try {
      if (deleteTarget.type === "category") {
        await menuApi.deleteCategory(deleteTarget.id);
        if (selectedCategory === deleteTarget.id) setSelectedCategory("all");
      } else {
        await menuApi.deleteItem(deleteTarget.id);
      }
      setDeleteTarget(null);
      await loadMenu();
    } catch (err) {
      setError(getApiErrorMessage(err));
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Menu Management</h1>
          <p className="mt-1 text-sm text-slate-500">
            Categories, dishes, INR prices, GST rates, modifiers, sold-out flags, and automatic price history.
          </p>
        </div>
        {canWrite && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={openCreateCategory}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <Plus className="h-4 w-4" />
              Category
            </button>
            <button
              type="button"
              disabled={categories.length === 0}
              onClick={openCreateItem}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-brand-700 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" />
              Add Dish
            </button>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Category Pills */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setSelectedCategory("all")}
          className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
            selectedCategory === "all"
              ? "bg-slate-900 text-white"
              : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          All Categories ({items.length})
        </button>
        {categories.map((cat) => (
          <div key={cat.id} className="group inline-flex items-center">
            <button
              type="button"
              onClick={() => setSelectedCategory(cat.id)}
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                selectedCategory === cat.id
                  ? "bg-brand-600 text-white"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {cat.name}
              <span className="opacity-75">({cat.item_count})</span>
            </button>
            {canWrite && (
              <div className="ml-1 hidden items-center gap-0.5 group-hover:inline-flex">
                <button
                  type="button"
                  title="Edit category"
                  onClick={() => openEditCategory(cat)}
                  className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                >
                  <Pencil className="h-3 w-3" />
                </button>
                <button
                  type="button"
                  title="Delete category"
                  onClick={() => setDeleteTarget({ type: "category", id: cat.id, name: cat.name })}
                  className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Filters + Catalog */}
      <div className="overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-xs">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search dishes…"
              className="w-full rounded-lg border border-slate-200 py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-500/20"
            />
          </div>
          <div className="flex items-center gap-1.5">
            {(["all", "veg", "nonveg"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setVegFilter(mode)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                  vegFilter === mode
                    ? "bg-slate-900 text-white"
                    : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                {mode === "all" ? "All" : mode === "veg" ? "Veg" : "Non-Veg"}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <TableSkeleton rows={6} />
        ) : filteredItems.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">
            No menu items match your filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">Dish</th>
                  <th className="px-5 py-3">Category</th>
                  <th className="px-5 py-3">Price / GST</th>
                  <th className="px-5 py-3">Modifiers</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredItems.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">
                      <div className="flex items-start gap-2.5">
                        <span
                          title={item.is_veg ? "Vegetarian" : "Non-Vegetarian"}
                          className={`mt-1 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-sm border ${
                            item.is_veg ? "border-emerald-600" : "border-red-600"
                          }`}
                        >
                          <span
                            className={`h-2 w-2 rounded-full ${
                              item.is_veg ? "bg-emerald-600" : "bg-red-600"
                            }`}
                          />
                        </span>
                        <div>
                          <p className="font-medium text-slate-900">
                            {item.name}
                            <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-500">
                              v{item.current_version}
                            </span>
                          </p>
                          {item.description && (
                            <p className="mt-0.5 max-w-xs truncate text-xs text-slate-500">
                              {item.description}
                            </p>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-600">
                      <p className="font-medium text-slate-800">{item.category_name}</p>
                      <p className="mt-0.5 capitalize text-slate-400">{item.station.replace("_", " ")}</p>
                    </td>
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{formatINR(Number(item.price))}</p>
                      <p className="text-[11px] text-slate-500">GST {Number(item.gst_rate)}%</p>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-600">
                      <button
                        type="button"
                        onClick={() => setModItem(item)}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <SlidersHorizontal className="h-3 w-3" />
                        {item.modifiers.length} modifier{item.modifiers.length === 1 ? "" : "s"}
                      </button>
                    </td>
                    <td className="px-5 py-3.5">
                      {canWrite ? (
                        <button
                          type="button"
                          onClick={() => handleToggleSoldOut(item)}
                          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium transition ${
                            item.is_sold_out
                              ? "bg-red-50 text-red-700 hover:bg-red-100"
                              : "bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
                          }`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${
                              item.is_sold_out ? "bg-red-500" : "bg-emerald-500"
                            }`}
                          />
                          {item.is_sold_out ? "Sold Out" : "Available"}
                        </button>
                      ) : (
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
                            item.is_sold_out ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"
                          }`}
                        >
                          {item.is_sold_out ? "Sold Out" : "Available"}
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          title="Price version history"
                          onClick={() => openVersions(item)}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                        >
                          <History className="h-4 w-4" />
                        </button>
                        {canWrite && (
                          <>
                            <button
                              type="button"
                              title="Edit dish"
                              onClick={() => openEditItem(item)}
                              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            <button
                              type="button"
                              title="Archive dish"
                              onClick={() => setDeleteTarget({ type: "item", id: item.id, name: item.name })}
                              className="rounded-lg p-1.5 text-slate-500 hover:bg-red-50 hover:text-red-600"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Category Modal */}
      {catModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">
                {editingCat ? "Edit Category" : "New Category"}
              </h2>
              <button type="button" onClick={() => setCatModalOpen(false)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            {catError && (
              <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                {catError}
              </div>
            )}
            <form onSubmit={handleSaveCategory} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700">Category Name</label>
                <input
                  required
                  value={catName}
                  onChange={(e) => setCatName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">Description</label>
                <input
                  value={catDesc}
                  onChange={(e) => setCatDesc(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700">Display Order</label>
                <input
                  type="number"
                  min={0}
                  value={catOrder}
                  onChange={(e) => setCatOrder(e.target.value)}
                  className="mt-1 w-28 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setCatModalOpen(false)} className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                  Cancel
                </button>
                <button type="submit" disabled={catSaving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50">
                  {catSaving ? "Saving…" : "Save"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Item Modal */}
      {itemModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">
                {editingItem ? `Edit Dish (v${editingItem.current_version})` : "Add Menu Dish"}
              </h2>
              <button type="button" onClick={() => setItemModalOpen(false)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            {itemError && (
              <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                {itemError}
              </div>
            )}
            <form onSubmit={handleSaveItem} className="mt-4 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-slate-700">Dish Name</label>
                  <input
                    required
                    value={itemName}
                    onChange={(e) => setItemName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">Category</label>
                  <select
                    required
                    value={itemCategoryId}
                    onChange={(e) => setItemCategoryId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-600"
                  >
                    {categories.map((cat) => (
                      <option key={cat.id} value={cat.id}>
                        {cat.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Description</label>
                <textarea
                  rows={2}
                  value={itemDesc}
                  onChange={(e) => setItemDesc(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700">Price (INR)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={itemPrice}
                    onChange={(e) => setItemPrice(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">GST Rate (%)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="28"
                    required
                    value={itemGst}
                    onChange={(e) => setItemGst(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">Station</label>
                  <select
                    value={itemStation}
                    onChange={(e) => setItemStation(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-600"
                  >
                    {STATIONS.map((s) => (
                      <option key={s.value} value={s.value}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex items-center gap-4">
                <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={itemIsVeg}
                    onChange={(e) => setItemIsVeg(e.target.checked)}
                    className="rounded border-slate-300 text-emerald-600"
                  />
                  Vegetarian dish
                </label>
              </div>

              {editingItem && (
                <div>
                  <label className="block text-xs font-medium text-slate-700">
                    Change reason (logged if price, GST, or name changes)
                  </label>
                  <input
                    value={changeReason}
                    onChange={(e) => setChangeReason(e.target.value)}
                    placeholder="e.g., Seasonal ingredient revision"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                  />
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setItemModalOpen(false)} className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                  Cancel
                </button>
                <button type="submit" disabled={itemSaving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50">
                  {itemSaving ? "Saving…" : editingItem ? "Save Changes" : "Create Dish"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modifiers Modal */}
      {modItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Modifiers — {modItem.name}</h2>
                <p className="text-xs text-slate-500">Options and price add-ons attached to this dish.</p>
              </div>
              <button type="button" onClick={() => setModItem(null)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>

            <ul className="mt-4 divide-y divide-slate-100 rounded-lg border border-slate-200">
              {modItem.modifiers.length === 0 ? (
                <li className="p-4 text-center text-xs text-slate-500">No modifiers configured yet.</li>
              ) : (
                modItem.modifiers.map((m) => (
                  <li key={m.id} className="flex items-center justify-between px-3 py-2.5 text-sm">
                    <div>
                      <p className="font-medium text-slate-800">{m.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {m.group_name} · +{formatINR(Number(m.price_delta))}
                      </p>
                    </div>
                    {canWrite && (
                      <button
                        type="button"
                        onClick={() => handleDeleteModifier(m.id)}
                        className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </li>
                ))
              )}
            </ul>

            {canWrite && (
              <form onSubmit={handleAddModifier} className="mt-4 space-y-3 border-t border-slate-100 pt-4">
                <div className="grid grid-cols-2 gap-2.5">
                  <input
                    required
                    value={modName}
                    onChange={(e) => setModName(e.target.value)}
                    placeholder="e.g., Extra Cheese"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-xs outline-none focus:border-brand-600"
                  />
                  <input
                    value={modGroup}
                    onChange={(e) => setModGroup(e.target.value)}
                    placeholder="Group (Add-ons)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-xs outline-none focus:border-brand-600"
                  />
                </div>
                <div className="flex gap-2.5">
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={modPrice}
                    onChange={(e) => setModPrice(e.target.value)}
                    placeholder="Price delta"
                    className="w-28 rounded-lg border border-slate-300 px-3 py-2 text-xs outline-none focus:border-brand-600"
                  />
                  <button
                    type="submit"
                    disabled={modSaving}
                    className="flex-1 rounded-lg bg-brand-600 px-3 py-2 text-xs font-medium text-white hover:bg-brand-700 disabled:opacity-50"
                  >
                    {modSaving ? "Adding…" : "Add Modifier"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* Price Version History Modal */}
      {versionItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-lg rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Price History — {versionItem.name}
                </h2>
                <p className="text-xs text-slate-500">
                  Historical snapshots preserve prices for past orders.
                </p>
              </div>
              <button type="button" onClick={() => setVersionItem(null)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            {versionsLoading ? (
              <TableSkeleton rows={3} />
            ) : (
              <ul className="mt-4 divide-y divide-slate-100 rounded-lg border border-slate-200">
                {versions.map((v) => (
                  <li key={v.id} className="flex items-center justify-between gap-4 px-4 py-3 text-sm">
                    <div>
                      <p className="font-medium text-slate-900">
                        v{v.version_number} · {v.name_snapshot}
                      </p>
                      <p className="text-xs text-slate-500">
                        {v.change_reason || "Updated"} · {v.changed_by_name || "System"}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-slate-900">{formatINR(Number(v.price_snapshot))}</p>
                      <p className="text-[11px] text-slate-400">
                        GST {Number(v.gst_rate_snapshot)}% · {formatDateTime(v.created_at)}
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title={deleteTarget?.type === "category" ? "Delete category?" : "Archive menu item?"}
        description={
          deleteTarget?.type === "category"
            ? `'${deleteTarget.name}' will be removed. Categories containing active dishes cannot be deleted.`
            : `'${deleteTarget?.name}' will be archived from active ordering while keeping price history intact.`
        }
        confirmLabel={deleteTarget?.type === "category" ? "Delete" : "Archive"}
        destructive
        isSubmitting={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
