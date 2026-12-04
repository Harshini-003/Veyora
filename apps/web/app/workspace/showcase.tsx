"use client";

import { useEffect, useState } from "react";
import { siteBase } from "../edition";
import { Chart } from "../visuals";
import { Table, type Analytics, type Job, type Row } from "./api";

export const demoSections = ["Forecast Lab", "Customer Intelligence", "What-if Simulator", "Reports"];

type Forecast = NonNullable<Job["result"]>;
type Snapshot = {
  dataset_version: string;
  aggregate: Analytics;
  by_product: Record<string, Analytics>;
  forecasts: Record<string, Forecast>;
  customers: Record<string, unknown>;
};

let pending: Promise<Snapshot> | undefined;
export function loadSnapshot() {
  pending ??= fetch(siteBase + "/demo/snapshot.json").then(response => {
    if (!response.ok) throw new Error("The synthetic sample snapshot could not be loaded.");
    return response.json() as Promise<Snapshot>;
  }).catch(error => {
    pending = undefined;
    throw error;
  });
  return pending;
}

function downloadDemand(analytics: Analytics) {
  const csv = ["date,synthetic_units", ...analytics.trend.map(point => `${point.date},${point.value}`)].join("\n") + "\n";
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "veyora-synthetic-demand.csv";
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function plan(stock: number, dailyDemand: number, leadDays: number) {
  return {
    coverage: dailyDemand ? Math.round(stock / dailyDemand * 100) / 100 : null,
    shortfall: Math.max(0, stock < dailyDemand * leadDays ? dailyDemand * leadDays - stock : 0),
  };
}

function Scenario() {
  const [stock, setStock] = useState(120);
  const [demand, setDemand] = useState(24);
  const [lead, setLead] = useState(7);
  const current = plan(stock, demand, lead);
  const baseline = plan(120, 24, 7);
  return <section className="panel">
    <h2>Simulated inventory exposure</h2>
    <p>Change sample inventory, daily demand and lead time. The browser calculates coverage and a lead-time shortfall assuming steady demand and no receipts.</p>
    <div className="filters">
      <label>Stock<input type="number" min={0} max={10000} value={stock} onChange={event => setStock(Math.min(10000, Math.max(0, Number(event.target.value))))} /></label>
      <label>Daily demand<input type="number" min={0} max={1000} value={demand} onChange={event => setDemand(Math.min(1000, Math.max(0, Number(event.target.value))))} /></label>
      <label>Lead time in days<input type="number" min={0} max={365} value={lead} onChange={event => setLead(Math.min(365, Math.max(0, Number(event.target.value))))} /></label>
    </div>
    <Table data={[{ measure: "Coverage in days", baseline: baseline.coverage, simulated: current.coverage },
      { measure: "Shortage units", baseline: baseline.shortfall, simulated: current.shortfall }]} />
  </section>;
}

function ForecastReview({ forecasts }: { forecasts: Snapshot["forecasts"] }) {
  const [horizon, setHorizon] = useState("14");
  const result = forecasts[horizon];
  const holdout = result.held_out?.filter(row => typeof row.date === "string" &&
    typeof row.actual === "number" && typeof row.predicted === "number") ?? [];
  return <section className="panel">
    <h2>Saved forecast comparison</h2>
    <p>Models were trained and evaluated offline on aggregate synthetic demand. Select a saved run to inspect its separate holdout and calibrated uncertainty.</p>
    <label>Forecast horizon<select value={horizon} onChange={event => setHorizon(event.target.value)}>
      {Object.keys(forecasts).map(days => <option key={days} value={days}>{days} days</option>)}
    </select></label>
    <h3>{result.model}</h3>
    {result.predictions && <Chart points={result.predictions} label="Forecast units" bounds={result.intervals?.points} />}
    {result.intervals && <p>Nominal {Math.round(result.intervals.nominal_level * 100)}% intervals covered {Math.round(result.intervals.held_out_coverage * 100)}% of held-out days. {result.intervals.method}</p>}
    <h3>Actual versus predicted demand</h3>
    {holdout.length > 0 && <Chart points={holdout.map(row => ({ date: String(row.date), value: Number(row.actual) }))}
      comparison={holdout.map(row => ({ date: String(row.date), value: Number(row.predicted) }))} label="Held-out actual and predicted units" />}
    <p>Gold line shows actual demand. Dashed platinum line shows predictions.</p>
    <details><summary>Held-out observations</summary><Table data={holdout} /></details>
    <h3>Model comparison</h3>
    <Table data={result.models?.map(model => ({ model: model.model, validation_MAE: model.validation_mae, test_MAE: model.test?.mae ?? null })) ?? []} />
    {result.xgboost_explanation && <><h3>XGBoost feature contributions</h3><p>{result.xgboost_explanation.note}</p><Table data={result.xgboost_explanation.features} /></>}
  </section>;
}

export function Showcase({ section }: { section: string }) {
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    loadSnapshot().then(value => { if (active) setSnapshot(value); })
      .catch(reason => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, []);
  if (section === "What-if Simulator") return <Scenario />;
  if (error) return <p role="alert" className="error">{error}</p>;
  if (!snapshot) return <p role="status">Loading synthetic analysis…</p>;
  if (section === "Forecast Lab") return <ForecastReview forecasts={snapshot.forecasts} />;
  if (section === "Customer Intelligence") {
    const segments = snapshot.customers.segments as Row[] | undefined;
    const candidates = snapshot.customers.candidates as Row[] | undefined;
    return <section className="panel">
      <h2>Synthetic RFM customer groups</h2>
      <p>Saved recency, frequency and monetary-value clustering on Celestial Retail sample transactions.</p>
      <Table data={segments ?? []} />
      <h3>Cluster candidates</h3>
      <Table data={candidates ?? []} />
    </section>;
  }
  return <section className="panel">
    <h2>Sample demand report</h2>
    <p>Download the daily synthetic aggregate behind the executive chart.</p>
    <button className="button" onClick={() => downloadDemand(snapshot.aggregate)}>Download demand CSV</button>
  </section>;
}
