"use client";
import { useMemo, useState } from "react";
import type { Segment } from "@/lib/data";
import { money, num, pct } from "@/lib/format";

type SortKey = "n" | "median" | "yoy_pct";

export function SegmentTable({ segments }: { segments: Segment[] }) {
  const [q, setQ] = useState("");
  const [type, setType] = useState<"all" | "house" | "unit">("all");
  const [sort, setSort] = useState<SortKey>("n");

  const rows = useMemo(() => {
    let r = segments;
    if (type !== "all") r = r.filter((s) => s.type === type);
    if (q.trim()) r = r.filter((s) => s.post_code.includes(q.trim()));
    return [...r].sort((a, b) => (b[sort] ?? -Infinity) - (a[sort] ?? -Infinity)).slice(0, 120);
  }, [segments, q, type, sort]);

  const Th = ({ k, children, className = "" }: { k?: SortKey; children: React.ReactNode; className?: string }) => (
    <th
      className={`px-3 py-2 text-xs font-semibold text-slate-500 ${k ? "cursor-pointer select-none hover:text-slate-900" : ""} ${className}`}
      onClick={() => k && setSort(k)}
    >
      {children} {k && sort === k ? "↓" : ""}
    </th>
  );

  return (
    <div>
      <div className="flex flex-wrap items-center gap-3 mb-3">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search post code…"
          className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm w-44 outline-none focus:border-teal-500"
        />
        <div className="flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm">
          {(["all", "house", "unit"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setType(t)}
              className={`px-3 py-1 rounded-md capitalize ${type === t ? "bg-teal-600 text-white" : "text-slate-600"}`}
            >
              {t}
            </button>
          ))}
        </div>
        <span className="text-xs text-slate-400 ml-auto">{rows.length} shown · sorted by {sort}</span>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b border-slate-200 text-left">
            <tr>
              <Th className="text-left">Post code</Th>
              <Th className="text-left">Type</Th>
              <Th k="median" className="text-right">Median price</Th>
              <Th k="yoy_pct" className="text-right">YoY</Th>
              <Th k="n" className="text-right">Sales (2023)</Th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((s) => {
              const up = (s.yoy_pct ?? 0) > 0;
              return (
                <tr key={s.post_code} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-medium text-slate-900 tnum">{s.post_code}</td>
                  <td className="px-3 py-2 capitalize text-slate-500">{s.type}</td>
                  <td className="px-3 py-2 text-right tnum font-medium">{money(s.median)}</td>
                  <td className={`px-3 py-2 text-right tnum ${up ? "text-emerald-600" : "text-rose-600"}`}>
                    {pct(s.yoy_pct)}
                  </td>
                  <td className="px-3 py-2 text-right tnum text-slate-500">{num(s.n)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
