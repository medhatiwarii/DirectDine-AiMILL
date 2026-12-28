import { api } from "./api";
import type { Order } from "../types/order";

export interface OrderItemPayload {
  menu_item_id: string;
  quantity: number;
  modifier_ids: string[];
  notes?: string;
}

export const orderApi = {
  list: async (params?: { status?: string; channel?: string; table_id?: string; active_only?: boolean }): Promise<Order[]> => {
    const { data } = await api.get<Order[]>("/orders", { params });
    return data;
  },
  get: async (orderId: string): Promise<Order> => {
    const { data } = await api.get<Order>(`/orders/${orderId}`);
    return data;
  },
  create: async (payload: {
    channel: "dine_in" | "takeaway";
    table_id?: string;
    customer_name?: string;
    customer_phone?: string;
    notes?: string;
    items: OrderItemPayload[];
  }): Promise<Order> => {
    const { data } = await api.post<Order>("/orders", payload);
    return data;
  },
  addItem: async (orderId: string, item: OrderItemPayload): Promise<Order> => {
    const { data } = await api.post<Order>(`/orders/${orderId}/items`, item);
    return data;
  },
  removeItem: async (orderId: string, orderItemId: string): Promise<Order> => {
    const { data } = await api.delete<Order>(`/orders/${orderId}/items/${orderItemId}`);
    return data;
  },
  sendToKitchen: async (orderId: string): Promise<Order> => {
    const { data } = await api.post<Order>(`/orders/${orderId}/send-to-kitchen`);
    return data;
  },
  updateStatus: async (orderId: string, status: string): Promise<Order> => {
    const { data } = await api.patch<Order>(`/orders/${orderId}/status`, { status });
    return data;
  },
};
