import { getOverview, getSegments } from "@/lib/data";
import { Card, KpiCard, PageHeader, Disclaimer } from "@/components/Cards";
import { SegmentTable } from "@/components/SegmentTable";
import { money, num, pct } from "@/lib/format";

export default async function CommandCenter() {
  const o = await getOverview();
  const { segments, last_year } = await getSegments();

  return (
    <>
      <PageHeader
        kicker="Command Center"
        title="NSW property market at a glance"
        subtitle={`Built from ${num(o.n_total)} cleaned sale transactions (${o.year_min}–${o.year_max}) across ${num(o.n_post_codes)} post codes and ${o.n_councils} councils.`}
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-8">
        <KpiCard label={`Median house (${o.last_year})`} value={money(o.median_house)} trend={o.yoy_house_pct} sub="YoY" />
        <KpiCard label={`Median unit (${o.last_year})`} value={money(o.median_unit)} trend={o.yoy_unit_pct} sub="YoY" />
        <KpiCard label="Model typical error" value={`${o.model_med_ape}%`} sub={`median abs. error · R²log ${o.model_r2_log}`} />
        <KpiCard label="Mispricing flags" value={num(o.n_flagged)} sub={`of ${num(o.n_scored)} recent sales`} />
      </div>

      {o.top_mover && (
        <Card className="p-4 mb-8 flex items-center gap-4 bg-gradient-to-r from-teal-50 to-white border-teal-100">
          <div className="h-10 w-10 rounded-lg bg-teal-600 text-white grid place-items-center text-lg shrink-0">↗</div>
          <div>
            <p className="text-sm text-slate-500">Fastest-growing segment (5-yr CAGR)</p>
            <p className="text-slate-900 font-semibold">
              Post code <span className="tnum">{o.top_mover.post_code}</span> —{" "}
              <span className="text-teal-700">{pct(o.top_mover.cagr_pct)}/yr</span>, now {money(o.top_mover.median_now)} median
            </p>
          </div>
        </Card>
      )}

      <div className="mb-2 flex items-baseline justify-between">
        <h2 className="text-lg font-semibold text-slate-900">Market by post code</h2>
        <span className="text-xs text-slate-400">Median price · year-on-year · volume ({last_year})</span>
      </div>
      <SegmentTable segments={segments} />

      <Disclaimer />
    </>
  );
}
