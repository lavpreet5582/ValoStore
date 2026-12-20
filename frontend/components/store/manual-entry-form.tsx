"use client";

import { useState } from "react";
import { addStoreEntry, type StoreEntry } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function ManualEntryForm({
  onAdded,
}: {
  onAdded: (entry: StoreEntry) => void;
}) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    skin_uuid: "",
    skin_name: "",
    original_price: "",
    discounted_price: "",
    note: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function set(key: keyof typeof form, value: string) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const entry = await addStoreEntry({
        skin_uuid: form.skin_uuid.trim(),
        skin_name: form.skin_name.trim() || null,
        original_price: Number(form.original_price),
        discounted_price: Number(form.discounted_price),
        note: form.note.trim() || null,
      });
      onAdded(entry);
      setForm({ skin_uuid: "", skin_name: "", original_price: "", discounted_price: "", note: "" });
      setOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save entry");
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button variant="outline" onClick={() => setOpen(true)}>
        + Add manual offer
      </Button>
    );
  }

  return (
    <form
      onSubmit={submit}
      className="grid gap-3 rounded-xl border bg-card p-5 sm:grid-cols-2"
    >
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-uuid">Skin UUID</Label>
        <Input
          id="me-uuid"
          required
          value={form.skin_uuid}
          onChange={(e) => set("skin_uuid", e.target.value)}
          placeholder="From the skin detail page URL"
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-name">Skin name (optional)</Label>
        <Input
          id="me-name"
          value={form.skin_name}
          onChange={(e) => set("skin_name", e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-orig">Original price (VP)</Label>
        <Input
          id="me-orig"
          type="number"
          min={0}
          required
          value={form.original_price}
          onChange={(e) => set("original_price", e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-disc">Discounted price (VP)</Label>
        <Input
          id="me-disc"
          type="number"
          min={0}
          required
          value={form.discounted_price}
          onChange={(e) => set("discounted_price", e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-1.5 sm:col-span-2">
        <Label htmlFor="me-note">Note (optional)</Label>
        <Input
          id="me-note"
          value={form.note}
          onChange={(e) => set("note", e.target.value)}
        />
      </div>
      {error && <p className="text-sm text-destructive sm:col-span-2">{error}</p>}
      <div className="flex gap-2 sm:col-span-2">
        <Button type="submit" disabled={busy}>
          {busy ? "Saving…" : "Save offer"}
        </Button>
        <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
