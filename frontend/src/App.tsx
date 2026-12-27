import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./features/auth/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { StaffPage } from "./pages/StaffPage";
import { RolesPage } from "./pages/RolesPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { ModuleComingSoonPage } from "./pages/ModuleComingSoonPage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route
              path="dashboard"
              element={
                <ProtectedRoute requiredPermission="dashboard:read">
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="staff"
              element={
                <ProtectedRoute requiredPermission="staff:read">
                  <StaffPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="roles"
              element={
                <ProtectedRoute requiredPermission="roles:read">
                  <RolesPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="audit-logs"
              element={
                <ProtectedRoute requiredPermission="audit:read">
                  <AuditLogsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="menu"
              element={
                <ProtectedRoute requiredPermission="menu:read">
                  <ModuleComingSoonPage
                    title="Menu & Item Management"
                    day="Day 2"
                    description="Manage categories, items, GST tax rates, modifiers, sold-out toggles, and historical price versions."
                    plannedItems={[
                      "Menu category CRUD",
                      "Items with descriptions, INR prices, and GST rates",
                      "Modifiers and add-ons",
                      "Instant sold-out status toggle",
                      "Price history versioning for past orders",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="tables"
              element={
                <ProtectedRoute requiredPermission="tables:read">
                  <ModuleComingSoonPage
                    title="Floor Plan & Table Management"
                    day="Day 2"
                    description="Interactive dining room floor plan with occupancy status, active orders, and waiter table actions."
                    plannedItems={[
                      "Live occupied vs available table statuses",
                      "Open table & assign active order",
                      "Table status transitions",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="orders"
              element={
                <ProtectedRoute requiredPermission="orders:read">
                  <ModuleComingSoonPage
                    title="Dine-in & Takeaway Orders"
                    day="Day 2"
                    description="Waiter order capture persisted to the database and connected directly to the kitchen queue."
                    plannedItems={[
                      "Create dine-in and takeaway orders",
                      "Attach modifiers, quantities, and server-side totals",
                      "Role-authorized item removal",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="kitchen"
              element={
                <ProtectedRoute requiredPermission="kitchen:read">
                  <ModuleComingSoonPage
                    title="Kitchen Display System & KOT"
                    day="Day 3"
                    description="Real-time WebSocket kitchen queue combining dine-in and direct online orders without exposing billing data."
                    plannedItems={[
                      "KOT numbering & duplicate prevention",
                      "Accept, Preparing, and Ready live status flow",
                      "WebSocket push updates across kitchen & floor",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="billing"
              element={
                <ProtectedRoute requiredPermission="billing:read">
                  <ModuleComingSoonPage
                    title="POS, GST & Split Billing"
                    day="Day 3"
                    description="Cashier interface with CGST/SGST tax breakdown, authorized discounts, and split Cash/UPI payments."
                    plannedItems={[
                      "PRD Table 7 validation: ₹1,743.00 bill",
                      "3-way split rounding: ₹33.34 + ₹33.33 + ₹33.33",
                      "Simulated Cash & UPI payment recording",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="inventory"
              element={
                <ProtectedRoute requiredPermission="inventory:read">
                  <ModuleComingSoonPage
                    title="Recipe-Based Inventory"
                    day="Day 4"
                    description="Track ingredients, recipes, automatic order deductions, stock movements, and low-stock alerts."
                    plannedItems={[
                      "Ingredient stock records & units",
                      "Menu item recipes & auto-deduction",
                      "Negative stock detection & low-stock alerts",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="finance"
              element={
                <ProtectedRoute requiredPermission="finance:read">
                  <ModuleComingSoonPage
                    title="Finance Reconciliation & Reports"
                    day="Day 5"
                    description="Import settlement CSVs, catch discrepancies and duplicate refunds, and view daily sales analytics."
                    plannedItems={[
                      "PRD validation: ₹63.00 settlement discrepancy & duplicate refund",
                      "Daily sales, channel mix, and popular dishes",
                      "Controlled AI ordering assistant (after P0 completion)",
                    ]}
                  />
                </ProtectedRoute>
              }
            />
          </Route>

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
