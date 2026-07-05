import { getModel } from "@/lib/data";
import { Card, PageHeader, Disclaimer } from "@/components/Cards";
import { money, num } from "@/lib/format";

const CHART_TITLES: Record<string, { t: string; d: string }> = {
  "pred_vs_actual.png": { t: "Predicted vs actual", d: "Test-set sales; tight around the diagonal in the liquid market, wider at the extremes." },
  "ape_hist.png": { t: "Error distribution", d: "Absolute % error per transaction — the bulk sits under the median line." },
  "importance.png": { t: "What drives price (SHAP)", d: "SHAP values: sale year and location move the price most, then land size — as you'd expect." },
  "ape_by_band.png": { t: "Error by price band", d: "Tightest in the $500K–$1M core; harder at the cheap and ultra-prime tails." },
};

export default async function ModelPage() {
  const m = await getModel();
  const rows = [
    ["Median abs. % error", `${m.model.med_ape}%`, `${m.baseline.med_ape}%`],
    ["Median abs. error", money(m.model.medae), "—"],
    ["Mean abs. error", money(m.model.mae), money(m.baseline.mae)],
    ["R² (log price)", `${m.model.r2_log}`, `${m.baseline.r2_log}`],
  ];

  return (
    <>
      <PageHeader
        kicker="Model & Method"
        title="How the fair-price model works — and where it doesn't"
        subtitle={`An XGBoost model trained on ${num(m.n_train)} sales up to 2021 and tested on ${num(m.n_test)} unseen ${m.test_years} sales — a temporal split, so the model never trains on the future.`}
      />

      {/* scoreboard */}
      <div className="grid md:grid-cols-2 gap-5 mb-8">
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Model vs honest baseline</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-400 border-b border-slate-200">
                <th className="py-2">Metric</th>
                <th className="py-2 text-right text-teal-700">MarketLens</th>
                <th className="py-2 text-right">Location median</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map(([k, a, b]) => (
                <tr key={k}>
                  <td className="py-2 text-slate-600">{k}</td>
                  <td className="py-2 text-right tnum font-semibold text-teal-700">{a}</td>
                  <td className="py-2 text-right tnum text-slate-400">{b}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 text-xs text-slate-400">
            The baseline predicts each post code × type&apos;s historical median. It fails out-of-time because it
            can&apos;t extrapolate the price trend — the model can, because sale-year is a feature.
          </p>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">The choices, and why</h3>
          <ul className="space-y-2 text-sm text-slate-600">
            <li><span className="font-medium text-slate-900">Log-price target</span> — prices are right-skewed; log stabilises the loss.</li>
            <li><span className="font-medium text-slate-900">XGBoost (gradient-boosted trees)</span> — tabular data, native missing-value handling for units (no land area), captures non-linear location effects. Chosen over deep learning deliberately.</li>
            <li><span className="font-medium text-slate-900">L1 + L2 regularization</span> — reg_alpha and reg_lambda keep the trees from overfitting the training years.</li>
            <li><span className="font-medium text-slate-900">Temporal split</span> — train ≤2021, test 2022+. A random split would leak the future.</li>
            <li><span className="font-medium text-slate-900">SHAP explanations</span> — every prediction can be broken down into what pushed the price up or down.</li>
          </ul>
        </Card>
      </div>

      {/* charts */}
      <h2 className="text-lg font-semibold text-slate-900 mb-3">Evaluation</h2>
      <div className="grid md:grid-cols-2 gap-5 mb-8">
        {m.charts.map((c) => (
          <Card key={c} className="p-4">
            <p className="text-sm font-semibold text-slate-900">{CHART_TITLES[c]?.t ?? c}</p>
            <p className="text-xs text-slate-400 mb-3">{CHART_TITLES[c]?.d}</p>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={`/charts/${c}`} alt={CHART_TITLES[c]?.t ?? c} className="w-full rounded-lg border border-slate-100" />
          </Card>
        ))}
      </div>

      {/* honest limitations */}
      <Card className="p-5 bg-amber-50/40 border-amber-100">
        <h3 className="text-sm font-semibold text-slate-900 mb-2">Honest limitations (what I&apos;d fix with more time)</h3>
        <ul className="space-y-1.5 text-sm text-slate-600 list-disc pl-5">
          <li>The model only knows location, type, land size, zoning and date — not beds/baths, condition, land quality or aspect. That&apos;s why the typical error is ~{m.model.med_ape}%, not the ~10% of a full valuation model.</li>
          <li>Post codes are coarse geography; real AVMs use lat/long, distance to CBD/transport, and school catchments.</li>
          <li>The projection is a straight line, not a true time-series model — fine as a directional read, not a point forecast.</li>
          <li>Data is a remix with synthetic personal fields; on real registry data I&apos;d first sit with valuers to find where my assumptions break.</li>
        </ul>
      </Card>

      <Disclaimer />
    </>
  );
}
