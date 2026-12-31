import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { formatActionLabel, formatINR, getInitials } from "../src/utils/format";
import { DirectOrderPage } from "../src/pages/DirectOrderPage";
import { api } from "../src/services/api";

vi.mock("../src/services/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../src/services/api")>();
  return {
    ...actual,
    api: {
      ...actual.api,
      get: vi.fn(),
      post: vi.fn(),
    },
  };
});

describe("Formatting Utilities", () => {
  it("formats INR currency and initials accurately", () => {
    expect(formatINR(1743)).toContain("1,743.00");
    expect(formatINR(761)).toContain("761.00");
    expect(getInitials("Aarav Mehta")).toBe("AM");
    expect(formatActionLabel("auth.login_succeeded")).toBe("Staff Sign-In");
  });
});

describe("Public Direct Ordering Storefront & AI Quick-Order", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("displays transparent fixed fee and requires confirmation for AI-parsed items", async () => {
    vi.mocked(api.get).mockResolvedValueOnce({
      data: {
        restaurant: { name: "Spice Route Kitchen", slug: "spice-route-kitchen", currency: "INR", phone: null },
        outlet: { name: "Indiranagar Flagship", address: "100 Feet Road", city: "Bengaluru", pincode: "560038" },
        pricing_policy: {
          platform_fee: "19.00",
          delivery_fee: "49.00",
          comparison_note: "Flat ₹19 DirectDine fee instead of 25–30% aggregator commission",
        },
        categories: [{ id: "cat-1", name: "Main Course", description: null }],
        items: [
          {
            id: "item-1",
            category_id: "cat-1",
            category_name: "Main Course",
            name: "Paneer Butter Masala",
            description: "Rich tomato-cashew gravy",
            price: "320.00",
            gst_rate: "5.00",
            is_veg: true,
            is_sold_out: false,
            modifiers: [],
          },
        ],
      },
    });

    vi.mocked(api.post).mockResolvedValueOnce({
      data: {
        status: "needs_clarification",
        requires_customer_confirmation: true,
        items: [
          { menu_item_id: "item-1", name: "Paneer Butter Masala", quantity: 2, unit_price: "320.00" },
        ],
        rejected: [
          { requested_text: "sushi platter", reason: "not_on_menu", detail: "'sushi platter' is not on the menu." },
        ],
        clarification_questions: ["Could you clarify 'sushi platter'?"],
        estimated_subtotal: "640.00",
      },
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/order/spice-route-kitchen"]}>
        <Routes>
          <Route path="/order/:slug" element={<DirectOrderPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Flat ₹19 DirectDine fee/i)).toBeInTheDocument();
    expect(screen.getByText("Paneer Butter Masala")).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText(/2 Paneer Butter Masala/i), "2 Paneer Butter Masala and sushi platter");
    await user.click(screen.getByRole("button", { name: /parse order/i }));

    expect(await screen.findByText(/not on the menu/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /confirm & add to cart/i })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /confirm & add to cart/i }));
    await waitFor(() => {
      expect(screen.getByText(/2× Paneer Butter Masala/i)).toBeInTheDocument();
    });
  });
});
