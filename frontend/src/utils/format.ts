export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "Never";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatActionLabel(action: string): string {
  const labels: Record<string, string> = {
    "system.seeded": "System Seeded",
    "auth.login_succeeded": "Staff Sign-In",
    "auth.login_failed": "Failed Sign-In",
    "auth.login_blocked_inactive": "Blocked Inactive Login",
    "auth.logout": "Staff Sign-Out",
    "staff.created": "Staff Created",
    "staff.status_updated": "Staff Status Updated",
  };
  return labels[action] ?? action;
}

export function getInitials(name: string): string {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function formatINR(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(amount);
}
