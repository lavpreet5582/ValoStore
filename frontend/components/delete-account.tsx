"use client";

import { useState } from "react";
import { deleteAccount } from "@/lib/api";

export function DeleteAccount() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return <details className="rounded-xl border border-red-400/40 p-5">
    <summary className="cursor-pointer font-semibold text-red-300">Delete ValoStore account</summary>
    <form className="mt-4 grid max-w-lg gap-4" onSubmit={async e => {
      e.preventDefault();
      if (busy) return;
      const password = String(new FormData(e.currentTarget).get("password"));
      setBusy(true);
      try { await deleteAccount(password); }
      catch (err) {
        setError(err instanceof Error ? err.message : "Could not delete account.");
        setBusy(false);
      }
    }}>
      <p>This permanently deletes your ValoStore profile, wishlist, offers, history and preferences. Your Riot account is unaffected.</p>
      <label>Current ValoStore password
        <input className="mt-2 block w-full rounded border bg-background p-3" required name="password" type="password" autoComplete="current-password"/>
      </label>
      <label><input type="checkbox" required /> I understand this cannot be undone.</label>
      {error && <p role="alert">{error}</p>}
      <button disabled={busy} className="rounded bg-red-700 p-3 text-white">{busy ? "Deleting…" : "Permanently delete my account"}</button>
    </form>
  </details>;
}
