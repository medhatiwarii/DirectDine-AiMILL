import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../src/App";
import { authApi, dashboardApi, TOKEN_STORAGE_KEY } from "../src/services/api";

vi.mock("../src/services/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../src/services/api")>();
  return {
    ...actual,
    authApi: {
      login: vi.fn(),
      me: vi.fn(),
      logout: vi.fn(),
    },
    dashboardApi: {
      getSummary: vi.fn(),
    },
  };
});

const mockOwnerUser = {
  id: "user-1",
  full_name: "Aarav Mehta",
  email: "owner@spiceroute.in",
  phone: "+91-9845011101",
  role_id: "role-1",
  role_name: "owner",
  role_display_name: "Owner",
  permissions: ["dashboard:read", "staff:read", "staff:write", "roles:read", "audit:read"],
  restaurant_id: "rest-1",
  restaurant_name: "Spice Route Kitchen",
  outlet_id: "out-1",
  outlet_name: "Indiranagar Flagship",
  outlet_code: "SRK-IND-01",
  is_active: true,
  last_login_at: null,
  created_at: "2026-12-27T06:00:00Z",
};

describe("DirectDine Auth & Protected Routing", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    window.history.pushState({}, "", "/dashboard");
  });

  it("redirects unauthenticated users to the login screen", async () => {
    render(<App />);
    expect(await screen.findByRole("heading", { name: /staff sign in/i })).toBeInTheDocument();
  });

  it("allows staff to sign in and renders the dashboard overview", async () => {
    vi.mocked(authApi.login).mockResolvedValue({
      access_token: "fake-jwt-token",
      token_type: "bearer",
      expires_in_minutes: 480,
      user: mockOwnerUser,
    });
    vi.mocked(dashboardApi.getSummary).mockResolvedValue({
      restaurant: {
        id: "rest-1",
        name: "Spice Route Kitchen",
        slug: "spice-route-kitchen",
        gstin: "29AABCS1429B1Z5",
        currency: "INR",
        phone: "+91-80-4123-8800",
        email: "hello@spiceroute.in",
      },
      outlet: {
        id: "out-1",
        name: "Indiranagar Flagship",
        code: "SRK-IND-01",
        city: "Bengaluru",
        state: "Karnataka",
        address: "100 Feet Road",
        pincode: "560038",
        phone: "+91-80-4123-8801",
      },
      metrics: {
        total_staff: 7,
        active_staff: 7,
        roles_count: 7,
        permissions_count: 21,
        audit_events_count: 3,
      },
      recent_events: [],
      modules: [
        {
          key: "auth",
          title: "Auth, RBAC & Audit Logs",
          phase: "Day 1",
          status: "live",
          description: "JWT staff login and RBAC.",
        },
      ],
    });

    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: /staff sign in/i });
    await user.type(screen.getByLabelText(/^password$/i), "DirectDine@123");
    await user.click(screen.getByRole("button", { name: /^sign in$/i }));

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /welcome back, aarav/i })).toBeInTheDocument();
    });
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBe("fake-jwt-token");
    expect(screen.getByText("7/7")).toBeInTheDocument();
    expect(screen.getAllByText("SRK-IND-01").length).toBeGreaterThanOrEqual(1);
  });

  it("shows an error alert when login fails", async () => {
    vi.mocked(authApi.login).mockRejectedValue({
      isAxiosError: true,
      response: { data: { detail: "Invalid email or password" } },
    });

    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("heading", { name: /staff sign in/i });
    await user.type(screen.getByLabelText(/^password$/i), "wrongpass");
    await user.click(screen.getByRole("button", { name: /^sign in$/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/invalid email or password/i);
  });
});
