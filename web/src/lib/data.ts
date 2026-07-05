// Build-time data layer. Reads the precomputed JSON the Python/Spark engine exported
// into public/data. Server-only (fs) — pages import these and are statically rendered.
import { promises as fs } from "fs";
import path from "path";

const DIR = path.join(process.cwd(), "public", "data");

async function read<T>(name: string): Promise<T> {
  return JSON.parse(await fs.readFile(path.join(DIR, name), "utf8")) as T;
}

export type Overview = {
  n_total: number; last_year: number; year_min: number; year_max: number;
  median_house: number; median_unit: number; yoy_house_pct: number; yoy_unit_pct: number;
  n_post_codes: number; n_councils: number; model_med_ape: number; model_r2_log: number;
  n_flagged: number; n_scored: number;
  top_mover: { post_code: string; cagr_pct: number; median_now: number } | null;
};

export type Segment = {
  post_code: string; median: number; n: number; yoy_pct: number | null; type: string;
};

export type ModelMetrics = {
  n_train: number; n_test: number; test_years: string;
  model: { med_ape: number; mae: number; medae: number; r2_log: number; r2_price: number };
  baseline: { med_ape: number; mae: number; r2_log: number };
  med_ape_by_type: Record<string, number>;
  med_ape_by_band: Record<string, { med_ape: number; n: number }>;
  importances: { feature: string; importance: number }[];
  features: { categorical: string[]; numeric: string[] };
  charts: string[];
};

export type Forecast = {
  trend: {
    years: number[];
    series: Record<string, { median: (number | null)[]; n: number[] }>;
    projection: Record<string, { year: number; median: number; projected: boolean }[]>;
  };
  hottest: HotSegment[]; coolest: HotSegment[];
  fit_years: number; projected_years: number;
};
export type HotSegment = {
  post_code: string; cagr_pct: number; median_now: number; median_then: number;
  from_year: number; to_year: number; n: number;
};

export type AnomalyRow = {
  property_id: number; address: string; post_code: string; property_type: string;
  date: string; actual: number; predicted: number; residual_pct: number;
};
export type Anomalies = {
  scored_from_year: number; n_scored: number; flag_pct: number; n_flagged: number;
  pct_flagged: number; overpriced: AnomalyRow[]; underpriced: AnomalyRow[];
};

export const getOverview = () => read<Overview>("overview.json");
export const getSegments = () => read<{ last_year: number; segments: Segment[] }>("segments.json");
export const getModel = () => read<ModelMetrics>("model.json");
export const getForecast = () => read<Forecast>("forecast.json");
export const getAnomalies = () => read<Anomalies>("anomalies.json");
