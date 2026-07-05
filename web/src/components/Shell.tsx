"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", label: "Command Center", icon: "▣" },
  { href: "/trends", label: "Trends & Forecast", icon: "◢" },
  { href: "/mispricing", label: "Mispricing", icon: "◈" },
  { href: "/model", label: "Model & Method", icon: "◉" },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  return (
    <div className="flex min-h-screen">
      {/* sidebar */}
      <aside className="hidden md:flex md:w-64 flex-col bg-slate-900 text-slate-300 shrink-0">
        <div className="px-6 py-6 border-b border-slate-800">
          <div className="flex items-center gap-2">
            <span className="inline-block h-7 w-7 rounded-md bg-teal-500 text-slate-900 font-bold grid place-items-center">M</span>
            <span className="text-white font-semibold tracking-tight">MarketLens</span>
          </div>
          <p className="mt-1 text-[11px] text-slate-500 leading-tight">NSW Property Market Intelligence</p>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV.map((n) => {
            const active = path === n.href;
            return (
              <Link key={n.href} href={n.href}
                className={`flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors ${
                  active ? "bg-teal-500/15 text-teal-300 font-medium" : "hover:bg-slate-800 hover:text-white"
                }`}>
                <span className="text-xs opacity-70">{n.icon}</span>{n.label}
              </Link>
            );
          })}
        </nav>
        <div className="px-6 py-4 border-t border-slate-800 text-[11px] text-slate-500 leading-relaxed">
          Built on 4.85M NSW sales · PySpark → model → static app
        </div>
      </aside>

      {/* main */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* mobile top nav */}
        <div className="md:hidden bg-slate-900 text-white px-4 py-3 flex gap-3 overflow-x-auto text-sm">
          {NAV.map((n) => (
            <Link key={n.href} href={n.href}
              className={path === n.href ? "text-teal-300 font-medium whitespace-nowrap" : "text-slate-300 whitespace-nowrap"}>
              {n.label}
            </Link>
          ))}
        </div>
        <main className="flex-1 px-5 sm:px-8 py-8 max-w-[1200px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
