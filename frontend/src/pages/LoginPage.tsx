import React, { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Lock, Mail, ShieldCheck, UtensilsCrossed } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { getApiErrorMessage } from "../services/api";

const DEMO_ACCOUNTS = [
  { role: "Owner", email: "owner@spiceroute.in" },
  { role: "Manager", email: "manager@spiceroute.in" },
  { role: "Cashier", email: "cashier@spiceroute.in" },
  { role: "Waiter", email: "waiter@spiceroute.in" },
  { role: "Kitchen", email: "kitchen@spiceroute.in" },
  { role: "Store", email: "store@spiceroute.in" },
  { role: "Accountant", email: "accountant@spiceroute.in" },
];

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = (location.state as { from?: { pathname?: string } })?.from?.pathname || "/dashboard";

  const [email, setEmail] = useState("owner@spiceroute.in");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to={redirectTo} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(getApiErrorMessage(err, "Invalid email or password."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Left Brand Panel */}
      <div className="hidden flex-col justify-between bg-slate-950 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 shadow-lg">
            <UtensilsCrossed className="h-5 w-5" />
          </div>
          <div>
            <p className="text-lg font-semibold leading-none">DirectDine</p>
            <p className="mt-1 text-xs text-slate-400">AI Mill Restaurant Intelligence Platform</p>
          </div>
        </div>

        <div className="max-w-md space-y-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-brand-500/30 bg-brand-600/15 px-3 py-1 text-xs font-medium text-brand-200">
            <ShieldCheck className="h-3.5 w-3.5" />
            Role-based access enforced on API
          </span>
          <h1 className="text-4xl font-semibold leading-tight tracking-tight">
            One operating system for floor, kitchen, billing &amp; direct orders.
          </h1>
          <p className="text-sm leading-relaxed text-slate-400">
            Sign in with your outlet staff credentials. Every action is scoped to{" "}
            <span className="font-medium text-slate-200">Spice Route Kitchen — Indiranagar Flagship</span>{" "}
            and recorded in the audit log.
          </p>
        </div>

        <div className="grid grid-cols-3 gap-4 border-t border-slate-800/80 pt-6 text-xs text-slate-400">
          <div>
            <p className="text-lg font-semibold text-white">7</p>
            <p className="mt-0.5">RBAC Staff Roles</p>
          </div>
          <div>
            <p className="text-lg font-semibold text-white">21</p>
            <p className="mt-0.5">Granular Permissions</p>
          </div>
          <div>
            <p className="text-lg font-semibold text-white">INR</p>
            <p className="mt-0.5">GST-Ready Backbone</p>
          </div>
        </div>
      </div>

      {/* Right Sign-In Form */}
      <div className="flex items-center justify-center bg-[#F8F7F4] p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
              <UtensilsCrossed className="h-4 w-4" />
            </div>
            <div>
              <p className="text-base font-semibold leading-none text-slate-900">DirectDine</p>
              <p className="mt-0.5 text-xs text-slate-500">Restaurant Operating System</p>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm sm:p-8">
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">Staff sign in</h2>
            <p className="mt-1.5 text-sm text-slate-500">
              Enter your restaurant account credentials to continue.
            </p>

            {error && (
              <div
                role="alert"
                className="mt-5 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700"
              >
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label htmlFor="email" className="block text-sm font-medium text-slate-700">
                  Work email
                </label>
                <div className="relative mt-1.5">
                  <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    id="email"
                    type="email"
                    autoComplete="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="owner@spiceroute.in"
                    className="w-full rounded-lg border border-slate-300 bg-white py-2.5 pl-10 pr-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-brand-600 focus:ring-2 focus:ring-brand-500/20"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="password" className="block text-sm font-medium text-slate-700">
                  Password
                </label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-lg border border-slate-300 bg-white py-2.5 pl-10 pr-10 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-brand-600 focus:ring-2 focus:ring-brand-500/20"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 hover:text-slate-700"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? "Signing in…" : "Sign in"}
              </button>
            </form>

            <div className="mt-6 border-t border-slate-100 pt-5">
              <p className="text-xs font-medium text-slate-500">
                Local demo accounts (password: <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-slate-700">DirectDine@123</code>)
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {DEMO_ACCOUNTS.map((acct) => (
                  <button
                    key={acct.email}
                    type="button"
                    onClick={() => {
                      setEmail(acct.email);
                      setPassword("DirectDine@123");
                      setError(null);
                    }}
                    className={`rounded-md border px-2.5 py-1 text-xs font-medium transition ${
                      email === acct.email
                        ? "border-brand-200 bg-brand-50 text-brand-700"
                        : "border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50"
                    }`}
                  >
                    {acct.role}
                  </button>
                ))}
              </div>
              <a
                href="/order/spice-route-kitchen"
                className="mt-4 inline-flex text-xs font-semibold text-brand-600 hover:text-brand-700"
              >
                Open Public Direct Ordering Page →
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
