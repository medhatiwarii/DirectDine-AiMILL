import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  ChefHat,
  ClipboardList,
  CreditCard,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ShieldCheck,
  Store,
  TrendingUp,
  Users,
  UtensilsCrossed,
  X,
} from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { getInitials } from "../utils/format";

interface NavItem {
  label: string;
  to: string;
  icon: React.ElementType;
  permission?: string;
  badge?: string;
}

const CORE_NAV: NavItem[] = [
  { label: "Overview", to: "/dashboard", icon: LayoutDashboard, permission: "dashboard:read" },
  { label: "Staff Directory", to: "/staff", icon: Users, permission: "staff:read" },
  { label: "Roles & Permissions", to: "/roles", icon: ShieldCheck, permission: "roles:read" },
  { label: "Audit Logs", to: "/audit-logs", icon: History, permission: "audit:read" },
];

const OPS_NAV: NavItem[] = [
  { label: "Menu", to: "/menu", icon: UtensilsCrossed, permission: "menu:read", badge: "Day 2" },
  { label: "Floor Plan", to: "/tables", icon: LayoutDashboard, permission: "tables:read", badge: "Day 2" },
  { label: "Orders", to: "/orders", icon: ClipboardList, permission: "orders:read", badge: "Day 2" },
  { label: "Kitchen Display", to: "/kitchen", icon: ChefHat, permission: "kitchen:read", badge: "Day 3" },
  { label: "POS & Billing", to: "/billing", icon: CreditCard, permission: "billing:read", badge: "Day 3" },
  { label: "Inventory", to: "/inventory", icon: Package, permission: "inventory:read", badge: "Day 4" },
  { label: "Finance & Reports", to: "/finance", icon: TrendingUp, permission: "finance:read", badge: "Day 5" },
];

export function DashboardLayout() {
  const { user, logout, hasPermission } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const visibleCore = CORE_NAV.filter((item) => !item.permission || hasPermission(item.permission));
  const visibleOps = OPS_NAV.filter((item) => !item.permission || hasPermission(item.permission));

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const renderSidebarContent = () => (
    <div className="flex h-full flex-col bg-slate-950 text-slate-200">
      <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
            <UtensilsCrossed className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold leading-none text-white">DirectDine</p>
            <p className="mt-1 text-[11px] leading-none text-slate-400">Restaurant OS</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
          className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {user && (
        <div className="mx-3 mt-4 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2.5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Store className="h-3.5 w-3.5 text-brand-500" />
            <span className="truncate font-medium text-slate-200">{user.restaurant_name}</span>
          </div>
          <p className="mt-1 truncate pl-5 text-[11px] text-slate-400">
            {user.outlet_name} · <span className="font-mono text-slate-500">{user.outlet_code}</span>
          </p>
        </div>
      )}

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-5">
        <div>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Foundation
          </p>
          <ul className="mt-2 space-y-1">
            {visibleCore.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                      isActive
                        ? "bg-brand-600 text-white shadow-sm"
                        : "text-slate-300 hover:bg-slate-900 hover:text-white"
                    }`
                  }
                >
                  <item.icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </div>

        {visibleOps.length > 0 && (
          <div>
            <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Operations Roadmap
            </p>
            <ul className="mt-2 space-y-1">
              {visibleOps.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-sm font-medium transition ${
                        isActive
                          ? "bg-slate-800 text-white"
                          : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
                      }`
                    }
                  >
                    <span className="flex items-center gap-3 truncate">
                      <item.icon className="h-4 w-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </span>
                    {item.badge && (
                      <span className="shrink-0 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-medium text-slate-400">
                        {item.badge}
                      </span>
                    )}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        )}
      </nav>

      {user && (
        <div className="border-t border-slate-800/80 p-3">
          <div className="flex items-center gap-3 rounded-lg px-2 py-2">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-600/20 text-xs font-semibold text-brand-200">
              {getInitials(user.full_name)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-white">{user.full_name}</p>
              <p className="truncate text-xs text-slate-400">{user.role_display_name}</p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              aria-label="Sign out"
              className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F8F7F4]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">
        <div className="sticky top-0 h-screen">{renderSidebarContent()}</div>
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-[1px]"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-50 w-72 max-w-[85vw] shadow-2xl">
            {renderSidebarContent()}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/95 px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-50 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:block">
              <p className="text-xs font-medium text-slate-500">
                Active Outlet · <span className="text-slate-800">{user?.outlet_name}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Day 1 · v0.1.0
            </span>
            <span className="hidden rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700 md:inline-flex">
              {user?.role_display_name}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
