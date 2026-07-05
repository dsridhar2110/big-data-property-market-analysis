import { pct } from "@/lib/format";

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`rounded-xl border border-slate-200 bg-white shadow-sm ${className}`}>{children}</div>
  );
}

export function PageHeader({ title, subtitle, kicker }: { title: string; subtitle?: string; kicker?: string }) {
  return (
    <div className="mb-6">
      {kicker && <p className="text-xs font-semibold uppercase tracking-wider text-teal-600 mb-1">{kicker}</p>}
      <h1 className="text-2xl font-bold text-slate-900 tracking-tight">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-slate-500 max-w-2xl">{subtitle}</p>}
    </div>
  );
}

export function KpiCard({ label, value, sub, trend }: {
  label: string; value: string; sub?: string; trend?: number | null;
}) {
  const up = trend != null && trend > 0;
  const down = trend != null && trend < 0;
  return (
    <Card className="p-4">
      <p className="text-[11px] font-medium uppercase tracking-wide text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-bold text-slate-900 tnum">{value}</p>
      <div className="mt-1 flex items-center gap-2 text-xs">
        {trend != null && (
          <span className={`tnum font-medium ${up ? "text-emerald-600" : down ? "text-rose-600" : "text-slate-400"}`}>
            {up ? "▲" : down ? "▼" : ""} {pct(trend)}
          </span>
        )}
        {sub && <span className="text-slate-400">{sub}</span>}
      </div>
    </Card>
  );
}

export function Disclaimer() {
  return (
    <p className="mt-10 border-t border-slate-200 pt-4 text-[11px] leading-relaxed text-slate-400">
      MarketLens is an independent portfolio project. Data is the Monash FIT5202 NSW property dataset
      (a remix of real-world data with synthetic personal fields). The model is a simple, explainable
      baseline — not a production valuation engine. Mispricing flags are a human-in-the-loop worklist,
      never an automatic decision.
    </p>
  );
}
