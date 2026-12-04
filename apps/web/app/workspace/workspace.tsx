"use client";
import Link from "../edition-link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { publicDemo } from "../edition";
import { demoSections, loadSnapshot, Showcase } from "./showcase";
import { Chart } from "../visuals";
import { api, format, metrics, Table, type Account, type Analytics, type Dataset } from "./api";
import { Tools } from "./tools";
import { Recovery } from "./recovery";
import { Administration } from "./administration";

type Space = { id: string; name: string; role: string };
const publicSections = ["Overview", "Exploratory Analysis", "Inventory", "Revenue", "Seasonality", "Recommendations"];
const privateSections = ["Data Studio", "Forecast Lab", "Experiments", "Customer Intelligence", "What-if Simulator", "Reports", "Settings", "System Health"];
const sectionSlug = (name: string) => name.toLowerCase().replaceAll(" ", "-");

export function Workspace() {
  const params = useSearchParams();
  const demoMode = publicDemo || params.get("demo") === "1";
  const resetToken = params.get("reset");
  const [recovering, setRecovering] = useState(false);
  const [account, setAccount] = useState<Account>();
  const [checking, setChecking] = useState(true);
  const [registering, setRegistering] = useState(false);
  const [section, setSection] = useState("Overview");
  const [collapsed, setCollapsed] = useState(false);
  const [spaces, setSpaces] = useState<Space[]>([]);
  const [space, setSpace] = useState("");
  const [dataset, setDataset] = useState("demo");
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [product, setProduct] = useState("");
  const [store, setStore] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [data, setData] = useState<Analytics>();
  const [error, setError] = useState("");
  const [dataError, setDataError] = useState("");
  const [busy, setBusy] = useState(false);
  const signedIn = Boolean(account) && !demoMode;

  const membership = spaces.find(item => item.id === space);

  useEffect(() => { if (publicDemo) return; api<Account>("/auth/me").then(setAccount).catch(() => {}).finally(() => setChecking(false)); }, []);
  useEffect(() => {
    if (!signedIn) return;
    let active = true;
    api<Space[]>("/workspaces").then(items => {
      if (!active || !items.length) return;
      const cookie = document.cookie.split("; ").find(value => value.startsWith("veyora_workspace="))?.split("=")[1];
      const selected = items.find(item => item.id === cookie) ?? items[0];
      setSpaces(items);
      document.cookie = "veyora_workspace=" + selected.id + "; Path=/; SameSite=Lax";
      setSpace(selected.id);
    }).catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [signedIn]);
  useEffect(() => {
    if (!signedIn || !space) return;
    let active = true;
    api<Dataset[]>("/datasets").then(items => { if (active) setDatasets(items); }).catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [signedIn, space]);
  useEffect(() => {
    if (!demoMode && (!signedIn || !space)) return;
    let active = true;
    const query = new URLSearchParams();
    if (product) query.set("product", product);
    if (signedIn && store) query.set("store", store);
    if (signedIn && start) query.set("start", start);
    if (signedIn && end) query.set("end", end);
    const response = publicDemo ? loadSnapshot().then(snapshot => product ? snapshot.by_product[product] : snapshot.aggregate) : api<Analytics>(`${signedIn ? "/analytics/" + dataset : "/demo"}?${query}`);
    response.then(value => {
      if (active) { setData(value); setDataError(""); }
    }).catch(err => { if (active) { setData(undefined); setDataError(err.message); } });
    return () => { active = false; };
  }, [signedIn, demoMode, space, dataset, product, store, start, end]);

  async function act(operation: () => Promise<void>) {
    setError(""); setBusy(true);
    try { await operation(); } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  function select(id: string) {
    setData(undefined); setDataError(""); setDataset(id); setProduct(""); setStore(""); setStart(""); setEnd("");
  }
  function switchSpace(id: string) {
    document.cookie = "veyora_workspace=" + id + "; Path=/; SameSite=Lax";
    setSpace(id);
    setDatasets([]);
    select("demo");
    setSection("Overview");
  }
  if (!publicDemo && (resetToken || recovering)) return <Recovery token={resetToken} back={() => setRecovering(false)} />;
  if (checking && !demoMode) return <main id="main" className="section" aria-busy="true">Loading workspace…</main>;
  if (!signedIn && !demoMode) return <main id="main" className="auth">
    <Link className="brand" href="/">✧ VEYORA</Link>
    <form className="panel" onSubmit={event => {
      event.preventDefault();
      const body = JSON.stringify(Object.fromEntries(new FormData(event.currentTarget)));
      void act(async () => {
        await api(registering ? "/auth/register" : "/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body });
        setAccount(await api<Account>("/auth/me"));
      });
    }}>
      <h1>{registering ? "Create your workspace" : "Sign in to VEYORA"}</h1>
      <label>Email<input name="email" type="email" autoComplete="email" required /></label>
      <label>Password<input name="password" type="password" minLength={12} maxLength={128} autoComplete={registering ? "new-password" : "current-password"} required /></label>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button" disabled={busy}>{registering ? "Create account" : "Sign in"}</button>
      <button className="link" type="button" onClick={() => { setRegistering(!registering); setError(""); }}>{registering ? "Already have an account? Sign in" : "Create an account"}</button>
      <button className="link" type="button" onClick={() => setRecovering(true)}>Forgot password?</button>
      <Link href="/workspace?demo=1">Explore the sample workspace ↗</Link>
    </form>
  </main>;

  const navigation = publicDemo ? [...publicSections, ...demoSections] : [...publicSections];
  if (signedIn) {
    navigation.push(...privateSections.filter(item => membership?.role !== "Business Viewer" || !["Data Studio", "Forecast Lab"].includes(item)));
    if (membership?.role === "Administrator") navigation.push("Administration");
  }
  const visibleSection = publicDemo
    ? navigation.find(item => sectionSlug(item) === params.get("section")) ?? "Overview"
    : navigation.includes(section) ? section : "Overview";
  function navigate(item: string) {
    setError("");
    if (!publicDemo) {
      setSection(item);
      return;
    }
    if (item === visibleSection) return;
    const url = new URL(window.location.href);
    if (item === "Overview") url.searchParams.delete("section");
    else url.searchParams.set("section", sectionSlug(item));
    window.history.pushState(null, "", url);
  }
  const quality = data?.dataset.quality;
  return <div className={`workspace ${collapsed ? "collapsed" : ""}`} data-motion={account?.motion}>
    <aside className="sidebar"><Link className="brand" href="/">✧ <span>VEYORA</span></Link><button className="link toggle" aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>{collapsed ? "Expand" : "Collapse"}</button>
      <nav aria-label="Workspace navigation">{navigation.map(item => <button key={item} title={item} aria-label={item} aria-current={visibleSection === item ? "page" : undefined} onClick={() => navigate(item)}><span aria-hidden="true">◇</span><span className="nav-name">{item}</span></button>)}</nav>
      <p className="sidebar-note">{demoMode ? "Public sample workspace" : account?.email}</p>
    </aside>
    <main id="main" className="workspace-main">
      <header className="workspace-head"><div><p className="eyebrow">{!signedIn || dataset === "demo" ? "Synthetic sample data" : "Private workspace"}</p><h1>{visibleSection === "Overview" ? "Executive Overview" : visibleSection}</h1></div>
        {publicDemo ? null : demoMode ? <Link className="button outline" href="/workspace">My workspace ↗</Link> : <button className="button outline" disabled={busy} onClick={() => void act(async () => {
          await api("/auth/logout", { method: "POST", headers: { "X-CSRF-Token": account?.csrf ?? "" } });
          document.cookie = "veyora_workspace=; Max-Age=0; Path=/; SameSite=Lax"; setAccount(undefined); setRegistering(false); setSpaces([]); setSpace(""); setDatasets([]); select("demo"); setSection("Overview");
        })}>Sign out</button>}
      </header>
      <div className="filters">
        {signedIn && <label>Workspace<select value={space} onChange={event => switchSpace(event.target.value)}>{spaces.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
        {signedIn && <label>Dataset<select value={dataset} onChange={e => select(e.target.value)}><option value="demo">Celestial Retail · synthetic</option>{datasets.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
        {(!publicDemo || !demoSections.includes(visibleSection)) && <label>Product<select value={product} onChange={e => setProduct(e.target.value)}><option value="">All products</option>{data?.products.map(item => <option key={item}>{item}</option>)}{product && !data?.products.includes(product) && <option>{product}</option>}</select></label>}
        {signedIn && <><label>Store<select value={store} onChange={e => setStore(e.target.value)}><option value="">All stores</option>{data?.stores.map(item => <option key={item}>{item}</option>)}{store && !data?.stores.includes(store) && <option>{store}</option>}</select></label>
          <label>From<input type="date" value={start} onChange={e => setStart(e.target.value)} /></label><label>Through<input type="date" value={end} onChange={e => setEnd(e.target.value)} /></label></>}
      </div>
      {(error || dataError) && <p className="error" role="alert">{error || dataError}</p>}
      {!data && !dataError && <p className="loading" role="status">Calculating dataset results…</p>}
      {visibleSection === "Overview" && data && <>
        <div className="metrics">{[["Units sold", data.overview.units_sold], ["Products", data.overview.products], ["Records retained", `${quality?.retention_pct}%`], ["Inventory alerts", data.recommendations.length]].map(([label, value]) => <article key={label}><p>{label}</p><strong>{format(value)}</strong></article>)}</div>
        <div className="dashboard-grid"><section className="panel"><h2>Observed demand</h2><Chart points={data.trend} label="Daily units sold" /></section><section className="panel"><h2>Inventory signals</h2>{data.inventory.length ? data.inventory.map(row => <div className="signal" key={String(row.product)}><strong>{row.product}</strong><span>{row.risk}</span></div>) : <p>{data.warnings.inventory || "No consistent stock inputs found."}</p>}</section></div>
      </>}
      {visibleSection === "Exploratory Analysis" && data && <div className="dashboard-grid"><section className="panel"><h2>Quantity distribution</h2><Table data={data.eda.histogram} /><h3>Net units by product</h3><Table data={metrics(data.eda.product_units)} /></section><section className="panel"><h2>Descriptive statistics</h2><Table data={metrics(data.eda.statistics)} /><h3>Quantity quartiles</h3><Table data={data.eda.quantity_box} /><h3>Numeric correlations</h3><p>Pearson correlation describes association.</p><Table data={data.eda.correlations} /></section></div>}
      {visibleSection === "Inventory" && data && <section className="panel"><h2>Stock exposure by product</h2><p>Trailing 28-day recorded demand and a 95% service-level assumption. Risk labels are rules based.</p>{data.warnings.inventory && <p>{data.warnings.inventory}</p>}<Table data={data.inventory} /></section>}
      {visibleSection === "Revenue" && data && <section className="panel"><h2>Net sales by currency</h2>{data.overview.net_sales ? <Table data={metrics(data.overview.net_sales)} /> : <p>Map price and currency to calculate net sales.</p>}<p>Returned units · {format(data.overview.returned_units)}</p><h3>Revenue breakdown</h3><Table data={data.revenue} /></section>}
      {visibleSection === "Seasonality" && data && <section className="panel"><h2>Mean recorded daily demand by weekday</h2><Table data={metrics(data.eda.seasonality)} /><h3>Monthly demand</h3><Table data={data.calendar.monthly} /><h3>Quarterly demand</h3><Table data={data.calendar.quarterly} /><h3>Observed extremes</h3><Table data={[{ period: "Peak", ...data.calendar.peak }, { period: "Low", ...data.calendar.low }]} /></section>}
      {visibleSection === "Recommendations" && !signedIn && data && <section className="panel"><h2>Replenishment actions</h2><Table data={data.recommendations} /></section>}
      {publicDemo && demoSections.includes(visibleSection) && <Showcase section={visibleSection} />}
      {signedIn && account && visibleSection === "Administration" && <Administration key={space} account={account} />}
      {signedIn && account && visibleSection === "Settings" && <form className="panel" onSubmit={event => {
        event.preventDefault();
        const body = JSON.stringify(Object.fromEntries(new FormData(event.currentTarget)));
        void act(async () => {
          const created = await api<Space>("/workspaces", { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF-Token": account.csrf }, body });
          setSpaces(current => [...current, created]); switchSpace(created.id);
        });
      }}><label>New workspace name<input name="name" maxLength={100} required /></label><button disabled={busy} className="button">Create workspace</button></form>}
      {signedIn && account && <Tools key={space} admin={membership?.role === "Administrator"} writable={membership?.role !== "Business Viewer"} section={visibleSection} account={account} updateAccount={setAccount} dataset={dataset} product={product} quality={quality} onImport={entry => { setDatasets(current => [...current, entry]); select(entry.id); }} onDelete={() => { setDatasets(current => current.filter(item => item.id !== dataset)); select("demo"); }} />}
    </main>
  </div>;
}
