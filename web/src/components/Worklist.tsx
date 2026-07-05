"use client";
import { useState } from "react";
import type { AnomalyRow } from "@/lib/data";
import { moneyFull, pct } from "@/lib/format";

export function Worklist({ over, under }: { over: AnomalyRow[]; under: AnomalyRow[] }) {
  const [tab, setTab] = useState<"under" | "over">("under");
  const rows = tab === "under" ? under : over;

  return (
    <div>
      <div className="flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm w-fit mb-4">
        <button onClick={() => setTab("under")}
          className={`px-4 py-1.5 rounded-md ${tab === "under" ? "bg-teal-600 text-white" : "text-slate-600"}`}>
          Sold below fair value
        </button>
        <button onClick={() => setTab("over")}
          className={`px-4 py-1.5 rounded-md ${tab === "over" ? "bg-teal-600 text-white" : "text-slate-600"}`}>
          Sold above fair value
        </button>
      </div>

      <p className="text-xs text-slate-400 mb-3">
        {tab === "under"
          ? "Sold far below the model's fair-price estimate — often non-arms-length transfers (family sales) or data errors a valuer should pull."
          : "Sold far above the model's fair-price estimate — unusual premiums, unique properties, or data errors worth a look."}
      </p>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b border-slate-200 text-left">
            <tr>
              <th className="px-3 py-2 text-xs font-semibold text-slate-500">Address</th>
              <th className="px-3 py-2 text-xs font-semibold text-slate-500">Post code</th>
              <th className="px-3 py-2 text-xs font-semibold text-slate-500">Date</th>
              <th className="px-3 py-2 text-xs font-semibold text-slate-500 text-right">Sold for</th>
              <th className="px-3 py-2 text-xs font-semibold text-slate-500 text-right">Model fair price</th>
              <th className="px-3 py-2 text-xs font-semibold text-slate-500 text-right">Gap</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.slice(0, 60).map((r) => (
              <tr key={r.property_id} className="hover:bg-slate-50">
                <td className="px-3 py-2 text-slate-900 capitalize">{r.address.toLowerCase()}</td>
                <td className="px-3 py-2 tnum text-slate-500">{r.post_code}</td>
                <td className="px-3 py-2 tnum text-slate-400">{r.date}</td>
                <td className="px-3 py-2 text-right tnum font-medium">{moneyFull(r.actual)}</td>
                <td className="px-3 py-2 text-right tnum text-slate-500">{moneyFull(r.predicted)}</td>
                <td className={`px-3 py-2 text-right tnum font-semibold ${r.residual_pct < 0 ? "text-rose-600" : "text-amber-600"}`}>
                  {pct(r.residual_pct)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
