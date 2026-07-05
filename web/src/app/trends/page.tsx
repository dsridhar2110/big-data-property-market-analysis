import { getForecast } from "@/lib/data";
import { Card, PageHeader, Disclaimer } from "@/components/Cards";
import { TrendChart } from "@/components/TrendChart";
import { money, num, pct } from "@/lib/format";

export default async function TrendsPage() {
  const f = await getForecast();

  const MoverRow = ({ h, up }: { h: (typeof f.hottest)[number]; up: boolean }) => (
    <div className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
      <div>
        <span className="font-medium text-slate-900 tnum">{h.post_code}</span>
        <span className="text-xs text-slate-400 ml-2">{num(h.n)} sales · {h.from_year}→{h.to_year}</span>
      </div>
      <div className="text-right">
        <span className={`tnum font-semibold ${up ? "text-emerald-600" : "text-rose-600"}`}>{pct(h.cagr_pct)}/yr</span>
        <span className="text-xs text-slate-400 ml-2">{money(h.median_now)}</span>
      </div>
    </div>
  );

  return (
    <>
      <PageHeader
        kicker="Trends & Forecast"
        title="Where the market has been — and a simple read on where it's going"
        subtitle="Median sale price by year with a transparent straight-line projection. The projection is deliberately simple and explainable, not a black-box time-series model."
      />

      <Card className="p-5 mb-8">
        <TrendChart forecast={f} />
      </Card>

      <div className="grid md:grid-cols-2 gap-5">
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-2">Fastest-growing post codes</h3>
          <p className="text-xs text-slate-400 mb-3">5-year compound annual growth in median price (min. volume)</p>
          {f.hottest.map((h) => <MoverRow key={h.post_code} h={h} up />)}
        </Card>
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-2">Coolest post codes</h3>
          <p className="text-xs text-slate-400 mb-3">Weakest recent growth — where the model sees softening</p>
          {f.coolest.map((h) => <MoverRow key={h.post_code} h={h} up={h.cagr_pct > 0} />)}
        </Card>
      </div>

      <Disclaimer />
    </>
  );
}
