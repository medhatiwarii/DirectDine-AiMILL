export interface OrderModifierSnapshot {
  id: string;
  name: string;
  price_delta: string;
}

export interface OrderItem {
  id: string;
  menu_item_id: string | null;
  item_name_snapshot: string;
  unit_price_snapshot: string | number;
  gst_rate_snapshot: string | number;
  modifiers: OrderModifierSnapshot[];
  modifiers_total: string | number;
  quantity: number;
  line_subtotal: string | number;
  line_tax: string | number;
  line_total: string | number;
  station: string;
  notes: string | null;
  status: string;
  created_at: string;
}

export interface Order {
  id: string;
  order_number: string;
  channel: "dine_in" | "takeaway" | "direct_online" | string;
  status: string;
  table_id: string | null;
  table_number: string | null;
  table_display_name: string | null;
  created_by_name: string | null;
  customer_name: string | null;
  customer_phone: string | null;
  notes: string | null;
  subtotal: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  items: OrderItem[];
  created_at: string;
  updated_at: string;
}
