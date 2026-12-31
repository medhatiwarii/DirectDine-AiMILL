import { api } from "./api";
import type { DiningTable, TableStatus } from "../types/table";

export const tableApi = {
  list: async (params?: { section?: string; status?: TableStatus }): Promise<DiningTable[]> => {
    const { data } = await api.get<DiningTable[]>("/tables", { params });
    return data;
  },
  create: async (payload: {
    table_number: string;
    display_name: string;
    section: string;
    capacity: number;
    notes?: string;
  }): Promise<DiningTable> => {
    const { data } = await api.post<DiningTable>("/tables", payload);
    return data;
  },
  open: async (tableId: string): Promise<DiningTable> => {
    const { data } = await api.post<DiningTable>(`/tables/${tableId}/open`);
    return data;
  },
  updateStatus: async (tableId: string, status: TableStatus, notes?: string): Promise<DiningTable> => {
    const { data } = await api.patch<DiningTable>(`/tables/${tableId}/status`, { status, notes });
    return data;
  },
  remove: async (tableId: string): Promise<void> => {
    await api.delete(`/tables/${tableId}`);
  },
};
