import Link from "./edition-link";
import { publicDemo } from "./edition";
import { Constellation } from "./visuals";

export default function Home() {
  return <>
    <header className="header"><Link className="brand" href="/">✧ VEYORA</Link><nav><a href="#capabilities">Capabilities</a><a href="#methodology">Methodology</a>{publicDemo ? <Link href="/workspace">Sample workspace</Link> : <Link href="/workspace">Sign in</Link>}</nav></header>
    <main id="main">
      <section className="hero">
        <Constellation />
        <div className="hero-copy">
          <p className="eyebrow">Predictive supply chain intelligence</p>
          <h1>Predict the unseen.<br /><em>Master the future.</em></h1>
          <p className="intro">Transform historical sales into demand forecasts, inventory decisions and a clearer view of what comes next.</p>
          <div className="actions">{publicDemo ? <Link className="button" href="/workspace">View Interactive Demo ↗</Link> : <><Link className="button" href="/workspace">Explore Workspace ↗</Link><Link className="button outline" href="/workspace?demo=1">View Interactive Demo</Link></>}</div>
        </div>
        <p className="edition">Celestial Noir Edition</p>
      </section>
      <section className="section" id="capabilities">
        <h2>From data to decisions</h2>
        <div className="capabilities">
          <article><span aria-hidden>⌁</span><h3>Demand forecasting</h3><p>Compare chronological forecast errors before committing to a planning horizon.</p></article>
          <article><span aria-hidden>◇</span><h3>Inventory intelligence</h3><p>Connect stock, lead time and demand to reorder points and shortage exposure.</p></article>
          <article><span aria-hidden>◎</span><h3>Customer intelligence</h3><p>Explore purchasing behavior with recency, frequency and monetary segmentation.</p></article>
        </div>
      </section>
      <section className="section method" id="methodology"><h2>See how each decision is made</h2><p>Review the cleaning report for a versioned dataset, compare against simple forecasting baselines, and inspect held-out evaluation metrics.</p><Link href="/workspace?demo=1">Inspect sample data ↗</Link></section>
    </main>
    <footer className="header"><Link className="brand" href="/">✧ VEYORA</Link><nav aria-label="Footer"><Link href="/about">About</Link><Link href="/privacy">Data handling</Link><Link href="/terms">Use of forecasts</Link></nav></footer>
  </>;
}
