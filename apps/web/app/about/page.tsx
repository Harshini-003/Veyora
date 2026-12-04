import Link from "../edition-link";
import { publicDemo } from "../edition";

export default function About() {
  return <main id="main" className="section">
    <Link className="brand" href="/">✧ VEYORA</Link>
    <h1>About VEYORA</h1>
    <p>VEYORA helps analysts and retail planners interpret historical demand and review stock decisions. The public demonstration uses synthetic sales, customer and stock records.</p>
    <h2>Getting started</h2>
    {publicDemo ? <p>Explore synthetic retail analytics, saved forecast comparisons, and browser-calculated planning scenarios. The public workspace contains no account or upload forms.</p> : <p>Open the sample workspace or register to import sales records. A CSV or XLSX file needs a date, product identifier and signed quantity. Add price and currency for revenue reporting, customer and transaction identifiers for segmentation, and stock and lead time for inventory analysis.</p>}
    <div className="actions"><Link className="button" href="/workspace?demo=1">Open sample workspace</Link>{!publicDemo && <Link className="button outline" href="/workspace">Sign in</Link>}</div>
  </main>;
}
