import { api } from "./api";
import type { MenuCategory, MenuItem, MenuItemVersion, Modifier } from "../types/menu";

export const menuApi = {
  listCategories: async (): Promise<MenuCategory[]> => {
    const { data } = await api.get<MenuCategory[]>("/menu/categories");
    return data;
  },
  createCategory: async (payload: { name: string; description?: string; display_order?: number }): Promise<MenuCategory> => {
    const { data } = await api.post<MenuCategory>("/menu/categories", payload);
    return data;
  },
  updateCategory: async (
    categoryId: string,
    payload: { name?: string; description?: string; display_order?: number }
  ): Promise<MenuCategory> => {
    const { data } = await api.patch<MenuCategory>(`/menu/categories/${categoryId}`, payload);
    return data;
  },
  deleteCategory: async (categoryId: string): Promise<void> => {
    await api.delete(`/menu/categories/${categoryId}`);
  },
  listItems: async (params?: {
    category_id?: string;
    search?: string;
    is_veg?: boolean;
    only_available?: boolean;
  }): Promise<MenuItem[]> => {
    const { data } = await api.get<MenuItem[]>("/menu/items", { params });
    return data;
  },
  createItem: async (payload: {
    category_id: string;
    name: string;
    description?: string;
    price: number;
    gst_rate: number;
    is_veg: boolean;
    station: string;
  }): Promise<MenuItem> => {
    const { data } = await api.post<MenuItem>("/menu/items", payload);
    return data;
  },
  updateItem: async (
    itemId: string,
    payload: {
      category_id?: string;
      name?: string;
      description?: string;
      price?: number;
      gst_rate?: number;
      is_veg?: boolean;
      station?: string;
      change_reason?: string;
    }
  ): Promise<MenuItem> => {
    const { data } = await api.patch<MenuItem>(`/menu/items/${itemId}`, payload);
    return data;
  },
  toggleSoldOut: async (itemId: string, is_sold_out: boolean): Promise<MenuItem> => {
    const { data } = await api.patch<MenuItem>(`/menu/items/${itemId}/sold-out`, { is_sold_out });
    return data;
  },
  deleteItem: async (itemId: string): Promise<void> => {
    await api.delete(`/menu/items/${itemId}`);
  },
  listVersions: async (itemId: string): Promise<MenuItemVersion[]> => {
    const { data } = await api.get<MenuItemVersion[]>(`/menu/items/${itemId}/versions`);
    return data;
  },
  addModifier: async (
    itemId: string,
    payload: { name: string; group_name: string; price_delta: number }
  ): Promise<Modifier> => {
    const { data } = await api.post<Modifier>(`/menu/items/${itemId}/modifiers`, payload);
    return data;
  },
  deleteModifier: async (modifierId: string): Promise<void> => {
    await api.delete(`/menu/modifiers/${modifierId}`);
  },
};
