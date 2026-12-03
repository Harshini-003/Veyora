import Link from "next/link";

export default function Privacy() {
  return <main id="main" className="section">
    <Link className="brand" href="/">✧ VEYORA</Link>
    <h1>Data handling</h1>
    <p>VEYORA stores account email, a password hash, session records and motion preferences. Uploaded files and their cleaned copies are associated with a workspace. Authorized workspace members can view and export these data.</p>
    <p>Deleting a dataset removes its raw and cleaned files and associated forecast records from active storage. Backups are managed by the operator. Local development writes password recovery links to the development mail folder. A configured SMTP provider handles production recovery email.</p>
  </main>;
}
