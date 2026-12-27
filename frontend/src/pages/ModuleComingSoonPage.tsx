import { CalendarClock } from "lucide-react";

interface ModuleComingSoonPageProps {
  title: string;
  day: string;
  description: string;
  plannedItems: string[];
}

export function ModuleComingSoonPage({
  title,
  day,
  description,
  plannedItems,
}: ModuleComingSoonPageProps) {
  return (
    <div className="mx-auto max-w-2xl py-8">
      <div className="rounded-2xl border border-slate-200/80 bg-white p-8 shadow-xs">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
          <CalendarClock className="h-3.5 w-3.5" />
          Scheduled for {day}
        </span>
        <h1 className="mt-4 text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>

        <div className="mt-6 rounded-xl border border-slate-100 bg-slate-50 p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Planned Deliverables
          </p>
          <ul className="mt-3 space-y-2 text-sm text-slate-700">
            {plannedItems.map((item) => (
              <li key={item} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-500" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <p className="mt-5 text-xs text-slate-400">
          This route is wired to role-based navigation and protected by backend permissions. It will be
          connected to live PostgreSQL/SQLAlchemy APIs on {day}.
        </p>
      </div>
    </div>
  );
}
