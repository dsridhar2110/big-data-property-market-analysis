import { getAnomalies } from "@/lib/data";
import { KpiCard, PageHeader, Disclaimer } from "@/components/Cards";
import { Worklist } from "@/components/Worklist";
import { num } from "@/lib/format";

export default async function MispricingPage() {
  const a = await getAnomalies();

  return (
    <>
      <PageHeader
        kicker="Mispricing"
        title="Transactions worth a human second look"
        subtitle={`Every sale from ${a.scored_from_year} onward is scored against the model's fair-price estimate. A transaction is flagged when it sits more than ${a.flag_pct}% away — roughly 3× the model's typical error, so it is clearly outside normal uncertainty.`}
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-8">
        <KpiCard label="Sales scored" value={num(a.n_scored)} sub={`from ${a.scored_from_year}`} />
        <KpiCard label="Flagged" value={num(a.n_flagged)} sub={`±${a.flag_pct}% from fair value`} />
        <KpiCard label="Flag rate" value={`${a.pct_flagged}%`} sub="of scored sales" />
        <KpiCard label="Worklist" value={num(a.overpriced.length + a.underpriced.length)} sub="ranked for review" />
      </div>

      <Worklist over={a.overpriced} under={a.underpriced} />

      <Disclaimer />
    </>
  );
}
