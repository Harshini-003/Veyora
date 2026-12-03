import { Suspense } from "react";
import { Workspace } from "./workspace";
export default function Page() {
  return <Suspense fallback={<main id="main" className="section" aria-busy="true">Loading workspace…</main>}><Workspace /></Suspense>;
}
