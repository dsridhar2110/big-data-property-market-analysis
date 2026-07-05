"use client";
import { useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from "recharts";
import type { Forecast } from "@/lib/data";
import { money } from "@/lib/format";

export function TrendChart({ forecast }: { forecast: Forecast }) {
  const [type, setType] = useState<"house" | "unit">("house");
  const { years, series, projection } = forecast.trend;
  const hist = series[type];
  const proj = projection[type] ?? [];

  const lastHistYear = years[years.length - 1];
  const lastHistVal = hist.median[hist.median.length - 1];
  const projYears = proj.map((p) => p.year);
  const allYears = [...years, ...projYears];

  const data = allYears.map((y) => {
    const hi = years.indexOf(y);
    const pj = proj.find((p) => p.year === y);
    return {
      year: y,
      median: hi >= 0 ? hist.median[hi] : null,
      // projection line starts at the last historical point so the two connect
      proj: y === lastHistYear ? lastHistVal : pj ? pj.median : null,
    };
  });

  return (
    <div>
      <div className="flex items-center gap-3 mb-4">
        <div className="flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm">
          {(["house", "unit"] as const).map((t) => (
            <button key={t} onClick={() => setType(t)}
              className={`px-4 py-1 rounded-md capitalize ${type === t ? "bg-teal-600 text-white" : "text-slate-600"}`}>
              {t}
            </button>
          ))}
        </div>
        <span className="text-xs text-slate-400">
          Solid = actual median · dashed = {forecast.projected_years}-yr linear projection (fit on last {forecast.fit_years} yrs)
        </span>
      </div>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="year" tick={{ fontSize: 12, fill: "#64748b" }} />
            <YAxis tickFormatter={(v) => money(v)} tick={{ fontSize: 12, fill: "#64748b" }} width={60} />
            <Tooltip
              formatter={(v) => money(Number(v))}
              labelFormatter={(l) => `Year ${l}`}
              contentStyle={{ borderRadius: 8, border: "1px solid #e2e8f0", fontSize: 13 }}
            />
            <Legend />
            <Line type="monotone" dataKey="median" name={`${type} median`} stroke="#0d9488"
              strokeWidth={2.5} dot={{ r: 2 }} connectNulls />
            <Line type="monotone" dataKey="proj" name="projection" stroke="#d97706"
              strokeWidth={2} strokeDasharray="6 4" dot={{ r: 3 }} connectNulls />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
