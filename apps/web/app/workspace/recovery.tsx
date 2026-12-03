"use client";
import Link from "next/link";
import { useState } from "react";
import { api } from "./api";

export function Recovery({ token, back }: { token: string | null; back: () => void }) {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  return <main id="main" className="auth"><Link className="brand" href="/">✧ VEYORA</Link>
    <form className="panel" onSubmit={event => {
      event.preventDefault();
      const form = Object.fromEntries(new FormData(event.currentTarget));
      setPending(true); setMessage(""); setError("");
      api(token ? "/auth/reset" : "/auth/recovery", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...form, token }) })
        .then(() => setMessage(token ? "Password updated. Sign in with your new password." : "If the address is registered, a recovery link will be sent. Local development writes it to the mail folder."))
        .catch(err => setError(err.message)).finally(() => setPending(false));
    }}>
      <h1>Reset your password</h1>
      {token ? <label>New password<input name="password" type="password" minLength={12} maxLength={128} autoComplete="new-password" required /></label> :
        <label>Email<input name="email" type="email" autoComplete="email" required /></label>}
      {message && <p role="status">{message}</p>}{error && <p className="error" role="alert">{error}</p>}
      <button className="button" disabled={pending}>{token ? "Update password" : "Request reset link"}</button>
      {token ? <Link href="/workspace">Back to sign in</Link> : <button type="button" className="link" onClick={back}>Back to sign in</button>}
    </form></main>;
}
