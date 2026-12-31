export interface Modifier {
  id: string;
  menu_item_id: string;
  name: string;
  group_name: string;
  price_delta: string | number;
  is_available: boolean;
  created_at: string;
}

export interface MenuCategory {
  id: string;
  name: string;
  description: string | null;
  display_order: number;
  is_active: boolean;
  item_count: number;
  created_at: string;
  updated_at: string;
}

export interface MenuItem {
  id: string;
  category_id: string;
  category_name: string;
  name: string;
  description: string | null;
  price: string | number;
  gst_rate: string | number;
  is_veg: boolean;
  is_sold_out: boolean;
  is_active: boolean;
  station: string;
  current_version: number;
  modifiers: Modifier[];
  created_at: string;
  updated_at: string;
}

export interface MenuItemVersion {
  id: string;
  menu_item_id: string;
  version_number: number;
  name_snapshot: string;
  price_snapshot: string | number;
  gst_rate_snapshot: string | number;
  changed_by_name: string | null;
  change_reason: string | null;
  created_at: string;
}
