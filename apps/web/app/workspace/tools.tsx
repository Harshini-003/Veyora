"use client";
import { useEffect, useState } from "react";
import { Chart } from "../visuals";
import { api, metrics, Table, title, type Account, type Analytics, type Dataset, type Job, type Row } from "./api";

const fields = ["date", "product", "quantity", "price", "store", "category", "region", "customer", "transaction", "currency", "stock", "lead_time", "unit_cost", "ordering_cost", "annual_holding_cost"];
const baseline = { demand: 15, stock: 90, lead_days: 7, price: 48, order_units: 60, safety_stock: 20, ordering_cost: 10, holding_cost: 1 };
type Preview = { columns: string[]; rows: Row[]; count: number };
type Props = { section: string; account: Account; updateAccount: (value: Account) => void; dataset: string; product: string; writable: boolean; admin: boolean; quality?: Analytics["dataset"]["quality"]; onImport: (entry: Dataset) => void; onDelete: () => void };

export function Tools({ section, account, updateAccount, dataset, product, quality, writable, admin, onImport, onDelete }: Props) {
  const [file, setFile] = useState<File>();
  const [preview, setPreview] = useState<Preview>();
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [deduplicate, setDeduplicate] = useState(true);
  const [dateFormat, setDateFormat] = useState("");
  const [days, setDays] = useState(14);
  const [advanced, setAdvanced] = useState(false);
  const [job, setJob] = useState<Job>();
  const [registry, setRegistry] = useState<{ id: string; dataset: string; product: string | null; versions: { run: string; model: string; promoted_at: string }[] }[]>([]);
  const [promotion, setPromotion] = useState("");
  const [history, setHistory] = useState<Job[]>();
  const [customer, setCustomer] = useState<{ dataset: string; reference_date: string; segments: Row[]; candidates: Row[] }>();
  const [recommendations, setRecommendations] = useState<{ dataset: string; data: Row[] }>();
  const [decision, setDecision] = useState({ product: "", status: "Acknowledged", reason: "" });
  const [scenarioName, setScenarioName] = useState("");
  const [saved, setSaved] = useState<Row[]>();
  const [simulationId, setSimulationId] = useState("");
  const [scenario, setScenario] = useState(baseline);
  const [simulation, setSimulation] = useState<{ baseline: Row; modified: Row; difference: Row }>();
  const [importState, setImportState] = useState("");
  const [health, setHealth] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const extension = file?.name.split(".").pop()?.toLowerCase() || "";
  const jobId = job?.id, jobState = job?.state;
  const pending = jobState === "queued" || jobState === "running";
  useEffect(() => {
    if (!jobId || !pending) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const current = await api<Job>("/jobs/" + jobId);
        if (!active) return;
        setJob(current);
        if (["queued", "running"].includes(current.state)) timer = setTimeout(poll, 850);
      } catch (err) {
        if (active) { setError((err as Error).message); setJob(undefined); }
      }
    }
    timer = setTimeout(poll, 850);
    return () => { active = false; clearTimeout(timer); };
  }, [jobId, pending]);
  async function act(operation: () => Promise<void>) {
    setError(""); setBusy(true);
    try { await operation(); } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  function json(body: unknown, method = "POST") {
    return { method, headers: { "Content-Type": "application/json", "X-CSRF-Token": account.csrf }, body: JSON.stringify(body) };
  }
  function choose(next?: File) { setFile(next); setPreview(undefined); setMapping({}); setError(""); }
  function raw() { return { method: "POST", headers: { "X-CSRF-Token": account.csrf }, body: file }; }

  let content;
  switch (section) {
    case "Data Studio":
      content = <>
        <h2>Import a dataset</h2><p>CSV or XLSX, up to 10 MB and 100,000 rows. Review the file before approving cleaning.</p>
        <label className="drop" onDragOver={event => event.preventDefault()} onDrop={event => { event.preventDefault(); choose(event.dataTransfer.files[0]); }}>Drop a file or browse<input type="file" accept=".csv,.xlsx" onChange={event => choose(event.target.files?.[0])} />{file?.name}</label>
        <button className="button outline" disabled={!file || busy} onClick={() => void act(async () => setPreview(await api<Preview>("/datasets/preview?extension=" + encodeURIComponent(extension), raw())))}>Preview file</button>
        {preview && <><h3>Preview · {preview.count} rows</h3><Table data={preview.rows} />
          <div className="filters mapping">{fields.map(field => <label key={field}>{title(field)}<select value={mapping[field] || ""} onChange={event => {
            const next = { ...mapping };
            if (event.target.value) next[field] = event.target.value; else delete next[field];
            setMapping(next);
          }}><option value="">Auto</option>{preview.columns.map(column => <option key={column}>{column}</option>)}</select></label>)}</div>
          <label>Optional date format<input value={dateFormat} placeholder="%d/%m/%Y" onChange={event => setDateFormat(event.target.value)} /></label>
          <label className="check"><input type="checkbox" checked={deduplicate} onChange={event => setDeduplicate(event.target.checked)} /> Drop exact duplicates</label>
          <button className="button" disabled={busy} onClick={() => void act(async () => {
            const query = new URLSearchParams({ extension, name: file?.name || "Upload", mapping: JSON.stringify(mapping), deduplicate: String(deduplicate) });
            if (dateFormat) query.set("date_format", dateFormat);
            type ImportStatus = { id: string; state: string; result?: Dataset & { error?: string } };
            let status = await api<ImportStatus>("/ingestions?" + query, raw());
            setImportState(status.state);
            for (let attempt = 0; attempt < 240 && ["queued", "running"].includes(status.state); attempt++) {
              await new Promise(resolve => window.setTimeout(resolve, 750));
              status = await api<ImportStatus>("/ingestions/" + status.id);
              setImportState(status.state);
            }
            if (status.state !== "completed" || !status.result) {
              throw new Error(status.result?.error ?? "This import is still processing. Refresh the dataset list later.");
            }
            onImport(status.result); choose();
          })}>Approve cleaning and import</button></>}
        {importState && <p role="status">Import status · {importState}</p>}
        {quality && <><h2>Data quality</h2><Table data={[{ original: quality.original, processed: quality.processed, invalid: quality.invalid, duplicates: quality.duplicates, flagged_outliers: quality.flagged_outliers }]} /><h3>Original missing values</h3><Table data={metrics(quality.missing)} /></>}
        {dataset !== "demo" && <button className="button outline danger" disabled={busy} onClick={() => {
          if (!window.confirm("Delete the selected dataset and its forecast runs?")) return;
          void act(async () => { await api("/datasets/" + dataset, json({}, "DELETE")); onDelete(); });
        }}>Delete selected dataset</button>}
      </>;
      break;
    case "Forecast Lab":
      content = <><h2>Compare demand models</h2><p>Forecasts use the selected dataset and product across all dates and stores.</p>
        <div className="filters"><label>Forecast horizon<select value={days} onChange={event => setDays(Number(event.target.value))}>{[7,14,30,60,90].map(n => <option key={n} value={n}>{n} days</option>)}</select></label>
          <label className="check"><input type="checkbox" checked={advanced} onChange={event => setAdvanced(event.target.checked)} /> Include SARIMA, XGBoost and Prophet when installed</label></div>
        <button className="button" disabled={busy || pending} onClick={() => void act(async () => setJob(await api<Job>("/forecasting", json({ dataset, product: product || null, days, advanced }))))}>Run forecast</button>
        {job && <p className={pending ? "loading" : undefined} role="status">Forecast status · {job.state}</p>}
        {job?.result?.error && <p className="error">{job.result.error}</p>}
        {job?.result?.predictions && <><h2>{job.result.model}</h2><Chart points={job.result.predictions} label="Forecast units" bounds={job.result.intervals?.points} /><p>{job.result.assumption}</p></>}
        {job?.result?.models && <Table data={job.result.models.map(model => ({ model: model.model, validation_mae: model.validation_mae, test_mae: model.test?.mae ?? null, test_wape_pct: model.test?.wape_pct ?? null, test_bias_units: model.test?.bias_units ?? null }))} />}
        {job?.result?.intervals && <details open>
          <summary>{Math.round(job.result.intervals.nominal_level * 100)}% prediction intervals</summary>
          <p>{job.result.intervals.method} Held-out coverage {Math.round(job.result.intervals.held_out_coverage * 100)}% across {job.result.held_out?.length} days. Calibration used {job.result.intervals.calibration_blocks} forecast blocks.</p>
          <Table data={job.result.intervals.points} />
        </details>}
        {job?.result?.xgboost_explanation && <section>
          <h3>XGBoost feature contributions</h3>
          <p>{job.result.xgboost_explanation.note}</p>
          <Table data={job.result.xgboost_explanation.features} />
        </section>}
        {job?.result?.held_out && <><h3>Held-out predictions and residuals</h3><Table data={job.result.held_out} /></>}
        {Object.entries(job?.result?.failures ?? {}).map(([model, reason]) => <p key={model}>{model} · {reason}</p>)}
      </>;
      break;
    case "Experiments": {
      async function load() {
        const [runs, versions] = await Promise.all([api<Job[]>("/forecasting"), api<typeof registry>("/models")]);
        setHistory(runs); setRegistry(versions);
      }
      content = <><button className="button" disabled={busy} onClick={() => void act(load)}>Load experiment history</button>
        {history && <Table data={history.map(run => ({ run: run.id, state: run.state, selected_model: run.result?.model ?? null, finished_at: run.result?.finished_at ?? null }))} />}
        {admin && history?.some(run => run.state === "completed") && <form onSubmit={event => {
          event.preventDefault();
          void act(async () => { await api("/models/promote", json({ run: promotion })); await load(); });
        }}><div className="filters"><label>Completed run<select value={promotion} onChange={event => setPromotion(event.target.value)} required>
          <option value="">Select a run</option>{history.filter(run => run.state === "completed").map(run => <option key={run.id} value={run.id}>{run.result?.model} · {run.id.slice(0, 8)}</option>)}
        </select></label><button disabled={busy} className="button">Promote run</button></div></form>}
        {history && <h2>Model registry</h2>}
        {registry.map(item => <div className="signal" key={item.id}>
          <span>{item.product ?? "All products"} · {item.versions[0]?.model} · {item.versions[0]?.run.slice(0, 8)}</span>
          {admin && item.versions.length > 1 && <button className="button outline" disabled={busy} onClick={() => void act(async () => {
            await api("/models/" + item.id + "/rollback", json({})); await load();
          })}>Restore previous run</button>}
        </div>)}
      </>;
      break;
    }
    case "Customer Intelligence":
      content = <><h2>RFM segmentation</h2><p>Uses the full dataset. Gross purchase spend excludes negative-quantity returns.</p><button className="button" disabled={busy} onClick={() => void act(async () => {
        const result = await api<Omit<NonNullable<typeof customer>, "dataset">>("/customers/" + dataset);
        setCustomer({ ...result, dataset });
      })}>Segment customers</button>{customer?.dataset === dataset && <><p>Reference date · {customer.reference_date}</p><Table data={customer.segments} /><h3>Cluster candidates</h3><Table data={customer.candidates} /></>}</>;
      break;
    case "Recommendations": {
      const current = recommendations?.dataset === dataset ? recommendations.data : undefined;
      async function load() {
        setRecommendations({ dataset, data: await api<Row[]>("/recommendations/" + dataset) });
      }
      content = <><h2>Replenishment actions</h2><p>Recommendations use the full selected dataset.</p>
        <button className="button outline" disabled={busy} onClick={() => void act(load)}>Load recommendations</button>
        {current && <Table data={current} />}
        {writable && current?.length ? <form onSubmit={event => {
          event.preventDefault();
          void act(async () => { await api("/recommendations/" + dataset, json(decision, "PUT")); await load(); });
        }}><div className="filters">
          <label>Recommendation product<select value={decision.product} onChange={event => setDecision({ ...decision, product: event.target.value })} required><option value="">Select product</option>{current.map(row => <option key={String(row.product)}>{row.product}</option>)}</select></label>
          <label>Status<select value={decision.status} onChange={event => setDecision({ ...decision, status: event.target.value })}>{["Open", "Acknowledged", "Resolved", "Dismissed"].map(status => <option key={status}>{status}</option>)}</select></label>
          <label>Reason<input maxLength={500} required={decision.status === "Dismissed"} value={decision.reason} onChange={event => setDecision({ ...decision, reason: event.target.value })} /></label>
          <button className="button" disabled={busy}>Update recommendation</button>
        </div></form> : null}
      </>;
      break;
    }
    case "What-if Simulator":
      content = <><h2>Simulated estimates</h2><p>The entered price and demand are independent. Orders arrive after lead time.</p><form onSubmit={event => {
        event.preventDefault(); void act(async () => {
          const result = await api<NonNullable<typeof simulation> & { id?: string }>("/simulations", json({ baseline, modified: scenario, name: scenarioName.trim() || null, dataset }));
          setSimulation(result); setSimulationId(result.id ?? "");
        });
      }}><div className="filters mapping">{Object.entries(scenario).map(([name,value]) => <label key={name}>{title(name)}<input type="number" min="0" max={name === "lead_days" ? 365 : 100000000} step="any" required value={value} onChange={event => setScenario({ ...scenario, [name]: Number(event.target.value) })} /></label>)}</div>
        <div className="filters">{writable && <label>Save as (optional)<input maxLength={100} value={scenarioName} onChange={event => setScenarioName(event.target.value)} /></label>}</div><div className="actions"><button className="button" disabled={busy}>Calculate scenario</button><button className="button outline" type="button" onClick={() => { setScenario(baseline); setSimulation(undefined); setScenarioName(""); setSimulationId(""); }}>Reset</button></div>
      </form>{simulation && <Table data={Object.keys(simulation.baseline).map(key => ({ metric: title(key), baseline: simulation.baseline[key], modified: simulation.modified[key], change: simulation.difference[key] }))} />}
        {simulationId && <a className="button outline" href={`/api/v1/simulations/${simulationId}/export`} download>Download saved scenario ↓</a>}
        <button className="button outline" disabled={busy} onClick={() => void act(async () => {
          const results = await api<Row[]>("/simulations");
          setSaved(results.map(row => ({ id: row.id, name: row.name, created_at: row.created_at })));
        })}>Load saved scenarios</button>
        {saved?.map(row => <div className="signal" key={String(row.id)}><strong>{row.name}</strong><a href={`/api/v1/simulations/${row.id}/export`} download>CSV ↓</a></div>)}
      </>;
      break;
    case "Reports":
      content = <><h2>Dataset exports</h2><p>Exports cover the full dataset.</p>{["demand", "inventory", "cleaned"].map(kind => <div className="signal" key={kind}><strong>{title(kind)}</strong><div className="actions">{["csv","xlsx","pdf"].map(format => <a className="button outline" key={format} href={`/api/v1/reports/${dataset}?kind=${kind}&format=${format}`} download>{format.toUpperCase()} ↓</a>)}</div></div>)}</>;
      break;
    case "Settings":
      content = <><h2>Motion preferences</h2><label>Animation<select disabled={busy} value={account.motion} onChange={event => {
        const motion = event.target.value;
        void act(async () => { await api("/users/preferences", json({ motion }, "PUT")); updateAccount({ ...account, motion }); });
      }}><option value="system">Follow device setting</option><option value="off">Disable animations</option><option value="full">Enable supported animations</option></select></label></>;
      break;
    case "System Health":
      content = <><h2>API liveness</h2><button className="button" disabled={busy} onClick={() => void act(async () => setHealth((await api<{ status: string }>("/health")).status))}>Check API</button>{health && <p role="status">API status · {health}</p>}</>;
      break;
    default:
      return null;
  }
  return <section className="panel" aria-busy={busy}>{error && <p className="error" role="alert">{error}</p>}{content}</section>;
}
