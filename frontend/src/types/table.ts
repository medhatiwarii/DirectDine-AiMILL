export type TableStatus = "available" | "occupied" | "reserved" | "cleaning";

export interface ActiveOrderSummary {
  id: string;
  order_number: string;
  status: string;
  item_count: number;
  total_amount: string;
}

export interface DiningTable {
  id: string;
  table_number: string;
  display_name: string;
  section: string;
  capacity: number;
  status: TableStatus;
  position_x: number;
  position_y: number;
  current_waiter_id: string | null;
  current_waiter_name: string | null;
  opened_at: string | null;
  notes: string | null;
  is_active: boolean;
  active_order: ActiveOrderSummary | null;
  created_at: string;
  updated_at: string;
}
