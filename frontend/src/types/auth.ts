export interface RestaurantSummary {
  id: string;
  name: string;
  slug: string;
  gstin: string | null;
  currency: string;
  phone: string | null;
  email: string | null;
}

export interface OutletSummary {
  id: string;
  name: string;
  code: string;
  city: string | null;
  state: string | null;
  address: string | null;
  pincode: string | null;
  phone: string | null;
}

export interface AuthUser {
  id: string;
  full_name: string;
  email: string;
  phone: string | null;
  role_id: string;
  role_name: string;
  role_display_name: string;
  permissions: string[];
  restaurant_id: string;
  restaurant_name: string;
  outlet_id: string;
  outlet_name: string;
  outlet_code: string;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: AuthUser;
}

export interface Permission {
  id: string;
  code: string;
  module: string;
  description: string | null;
}

export interface Role {
  id: string;
  name: string;
  display_name: string;
  description: string | null;
  is_system: boolean;
  permissions: Permission[];
}

export interface AuditLog {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  actor_user_id: string | null;
  actor_name: string | null;
  actor_email: string | null;
  metadata_json: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}

export interface ModuleStatus {
  key: string;
  title: string;
  phase: string;
  status: "live" | "planned" | string;
  description: string;
}

export interface DashboardSummary {
  restaurant: RestaurantSummary;
  outlet: OutletSummary;
  metrics: {
    total_staff: number;
    active_staff: number;
    roles_count: number;
    permissions_count: number;
    audit_events_count: number;
  };
  recent_events: AuditLog[];
  modules: ModuleStatus[];
}

export interface CreateUserPayload {
  full_name: string;
  email: string;
  phone?: string;
  password: string;
  role_name: string;
}
