"use client";
import { useEffect, useState } from "react";
import { api, Table, type Account, type Row } from "./api";

export function Administration({ account }: { account: Account }) {
  const [members, setMembers] = useState<Row[]>([]);
  const [audit, setAudit] = useState<Row[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function load() {
    const state = await api<{ members: Row[]; audit: Row[] }>("/admin");
    setMembers(state.members); setAudit(state.audit);
  }
  useEffect(() => {
    let active = true;
    api<{ members: Row[]; audit: Row[] }>("/admin").then(state => {
      if (!active) return;
      setMembers(state.members);
      setAudit(state.audit);
    }).catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  return <section className="panel"><h2>Workspace membership</h2><Table data={members} />
    <form onSubmit={event => {
      event.preventDefault();
      const form = event.currentTarget;
      const body = JSON.stringify(Object.fromEntries(new FormData(form)));
      setBusy(true); setError("");
      api("/admin/members", { method: "PUT", headers: { "Content-Type": "application/json", "X-CSRF-Token": account.csrf }, body })
        .then(load).then(() => form.reset()).catch(err => setError(err.message)).finally(() => setBusy(false));
    }}>
      <div className="filters"><label>Registered account<input name="email" type="email" required /></label>
        <label>Role<select name="role">{["Business Viewer", "Analyst", "Administrator"].map(role => <option key={role}>{role}</option>)}</select></label>
        <button className="button" disabled={busy}>Save membership</button></div>
    </form>
    {error && <p className="error" role="alert">{error}</p>}
    <h2>Recent audit events</h2><Table data={audit} />
  </section>;
}
