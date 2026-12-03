export type Value = string | number | boolean | null;
export type Row = Record<string, Value>;
export type Dataset = { id: string; name: string };
export type Account = { email: string; csrf: string; motion: string };
export type Analytics = {
  dataset: Dataset & { quality: { original: number; processed: number; invalid: number; duplicates: number; flagged_outliers: number; retention_pct: number; missing: Record<string, number> } };
  overview: { units_sold: number; returned_units: number; products: number; net_sales?: Record<string, number> };
  products: string[]; stores: string[]; trend: { date: string; value: number }[];
  inventory: Row[]; recommendations: Row[]; warnings: Record<string, string>;
  revenue: Row[]; calendar: { monthly: Row[]; quarterly: Row[]; peak: Row; low: Row };
  eda: { correlations: Row[]; quantity_box: Row[]; statistics: Record<string, number>; histogram: Row[]; seasonality: Record<string, number>; product_units: Record<string, number> };
};
export type Job = { id: string; state: string; result?: {
  xgboost_explanation?: { features: { feature: string; split_gain: number; mean_abs_shap: number; latest_shap: number }[]; rows_explained: number; note: string } | null;
  intervals?: { nominal_level: number; calibration_blocks: number; held_out_coverage: number; mean_interval_width: number; method: string; points: { date: string; lower: number; upper: number }[] } | null;
  model?: string; predictions?: Analytics["trend"]; assumption?: string; error?: string;
  models?: { model: string; validation_mae: number; test: Record<string, number | null> | null }[];
  held_out?: Row[]; failures?: Record<string, string>; finished_at?: string;
} };
export const title = (value: string) => value.replaceAll("_", " ").replace(/^./, match => match.toUpperCase());
export const format = (value: Value) => value === null ? "Unavailable" : typeof value === "number" ? value.toLocaleString(undefined, { maximumFractionDigits: 4 }) : String(value);
export const metrics = (object: Record<string, Value>) => Object.entries(object).map(([key, value]) => ({ metric: title(key), value }));

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch("/api/v1" + path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = body.detail;
    throw new Error(typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map(item => item.msg).join(" ") : `Request failed (${response.status}).`);
  }
  return response.json();
}

export function Table({ data }: { data: Row[] }) {
  if (!data.length) return <p className="muted">No results available.</p>;
  const keys = Object.keys(data[0]);
  return <div className="table-wrap"><table><thead><tr>{keys.map(key => <th key={key} scope="col">{title(key)}</th>)}</tr></thead><tbody>{data.map((row, index) => <tr key={index}>{keys.map(key => <td key={key}>{format(row[key] ?? null)}</td>)}</tr>)}</tbody></table></div>;
}
